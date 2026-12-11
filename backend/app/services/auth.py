"""Authentication & role-based access control (Admin & Sales User)."""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import time

from fastapi import Depends, Header, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User

_SECRET = os.getenv("AUTH_SECRET", "sanna-dev-secret-change-in-prod").encode()
TOKEN_TTL_SEC = 60 * 60 * 24 * 7  # 7 days


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 120_000).hex()
    return f"{salt}${dk}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt, dk = stored.split("$", 1)
        check = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 120_000).hex()
        return hmac.compare_digest(check, dk)
    except Exception:
        return False


def create_token(user: User) -> str:
    payload = {"sub": user.id, "role": user.role, "exp": int(time.time()) + TOKEN_TTL_SEC}
    raw = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode()
    sig = hmac.new(_SECRET, raw.encode(), hashlib.sha256).hexdigest()
    return f"{raw}.{sig}"


def decode_token(token: str) -> dict | None:
    try:
        raw, sig = token.split(".", 1)
        expected = hmac.new(_SECRET, raw.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected):
            return None
        data = json.loads(base64.urlsafe_b64decode(raw.encode()).decode())
        if data.get("exp", 0) < time.time():
            return None
        return data
    except Exception:
        return None


def seed_default_users(db: Session) -> None:
    if db.scalars(select(User).limit(1)).first():
        return
    db.add_all([
        User(name="Admin", email="admin@sannainnovations.com", password_hash=hash_password("admin123"), role="admin"),
        User(name="Sales Rep", email="sales@sannainnovations.com", password_hash=hash_password("sales123"), role="user"),
    ])
    db.commit()


def get_current_user(
    authorization: str | None = Header(default=None),
    token: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> User:
    raw = None
    if authorization and authorization.lower().startswith("bearer "):
        raw = authorization.split(" ", 1)[1].strip()
    elif token:
        raw = token.strip()
    data = decode_token(raw) if raw else None
    if not data:
        raise HTTPException(401, "Not authenticated")
    user = db.get(User, data["sub"])
    if not user or not user.is_active:
        raise HTTPException(401, "User inactive or not found")
    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != "admin":
        raise HTTPException(403, "Admin access required")
    return user
