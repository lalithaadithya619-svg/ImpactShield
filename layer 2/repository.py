"""
Repository layer: typed read/write access on top of the raw SQLite tables.

Every other module (detection, risk, incidents...) talks to storage through
here rather than writing SQL directly, so the schema in db.py can change
without rippling through the whole codebase.
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Optional

from intelligence.core.models import (
    AnomalySignal,
    Incident,
    RecoveryAssessment,
    RiskAssessment,
    SecurityEvent,
    SimulationStatus,
    TrustState,
)
from intelligence.storage import db


# ---------------------------------------------------------------------------
# Events
# ---------------------------------------------------------------------------

def save_event(event: SecurityEvent) -> None:
    with db.cursor() as cur:
        cur.execute(
            """INSERT INTO events (event_id, timestamp, user, device, resource, event_type, data)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                event.event_id,
                event.timestamp.isoformat(),
                event.user,
                event.device,
                event.resource,
                event.event_type if isinstance(event.event_type, str) else event.event_type.value,
                event.model_dump_json(),
            ),
        )


def _row_to_event(row) -> SecurityEvent:
    return SecurityEvent.model_validate_json(row["data"])


def get_events(
    user: Optional[str] = None,
    device: Optional[str] = None,
    event_type: Optional[str] = None,
    since: Optional[datetime] = None,
    limit: int = 500,
) -> list[SecurityEvent]:
    query = "SELECT * FROM events WHERE 1=1"
    params: list = []
    if user:
        query += " AND user = ?"
        params.append(user)
    if device:
        query += " AND device = ?"
        params.append(device)
    if event_type:
        query += " AND event_type = ?"
        params.append(event_type)
    if since:
        query += " AND timestamp >= ?"
        params.append(since.isoformat())
    query += " ORDER BY timestamp DESC LIMIT ?"
    params.append(limit)

    with db.cursor() as cur:
        cur.execute(query, params)
        rows = cur.fetchall()
    return [_row_to_event(r) for r in rows]


def count_events_in_window(
    user: str,
    device: Optional[str],
    event_types: list[str],
    window_seconds: int,
    now: Optional[datetime] = None,
) -> int:
    now = now or datetime.now(timezone.utc)
    since = now - timedelta(seconds=window_seconds)
    placeholders = ",".join("?" for _ in event_types)
    query = f"""SELECT COUNT(*) as c FROM events
                WHERE user = ? AND event_type IN ({placeholders}) AND timestamp >= ?"""
    params = [user, *event_types, since.isoformat()]
    if device:
        query += " AND device = ?"
        params.append(device)
    with db.cursor() as cur:
        cur.execute(query, params)
        row = cur.fetchone()
    return int(row["c"]) if row else 0


def get_baseline_rate(
    user: str,
    event_types: list[str],
    baseline_minutes: int,
    now: Optional[datetime] = None,
) -> float:
    """Average events-per-minute for this user over the baseline window."""
    now = now or datetime.now(timezone.utc)
    since = now - timedelta(minutes=baseline_minutes)
    placeholders = ",".join("?" for _ in event_types)
    query = f"""SELECT COUNT(*) as c FROM events
                WHERE user = ? AND event_type IN ({placeholders}) AND timestamp >= ? AND timestamp < ?"""
    # Exclude the last minute so the current spike doesn't pollute its own baseline
    boundary = now - timedelta(minutes=1)
    params = [user, *event_types, since.isoformat(), boundary.isoformat()]
    with db.cursor() as cur:
        cur.execute(query, params)
        row = cur.fetchone()
    total = int(row["c"]) if row else 0
    minutes = max(baseline_minutes - 1, 1)
    return total / minutes


def known_devices_for_user(user: str) -> set[str]:
    with db.cursor() as cur:
        cur.execute("SELECT DISTINCT device FROM events WHERE user = ?", (user,))
        rows = cur.fetchall()
    return {r["device"] for r in rows}


def known_hours_for_user(user: str) -> set[int]:
    """Hours-of-day (UTC) the user has historically been active in."""
    with db.cursor() as cur:
        cur.execute("SELECT timestamp FROM events WHERE user = ?", (user,))
        rows = cur.fetchall()
    hours = set()
    for r in rows:
        try:
            ts = datetime.fromisoformat(r["timestamp"])
            hours.add(ts.hour)
        except ValueError:
            continue
    return hours


# ---------------------------------------------------------------------------
# Anomaly signals
# ---------------------------------------------------------------------------

