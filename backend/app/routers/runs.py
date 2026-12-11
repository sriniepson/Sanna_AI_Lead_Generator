from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..agents.discovery import INDUSTRY_TAGS, run_discovery
from ..database import get_db
from ..models import DiscoveryRun, User
from ..schemas import DiscoveryRequest
from ..services.auth import get_current_user, require_admin

router = APIRouter(prefix="/api/runs", tags=["runs"])


@router.get("/industries")
def industries(_: User = Depends(get_current_user)):
    return list(INDUSTRY_TAGS)


@router.post("")
def start_run(req: DiscoveryRequest, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    run = run_discovery(db, req)
    db.refresh(run)
    return {c.name: getattr(run, c.name) for c in run.__table__.columns}


@router.get("")
def list_runs(_: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.scalars(select(DiscoveryRun).order_by(DiscoveryRun.started_at.desc())).all()
