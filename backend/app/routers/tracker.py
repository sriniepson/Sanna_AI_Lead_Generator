from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Lead, LeadActivity, User
from ..services.activity import log_activity
from ..services.auth import get_current_user

router = APIRouter(prefix="/api", tags=["tracker"])


@router.get("/tracker")
def get_tracker(stage: str = "all", _: User = Depends(get_current_user), db: Session = Depends(get_db)):
    cnt = lambda *w: db.scalar(select(func.count()).select_from(Lead).where(*w)) or 0
    funnel = {
        "qualified": cnt(Lead.score.is_not(None), Lead.record_status != "rejected"),
        "sent_1": cnt(Lead.outreach_status == "sent", Lead.sequence_step == 1),
        "followed_up": cnt(Lead.sequence_step >= 2, Lead.outreach_status == "sent"),
        "bounced": cnt(Lead.outreach_status == "email_bounced"),
        "replied": cnt(Lead.outreach_status == "replied"),
        "contacted": cnt(Lead.record_status == "contacted"),
    }
    stmt = select(Lead).where(Lead.record_status != "rejected").order_by(Lead.score.is_(None), Lead.score.desc(), Lead.discovered_at.desc()).limit(300)
    if stage == "sent_1":
        stmt = stmt.where(Lead.outreach_status == "sent", Lead.sequence_step == 1)
    elif stage == "followed_up":
        stmt = stmt.where(Lead.sequence_step >= 2, Lead.outreach_status == "sent")
    elif stage == "bounced":
        stmt = stmt.where(Lead.outreach_status == "email_bounced")
    elif stage == "replied":
        stmt = stmt.where(Lead.outreach_status == "replied")
    elif stage == "fallback":
        stmt = stmt.where(Lead.fallback_channel.is_not(None))
    elif stage == "qualified":
        stmt = stmt.where(Lead.score.is_not(None), Lead.outreach_status.in_(["not_drafted", "draft_ready", "approved"]))
    return {"funnel": funnel, "leads": db.scalars(stmt).all()}


@router.get("/leads/{lead_id}/activities")
def list_activities(lead_id: str, _: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not db.get(Lead, lead_id):
        raise HTTPException(404, "Lead not found")
    return db.scalars(select(LeadActivity).where(LeadActivity.lead_id == lead_id).order_by(LeadActivity.created_at.desc())).all()


@router.post("/leads/{lead_id}/activity")
def add_activity(lead_id: str, body: dict, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    lead = db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(404, "Lead not found")
    channel = body.get("channel", "system")
    event = body.get("event", "note")
    detail = body.get("detail", "")
    act = log_activity(db, lead_id, channel, event, detail, actor=user.name)
    if body.get("mark_contacted"):
        lead.record_status = "contacted"
    db.commit()
    return act
