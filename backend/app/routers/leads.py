from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Lead

router = APIRouter(prefix="/api/leads", tags=["leads"])
EDITABLE = {"record_status", "owner", "notes", "next_follow_up_date", "outreach_status",
            "outreach_subject", "outreach_body"}


@router.get("")
def list_leads(q: str | None = None, priority: str | None = None, status: str | None = None,
               industry: str | None = None, db: Session = Depends(get_db),
               limit: int = Query(200, le=1000)):
    stmt = select(Lead).order_by(Lead.discovered_at.desc()).limit(limit)
    if q:
        like = f"%{q}%"
        stmt = stmt.where(or_(Lead.company_name.ilike(like), Lead.domain.ilike(like)))
    if priority:
        stmt = stmt.where(Lead.priority_band == priority)
    if status:
        stmt = stmt.where(Lead.record_status == status)
    if industry:
        stmt = stmt.where(Lead.industry == industry)
    return db.scalars(stmt).all()


@router.get("/{lead_id}")
def get_lead(lead_id: str, db: Session = Depends(get_db)):
    lead = db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(404, "Lead not found")
    return lead


@router.patch("/{lead_id}")
def update_lead(lead_id: str, patch: dict, db: Session = Depends(get_db)):
    lead = db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(404, "Lead not found")
    for k, v in patch.items():
        if k in EDITABLE:
            setattr(lead, k, v)
    db.commit()
    return lead
