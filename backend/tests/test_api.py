from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models import Lead
from app.services.spend_guard import can_spend, record_usage

engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
TestingSession = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
Base.metadata.create_all(engine)


def override_db():
    db = TestingSession()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_db
client = TestClient(app)


def test_health_and_industries():
    assert client.get("/api/health").json() == {"ok": True}
    inds = client.get("/api/runs/industries").json()
    assert "Healthcare & Clinics" in inds and len(inds) >= 5


def test_lead_lifecycle_score_draft_patch_export():
    db = TestingSession()
    lead = Lead(
        company_name="Test Diagnostics",
        industry="Healthcare & Clinics",
        city="Bengaluru",
        state="Karnataka",
        domain="testdiag.in",
        dedupe_key="d:testdiag.in",
        source_name="OpenStreetMap",
        source_url="https://www.openstreetmap.org/node/1",
        record_status="researched",
        website_observations=[{"signal": "no_mobile_viewport", "text": "No viewport tag", "evidence": "https://testdiag.in"}],
    )
    db.add(lead)
    db.commit()
    lid = lead.lead_id
    db.close()

    assert len(client.get("/api/leads?q=testdiag").json()) == 1
    scored = client.post(f"/api/leads/{lid}/score").json()
    assert scored["score"] > 0 and scored["priority_band"] in ("Hot", "Warm", "Cold")

    overridden = client.post(f"/api/leads/{lid}/override", json={"score": 88, "reason": "Strategic clinic"}).json()
    assert overridden["score"] == 88 and overridden["priority_band"] == "Hot"

    drafted = client.post(f"/api/leads/{lid}/draft").json()
    assert drafted["outreach_status"] == "draft_ready" and "Test Diagnostics" in drafted["outreach_subject"]

    patched = client.patch(f"/api/leads/{lid}", json={"owner": "Sowmya", "next_follow_up_date": "2026-12-12", "notes": "Call at 11am"}).json()
    assert patched["owner"] == "Sowmya" and patched["next_follow_up_date"] == "2026-12-12"

    csv_r = client.get("/api/export?format=csv")
    assert csv_r.status_code == 200 and b"Test Diagnostics" in csv_r.content
    xlsx_r = client.get("/api/export?format=xlsx")
    assert xlsx_r.status_code == 200 and len(xlsx_r.content) > 500


def test_spend_guard_cap(monkeypatch):
    monkeypatch.setenv("MONTHLY_SPEND_CAP_INR", "10")
    db = TestingSession()
    assert can_spend(db) is True
    record_usage(db, "gemini-2.0-flash", "outreach_draft", units=1, cost_inr=12.0)
    db.commit()
    assert can_spend(db) is False
    db.close()
