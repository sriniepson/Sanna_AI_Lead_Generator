from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import DiscoveryRun, Lead, User
from ..services.auth import get_current_user
from ..services.exporter import to_csv, to_xlsx
from ..services.spend_guard import spend_totals

router = APIRouter(prefix="/api", tags=["reports"])


@router.get("/export")
def export(format: str = "csv", priority: str | None = None, status: str | None = None,
           country: str | None = None, _: User = Depends(get_current_user), db: Session = Depends(get_db)):
    stmt = select(Lead).order_by(Lead.score.is_(None), Lead.score.desc(), Lead.company_name)
    if priority:
        stmt = stmt.where(Lead.priority_band == priority)
    if status:
        stmt = stmt.where(Lead.record_status == status)
    if country:
        stmt = stmt.where(Lead.country == country)
    leads = db.scalars(stmt).all()
    if format == "xlsx":
        return Response(to_xlsx(leads), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        headers={"Content-Disposition": 'attachment; filename="sanna_leads.xlsx"'})
    return Response(to_csv(leads), media_type="text/csv", headers={"Content-Disposition": 'attachment; filename="sanna_leads.csv"'})


@router.get("/summary")
def summary(_: User = Depends(get_current_user), db: Session = Depends(get_db)):
    count = lambda *w: db.scalar(select(func.count()).select_from(Lead).where(*w)) or 0
    today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    runs = db.scalars(select(DiscoveryRun).where(DiscoveryRun.started_at >= today.replace(tzinfo=None))).all()
    return {
        "total": count(),
        "researched": count(Lead.record_status.in_(["researched", "qualified", "contacted"])),
        "failed_research": count(Lead.record_status == "research_failed"),
        "qualified": count(Lead.score.is_not(None)),
        "hot": count(Lead.priority_band == "Hot"),
        "warm": count(Lead.priority_band == "Warm"),
        "cold": count(Lead.priority_band == "Cold"),
        "with_contact": count(Lead.public_business_email.is_not(None) | Lead.public_business_phone.is_not(None) | Lead.whatsapp_number.is_not(None)),
        "drafts": count(Lead.outreach_status != "not_drafted"),
        "sent": count(Lead.outreach_status == "sent"),
        "spend": spend_totals(db),
        "today": {
            "runs": len(runs),
            "fetched": sum(r.fetched for r in runs),
            "saved": sum(r.saved for r in runs),
            "duplicates": sum(r.duplicates for r in runs),
            "failed": sum(r.failed for r in runs),
            "est_cost_inr": sum(r.est_cost_inr for r in runs),
        },
    }
