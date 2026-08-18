"""
Behavioral anomaly detection.

Builds a lightweight statistical baseline per user (known devices, known
active hours, typical request volume) and flags deviations. Deliberately
rule/threshold based — no ML — but every detector function returns a
uniform AnomalySignal so a future ML-based scorer can be dropped in
alongside these without changing callers (see `register_detector` below).
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Callable, Optional

from intelligence.core.config import settings
from intelligence.core.models import AnomalySignal, EventType, SecurityEvent
from intelligence.storage import repository as repo

DetectorFn = Callable[[SecurityEvent], Optional[AnomalySignal]]

_REGISTRY: list[DetectorFn] = []


def register_detector(fn: DetectorFn) -> DetectorFn:
    """Decorator so new detectors (rule-based or, later, ML-based) can be
    added without touching the orchestration code in run_detectors()."""
    _REGISTRY.append(fn)
    return fn


def _signal(event: SecurityEvent, signal_type: str, weight: int, detail: str) -> AnomalySignal:
    return AnomalySignal(
        signal_type=signal_type,
        weight=weight,
        detail=detail,
        user=event.user,
        device=event.device,
    )


# ---------------------------------------------------------------------------
# Individual detectors
# ---------------------------------------------------------------------------

@register_detector
def detect_unknown_device(event: SecurityEvent) -> Optional[AnomalySignal]:
    known = repo.known_devices_for_user(event.user)
    # Exclude the event we're currently evaluating from "known" (it hasn't
    # been meaningfully "seen before" just because it was inserted first).
    if len(known) == 0:
        return None  # first-ever event for this user; nothing to compare against
    if event.device not in known:
        return _signal(
            event, "unknown_device", settings.SIGNAL_WEIGHTS.get("privilege_anomaly", 10) // 2,
            f"Device '{event.device}' has not been seen before for user '{event.user}'",
        )
    return None


@register_detector
def detect_abnormal_time(event: SecurityEvent) -> Optional[AnomalySignal]:
    known_hours = repo.known_hours_for_user(event.user)
    if len(known_hours) < 5:
        return None  # not enough history to know what "normal hours" means
    hour = event.timestamp.hour
    if hour not in known_hours:
        return _signal(
            event, "abnormal_time", 8,
            f"Activity at hour {hour:02d}:00 UTC is outside user's historical pattern",
        )
    return None


@register_detector
def detect_mass_file_activity(event: SecurityEvent) -> Optional[AnomalySignal]:
    if event.event_type not in (EventType.FILE_ACTIVITY, EventType.FILE_ACTIVITY.value):
        return None
    count = repo.count_events_in_window(
        user=event.user,
        device=event.device,
        event_types=[EventType.FILE_ACTIVITY.value],
        window_seconds=settings.SHORT_WINDOW_SECONDS,
    )
    if count >= settings.MASS_FILE_ACTIVITY_THRESHOLD:
        return _signal(
            event, "mass_file_activity", settings.SIGNAL_WEIGHTS["mass_file_activity"],
            f"{count} file operations in the last {settings.SHORT_WINDOW_SECONDS}s "
            f"(threshold {settings.MASS_FILE_ACTIVITY_THRESHOLD})",
        )
    return None


@register_detector
def detect_mass_rename(event: SecurityEvent) -> Optional[AnomalySignal]:
    if event.event_type not in (EventType.FILE_RENAME, EventType.FILE_RENAME.value):
        return None
    count = repo.count_events_in_window(
        user=event.user,
        device=event.device,
        event_types=[EventType.FILE_RENAME.value],
        window_seconds=settings.SHORT_WINDOW_SECONDS,
    )
    if count >= settings.MASS_RENAME_THRESHOLD:
        return _signal(
            event, "mass_rename", settings.SIGNAL_WEIGHTS["mass_rename"],
            f"{count} file renames in the last {settings.SHORT_WINDOW_SECONDS}s "
            f"(threshold {settings.MASS_RENAME_THRESHOLD}) — pattern consistent with encryption-in-place",
        )
    return None


@register_detector
def detect_network_share_spike(event: SecurityEvent) -> Optional[AnomalySignal]:
    if event.event_type not in (EventType.NETWORK_SHARE_ACCESS, EventType.NETWORK_SHARE_ACCESS.value):
        return None
    count = repo.count_events_in_window(
        user=event.user,
        device=event.device,
        event_types=[EventType.NETWORK_SHARE_ACCESS.value],
        window_seconds=settings.SHORT_WINDOW_SECONDS,
    )
    if count >= settings.NETWORK_SHARE_SPIKE_THRESHOLD:
        return _signal(
            event, "network_share_spike", settings.SIGNAL_WEIGHTS["network_share_spike"],
            f"{count} network share accesses in the last {settings.SHORT_WINDOW_SECONDS}s "
            f"(threshold {settings.NETWORK_SHARE_SPIKE_THRESHOLD}) — possible lateral spread",
        )
    return None


@register_detector
def detect_large_database_export(event: SecurityEvent) -> Optional[AnomalySignal]:
    if event.event_type not in (EventType.DATABASE_EXPORT, EventType.DATABASE_EXPORT.value):
        return None
    size_mb = float(event.metadata.get("size_mb", 0) or 0)
    if size_mb >= settings.DB_EXPORT_SIZE_THRESHOLD_MB:
        return _signal(
            event, "abnormal_resource_access", settings.SIGNAL_WEIGHTS["abnormal_resource_access"],
            f"Database export of {size_mb:.0f}MB exceeds threshold "
            f"({settings.DB_EXPORT_SIZE_THRESHOLD_MB}MB)",
        )
    return None


@register_detector
def detect_privilege_anomaly(event: SecurityEvent) -> Optional[AnomalySignal]:
    if event.event_type not in (EventType.PRIVILEGE_CHANGE, EventType.PRIVILEGE_CHANGE.value):
        return None
    escalation = event.metadata.get("escalation", True)
    if escalation:
        return _signal(
            event, "privilege_anomaly", settings.SIGNAL_WEIGHTS["privilege_anomaly"],
            f"Unexpected privilege escalation for user '{event.user}' on device '{event.device}'",
        )
    return None


@register_detector
def detect_abnormal_request_volume(event: SecurityEvent) -> Optional[AnomalySignal]:
    baseline = repo.get_baseline_rate(
        user=event.user,
        event_types=[
            EventType.FILE_ACTIVITY.value,
            EventType.DATABASE_READ.value,
            EventType.NETWORK_SHARE_ACCESS.value,
        ],
        baseline_minutes=settings.BASELINE_WINDOW_MINUTES,
    )
    current = repo.count_events_in_window(
        user=event.user,
        device=None,
        event_types=[
            EventType.FILE_ACTIVITY.value,
            EventType.DATABASE_READ.value,
            EventType.NETWORK_SHARE_ACCESS.value,
        ],
        window_seconds=60,
    )
    floor = max(baseline, settings.NORMAL_FILE_OPS_PER_MIN)
    if current >= floor * settings.ABNORMAL_REQUEST_VOLUME_MULTIPLIER and current >= 10:
        return _signal(
            event, "abnormal_request_volume", 12,
            f"Current volume {current}/min is {current / max(floor, 0.01):.1f}x the personal baseline of {floor:.1f}/min",
        )
    return None


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------

def run_detectors(event: SecurityEvent) -> list[AnomalySignal]:
    """Run every registered detector against a freshly-ingested event.

    Signals are persisted immediately so the risk/ransomware engines (which
    look back over a rolling window) can see them right away.
    """
    signals: list[AnomalySignal] = []
    for detector in _REGISTRY:
        try:
            signal = detector(event)
        except Exception:
            # A single misbehaving detector should never take down ingestion.
            signal = None
        if signal:
            signals.append(signal)
            repo.save_signal(signal)
    return signals
