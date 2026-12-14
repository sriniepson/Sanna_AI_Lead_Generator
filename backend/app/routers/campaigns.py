from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Lead, SendingAccount, User
from ..services.auth import get_current_user, require_admin
from ..services.mailer import send_lead_email, sync_imap_replies

router = APIRouter(prefix="/api", tags=["campaigns"])


def _mask(acc: SendingAccount) -> dict:
    return {
        "id": acc.id,
        "label": acc.label,
        "email": acc.email,
        "smtp_host": acc.smtp_host,
        "smtp_port": acc.smtp_port,
        "smtp_user": acc.smtp_user,
        "daily_limit": acc.daily_limit,
        "sent_today": acc.sent_today,
        "is_active": acc.is_active,
    }


@router.get("/sending-accounts")
def list_accounts(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    return [_mask(a) for a in db.scalars(select(SendingAccount)).all()]


@router.post("/sending-accounts")
def add_account(body: dict, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    acc = SendingAccount(
        label=body.get("label") or "Primary SMTP",
        email=body["email"].strip(),
        smtp_host=body.get("smtp_host") or "smtp.gmail.com",
        smtp_port=int(body.get("smtp_port", 587)),
        smtp_user=body.get("smtp_user") or body["email"].strip(),
        smtp_password=body["smtp_password"],
        daily_limit=int(body.get("daily_limit", 40)),
    )
    db.add(acc)
    db.commit()
    return _mask(acc)


@router.delete("/sending-accounts/{account_id}")
def delete_account(account_id: str, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    acc = db.get(SendingAccount, account_id)
    if not acc:
        raise HTTPException(404, "Account not found")
    db.delete(acc)
    db.commit()
    return {"deleted": True}


@router.post("/leads/{lead_id}/send")
def send_one(lead_id: str, _: User = Depends(get_current_user), db: Session = Depends(get_db)):
    lead = db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(404, "Lead not found")
    try:
        return send_lead_email(db, lead, step=0)
    except ValueError as e:
        raise HTTPException(409, str(e))
    except Exception as e:
        raise HTTPException(502, f"SMTP send failed: {e}")


@router.post("/send/batch")
def send_batch(body: dict | None = None, _: User = Depends(get_current_user), db: Session = Depends(get_db)):
    body = body or {}
    ids = body.get("lead_ids")
    limit = int(body.get("limit", 25))
    stmt = select(Lead).where(
        Lead.public_business_email.is_not(None),
        Lead.outreach_status.in_(["draft_ready", "approved"]),
    )
    if ids:
        stmt = stmt.where(Lead.lead_id.in_(ids))
    leads = db.scalars(stmt.order_by(Lead.score.is_(None), Lead.score.desc()).limit(limit)).all()
    sent = failed = 0
    errors: list[str] = []
    for l in leads:
        try:
            send_lead_email(db, l, step=0)
            sent += 1
        except Exception as e:
            failed += 1
            errors.append(f"{l.company_name}: {str(e)[:120]}")
    return {"attempted": len(leads), "sent": sent, "failed": failed, "errors": errors[:5]}


@router.post("/sequences/run")
def run_due_sequences(limit: int = 25, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    now = datetime.now(timezone.utc)
    leads = db.scalars(
        select(Lead)
        .where(
            Lead.outreach_status == "sent",
            Lead.next_sequence_at.is_not(None),
            Lead.next_sequence_at <= now,
            Lead.sequence_step < 3,
        )
        .limit(limit)
    ).all()
    sent = failed = 0
    for l in leads:
        try:
            send_lead_email(db, l, step=l.sequence_step)
            sent += 1
        except Exception:
            failed += 1
    return {"due": len(leads), "sent": sent, "failed": failed}


@router.post("/sequences/sync-replies")
def sync_replies(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    return sync_imap_replies(db)


@router.get("/unsubscribe/{lead_id}", response_class=HTMLResponse)
def unsubscribe(lead_id: str, db: Session = Depends(get_db)):
    lead = db.get(Lead, lead_id)
    if lead:
        lead.outreach_status = "opted_out"
        lead.next_sequence_at = None
        db.commit()
    return (
        "<html><body style='font-family:sans-serif;max-width:480px;margin:60px auto;text-align:center'>"
        "<h2>Unsubscribed</h2><p>You have been removed from future outreach from Sanna Innovations.</p>"
        "</body></html>"
    )