def save_signal(signal: AnomalySignal) -> None:
    with db.cursor() as cur:
        cur.execute(
            """INSERT INTO anomaly_signals (signal_id, timestamp, user, device, signal_type, data)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (
                signal.signal_id,
                signal.timestamp.isoformat(),
                signal.user,
                signal.device,
                signal.signal_type,
                signal.model_dump_json(),
            ),
        )


def get_recent_signals(user: str, window_seconds: int, now: Optional[datetime] = None) -> list[AnomalySignal]:
    now = now or datetime.now(timezone.utc)
    since = now - timedelta(seconds=window_seconds)
    with db.cursor() as cur:
        cur.execute(
            "SELECT * FROM anomaly_signals WHERE user = ? AND timestamp >= ? ORDER BY timestamp DESC",
            (user, since.isoformat()),
        )
        rows = cur.fetchall()
    return [AnomalySignal.model_validate_json(r["data"]) for r in rows]


# ---------------------------------------------------------------------------
# Risk assessments
# ---------------------------------------------------------------------------

def save_risk_assessment(assessment: RiskAssessment) -> None:
    with db.cursor() as cur:
        cur.execute(
            """INSERT INTO risk_assessments (subject, subject_type, timestamp, data)
               VALUES (?, ?, ?, ?)""",
            (assessment.subject, assessment.subject_type, assessment.timestamp.isoformat(), assessment.model_dump_json()),
        )


def get_latest_risk(subject: str) -> Optional[RiskAssessment]:
    with db.cursor() as cur:
        cur.execute(
            "SELECT * FROM risk_assessments WHERE subject = ? ORDER BY timestamp DESC LIMIT 1",
            (subject,),
        )
        row = cur.fetchone()
    return RiskAssessment.model_validate_json(row["data"]) if row else None


def get_all_latest_risk(limit: int = 100) -> list[RiskAssessment]:
    with db.cursor() as cur:
        cur.execute(
            """SELECT r.* FROM risk_assessments r
               INNER JOIN (
                   SELECT subject, MAX(timestamp) as max_ts FROM risk_assessments GROUP BY subject
               ) latest ON r.subject = latest.subject AND r.timestamp = latest.max_ts
               ORDER BY r.timestamp DESC LIMIT ?""",
            (limit,),
        )
        rows = cur.fetchall()
    return [RiskAssessment.model_validate_json(r["data"]) for r in rows]


# ---------------------------------------------------------------------------
# Trust state
# ---------------------------------------------------------------------------

def get_trust(subject: str, subject_type: str) -> Optional[TrustState]:
    with db.cursor() as cur:
        cur.execute(
            "SELECT * FROM trust_state WHERE subject = ? AND subject_type = ?",
            (subject, subject_type),
        )
        row = cur.fetchone()
    return TrustState.model_validate_json(row["data"]) if row else None


def save_trust(trust: TrustState) -> None:
    with db.cursor() as cur:
        cur.execute(
            """INSERT INTO trust_state (subject, subject_type, data, updated_at)
               VALUES (?, ?, ?, ?)
               ON CONFLICT(subject, subject_type) DO UPDATE SET data = excluded.data, updated_at = excluded.updated_at""",
            (trust.subject, trust.subject_type, trust.model_dump_json(), trust.last_updated.isoformat()),
        )


# ---------------------------------------------------------------------------
# Incidents
# ---------------------------------------------------------------------------

def save_incident(incident: Incident) -> None:
    with db.cursor() as cur:
        cur.execute(
            """INSERT INTO incidents (incident_id, status, severity, asset, created_at, updated_at, data)
               VALUES (?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(incident_id) DO UPDATE SET
                   status = excluded.status,
                   severity = excluded.severity,
                   updated_at = excluded.updated_at,
                   data = excluded.data""",
            (
                incident.incident_id,
                incident.status if isinstance(incident.status, str) else incident.status.value,
                incident.severity if isinstance(incident.severity, str) else incident.severity.value,
                incident.asset,
                incident.created_at.isoformat(),
                incident.updated_at.isoformat(),
                incident.model_dump_json(),
            ),
        )


def get_incident(incident_id: str) -> Optional[Incident]:
    with db.cursor() as cur:
        cur.execute("SELECT * FROM incidents WHERE incident_id = ?", (incident_id,))
        row = cur.fetchone()
    return Incident.model_validate_json(row["data"]) if row else None


def list_incidents(status: Optional[str] = None, limit: int = 100) -> list[Incident]:
    query = "SELECT * FROM incidents"
    params: list = []
    if status:
        query += " WHERE status = ?"
        params.append(status)
    query += " ORDER BY created_at DESC LIMIT ?"
    params.append(limit)
    with db.cursor() as cur:
        cur.execute(query, params)
        rows = cur.fetchall()
    return [Incident.model_validate_json(r["data"]) for r in rows]


def get_open_incident_for_asset(asset: str) -> Optional[Incident]:
    with db.cursor() as cur:
        cur.execute(
            "SELECT * FROM incidents WHERE asset = ? AND status IN ('OPEN','CONTAINED','RECOVERING') "
            "ORDER BY created_at DESC LIMIT 1",
            (asset,),
        )
        row = cur.fetchone()
    return Incident.model_validate_json(row["data"]) if row else None


# ---------------------------------------------------------------------------
# Recovery
# ---------------------------------------------------------------------------

def save_recovery_assessment(assessment: RecoveryAssessment) -> None:
    with db.cursor() as cur:
        cur.execute(
            "INSERT INTO recovery_assessments (asset, timestamp, data) VALUES (?, ?, ?)",
            (assessment.asset, assessment.timestamp.isoformat(), assessment.model_dump_json()),
        )


def get_latest_recovery(asset: str) -> Optional[RecoveryAssessment]:
    with db.cursor() as cur:
        cur.execute(
            "SELECT * FROM recovery_assessments WHERE asset = ? ORDER BY timestamp DESC LIMIT 1",
            (asset,),
        )
        row = cur.fetchone()
    return RecoveryAssessment.model_validate_json(row["data"]) if row else None


# ---------------------------------------------------------------------------
# Simulation state (single row)
# ---------------------------------------------------------------------------

def save_simulation_status(status: SimulationStatus) -> None:
    with db.cursor() as cur:
        cur.execute(
            """INSERT INTO simulation_state (id, data) VALUES (1, ?)
               ON CONFLICT(id) DO UPDATE SET data = excluded.data""",
            (status.model_dump_json(),),
        )


def get_simulation_status() -> SimulationStatus:
    with db.cursor() as cur:
        cur.execute("SELECT data FROM simulation_state WHERE id = 1")
        row = cur.fetchone()
    if row:
        return SimulationStatus.model_validate_json(row["data"])
    return SimulationStatus(running=False)
