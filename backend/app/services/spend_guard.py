"""Spend tracking and budget cap enforcement (brief Section 11)."""
from __future__ import annotations

import os
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import ApiUsageLog


def monthly_cap_inr() -> float:
    return float(os.getenv("MONTHLY_SPEND_CAP_INR", "9000"))


def daily_alert_inr() -> float:
    return float(os.getenv("DAILY_SPEND_ALERT_INR", "300"))


def spend_totals(db: Session) -> dict:
    now = datetime.now(timezone.utc)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0).replace(tzinfo=None)
    day_start = now.replace(hour=0, minute=0, second=0, microsecond=0).replace(tzinfo=None)
    month_inr = db.scalar(select(func.coalesce(func.sum(ApiUsageLog.cost_inr), 0.0)).where(ApiUsageLog.created_at >= month_start)) or 0.0
    day_inr = db.scalar(select(func.coalesce(func.sum(ApiUsageLog.cost_inr), 0.0)).where(ApiUsageLog.created_at >= day_start)) or 0.0
    cap = monthly_cap_inr()
    alert = daily_alert_inr()
    return {
        "today_inr": round(float(day_inr), 2),
        "month_inr": round(float(month_inr), 2),
        "monthly_cap_inr": cap,
        "daily_alert_inr": alert,
        "cap_reached": month_inr >= cap,
        "daily_alert_triggered": day_inr >= alert,
    }


def can_spend(db: Session) -> bool:
    return not spend_totals(db)["cap_reached"]


def record_usage(db: Session, provider: str, operation: str, units: int = 1, cost_inr: float = 0.0) -> None:
    db.add(ApiUsageLog(provider=provider, operation=operation, units=units, cost_inr=cost_inr))
