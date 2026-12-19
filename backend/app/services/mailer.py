"""Free SMTP email sender, daily quota rotation, bounce fallback & IMAP reply/bounce sync."""
from __future__ import annotations

import os
import smtplib
import uuid
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import PUBLIC_BASE_URL
from ..models import Lead, SendingAccount
from ..services.activity import log_activity, route_email_fallback


def _today_str() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def _pick_account(db: Session) -> SendingAccount | None:
    today = _today_str()
    accounts = db.scalars(select(SendingAccount).where(SendingAccount.is_active.is_(True))).all()
    dirty = False
    for acc in accounts:
        if acc.last_sent_date != today:
            acc.sent_today = 0
            acc.last_sent_date = today
            dirty = True
    if dirty:
        db.commit()  # release write lock before opening SMTP network socket
    eligible = [a for a in accounts if a.sent_today < a.daily_limit]
    if eligible:
        eligible.sort(key=lambda a: a.sent_today)
        return eligible[0]
    return None


def _env_smtp() -> dict | None:
    user = os.getenv("SMTP_USER")
    pwd = os.getenv("SMTP_PASSWORD")
    if not (user and pwd):
        return None
    return {
        "email": user,
        "host": os.getenv("SMTP_HOST", "smtp.gmail.com"),
        "port": int(os.getenv("SMTP_PORT", "587")),
        "user": user,
        "password": pwd,
    }


def _followup_content(lead: Lead, step: int) -> tuple[str, str]:
    base_subj = lead.outreach_subject or f"Quick idea for {lead.company_name}"
    subj = f"Re: {base_subj}" if not base_subj.lower().startswith("re:") else base_subj
    service = (lead.recommended_sanna_service or "digital growth").lower()
    if step == 1:
        body = (
            f"Hi {lead.company_name} team,\n\n"
            f"Just bumping this in case it got buried — happy to send over a quick 3-point audit for "
            f"{lead.domain or lead.company_name} around {service}.\n\nBest,\nSanna Innovations"
        )
    else:
        body = (
            f"Hi {lead.company_name} team,\n\n"
            f"Last quick note from me — if improving {service} isn't a priority right now, no worries at all. "
            f"Feel free to reply anytime if you'd like to revisit later.\n\nBest,\nSanna Innovations"
        )
    return subj, body


def send_lead_email(db: Session, lead: Lead, step: int = 0, actor: str = "system") -> Lead:
    if lead.outreach_status == "opted_out":
        raise ValueError("Lead has opted out of outreach")
    if not lead.public_business_email:
        ch = route_email_fallback(db, lead, "No public business email", actor=actor)
        db.commit()
        raise ValueError(f"No email; routed to {ch} fallback")
    if lead.email_verification_status == "mx_invalid":
        ch = route_email_fallback(db, lead, "Email domain failed MX check", actor=actor)
        db.commit()
        raise ValueError(f"MX invalid; routed to {ch} fallback")

    acc = _pick_account(db)
    env_cfg = None if acc else _env_smtp()
    if not acc and not env_cfg:
        raise ValueError("No active SMTP sending account configured (add one in Campaigns & SMTP)")

    sender_email = acc.email if acc else env_cfg["email"]
    host = acc.smtp_host if acc else env_cfg["host"]
    port = acc.smtp_port if acc else env_cfg["port"]
    user = acc.smtp_user if acc else env_cfg["user"]
    password = acc.smtp_password if acc else env_cfg["password"]

    if step == 0:
        if not (lead.outreach_subject and lead.outreach_body):
            raise ValueError("Outreach email must be drafted before sending")
        subject, body = lead.outreach_subject, lead.outreach_body
    else:
        subject, body = _followup_content(lead, step)

    unsub_url = f"{PUBLIC_BASE_URL.rstrip('/')}/api/unsubscribe/{lead.lead_id}"
    full_body = f"{body}\n\n---\nIf you prefer not to hear from us, opt out here: {unsub_url}\n"

    msg = EmailMessage()
    msg["From"] = sender_email
    msg["To"] = lead.public_business_email
    msg["Subject"] = subject
    msg_id = f"<{uuid.uuid4()}@sanna-leads.local>"
    msg["Message-ID"] = msg_id
    msg["List-Unsubscribe"] = f"<{unsub_url}>"
    msg.set_content(full_body)

    try:
        if int(port) == 465:
            with smtplib.SMTP_SSL(host, int(port), timeout=20) as smtp:
                smtp.ehlo()
                smtp.login(user, password)
                smtp.send_message(msg)
        else:
            with smtplib.SMTP(host, int(port), timeout=20) as smtp:
                smtp.ehlo()
                if smtp.has_extn("starttls"):
                    smtp.starttls()
                    smtp.ehlo()
                smtp.login(user, password)
                smtp.send_message(msg)
    except (smtplib.SMTPRecipientsRefused, smtplib.SMTPDataError) as e:
        ch = route_email_fallback(db, lead, f"SMTP rejected: {e}", actor=actor)
        db.commit()
        raise ValueError(f"Email bounced ({e}); routed to {ch} fallback") from e
    except smtplib.SMTPServerDisconnected as e:
        raise ValueError(
            f"SMTP connection closed by {host}:{port} — check host/port (465 for SSL, 587 for STARTTLS) and password/App Password"
        ) from e

    now = datetime.now(timezone.utc)
    lead.email_sent_at = now
    lead.email_message_id = msg_id
    lead.sequence_step = step + 1
    lead.next_sequence_at = now + timedelta(days=3 if step == 0 else 4) if step < 2 else None
    lead.outreach_status = "sent"
    lead.record_status = "contacted"
    if acc:
        acc.sent_today += 1
        acc.last_sent_date = _today_str()
    ev = "sent" if step == 0 else "followup_sent"
    log_activity(db, lead.lead_id, "email", ev, f"Email #{step + 1} sent to {lead.public_business_email} via {sender_email}", actor=actor)
    db.commit()
    return lead


