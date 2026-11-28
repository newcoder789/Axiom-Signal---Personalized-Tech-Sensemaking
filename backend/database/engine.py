import os
import logging
from sqlmodel import SQLModel, create_engine, Session
from sqlalchemy import text

logger = logging.getLogger(__name__)

# Environment Configuration
APP_ENV = os.getenv("APP_ENV", "development").lower()
SQL_ECHO = os.getenv("SQL_ECHO", "false").lower() in ("true", "1", "yes")

database_url = os.getenv("DATABASE_URL")

if not database_url:
    if APP_ENV == "production":
        raise RuntimeError(
            "FATAL: DATABASE_URL environment variable is required in production mode. "
            "Refusing to start with SQLite fallback."
        )
    logger.warning("⚠️ [WARN] DATABASE_URL not set. Falling back to local SQLite 'user_memory.db' (development mode).")
    sqlite_file_name = "user_memory.db"
    database_url = f"sqlite:///{sqlite_file_name}"
    connect_args = {"check_same_thread": False}
else:
    if database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql://", 1)
    connect_args = {}

engine = create_engine(database_url, echo=SQL_ECHO, connect_args=connect_args)

def check_db_connection(timeout_seconds: float = 2.0) -> bool:
    """Probe database connectivity with a lightweight SELECT 1 query."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception as e:
        logger.error(f"[DB PROBE FAILED] {e}")
        return False

def create_db_and_tables() -> bool:
    from .models import UserMemory, AgentInteraction, DetectedPattern, UserPreference
    try:
        # In production, verify connection first
        if APP_ENV == "production" and not check_db_connection():
            raise RuntimeError("Database connectivity check failed on startup")
        SQLModel.metadata.create_all(engine)
        return True
    except Exception as e:
        if APP_ENV == "production":
            logger.critical(f"FATAL: Database initialization failed in production: {e}")
            raise
        logger.warning(f"[WARN] Database initialization fallback (development mode): {e}")
        return False

def get_session():
    with Session(engine) as session:
        yield session
