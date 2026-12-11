from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from ..agents.outreach import draft_outreach
from ..agents.research import research_lead
from ..agents.scoring import band_for, score_lead
from ..database import SessionLocal, get_db
from ..models import BackgroundJob, Lead, User
from ..services.auth import get_current_user, require_admin

router = APIRouter(prefix="/api", tags=["pipeline"])


def _get(db: Session, lead_id: str) -> Lead:
    lead = db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(404, "Lead not found")
    return lead


@router.post("/leads/{lead_id}/research")
def research_one(lead_id: str, check_speed: bool = False, _: User = Depends(get_current_user), db: Session = Depends(get_db)):
    lead = _get(db, lead_id)
    return research_lead(db, lead, check_speed=check_speed)


@router.post("/research/batch")
def research_batch(limit: int = 100, check_speed: bool = False, _: User = Depends(get_current_user), db: Session = Depends(get_db)):
    leads = db.scalars(select(Lead).where(Lead.record_status == "new").limit(limit)).all()
    ok = failed = 0
    for l in leads:
        try:
            research_lead(db, l, check_speed=check_speed)
            ok += 1
        except Exception:
            db.rollback()
            failed += 1
    return {"attempted": len(leads), "ok": ok, "failed": failed}


def _bg_research_and_score(job_id: str, lead_ids: list[str], check_speed: bool) -> None:
    db = SessionLocal()
    try:
        job = db.get(BackgroundJob, job_id)
        if not job:
            return
        for lid in lead_ids:
            lead = db.get(Lead, lid)
            if not lead:
                job.done += 1
                continue
            try:
                research_lead(db, lead, check_speed=check_speed)
                score_lead(lead)
                db.commit()
                job.ok += 1
            except Exception:
                db.rollback()
                job.failed += 1
            job.done += 1
            db.commit()
        job.status = "completed"
        job.message = f"Researched & scored {job.ok} of {job.total} leads"
        db.commit()
    except Exception as e:
        db.rollback()
        if job := db.get(BackgroundJob, job_id):
            job.status, job.message = "failed", str(e)[:300]
            db.commit()
    finally:
        db.close()


@router.post("/jobs/research-score")
def start_research_job(background_tasks: BackgroundTasks, body: dict | None = None, _: User = Depends(get_current_user), db: Session = Depends(get_db)):
    body = body or {}
    ids = body.get("lead_ids")
    limit = int(body.get("limit", 200))
    check_speed = bool(body.get("check_speed", False))
    if ids:
        target_ids = list(db.scalars(select(Lead.lead_id).where(Lead.lead_id.in_(ids))))
    else:
        target_ids = list(db.scalars(select(Lead.lead_id).where(Lead.record_status == "new").limit(limit)))
    job = BackgroundJob(kind="research_score", total=len(target_ids))
    db.add(job)
    db.commit()
    if not target_ids:
        job.status = "completed"
        job.message = "No pending leads to research"
        db.commit()
    else:
        background_tasks.add_task(_bg_research_and_score, job.job_id, target_ids, check_speed)
    return job


@router.get("/jobs/{job_id}")
def get_job(job_id: str, _: User = Depends(get_current_user), db: Session = Depends(get_db)):
    job = db.get(BackgroundJob, job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    return job


@router.post("/leads/{lead_id}/score")
def score_one(lead_id: str, _: User = Depends(get_current_user), db: Session = Depends(get_db)):
    lead = _get(db, lead_id)
    try:
        score_lead(lead)
    except ValueError as e:
        raise HTTPException(409, str(e))
    db.commit()
    return lead


@router.post("/leads/{lead_id}/override")
def override_score(lead_id: str, body: dict, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    lead = _get(db, lead_id)
    score = max(0, min(100, int(body["score"])))
    lead.score, lead.priority_band, lead.score_overridden_by_human = score, band_for(score), True
    lead.score_reasons = [*(lead.score_reasons or []), {"criterion": "Human override", "points": score, "max": 100, "why": body.get("reason", "")}]
    db.commit()
    return lead


@router.post("/leads/{lead_id}/draft")
def draft_one(lead_id: str, _: User = Depends(get_current_user), db: Session = Depends(get_db)):
    lead = _get(db, lead_id)
    try:
        draft_outreach(lead, db=db)
    except ValueError as e:
        raise HTTPException(409, str(e))
    db.commit()
    return lead


@router.post("/draft/batch")
def draft_batch(limit: int = 100, body: dict | None = None, _: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ids = (body or {}).get("lead_ids")
    stmt = select(Lead).where(Lead.score.is_not(None))
    if ids:
        stmt = stmt.where(Lead.lead_id.in_(ids))
    else:
        stmt = stmt.where(or_(
            Lead.outreach_status == "not_drafted",
            Lead.whatsapp_draft.is_(None),
            Lead.call_script.is_(None),
        ))
    leads = db.scalars(stmt.order_by(Lead.score.desc()).limit(limit)).all()
    drafted = 0
    for l in leads:
        draft_outreach(l, db=db)
        drafted += 1
    db.commit()
    return {"drafted": drafted}


@router.post("/score/batch")
def score_batch(_: User = Depends(get_current_user), db: Session = Depends(get_db)):
    leads = db.scalars(select(Lead).where(Lead.record_status.in_(["researched", "research_failed"]))).all()
    for l in leads:
        score_lead(l)
    db.commit()
    return {"scored": len(leads)}
