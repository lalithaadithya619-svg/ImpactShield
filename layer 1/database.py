"""
Database configuration and session management.

Uses SQLite for local development. The engine URL is the ONLY
piece of code that needs to change to move to PostgreSQL later
(e.g. postgresql://user:pass@host/dbname). All models use
SQLAlchemy's generic column types, so no model code needs to
change either.
"""

import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# --------------------------------------------------------------------------
# Engine configuration
# --------------------------------------------------------------------------
# To migrate to PostgreSQL:
#   DATABASE_URL = "postgresql://user:password@localhost:5432/ransomshield"
#   remove connect_args (that's SQLite-only, for allowing cross-thread use)
DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./ransomshield.db")

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """
    FastAPI dependency that yields a database session and guarantees
    it is closed after the request, even if an exception is raised.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """
    Create all tables. Import models before calling this so their
    metadata is registered on Base.
    """
    Base.metadata.create_all(bind=engine)
