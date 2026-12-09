from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..agents.discovery import INDUSTRY_TAGS, run_discovery
from ..database import get_db
from ..models import DiscoveryRun
from ..schemas import DiscoveryRequest

router = APIRouter(prefix="/api/runs", tags=["runs"])


@router.get("/industries")
def industries():
    return list(INDUSTRY_TAGS)


@router.post("")
def start_run(req: DiscoveryRequest, db: Session = Depends(get_db)):
    run = run_discovery(db, req)
    db.refresh(run)
    return {c.name: getattr(run, c.name) for c in run.__table__.columns}


@router.get("")
def list_runs(db: Session = Depends(get_db)):
    return db.scalars(select(DiscoveryRun).order_by(DiscoveryRun.started_at.desc())).all()
