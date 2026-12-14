from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models import Lead
from app.services.auth import seed_default_users
from app.services.spend_guard import can_spend, record_usage

engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
TestingSession = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
Base.metadata.create_all(engine)
with TestingSession() as _s:
    seed_default_users(_s)


def override_db():
    db = TestingSession()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_db
client = TestClient(app)


def _auth_headers(email: str, password: str) -> dict[str, str]:
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['token']}"}


def test_health_and_industries():
    assert client.get("/api/health").json() == {"ok": True}
    assert client.get("/api/runs/industries").status_code == 401
    h = _auth_headers("admin@sannainnovations.com", "admin123")
    inds = client.get("/api/runs/industries", headers=h).json()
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

    admin_h = _auth_headers("admin@sannainnovations.com", "admin123")
    user_h = _auth_headers("sales@sannainnovations.com", "sales123")

    assert len(client.get("/api/leads?q=testdiag", headers=user_h).json()) == 1
    scored = client.post(f"/api/leads/{lid}/score", headers=user_h).json()
    assert scored["score"] > 0 and scored["priority_band"] in ("Hot", "Warm", "Cold")

    assert client.post(f"/api/leads/{lid}/override", json={"score": 88, "reason": "No"}, headers=user_h).status_code == 403
    overridden = client.post(f"/api/leads/{lid}/override", json={"score": 88, "reason": "Strategic clinic"}, headers=admin_h).json()
    assert overridden["score"] == 88 and overridden["priority_band"] == "Hot"

    drafted = client.post(f"/api/leads/{lid}/draft", headers=user_h).json()
    assert drafted["outreach_status"] == "draft_ready" and "Test Diagnostics" in drafted["outreach_subject"]
    assert drafted["whatsapp_draft"] and drafted["call_script"] and drafted["social_dm_draft"]

    bulk_r = client.post("/api/leads/bulk", json={"lead_ids": [lid], "owner": "Smitesh"}, headers=user_h).json()
    assert bulk_r["updated"] == 1

    patched = client.patch(f"/api/leads/{lid}", json={"owner": "Sowmya", "next_follow_up_date": "2026-12-12", "notes": "Call at 11am"}, headers=user_h).json()
    assert patched["owner"] == "Sowmya" and patched["next_follow_up_date"] == "2026-12-12"

    unsub_r = client.get(f"/api/unsubscribe/{lid}")
    assert unsub_r.status_code == 200 and "Unsubscribed" in unsub_r.text
    assert client.get(f"/api/leads/{lid}", headers=user_h).json()["outreach_status"] == "opted_out"

    csv_r = client.get("/api/export?format=csv", headers=user_h)
    assert csv_r.status_code == 200 and b"Test Diagnostics" in csv_r.content
    xlsx_r = client.get("/api/export?format=xlsx", headers=user_h)
    assert xlsx_r.status_code == 200 and len(xlsx_r.content) > 500

    cap = client.post("/api/webhooks/capture", json={
        "company_name": "Inbound Dental Studio",
        "industry": "Healthcare & Clinics",
        "city": "Mumbai",
        "email": "hello@inbounddental.in",
        "phone": "+919876543210",
    })
    assert cap.status_code == 200 and cap.json()["captured"] is True

    rule_r = client.post("/api/autopilot", json={"industry": "IT & SaaS", "country": "India", "city": "Pune", "limit": 25}, headers=admin_h)
    assert rule_r.status_code == 200 and rule_r.json()["industry"] == "IT & SaaS"
    assert client.delete(f"/api/autopilot/{rule_r.json()['id']}", headers=admin_h).status_code == 200

    act_r = client.post(f"/api/leads/{lid}/activity", json={"channel": "whatsapp", "event": "opened_whatsapp", "detail": "Sent WA"}, headers=user_h)
    assert act_r.status_code == 200
    acts = client.get(f"/api/leads/{lid}/activities", headers=user_h).json()
    assert len(acts) >= 1 and acts[0]["channel"] == "whatsapp"

    trk = client.get("/api/tracker?stage=all", headers=user_h).json()
    assert "funnel" in trk and "leads" in trk


def test_spend_guard_cap(monkeypatch):
    monkeypatch.setenv("MONTHLY_SPEND_CAP_INR", "10")
    db = TestingSession()
    assert can_spend(db) is True
    record_usage(db, "gemini-2.0-flash", "outreach_draft", units=1, cost_inr=12.0)
    db.commit()
    assert can_spend(db) is False
    db.close()
