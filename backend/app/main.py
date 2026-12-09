from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import Base, engine
from .routers import leads, pipeline, reports, runs

Base.metadata.create_all(engine)
app = FastAPI(title="Sanna Lead Generator")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"],
                   allow_methods=["*"], allow_headers=["*"])
app.include_router(leads.router)
app.include_router(runs.router)
app.include_router(pipeline.router)
app.include_router(reports.router)


@app.get("/api/health")
def health():
    return {"ok": True}


# Serve the built dashboard (frontend/dist) from the same port when present
from pathlib import Path

from fastapi.staticfiles import StaticFiles

_dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if _dist.exists():
    app.mount("/", StaticFiles(directory=_dist, html=True), name="ui")
