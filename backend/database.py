from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, scoped_session, sessionmaker
from config import Config

engine = create_engine(
    Config.DATABASE_URL,
    connect_args={"check_same_thread": False} if Config.DATABASE_URL.startswith("sqlite") else {},
    future=True,
)

SessionLocal = scoped_session(
    sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)
)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    import models  # noqa: F401
    Base.metadata.create_all(bind=engine)
    # Lightweight idempotent column migration for existing SQLite databases
    if Config.DATABASE_URL.startswith("sqlite"):
        from sqlalchemy import inspect, text
        insp = inspect(engine)
        tables = set(insp.get_table_names())
        with engine.begin() as conn:
            if "receipt_extractions" in tables:
                cols = {c["name"] for c in insp.get_columns("receipt_extractions")}
                if "vendor_gstin" not in cols:
                    conn.execute(text("ALTER TABLE receipt_extractions ADD COLUMN vendor_gstin VARCHAR(30)"))
                if "extraction_confidence" not in cols:
                    conn.execute(text("ALTER TABLE receipt_extractions ADD COLUMN extraction_confidence FLOAT"))
            if "claims" in tables:
                cols = {c["name"] for c in insp.get_columns("claims")}
                if "status" not in cols:
                    conn.execute(text("ALTER TABLE claims ADD COLUMN status VARCHAR(40) NOT NULL DEFAULT 'SUBMITTED'"))
                    conn.execute(text("UPDATE claims SET status = 'APPROVED' WHERE final_decision = 'Approved'"))
                    conn.execute(text("UPDATE claims SET status = 'REJECTED' WHERE final_decision = 'Rejected'"))
                    conn.execute(text("UPDATE claims SET status = 'NEEDS_INFORMATION' WHERE final_decision = 'Info Requested'"))
            if "audit_history" in tables:
                cols = {c["name"] for c in insp.get_columns("audit_history")}
                if "actor_id" not in cols:
                    conn.execute(text("ALTER TABLE audit_history ADD COLUMN actor_id INTEGER"))
                if "actor_role" not in cols:
                    conn.execute(text("ALTER TABLE audit_history ADD COLUMN actor_role VARCHAR(30)"))
                if "previous_status" not in cols:
                    conn.execute(text("ALTER TABLE audit_history ADD COLUMN previous_status VARCHAR(40)"))
                if "new_status" not in cols:
                    conn.execute(text("ALTER TABLE audit_history ADD COLUMN new_status VARCHAR(40)"))
            if "users" in tables:
                cols = {c["name"] for c in insp.get_columns("users")}
                if "registration_status" not in cols:
                    conn.execute(text("ALTER TABLE users ADD COLUMN registration_status VARCHAR(20) NOT NULL DEFAULT 'APPROVED'"))
