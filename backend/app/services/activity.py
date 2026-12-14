"""Per-lead activity logging & multi-channel fallback routing."""
from __future__ import annotations

from sqlalchemy.orm import Session

from ..models import Lead, LeadActivity


def log_activity(db: Session, lead_id: str, channel: str, event: str, detail: str = "", actor: str = "system") -> LeadActivity:
    act = LeadActivity(lead_id=lead_id, channel=channel, event=event, detail=detail[:500], actor=actor)
    db.add(act)
    return act


def pick_fallback_channel(lead: Lead) -> str:
    if lead.whatsapp_number:
        return "whatsapp"
    if lead.public_business_phone:
        return "call"
    if lead.social_links_if_public:
        return "social"
    if lead.contact_page_url:
        return "web_form"
    return "unreachable"


def route_email_fallback(db: Session, lead: Lead, reason: str, actor: str = "system") -> str:
    lead.email_verification_status = "bounced"
    lead.outreach_status = "email_bounced"
    lead.next_sequence_at = None
    channel = pick_fallback_channel(lead)
    lead.fallback_channel = channel
    log_activity(db, lead.lead_id, "email", "bounced", reason, actor=actor)
    log_activity(
        db,
        lead.lead_id,
        channel,
        "fallback_routed",
        f"Email failed ({reason[:80]}); routed to {channel}",
        actor="system",
    )
    return channel
