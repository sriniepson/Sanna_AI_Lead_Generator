from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Lead, User
from ..services.auth import get_current_user, require_admin

router = APIRouter(prefix="/api/leads", tags=["leads"])
EDITABLE = {
    "record_status", "owner", "notes", "next_follow_up_date", "outreach_status",
    "outreach_subject", "outreach_body", "whatsapp_draft", "call_script",
    "social_dm_draft", "call_outcome",
}


@router.get("")
def list_leads(q: str | None = None, priority: str | None = None, status: str | None = None,
               industry: str | None = None, country: str | None = None,
               sort: str = "score_desc", mine: bool = False, due: bool = False,
               user: User = Depends(get_current_user),
               db: Session = Depends(get_db), limit: int = Query(500, le=2000)):
    order = (Lead.score.is_(None), Lead.score.desc(), Lead.discovered_at.desc()) if sort == "score_desc" else (Lead.discovered_at.desc(),)
    stmt = select(Lead).order_by(*order).limit(limit)
    if q:
        like = f"%{q}%"
        stmt = stmt.where(or_(Lead.company_name.ilike(like), Lead.domain.ilike(like), Lead.city.ilike(like)))
    if priority:
        stmt = stmt.where(Lead.priority_band == priority)
    if status:
        stmt = stmt.where(Lead.record_status == status)
    if industry:
        stmt = stmt.where(Lead.industry == industry)
    if country:
        stmt = stmt.where(Lead.country == country)
    if mine:
        stmt = stmt.where(Lead.owner == user.name)
    if due:
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        stmt = stmt.where(Lead.next_follow_up_date.is_not(None), Lead.next_follow_up_date != "", Lead.next_follow_up_date <= today)
    return db.scalars(stmt).all()


@router.post("/bulk")
def bulk_update(body: dict, _: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ids = body.get("lead_ids") or []
    if not ids:
        return {"updated": 0}
    leads = db.scalars(select(Lead).where(Lead.lead_id.in_(ids))).all()
    for lead in leads:
        for k in ("record_status", "owner", "outreach_status"):
            if k in body and body[k] is not None:
                setattr(lead, k, body[k])
    db.commit()
    return {"updated": len(leads)}


@router.post("/bulk-delete")
def bulk_delete(body: dict, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    ids = body.get("lead_ids") or []
    if not ids:
        return {"deleted": 0}
    leads = db.scalars(select(Lead).where(Lead.lead_id.in_(ids))).all()
    for lead in leads:
        db.delete(lead)
    db.commit()
    return {"deleted": len(leads)}


@router.get("/{lead_id}")
def get_lead(lead_id: str, _: User = Depends(get_current_user), db: Session = Depends(get_db)):
    lead = db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(404, "Lead not found")
    return lead


@router.patch("/{lead_id}")
def update_lead(lead_id: str, patch: dict, _: User = Depends(get_current_user), db: Session = Depends(get_db)):
    lead = db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(404, "Lead not found")
    for k, v in patch.items():
        if k in EDITABLE:
            setattr(lead, k, v)
    db.commit()
    return lead


@router.delete("/{lead_id}")
def delete_lead(lead_id: str, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    lead = db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(404, "Lead not found")
    db.delete(lead)
    db.commit()
    return {"deleted": True}
