from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User
from ..services.auth import create_token, get_current_user, hash_password, require_admin, verify_password

router = APIRouter(prefix="/api", tags=["auth"])


def _pub(u: User) -> dict:
    return {"id": u.id, "name": u.name, "email": u.email, "role": u.role, "is_active": u.is_active}


@router.post("/auth/login")
def login(body: dict, db: Session = Depends(get_db)):
    email = (body.get("email") or "").strip().lower()
    password = body.get("password") or ""
    user = db.scalars(select(User).where(User.email == email)).first()
    if not user or not user.is_active or not verify_password(password, user.password_hash):
        raise HTTPException(401, "Invalid email or password")
    return {"token": create_token(user), "user": _pub(user)}


@router.get("/auth/me")
def me(user: User = Depends(get_current_user)):
    return _pub(user)


@router.get("/users")
def list_users(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    return [_pub(u) for u in db.scalars(select(User).order_by(User.created_at)).all()]


@router.post("/users")
def create_user(body: dict, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    email = body["email"].strip().lower()
    if db.scalars(select(User).where(User.email == email)).first():
        raise HTTPException(409, "Email already exists")
    u = User(
        name=body["name"].strip(),
        email=email,
        password_hash=hash_password(body["password"]),
        role="admin" if body.get("role") == "admin" else "user",
    )
    db.add(u)
    db.commit()
    return _pub(u)


@router.delete("/users/{user_id}")
def delete_user(user_id: str, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    if user_id == admin.id:
        raise HTTPException(400, "Cannot delete your own account")
    u = db.get(User, user_id)
    if not u:
        raise HTTPException(404, "User not found")
    db.delete(u)
    db.commit()
    return {"deleted": True}
