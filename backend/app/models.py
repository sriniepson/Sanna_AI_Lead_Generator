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
    country: Mapped[str] = mapped_column(String, default="India")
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
    whatsapp_number: Mapped[str | None] = mapped_column(String, nullable=True)
    whatsapp_draft: Mapped[str | None] = mapped_column(Text, nullable=True)
    call_script: Mapped[str | None] = mapped_column(Text, nullable=True)
    social_dm_draft: Mapped[str | None] = mapped_column(Text, nullable=True)
    call_outcome: Mapped[str | None] = mapped_column(String, nullable=True)
    tech_stack: Mapped[list] = mapped_column(JSON, default=list)
    ad_pixels: Mapped[list] = mapped_column(JSON, default=list)
    pagespeed_mobile: Mapped[int | None] = mapped_column(Integer, nullable=True)
    email_verification_status: Mapped[str] = mapped_column(String, default="not_checked")
    email_sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    email_message_id: Mapped[str | None] = mapped_column(String, nullable=True)
    sequence_step: Mapped[int] = mapped_column(Integer, default=0)
    next_sequence_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    quality_status: Mapped[str] = mapped_column(String, default="pending")
    quality_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    fallback_channel: Mapped[str | None] = mapped_column(String, nullable=True)
    owner: Mapped[str | None] = mapped_column(String, nullable=True)
    next_follow_up_date: Mapped[str | None] = mapped_column(String, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class DiscoveryRun(Base):
    __tablename__ = "discovery_runs"
    run_id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    industry: Mapped[str] = mapped_column(String)
    country: Mapped[str] = mapped_column(String, default="India")
    state: Mapped[str] = mapped_column(String, default="")
    city: Mapped[str] = mapped_column(String, default="")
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


class SendingAccount(Base):
    __tablename__ = "sending_accounts"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    label: Mapped[str] = mapped_column(String, default="Primary SMTP")
    email: Mapped[str] = mapped_column(String, unique=True)
    smtp_host: Mapped[str] = mapped_column(String, default="smtp.gmail.com")
    smtp_port: Mapped[int] = mapped_column(Integer, default=587)
    smtp_user: Mapped[str] = mapped_column(String)
    smtp_password: Mapped[str] = mapped_column(String)
    daily_limit: Mapped[int] = mapped_column(Integer, default=40)
    sent_today: Mapped[int] = mapped_column(Integer, default=0)
    last_sent_date: Mapped[str] = mapped_column(String, default="")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class BackgroundJob(Base):
    __tablename__ = "background_jobs"
    job_id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    kind: Mapped[str] = mapped_column(String)
    status: Mapped[str] = mapped_column(String, default="running")
    total: Mapped[int] = mapped_column(Integer, default=0)
    done: Mapped[int] = mapped_column(Integer, default=0)
    ok: Mapped[int] = mapped_column(Integer, default=0)
    failed: Mapped[int] = mapped_column(Integer, default=0)
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String)
    email: Mapped[str] = mapped_column(String, unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String)
    role: Mapped[str] = mapped_column(String, default="user")  # "admin" | "user"
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class AutopilotRule(Base):
    __tablename__ = "autopilot_rules"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String)
    industry: Mapped[str] = mapped_column(String)
    country: Mapped[str] = mapped_column(String, default="India")
    state: Mapped[str] = mapped_column(String, default="")
    city: Mapped[str] = mapped_column(String, default="")
    keywords: Mapped[list] = mapped_column(JSON, default=list)
    limit: Mapped[int] = mapped_column(Integer, default=50)
    min_score: Mapped[int] = mapped_column(Integer, default=70)
    auto_send_email: Mapped[bool] = mapped_column(Boolean, default=False)
    run_hour_utc: Mapped[int] = mapped_column(Integer, default=4)  # 09:30 IST
    last_run_date: Mapped[str] = mapped_column(String, default="")
    last_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class LeadActivity(Base):
    __tablename__ = "lead_activities"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    lead_id: Mapped[str] = mapped_column(String, index=True)
    channel: Mapped[str] = mapped_column(String)  # email, whatsapp, call, social, web_form, system
    event: Mapped[str] = mapped_column(String)    # sent, followup_sent, bounced, replied, fallback_routed, call_logged, etc.
    detail: Mapped[str] = mapped_column(Text, default="")
    actor: Mapped[str] = mapped_column(String, default="system")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
