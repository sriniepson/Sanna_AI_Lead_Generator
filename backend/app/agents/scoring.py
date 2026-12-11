"""Agent 3: Qualification & Scoring. Deterministic 100-point rubric with timing/intent triggers."""
from __future__ import annotations

from ..models import Lead

INDUSTRY_FIT = {
    "Healthcare & Clinics": (26, "Website design & SEO/GEO"),
    "Real Estate": (27, "CRM / workflow automation"),
    "Education & Coaching": (25, "Website & digital marketing"),
    "Restaurants & Hospitality": (22, "Digital marketing & branding"),
    "Retail & D2C": (27, "E-commerce website & digital marketing"),
    "Manufacturing & Industrial": (24, "Custom software & workflow automation"),
    "Professional Services": (25, "Website & SEO/GEO"),
    "IT & SaaS": (26, "AI automation, SEO/GEO & web engineering"),
    "Fitness & Wellness": (23, "Website, booking & digital marketing"),
    "Automotive": (22, "Website & digital marketing"),
}
GAP_POINTS = {
    "no_website": 25,
    "fetch_failed": 6,
    "no_https": 6,
    "no_mobile_viewport": 8,
    "no_meta_description": 5,
    "thin_content": 5,
    "no_contact_path": 6,
    "slow_mobile": 8,
}
SERVICE_BY_SIGNAL = {
    "no_website": "Website design & development",
    "no_mobile_viewport": "Website redesign (mobile-first)",
    "slow_mobile": "Performance & mobile web redesign",
    "no_meta_description": "SEO/GEO",
    "thin_content": "SEO/GEO & content",
    "no_contact_path": "Website & CRM lead capture",
}


def band_for(score: int) -> str:
    return "Hot" if score >= 75 else "Warm" if score >= 50 else "Cold"


def score_lead(lead: Lead) -> Lead:
    if lead.record_status == "new":
        raise ValueError("Lead must be researched before scoring")
    reasons: list[dict] = []
    fit, service = INDUSTRY_FIT.get(lead.industry, (20, "Website & digital marketing"))
    reasons.append({"criterion": "Service fit", "points": fit, "max": 30, "why": f"{lead.industry} businesses commonly need digital services"})

    signals = {o["signal"]: o for o in (lead.website_observations or [])}
    gap_sigs = [s for s in signals if s in GAP_POINTS]
    gap = min(25, sum(GAP_POINTS[s] for s in gap_sigs))
    if gap_sigs:
        reasons.append({"criterion": "Visible digital gap", "points": gap, "max": 25,
                        "why": "; ".join(signals[s]["text"] for s in gap_sigs)})
        top = max((s for s in gap_sigs if s in SERVICE_BY_SIGNAL), key=lambda s: GAP_POINTS[s], default=None)
        if top:
            service = SERVICE_BY_SIGNAL[top]
    else:
        reasons.append({"criterion": "Visible digital gap", "points": 0, "max": 25, "why": "No gaps detected on checked pages"})

    loc_label = ", ".join(p for p in (lead.city, lead.state, lead.country) if p) or "target region"
    legit = 8 + (6 if lead.domain else 0) + (6 if (lead.city or lead.state or lead.country) else 0)
    reasons.append({"criterion": "Business legitimacy & relevance", "points": legit, "max": 20,
                    "why": f"Listed in {lead.source_name} ({loc_label})" + (" with a live website" if lead.domain else "")})

    reach = (
        (7 if lead.public_business_email else 0)
        + (4 if lead.public_business_phone or lead.whatsapp_number else 0)
        + (2 if lead.contact_page_url else 0)
        + (2 if lead.social_links_if_public else 0)
    )
    reasons.append({"criterion": "Reachability", "points": min(15, reach), "max": 15,
                    "why": "Public email/phone/WhatsApp or contact route found" if reach else "No public contact route found yet"})

    timing = 0
    timing_notes: list[str] = []
    if "hiring_signal" in signals:
        timing += 4
        timing_notes.append("actively hiring")
    if (lead.ad_pixels or []) and gap > 0:
        timing += 4
        timing_notes.append(f"running {', '.join(lead.ad_pixels)} on a site with gaps")
    if lead.pagespeed_mobile is not None and lead.pagespeed_mobile < 50:
        timing += 2
        timing_notes.append(f"mobile speed {lead.pagespeed_mobile}/100")
    reasons.append({
        "criterion": "Timing / trigger signal",
        "points": min(10, timing),
        "max": 10,
        "why": "; ".join(timing_notes) if timing_notes else "No active growth or ad-spend trigger detected",
    })

    if lead.score_overridden_by_human:
        return lead
    total = sum(r["points"] for r in reasons)
    lead.score, lead.priority_band = total, band_for(total)
    lead.score_reasons, lead.recommended_sanna_service = reasons, service
    lead.service_fit_tags = sorted(signals)
    lead.record_status = "qualified" if lead.record_status in ("researched", "research_failed") else lead.record_status
    return lead
