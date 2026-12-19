from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import DATABASE_URL

_connect_args = {"check_same_thread": False, "timeout": 30} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=_connect_args)

if DATABASE_URL.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def _set_sqlite_pragmas(dbapi_conn, _record):
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA journal_mode=WAL")
        cur.execute("PRAGMA busy_timeout=30000")
        cur.execute("PRAGMA synchronous=NORMAL")
        cur.close()

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def ensure_columns() -> None:
    """Safely add new columns to existing SQLite tables without data loss."""
    if not DATABASE_URL.startswith("sqlite"):
        return
    migrations = {
        "leads": {
            "country": "VARCHAR DEFAULT 'India'",
            "whatsapp_number": "VARCHAR",
            "whatsapp_draft": "TEXT",
            "call_script": "TEXT",
            "social_dm_draft": "TEXT",
            "call_outcome": "VARCHAR",
            "tech_stack": "JSON DEFAULT '[]'",
            "ad_pixels": "JSON DEFAULT '[]'",
            "pagespeed_mobile": "INTEGER",
            "email_verification_status": "VARCHAR DEFAULT 'not_checked'",
            "email_sent_at": "DATETIME",
            "email_message_id": "VARCHAR",
            "sequence_step": "INTEGER DEFAULT 0",
            "next_sequence_at": "DATETIME",
            "quality_status": "VARCHAR DEFAULT 'pending'",
            "quality_reason": "TEXT",
            "fallback_channel": "VARCHAR",
        },
        "discovery_runs": {
            "country": "VARCHAR DEFAULT 'India'",
            "state": "VARCHAR DEFAULT ''",
        },
    }
    with engine.begin() as conn:
        for table, cols in migrations.items():
            existing = {r[1] for r in conn.execute(text(f"PRAGMA table_info({table})"))}
            if not existing:
                continue
            for col, ddl in cols.items():
                if col not in existing:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col} {ddl}"))


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
