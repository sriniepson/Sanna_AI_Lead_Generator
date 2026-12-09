import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


def _now():
    return datetime.now(timezone.utc)


class Lead(Base):
    __tablename__ = "leads"
    lead_id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    company_name: Mapped[str] = mapped_column(String, index=True)
    industry: Mapped[str] = mapped_column(String, default="")
    city: Mapped[str] = mapped_column(String, default="")
    state: Mapped[str] = mapped_column(String, default="")
    company_website: Mapped[str | None] = mapped_column(String, nullable=True)
    domain: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    dedupe_key: Mapped[str] = mapped_column(String, unique=True, index=True)
    source_name: Mapped[str] = mapped_column(String)
    source_url: Mapped[str] = mapped_column(String)
    discovered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    last_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    record_status: Mapped[str] = mapped_column(String, default="new")
    public_business_email: Mapped[str | None] = mapped_column(String, nullable=True)
    public_business_phone: Mapped[str | None] = mapped_column(String, nullable=True)
    contact_page_url: Mapped[str | None] = mapped_column(String, nullable=True)
    contact_verification_status: Mapped[str] = mapped_column(String, default="not_checked")
    website_title: Mapped[str | None] = mapped_column(String, nullable=True)
    meta_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    website_observations: Mapped[list] = mapped_column(JSON, default=list)
    social_links_if_public: Mapped[list] = mapped_column(JSON, default=list)
    service_fit_tags: Mapped[list] = mapped_column(JSON, default=list)
    score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    priority_band: Mapped[str | None] = mapped_column(String, nullable=True)
    score_reasons: Mapped[list] = mapped_column(JSON, default=list)
    recommended_sanna_service: Mapped[str | None] = mapped_column(String, nullable=True)
    score_overridden_by_human: Mapped[bool] = mapped_column(Boolean, default=False)
    outreach_subject: Mapped[str | None] = mapped_column(String, nullable=True)
    outreach_body: Mapped[str | None] = mapped_column(Text, nullable=True)
    outreach_status: Mapped[str] = mapped_column(String, default="not_drafted")
    owner: Mapped[str | None] = mapped_column(String, nullable=True)
    next_follow_up_date: Mapped[str | None] = mapped_column(String, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class DiscoveryRun(Base):
    __tablename__ = "discovery_runs"
    run_id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    industry: Mapped[str] = mapped_column(String)
    city: Mapped[str] = mapped_column(String)
    keywords: Mapped[list] = mapped_column(JSON, default=list)
    source_name: Mapped[str] = mapped_column(String)
    status: Mapped[str] = mapped_column(String, default="running")
    fetched: Mapped[int] = mapped_column(Integer, default=0)
    saved: Mapped[int] = mapped_column(Integer, default=0)
    duplicates: Mapped[int] = mapped_column(Integer, default=0)
    failed: Mapped[int] = mapped_column(Integer, default=0)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    est_cost_inr: Mapped[float] = mapped_column(Float, default=0)


class ApiUsageLog(Base):
    __tablename__ = "api_usage_logs"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    provider: Mapped[str] = mapped_column(String)
    operation: Mapped[str] = mapped_column(String)
    units: Mapped[int] = mapped_column(Integer, default=1)
    cost_inr: Mapped[float] = mapped_column(Float, default=0.0)
