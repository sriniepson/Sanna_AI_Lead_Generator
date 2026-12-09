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
