import pytest

from app.agents.outreach import template_draft
from app.agents.scoring import band_for, score_lead
from app.models import Lead


def mk(**kw):
    base = dict(company_name="Acme Clinic", industry="Healthcare & Clinics", city="Bengaluru", state="Karnataka",
                domain="acme.in", source_name="OpenStreetMap", source_url="u", record_status="researched",
                website_observations=[], public_business_email=None, public_business_phone=None, contact_page_url=None)
    return Lead(**{**base, **kw})


def test_bands():
    assert band_for(75) == "Hot" and band_for(50) == "Warm" and band_for(49) == "Cold"


def test_requires_research():
    with pytest.raises(ValueError):
        score_lead(mk(record_status="new"))


def test_no_website_is_hot_with_reasons():
    l = score_lead(mk(domain=None, website_observations=[{"signal": "no_website", "text": "none", "evidence": "u"}], public_business_phone="123"))
    assert l.score >= 50 and l.score_reasons and l.recommended_sanna_service == "Website design & development"


def test_draft_uses_evidence():
    l = score_lead(mk(website_observations=[{"signal": "no_mobile_viewport", "text": "x", "evidence": "u"}]))
    subj, body = template_draft(l)
    assert "mobile" in body and "Acme Clinic" in subj
