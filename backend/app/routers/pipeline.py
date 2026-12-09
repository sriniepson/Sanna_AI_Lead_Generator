from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..agents.research import research_lead
from ..database import get_db
from ..models import Lead

router = APIRouter(prefix="/api", tags=["pipeline"])


@router.post("/leads/{lead_id}/research")
def research_one(lead_id: str, db: Session = Depends(get_db)):
    lead = db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(404, "Lead not found")
    return research_lead(db, lead)


@router.post("/research/batch")
def research_batch(limit: int = 20, db: Session = Depends(get_db)):
    leads = db.scalars(select(Lead).where(Lead.record_status == "new").limit(limit)).all()
    ok = failed = 0
    for l in leads:
        try:
            research_lead(db, l)
            ok += 1
        except Exception:  # one failure must not stop the batch
            db.rollback()
            failed += 1
    return {"attempted": len(leads), "ok": ok, "failed": failed}


from ..agents.outreach import draft_outreach
from ..agents.scoring import band_for, score_lead


def _get(db, lead_id):
    lead = db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(404, "Lead not found")
    return lead


@router.post("/leads/{lead_id}/score")
def score_one(lead_id: str, db: Session = Depends(get_db)):
    lead = _get(db, lead_id)
    try:
        score_lead(lead)
    except ValueError as e:
        raise HTTPException(409, str(e))
    db.commit()
    return lead


@router.post("/leads/{lead_id}/override")
def override_score(lead_id: str, body: dict, db: Session = Depends(get_db)):
    lead = _get(db, lead_id)
    score = max(0, min(100, int(body["score"])))
    lead.score, lead.priority_band, lead.score_overridden_by_human = score, band_for(score), True
    lead.score_reasons = [*(lead.score_reasons or []), {"criterion": "Human override", "points": score, "max": 100, "why": body.get("reason", "")}]
    db.commit()
    return lead


@router.post("/leads/{lead_id}/draft")
def draft_one(lead_id: str, db: Session = Depends(get_db)):
    lead = _get(db, lead_id)
    try:
        draft_outreach(lead, db=db)
    except ValueError as e:
        raise HTTPException(409, str(e))
    db.commit()
    return lead


@router.post("/draft/batch")
def draft_batch(limit: int = 20, db: Session = Depends(get_db)):
    leads = db.scalars(
        select(Lead)
        .where(Lead.score.is_not(None), Lead.outreach_status == "not_drafted")
        .order_by(Lead.score.desc())
        .limit(limit)
    ).all()
    drafted = 0
    for l in leads:
        draft_outreach(l, db=db)
        drafted += 1
    db.commit()
    return {"drafted": drafted}


@router.post("/score/batch")
def score_batch(db: Session = Depends(get_db)):
    leads = db.scalars(select(Lead).where(Lead.record_status.in_(["researched", "research_failed"]))).all()
    for l in leads:
        score_lead(l)
    db.commit()
    return {"scored": len(leads)}
