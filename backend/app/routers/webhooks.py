"""Inbound Lead Capture, Meta WhatsApp Cloud API & AI Voice Call webhooks."""
from __future__ import annotations

import os
from datetime import datetime, timezone

import httpx
from fastapi import APIRouter, Depends, Header, HTTPException, Query
from fastapi.responses import PlainTextResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..agents.outreach import draft_outreach
from ..agents.quality import evaluate_quality
from ..agents.research import research_lead
from ..agents.scoring import score_lead
from ..database import get_db
from ..models import Lead, User
from ..services.activity import log_activity
from ..services.auth import get_current_user
from ..services.deduplication import dedupe_key, normalize_domain

router = APIRouter(prefix="/api", tags=["webhooks"])


@router.post("/webhooks/capture")
def capture_inbound_lead(
    body: dict,
    x_webhook_secret: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    """Unified inbound lead capture from website forms, Meta/Google Lead Ads, or landing pages."""
    expected = os.getenv("CAPTURE_WEBHOOK_SECRET")
    if expected and x_webhook_secret != expected:
        raise HTTPException(401, "Invalid webhook secret")

    company = (body.get("company_name") or body.get("name") or "").strip()
    if not company:
        raise HTTPException(422, "company_name or name is required")
    city = (body.get("city") or "").strip()
    website = (body.get("website") or body.get("company_website") or "").strip() or None
    key = dedupe_key(company, city or body.get("country", "India"), website)

    lead = db.scalars(select(Lead).where(Lead.dedupe_key == key)).first()
    if not lead:
        lead = Lead(
            company_name=company,
            industry=body.get("industry") or "Professional Services",
            city=city,
            state=body.get("state") or "",
            country=body.get("country") or "India",
            company_website=website,
            domain=normalize_domain(website),
            dedupe_key=key,
            source_name=body.get("source") or "Inbound Webhook",
            source_url=body.get("source_url") or "inbound://webhook",
            discovered_at=datetime.now(timezone.utc),
            public_business_email=(body.get("email") or "").strip() or None,
            public_business_phone=(body.get("phone") or "").strip() or None,
            whatsapp_number=(body.get("whatsapp") or "").strip() or None,
            notes=body.get("notes"),
            contact_verification_status="inbound_verified",
        )
        db.add(lead)
        db.commit()
    else:
        lead.public_business_email = lead.public_business_email or (body.get("email") or "").strip() or None
        lead.public_business_phone = lead.public_business_phone or (body.get("phone") or "").strip() or None
        lead.whatsapp_number = lead.whatsapp_number or (body.get("whatsapp") or "").strip() or None
        db.commit()

    if lead.company_website and not lead.last_checked_at:
        research_lead(db, lead, check_speed=False)
    else:
        lead.record_status = "researched" if lead.record_status == "new" else lead.record_status
    score_lead(lead)
    evaluate_quality(lead, db=db, min_score=0)
    draft_outreach(lead, db=db)
    log_activity(db, lead.lead_id, "web_form", "captured", f"Inbound capture from {lead.source_name}", actor="webhook")
    db.commit()
    return {"captured": True, "lead_id": lead.lead_id, "score": lead.score, "priority_band": lead.priority_band}


@router.get("/webhooks/whatsapp")
def whatsapp_verify(
    hub_mode: str | None = Query(default=None, alias="hub.mode"),
    hub_challenge: str | None = Query(default=None, alias="hub.challenge"),
    hub_verify_token: str | None = Query(default=None, alias="hub.verify_token"),
):
    expected = os.getenv("WHATSAPP_VERIFY_TOKEN", "sanna-wa-verify")
    if hub_mode == "subscribe" and hub_verify_token == expected and hub_challenge:
        return PlainTextResponse(hub_challenge)
    raise HTTPException(403, "Verification failed")


@router.post("/webhooks/whatsapp")
def whatsapp_incoming(body: dict, db: Session = Depends(get_db)):
    """Receives Meta WhatsApp Cloud API incoming messages and marks matching leads as replied."""
    updated = 0
    for entry in body.get("entry", []):
        for ch in entry.get("changes", []):
            for msg in ch.get("value", {}).get("messages", []):
                sender = (msg.get("from") or "").lstrip("+")
                text = (msg.get("text") or {}).get("body", "")
                if not sender:
                    continue
                lead = db.scalars(select(Lead).where(Lead.whatsapp_number == sender)).first()
                if lead:
                    lead.outreach_status = "replied"
                    lead.next_sequence_at = None
                    lead.notes = f"[WA Reply] {text}\n" + (lead.notes or "")
                    log_activity(db, lead.lead_id, "whatsapp", "replied", text[:200], actor="whatsapp_webhook")
                    updated += 1
    db.commit()
    return {"processed": updated}


@router.post("/leads/{lead_id}/send-whatsapp")
def send_whatsapp_cloud(lead_id: str, _: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Sends a message via Official Meta WhatsApp Cloud API (requires WHATSAPP_PHONE_NUMBER_ID & WHATSAPP_ACCESS_TOKEN)."""
    phone_id = os.getenv("WHATSAPP_PHONE_NUMBER_ID")
    token = os.getenv("WHATSAPP_ACCESS_TOKEN")
    if not (phone_id and token):
        raise HTTPException(409, "WhatsApp Cloud API not configured in .env; use the 1-click WhatsApp link instead")
    lead = db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(404, "Lead not found")
    if not lead.whatsapp_number:
        raise HTTPException(409, "Lead has no WhatsApp number")
    msg_text = lead.whatsapp_draft or f"Hi {lead.company_name} team, reaching out from Sanna Innovations."
    r = httpx.post(
        f"https://graph.facebook.com/v21.0/{phone_id}/messages",
        headers={"Authorization": f"Bearer {token}"},
        json={"messaging_product": "whatsapp", "to": lead.whatsapp_number, "type": "text", "text": {"body": msg_text}},
        timeout=15,
    )
    if r.status_code >= 400:
        raise HTTPException(502, f"WhatsApp API error: {r.text[:200]}")
    lead.outreach_status = "sent"
    lead.record_status = "contacted"
    log_activity(db, lead.lead_id, "whatsapp", "sent", f"Sent via WhatsApp Cloud API to {lead.whatsapp_number}")
    db.commit()
    return lead


@router.post("/webhooks/call-outcome")
def call_outcome_webhook(body: dict, db: Session = Depends(get_db)):
    """Syncs AI Voice Agent (Bolna/Vapi/Exotel) call outcomes and transcripts back to the lead."""
    lead_id = body.get("lead_id")
    phone = body.get("phone")
    lead = db.get(Lead, lead_id) if lead_id else None
    if not lead and phone:
        lead = db.scalars(select(Lead).where(Lead.public_business_phone == phone)).first()
    if not lead:
        raise HTTPException(404, "Lead not found")
    if outcome := body.get("outcome"):
        lead.call_outcome = outcome
        log_activity(db, lead.lead_id, "call", "call_logged", f"AI Call outcome: {outcome}", actor="voice_agent")
        if outcome.lower() in ("interested", "meeting booked"):
            lead.record_status = "contacted"
            lead.outreach_status = "replied"
    if transcript := body.get("transcript"):
        lead.notes = f"[AI Call Transcript]\n{transcript[:800]}\n\n" + (lead.notes or "")
    db.commit()
    return {"updated": True, "lead_id": lead.lead_id}
