from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..agents.quality import evaluate_quality
from ..database import SessionLocal, get_db
from ..models import AutopilotRule, Lead, User
from ..services.auth import get_current_user, require_admin
from ..services.autopilot import run_autopilot_rule

router = APIRouter(prefix="/api", tags=["autopilot"])


@router.get("/autopilot")
def list_rules(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    return db.scalars(select(AutopilotRule).order_by(AutopilotRule.created_at.desc())).all()


@router.post("/autopilot")
def create_rule(body: dict, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    rule = AutopilotRule(
        name=body.get("name") or f"{body['industry']} ({body.get('city') or body.get('country') or 'Global'})",
        industry=body["industry"],
        country=body.get("country", "India"),
        state=body.get("state", ""),
        city=body.get("city", ""),
        keywords=body.get("keywords") or [],
        limit=max(10, min(500, int(body.get("limit", 50)))),
        min_score=max(0, min(100, int(body.get("min_score", 70)))),
        auto_send_email=bool(body.get("auto_send_email", False)),
        run_hour_utc=int(body.get("run_hour_utc", 4)),
    )
    db.add(rule)
    db.commit()
    return rule


@router.patch("/autopilot/{rule_id}")
def toggle_rule(rule_id: str, body: dict, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    rule = db.get(AutopilotRule, rule_id)
    if not rule:
        raise HTTPException(404, "Rule not found")
    for k in ("is_active", "auto_send_email", "min_score", "limit"):
        if k in body:
            setattr(rule, k, body[k])
    db.commit()
    return rule


@router.delete("/autopilot/{rule_id}")
def delete_rule(rule_id: str, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    rule = db.get(AutopilotRule, rule_id)
    if not rule:
        raise HTTPException(404, "Rule not found")
    db.delete(rule)
    db.commit()
    return {"deleted": True}


def _run_bg(rule_id: str) -> None:
    with SessionLocal() as db:
        if rule := db.get(AutopilotRule, rule_id):
            run_autopilot_rule(db, rule)


@router.post("/autopilot/{rule_id}/run")
def trigger_rule(rule_id: str, background_tasks: BackgroundTasks, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    rule = db.get(AutopilotRule, rule_id)
    if not rule:
        raise HTTPException(404, "Rule not found")
    background_tasks.add_task(_run_bg, rule_id)
    return {"started": True, "rule_id": rule_id}


@router.post("/leads/{lead_id}/quality")
def check_quality(lead_id: str, min_score: int = 65, _: User = Depends(get_current_user), db: Session = Depends(get_db)):
    lead = db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(404, "Lead not found")
    evaluate_quality(lead, db=db, min_score=min_score)
    db.commit()
    return lead
