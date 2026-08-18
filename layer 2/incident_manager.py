"""
Incident management.

Opens, updates, contains, and resolves incidents. An incident is
auto-created whenever a risk assessment crosses the configured threshold
(see Settings.INCIDENT_AUTO_CREATE_THRESHOLD), carrying the indicators
that triggered it and a running timeline of everything that happens next
(containment, blast-radius calc, recovery).
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from intelligence.core.config import settings
from intelligence.core.models import (
    BlastRadiusResult,
    Incident,
    IncidentSeverity,
    IncidentStatus,
    RiskAssessment,
    TimelineEntry,
)
from intelligence.risk import blast_radius as blast_radius_module
from intelligence.risk import trust_engine
from intelligence.storage import repository as repo
from intelligence.websocket.manager import WSEventTypes, ws_manager


def _severity_for_score(score: int) -> IncidentSeverity:
    for level, (low, high) in settings.RISK_BANDS.items():
        if low <= score <= high:
            return IncidentSeverity(level)
    return IncidentSeverity.CRITICAL if score > 100 else IncidentSeverity.LOW


async def maybe_open_incident(
    assessment: RiskAssessment,
    asset: Optional[str] = None,
    device: Optional[str] = None,
) -> Optional[Incident]:
    """Called after each risk assessment. Opens a new incident if the score
    crosses the auto-create threshold and no open incident already exists
    for this asset."""
    if assessment.risk_score < settings.INCIDENT_AUTO_CREATE_THRESHOLD:
        return None

    asset_key = asset or assessment.subject
    existing = repo.get_open_incident_for_asset(asset_key)
    if existing:
        return await update_incident_risk(existing.incident_id, assessment)

    incident = Incident(
        severity=_severity_for_score(assessment.risk_score),
        asset=asset_key,
        user=assessment.subject if assessment.subject_type == "user" else None,
        device=device,
        risk_score=assessment.risk_score,
        indicators=list(assessment.risk_reasons),
        timeline=[TimelineEntry(label="INCIDENT_OPENED", detail=f"Risk score {assessment.risk_score} ({assessment.risk_level})")],
        status=IncidentStatus.OPEN,
    )
    repo.save_incident(incident)
    await ws_manager.broadcast(WSEventTypes.INCIDENT_CREATED, incident.model_dump(mode="json"))
    return incident


async def update_incident_risk(incident_id: str, assessment: RiskAssessment) -> Optional[Incident]:
    incident = repo.get_incident(incident_id)
    if not incident:
        return None
    incident.risk_score = assessment.risk_score
    incident.severity = _severity_for_score(assessment.risk_score)
    incident.indicators = list(dict.fromkeys(incident.indicators + assessment.risk_reasons))[:20]
    incident.timeline.append(
        TimelineEntry(label="RISK_UPDATED", detail=f"Risk score now {assessment.risk_score} ({assessment.risk_level})")
    )
    incident.updated_at = datetime.now(timezone.utc)
    repo.save_incident(incident)
    await ws_manager.broadcast(WSEventTypes.INCIDENT_UPDATED, incident.model_dump(mode="json"))
    return incident


async def attach_blast_radius(incident_id: str) -> Optional[Incident]:
    incident = repo.get_incident(incident_id)
    if not incident:
        return None
    result = await blast_radius_module.calculate_blast_radius(incident.asset)
    incident.blast_radius = result
    incident.timeline.append(
        TimelineEntry(
            label="BLAST_RADIUS_CALCULATED",
            detail=f"{len(result.affected_assets)} assets potentially affected "
                   f"({result.blast_radius_percentage}% of environment)",
        )
    )
    incident.updated_at = datetime.now(timezone.utc)
    repo.save_incident(incident)
    await ws_manager.broadcast(WSEventTypes.BLAST_RADIUS_CALCULATED, result.model_dump(mode="json"))
    await ws_manager.broadcast(WSEventTypes.INCIDENT_UPDATED, incident.model_dump(mode="json"))
    return incident


async def contain_incident(incident_id: str) -> Optional[Incident]:
    """Simulated containment: isolate the affected asset in the blast-radius
    graph and mark the incident contained. No real systems are touched."""
    incident = repo.get_incident(incident_id)
    if not incident:
        return None

    removed_edges = blast_radius_module.isolate_asset(incident.asset)
    new_blast_radius = await blast_radius_module.calculate_blast_radius(incident.asset)

    incident.blast_radius = new_blast_radius
    incident.containment_status = "CONTAINED"
    incident.status = IncidentStatus.CONTAINED
    incident.timeline.append(
        TimelineEntry(
            label="CONTAINMENT",
            detail=f"Isolated asset '{incident.asset}' ({len(removed_edges)} network paths severed). "
                   f"Blast radius now {new_blast_radius.blast_radius_percentage}%",
        )
    )
    incident.updated_at = datetime.now(timezone.utc)

    if incident.device:
        trust_engine.restore(incident.device, "device", reason="Post-containment trust restoration")
    if incident.user:
        # Users don't drift trust in this model, but note the containment event.
        pass

    repo.save_incident(incident)
    await ws_manager.broadcast(WSEventTypes.CONTAINMENT, incident.model_dump(mode="json"))
    return incident


async def mark_recovering(incident_id: str) -> Optional[Incident]:
    incident = repo.get_incident(incident_id)
    if not incident:
        return None
    incident.status = IncidentStatus.RECOVERING
    incident.recovery_status = "IN_PROGRESS"
    incident.timeline.append(TimelineEntry(label="RECOVERY_STARTED"))
    incident.updated_at = datetime.now(timezone.utc)
    repo.save_incident(incident)
    await ws_manager.broadcast(WSEventTypes.RECOVERY, incident.model_dump(mode="json"))
    return incident


async def resolve_incident(incident_id: str) -> Optional[Incident]:
    incident = repo.get_incident(incident_id)
    if not incident:
        return None
    incident.status = IncidentStatus.RESOLVED
    incident.recovery_status = "COMPLETE"
    incident.timeline.append(TimelineEntry(label="INCIDENT_RESOLVED"))
    incident.updated_at = datetime.now(timezone.utc)
    repo.save_incident(incident)
    await ws_manager.broadcast(WSEventTypes.INCIDENT_UPDATED, incident.model_dump(mode="json"))
    return incident


def get_incident(incident_id: str) -> Optional[Incident]:
    return repo.get_incident(incident_id)


def list_incidents(status: Optional[str] = None, limit: int = 100) -> list[Incident]:
    return repo.list_incidents(status=status, limit=limit)
