"""Agent 4: Outreach Assistant. Drafts only reference recorded evidence; never auto-sent."""
from __future__ import annotations

import os

import httpx

from sqlalchemy.orm import Session

from ..models import Lead
from ..services.spend_guard import can_spend, record_usage

PITCH = {
    "no_website": "I noticed {c} doesn't appear to have a website listed publicly, which can make it harder for new customers in Bengaluru to find and trust you.",
    "no_mobile_viewport": "While looking at {d}, I noticed the site doesn't seem to be optimised for mobile screens, where most local searches now happen.",
    "no_meta_description": "I noticed {d} is missing a search description, which is a quick win for showing up better on Google.",
    "thin_content": "The homepage of {d} has quite little content describing your services, which limits how well it ranks and converts.",
    "no_contact_path": "I couldn't find an easy way to enquire on {d} (no clear contact form or page), which may cost you leads.",
    "no_https": "{d} is currently served without HTTPS, which browsers flag as 'Not secure' to visitors.",
}


def template_draft(lead: Lead) -> tuple[str, str]:
    d = lead.domain or lead.company_name
    obs = [o["signal"] for o in (lead.website_observations or []) if o["signal"] in PITCH]
    opener = PITCH[obs[0]].format(c=lead.company_name, d=d) if obs else \
        f"I came across {lead.company_name} while researching {lead.industry.lower()} businesses in Bengaluru."
    service = lead.recommended_sanna_service or "digital services"
    subject = f"Quick idea for {lead.company_name}: {service}"
    body = (f"Hi {lead.company_name} team,\n\n{opener}\n\n"
            f"At Sanna Innovations we help Bengaluru businesses with {service.lower()}. "
            f"Would you be open to a 15-minute call this week to see if we can help?\n\n"
            f"Best regards,\nSanna Innovations")
    return subject, body


def _gemini_draft(lead: Lead, key: str) -> tuple[str, str] | None:
    facts = "\n".join(f"- {o['text']} ({o['evidence']})" for o in lead.website_observations or [])
    prompt = (f"Write a short, polite B2B cold email (max 110 words) from Sanna Innovations to {lead.company_name} "
              f"({lead.industry}, Bengaluru). Recommended service: {lead.recommended_sanna_service}. "
              f"Use ONLY these verified observations, invent no facts, no fake claims:\n{facts or '- none'}\n"
              "First line: 'Subject: ...'. Then the body.")
    try:
        r = httpx.post("https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent",
                       params={"key": key}, json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=30)
        r.raise_for_status()
        text = r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
        subj, _, body = text.partition("\n")
        return subj.replace("Subject:", "").strip(), body.strip()
    except Exception:
        return None


def draft_outreach(lead: Lead, db: Session | None = None) -> Lead:
    if lead.score is None:
        raise ValueError("Lead must be scored before drafting")
    key = os.getenv("GEMINI_API_KEY")
    allowed = True if db is None else can_spend(db)
    used_gemini = bool(key and allowed)
    res = _gemini_draft(lead, key) if used_gemini else None
    if res and db is not None:
        record_usage(db, provider="gemini-2.0-flash", operation="outreach_draft", units=1, cost_inr=0.05)
    subject, body = res or template_draft(lead)
    lead.outreach_subject, lead.outreach_body, lead.outreach_status = subject, body, "draft_ready"
    return lead
