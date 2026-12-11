from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from .database import Base, SessionLocal, ensure_columns, engine
from .routers import auth, campaigns, leads, pipeline, reports, runs
from .services.auth import seed_default_users

Base.metadata.create_all(engine)
ensure_columns()
with SessionLocal() as _db:
    seed_default_users(_db)
app = FastAPI(title="Sanna Lead Generator")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"],
                   allow_methods=["*"], allow_headers=["*"])


@app.middleware("http")
async def no_cache_api(request: Request, call_next):
    response = await call_next(request)
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response
app.include_router(auth.router)
app.include_router(leads.router)
app.include_router(runs.router)
app.include_router(pipeline.router)
app.include_router(reports.router)
app.include_router(campaigns.router)


@app.get("/api/health")
def health():
    return {"ok": True}


# Serve the built dashboard (frontend/dist) from the same port when present
from pathlib import Path

from fastapi.staticfiles import StaticFiles

_dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if _dist.exists():
    app.mount("/", StaticFiles(directory=_dist, html=True), name="ui")
