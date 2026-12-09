"""Agent 3: Qualification & Scoring. Fully deterministic and explainable (rubric from brief section 7)."""
from __future__ import annotations

from ..models import Lead

# Industry -> (service-fit points 0-30, primary recommended Sanna service)
INDUSTRY_FIT = {
    "Healthcare & Clinics": (26, "Website design & SEO/GEO"),
    "Real Estate": (27, "CRM / workflow automation"),
    "Education & Coaching": (25, "Website & digital marketing"),
    "Restaurants & Hospitality": (22, "Digital marketing & branding"),
    "Retail & D2C": (27, "E-commerce website & digital marketing"),
    "Manufacturing & Industrial": (24, "Custom software & workflow automation"),
    "Professional Services": (25, "Website & SEO/GEO"),
    "Fitness & Wellness": (23, "Website, booking & digital marketing"),
    "Automotive": (22, "Website & digital marketing"),
}
GAP_POINTS = {"no_website": 25, "fetch_failed": 18, "no_https": 6, "no_mobile_viewport": 8,
              "no_meta_description": 5, "thin_content": 5, "no_contact_path": 6}
SERVICE_BY_SIGNAL = {"no_website": "Website design & development", "no_mobile_viewport": "Website redesign (mobile-first)",
                     "no_meta_description": "SEO/GEO", "thin_content": "SEO/GEO & content", "no_contact_path": "Website & CRM lead capture"}


def band_for(score: int) -> str:
    return "Hot" if score >= 75 else "Warm" if score >= 50 else "Cold"


def score_lead(lead: Lead) -> Lead:
    if lead.record_status == "new":
        raise ValueError("Lead must be researched before scoring")
    reasons: list[dict] = []
    fit, service = INDUSTRY_FIT.get(lead.industry, (18, "Website & digital marketing"))
    reasons.append({"criterion": "Service fit", "points": fit, "max": 30, "why": f"{lead.industry} businesses commonly need digital services"})

    signals = {o["signal"]: o for o in (lead.website_observations or [])}
    gap = min(25, sum(GAP_POINTS.get(s, 0) for s in signals))
    if signals:
        reasons.append({"criterion": "Visible digital gap", "points": gap, "max": 25,
                        "why": "; ".join(o["text"] for o in signals.values() if o["signal"] in GAP_POINTS)})
        top = max((s for s in signals if s in SERVICE_BY_SIGNAL), key=lambda s: GAP_POINTS[s], default=None)
        if top:
            service = SERVICE_BY_SIGNAL[top]
    else:
        reasons.append({"criterion": "Visible digital gap", "points": 0, "max": 25, "why": "No gaps detected on checked pages"})

    legit = 8 + (6 if lead.domain else 0) + (6 if lead.city and lead.state else 0)
    reasons.append({"criterion": "Business legitimacy & relevance", "points": legit, "max": 20,
                    "why": f"Listed in {lead.source_name} with a Bengaluru location" + (" and a live website" if lead.domain else "")})

    reach = (8 if lead.public_business_email else 0) + (4 if lead.public_business_phone else 0) + (3 if lead.contact_page_url else 0)
    reasons.append({"criterion": "Reachability", "points": min(15, reach), "max": 15,
                    "why": "Public contact route found" if reach else "No public contact route found yet"})
    reasons.append({"criterion": "Timing / trigger signal", "points": 0, "max": 10, "why": "Not assessed in MVP (no growth signals collected)"})

    if lead.score_overridden_by_human:
        return lead
    total = sum(r["points"] for r in reasons)
    lead.score, lead.priority_band = total, band_for(total)
    lead.score_reasons, lead.recommended_sanna_service = reasons, service
    lead.service_fit_tags = sorted(signals)
    lead.record_status = "qualified" if lead.record_status in ("researched", "research_failed") else lead.record_status
    return lead
