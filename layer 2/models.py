"""
Domain models shared across the intelligence engine.

These are Pydantic models used both for internal representation and for
API request/response bodies, so Layer 3 (or any consumer) gets a stable,
typed contract.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


# ---------------------------------------------------------------------------
# Events
# ---------------------------------------------------------------------------

class EventType(str, Enum):
    AUTH_SUCCESS = "AUTH_SUCCESS"
    AUTH_FAILURE = "AUTH_FAILURE"
    FILE_ACTIVITY = "FILE_ACTIVITY"
    FILE_RENAME = "FILE_RENAME"
    NETWORK_SHARE_ACCESS = "NETWORK_SHARE_ACCESS"
    DATABASE_READ = "DATABASE_READ"
    DATABASE_EXPORT = "DATABASE_EXPORT"
    PRIVILEGE_CHANGE = "PRIVILEGE_CHANGE"
    POLICY_DENIED = "POLICY_DENIED"
    ANOMALY_DETECTED = "ANOMALY_DETECTED"


class SecurityEvent(BaseModel):
    event_id: str = Field(default_factory=lambda: _new_id("evt"))
    timestamp: datetime = Field(default_factory=_now)
    user: str
    device: str
    resource: Optional[str] = None
    action: str
    event_type: EventType
    metadata: dict[str, Any] = Field(default_factory=dict)

    class Config:
        use_enum_values = True


class EventIngestRequest(BaseModel):
    """What a caller (real system or simulator) posts to /api/events."""
    user: str
    device: str
    resource: Optional[str] = None
    action: str
    event_type: EventType
    metadata: dict[str, Any] = Field(default_factory=dict)
    timestamp: Optional[datetime] = None


# ---------------------------------------------------------------------------
# Detection
# ---------------------------------------------------------------------------

class AnomalySignal(BaseModel):
    """A single detected behavioral anomaly."""
    signal_id: str = Field(default_factory=lambda: _new_id("sig"))
    signal_type: str            # e.g. "mass_file_activity", "unknown_device"
    weight: int                 # contribution to ransomware score
    detail: str
    user: str
    device: str
    timestamp: datetime = Field(default_factory=_now)


class DetectionResult(BaseModel):
    """Output of running the detection pipeline for a user/device window."""
    user: str
    device: str
    window_start: datetime
    window_end: datetime
    signals: list[AnomalySignal] = Field(default_factory=list)
    ransomware_score: int = 0
    ransomware_level: str = "LOW"
    is_ransomware_pattern: bool = False


# ---------------------------------------------------------------------------
# Risk
# ---------------------------------------------------------------------------

class RiskAssessment(BaseModel):
    subject: str                 # user or asset identifier being scored
    subject_type: str            # "user" | "device" | "asset"
    risk_score: int
    risk_level: str
    risk_reasons: list[str] = Field(default_factory=list)
    inputs: dict[str, float] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=_now)
    previous_score: Optional[int] = None


class TrustState(BaseModel):
    subject: str
    subject_type: str
    trust_score: int
    last_updated: datetime = Field(default_factory=_now)
    history: list[dict[str, Any]] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Blast radius
# ---------------------------------------------------------------------------

class BlastRadiusResult(BaseModel):
    origin_asset: str
    affected_assets: list[str] = Field(default_factory=list)
    critical_affected: list[str] = Field(default_factory=list)
    sensitive_resources: list[str] = Field(default_factory=list)
    backup_exposed: bool = False
    total_assets: int = 0
    blast_radius_percentage: float = 0.0
    timestamp: datetime = Field(default_factory=_now)


# ---------------------------------------------------------------------------
# Incidents
# ---------------------------------------------------------------------------

class IncidentSeverity(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class IncidentStatus(str, Enum):
    OPEN = "OPEN"
    CONTAINED = "CONTAINED"
    RECOVERING = "RECOVERING"
    RESOLVED = "RESOLVED"


class TimelineEntry(BaseModel):
    timestamp: datetime = Field(default_factory=_now)
    label: str
    detail: str = ""


class Incident(BaseModel):
    incident_id: str = Field(default_factory=lambda: _new_id("inc"))
    severity: IncidentSeverity
    asset: str
    user: Optional[str] = None
    device: Optional[str] = None
    risk_score: int
    indicators: list[str] = Field(default_factory=list)
    timeline: list[TimelineEntry] = Field(default_factory=list)
    containment_status: str = "NOT_CONTAINED"
    recovery_status: str = "NOT_STARTED"
    status: IncidentStatus = IncidentStatus.OPEN
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)
    blast_radius: Optional[BlastRadiusResult] = None

    class Config:
        use_enum_values = True


# ---------------------------------------------------------------------------
# Recovery
# ---------------------------------------------------------------------------

class RecoveryAssessment(BaseModel):
    asset: str
    backup_coverage_percentage: float
    backup_isolated: bool
    rto_minutes: int              # Recovery Time Objective
    rpo_minutes: int              # Recovery Point Objective
    restore_readiness: str        # "READY" | "PARTIAL" | "NOT_READY"
    notes: list[str] = Field(default_factory=list)
    timestamp: datetime = Field(default_factory=_now)


# ---------------------------------------------------------------------------
# Simulation
# ---------------------------------------------------------------------------

class SimulationStatus(BaseModel):
    running: bool
    scenario: Optional[str] = None
    stage: Optional[str] = None
    started_at: Optional[datetime] = None
    events_emitted: int = 0
    current_incident_id: Optional[str] = None
    contained: bool = False
