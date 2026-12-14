"""Autonomous pipeline runner & daily scheduler."""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..agents.discovery import run_discovery
from ..agents.outreach import draft_outreach
from ..agents.quality import evaluate_quality
from ..agents.research import research_lead
from ..agents.scoring import score_lead
from ..database import SessionLocal
from ..models import AutopilotRule, Lead
from ..schemas import DiscoveryRequest
from ..services.mailer import send_lead_email, sync_imap_replies


def run_autopilot_rule(db: Session, rule: AutopilotRule) -> dict:
    req = DiscoveryRequest(
        industry=rule.industry,
        country=rule.country,
        state=rule.state,
        city=rule.city,
        keywords=rule.keywords or [],
        limit=rule.limit,
        adapter="all",
    )
    run = run_discovery(db, req)
    new_leads = db.scalars(
        select(Lead).where(Lead.record_status == "new").order_by(Lead.discovered_at.desc()).limit(rule.limit)
    ).all()

    researched = qualified = drafted = sent = 0
    for lead in new_leads:
        try:
            research_lead(db, lead, check_speed=False)
            score_lead(lead)
            evaluate_quality(lead, db=db, min_score=rule.min_score)
            db.commit()
            researched += 1
            if lead.quality_status == "qualified_high_intent":
                qualified += 1
                draft_outreach(lead, db=db)
                db.commit()
                drafted += 1
                if rule.auto_send_email and lead.public_business_email:
                    try:
                        send_lead_email(db, lead, step=0)
                        sent += 1
                    except Exception:
                        pass
        except Exception:
            db.rollback()

    try:
        sync_imap_replies(db)
    except Exception:
        pass

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    summary = f"Fetched {run.fetched}, saved {run.saved}, qualified {qualified}, drafted {drafted}, sent {sent}"
    rule.last_run_date = today
    rule.last_summary = summary
    db.commit()
    return {
        "rule_id": rule.id,
        "fetched": run.fetched,
        "saved": run.saved,
        "researched": researched,
        "qualified": qualified,
        "drafted": drafted,
        "sent": sent,
        "summary": summary,
    }


async def autopilot_loop() -> None:
    """Checks every 60s if any active AutopilotRule is due for today's run."""
    while True:
        await asyncio.sleep(60)
        try:
            now = datetime.now(timezone.utc)
            today = now.strftime("%Y-%m-%d")
            with SessionLocal() as db:
                rules = db.scalars(
                    select(AutopilotRule).where(
                        AutopilotRule.is_active.is_(True),
                        AutopilotRule.last_run_date != today,
                        AutopilotRule.run_hour_utc <= now.hour,
                    )
                ).all()
                for r in rules:
                    await asyncio.to_thread(run_autopilot_rule, db, r)
        except asyncio.CancelledError:
            break
        except Exception:
            continue