def sync_imap_replies(db: Session) -> dict:
    """Poll active SMTP/IMAP accounts for replies and exact per-lead bounces."""
    import email as py_email
    import imaplib

    accounts = db.scalars(select(SendingAccount).where(SendingAccount.is_active.is_(True))).all()
    creds = [(a.smtp_host.replace("smtp.", "imap."), a.smtp_user, a.smtp_password) for a in accounts]
    if not creds and (env := _env_smtp()):
        creds.append((env["host"].replace("smtp.", "imap."), env["user"], env["password"]))
    if not creds:
        return {"checked_accounts": 0, "replied": 0, "bounced": 0}

    sent_leads = db.scalars(select(Lead).where(Lead.outreach_status == "sent", Lead.public_business_email.is_not(None))).all()
    by_email = {l.public_business_email.lower(): l for l in sent_leads if l.public_business_email}
    replied = bounced = 0
    for imap_host, user, pwd in creds:
        if not by_email:
            break
        try:
            with imaplib.IMAP4_SSL(imap_host, 993) as box:
                box.login(user, pwd)
                box.select("INBOX")
                _, data = box.search(None, "ALL")
                ids = (data[0] or b"").split()[-80:]
                for mid in ids:
                    _, msg_data = box.fetch(mid, "(RFC822)")
                    if not msg_data or not isinstance(msg_data[0], tuple):
                        continue
                    msg = py_email.message_from_bytes(msg_data[0][1])
                    frm = (msg.get("From") or "").lower()
                    subj = (msg.get("Subject") or "").lower()
                    if "mailer-daemon" in frm or "postmaster" in frm or "undeliverable" in subj or "delivery status" in subj:
                        raw_txt = msg.as_string().lower()
                        for em, lead in list(by_email.items()):
                            if em in raw_txt:
                                route_email_fallback(db, lead, f"IMAP bounce: {subj[:80]}", actor="imap")
                                bounced += 1
                                by_email.pop(em, None)
                        continue
                    for em, lead in list(by_email.items()):
                        if em in frm:
                            lead.outreach_status = "replied"
                            lead.next_sequence_at = None
                            log_activity(db, lead.lead_id, "email", "replied", f"Reply received: {msg.get('Subject', '')[:120]}", actor="imap")
                            replied += 1
                            by_email.pop(em, None)
        except Exception:
            continue
    db.commit()
    return {"checked_accounts": len(creds), "replied": replied, "bounced": bounced}
