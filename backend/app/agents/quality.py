"""Quality Gate: filters out low-intent/random leads so only genuine service buyers enter outreach."""
from __future__ import annotations

import json
import os

import httpx
from sqlalchemy.orm import Session

from ..models import Lead
from ..services.spend_guard import can_spend, record_usage

PARKED_HINTS = ("domain for sale", "buy this domain", "godaddy", "sedo", "parked free", "coming soon", "under construction")


def _gemini_relevance(lead: Lead, key: str) -> tuple[bool, str] | None:
    obs_txt = "; ".join(o["text"] for o in (lead.website_observations or [])) or "none"
    prompt = (
        f"You are a B2B lead qualifier for Sanna Innovations (sells Web/App Development, Custom Software/CRM, "
        f"Digital Marketing, SEO/GEO, AI Automation).\n"
        f"Company: {lead.company_name} | Industry: {lead.industry} | Location: {lead.city}, {lead.country}\n"
        f"Website title: {lead.website_title or 'none'} | Tech: {lead.tech_stack} | Ads: {lead.ad_pixels}\n"
        f"Observations: {obs_txt}\n"
        "Is this a genuine SME/B2B prospect likely to buy our services (NOT a government site, chain/franchise, or irrelevant directory)?\n"
        'Reply ONLY as JSON: {"qualified": true/false, "reason": "short 10-word reason"}'
    )
    try:
        r = httpx.post(
            "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent",
            params={"key": key},
            json={"contents": [{"parts": [{"text": prompt}]}]},
            timeout=20,
        )
        r.raise_for_status()
        raw = r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
        raw = raw.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        data = json.loads(raw)
        return bool(data.get("qualified", True)), str(data.get("reason", ""))[:200]
    except Exception:
        return None


def evaluate_quality(lead: Lead, db: Session | None = None, min_score: int = 65) -> Lead:
    title = (lead.website_title or "").lower()
    if any(p in title for p in PARKED_HINTS):
        lead.quality_status = "rejected_noise"
        lead.quality_reason = "Parked or placeholder domain"
        lead.record_status = "rejected"
        return lead

    has_route = bool(
        (lead.public_business_email and lead.email_verification_status != "mx_invalid")
        or lead.public_business_phone
        or lead.whatsapp_number
        or lead.contact_page_url
    )
    if not has_route:
        lead.quality_status = "low_intent"
        lead.quality_reason = "No reachable email, phone, WhatsApp, or contact page"
        return lead

    score = lead.score or 0
    if score < min_score:
        lead.quality_status = "low_intent"
        lead.quality_reason = f"Score {score} below quality threshold ({min_score})"
        return lead

    key = os.getenv("GEMINI_API_KEY")
    if key and (db is None or can_spend(db)):
        res = _gemini_relevance(lead, key)
        if res is not None:
            if db is not None:
                record_usage(db, provider="gemini-2.0-flash", operation="quality_gate", units=1, cost_inr=0.02)
            ok, why = res
            if not ok:
                lead.quality_status = "rejected_noise"
                lead.quality_reason = why or "Filtered by AI relevance gate"
                lead.record_status = "rejected"
                return lead
            lead.quality_status = "qualified_high_intent"
            lead.quality_reason = why or f"High-intent match (score {score})"
            return lead

    lead.quality_status = "qualified_high_intent"
    lead.quality_reason = f"High-intent match (score {score}, reachable contact)"
    return lead
