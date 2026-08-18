"""
Lightweight SQLite storage abstraction.

Kept deliberately simple (no ORM) so it's easy to later swap for a shared
database used by Layer 1, if the deployment consolidates storage. Every
table stores a JSON blob alongside a few indexed columns for fast filtering,
which keeps this file stable even as the Pydantic models above it evolve.
"""
from __future__ import annotations

import json
import os
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime
from typing import Any, Iterator, Optional

from intelligence.core.config import settings


_LOCAL = threading.local()


def _connect() -> sqlite3.Connection:
    os.makedirs(os.path.dirname(settings.DB_PATH), exist_ok=True)
    conn = sqlite3.connect(settings.DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    return conn


def get_conn() -> sqlite3.Connection:
    if not hasattr(_LOCAL, "conn"):
        _LOCAL.conn = _connect()
    return _LOCAL.conn


@contextmanager
def cursor() -> Iterator[sqlite3.Cursor]:
    conn = get_conn()
    cur = conn.cursor()
    try:
        yield cur
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()


SCHEMA = """
CREATE TABLE IF NOT EXISTS events (
    event_id TEXT PRIMARY KEY,
    timestamp TEXT NOT NULL,
    user TEXT NOT NULL,
    device TEXT NOT NULL,
    resource TEXT,
    event_type TEXT NOT NULL,
    data TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_events_user_time ON events(user, timestamp);
CREATE INDEX IF NOT EXISTS idx_events_device_time ON events(device, timestamp);
CREATE INDEX IF NOT EXISTS idx_events_type_time ON events(event_type, timestamp);

CREATE TABLE IF NOT EXISTS anomaly_signals (
    signal_id TEXT PRIMARY KEY,
    timestamp TEXT NOT NULL,
    user TEXT NOT NULL,
    device TEXT NOT NULL,
    signal_type TEXT NOT NULL,
    data TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_signals_user_time ON anomaly_signals(user, timestamp);

CREATE TABLE IF NOT EXISTS risk_assessments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    subject TEXT NOT NULL,
    subject_type TEXT NOT NULL,
    timestamp TEXT NOT NULL,
    data TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_risk_subject_time ON risk_assessments(subject, timestamp);

CREATE TABLE IF NOT EXISTS trust_state (
    subject TEXT NOT NULL,
    subject_type TEXT NOT NULL,
    data TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (subject, subject_type)
);

CREATE TABLE IF NOT EXISTS incidents (
    incident_id TEXT PRIMARY KEY,
    status TEXT NOT NULL,
    severity TEXT NOT NULL,
    asset TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    data TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_incidents_status ON incidents(status);

CREATE TABLE IF NOT EXISTS recovery_assessments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    asset TEXT NOT NULL,
    timestamp TEXT NOT NULL,
    data TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS simulation_state (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    data TEXT NOT NULL
);
"""


def init_db() -> None:
    conn = get_conn()
    conn.executescript(SCHEMA)
    conn.commit()


def reset_db() -> None:
    """Wipe all rows (used by /api/simulation/reset). Keeps schema intact."""
    with cursor() as cur:
        for table in (
            "events",
            "anomaly_signals",
            "risk_assessments",
            "trust_state",
            "incidents",
            "recovery_assessments",
            "simulation_state",
        ):
            cur.execute(f"DELETE FROM {table};")


def dumps(obj: Any) -> str:
    def default(o):
        if isinstance(o, datetime):
            return o.isoformat()
        return str(o)
    return json.dumps(obj, default=default)
