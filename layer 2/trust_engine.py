"""
Trust adjustment engine.

Maintains a slowly-changing trust score (0-100) per subject (typically a
device, but works for any subject_type). Trust drops sharply on anomalies
and recovers gradually during quiet periods — modeling the idea that
trust is "expensive to earn, cheap to lose."
"""
from __future__ import annotations

from datetime import datetime, timezone

from intelligence.core.config import settings
from intelligence.core.models import TrustState
from intelligence.storage import repository as repo


def _get_or_init(subject: str, subject_type: str) -> TrustState:
    trust = repo.get_trust(subject, subject_type)
    if trust is None:
        trust = TrustState(
            subject=subject,
            subject_type=subject_type,
            trust_score=settings.DEFAULT_TRUST_SCORE,
        )
        repo.save_trust(trust)
    return trust


def _apply_time_recovery(trust: TrustState, now: datetime) -> TrustState:
    hours_elapsed = max((now - trust.last_updated).total_seconds() / 3600.0, 0)
    recovered = int(hours_elapsed * settings.TRUST_RECOVERY_PER_HOUR)
    if recovered > 0 and trust.trust_score < settings.DEFAULT_TRUST_SCORE:
        new_score = min(trust.trust_score + recovered, settings.DEFAULT_TRUST_SCORE)
        trust.trust_score = new_score
        trust.last_updated = now
    return trust


def get_trust_score(subject: str, subject_type: str = "device") -> int:
    now = datetime.now(timezone.utc)
    trust = _get_or_init(subject, subject_type)
    trust = _apply_time_recovery(trust, now)
    repo.save_trust(trust)
    return trust.trust_score


def penalize(subject: str, subject_type: str, reason: str, points: int | None = None) -> TrustState:
    now = datetime.now(timezone.utc)
    trust = _get_or_init(subject, subject_type)
    trust = _apply_time_recovery(trust, now)
    delta = points if points is not None else settings.TRUST_DECAY_ON_ANOMALY
    trust.trust_score = max(trust.trust_score - delta, 0)
    trust.last_updated = now
    trust.history.append({"timestamp": now.isoformat(), "delta": -delta, "reason": reason})
    trust.history = trust.history[-50:]  # cap history length
    repo.save_trust(trust)
    return trust


def restore(subject: str, subject_type: str, reason: str, points: int | None = None) -> TrustState:
    """Used after successful containment/recovery to rebuild trust faster
    than pure time-based decay would."""
    now = datetime.now(timezone.utc)
    trust = _get_or_init(subject, subject_type)
    delta = points if points is not None else settings.TRUST_RECOVERY_PER_HOUR * 6
    trust.trust_score = min(trust.trust_score + delta, settings.DEFAULT_TRUST_SCORE)
    trust.last_updated = now
    trust.history.append({"timestamp": now.isoformat(), "delta": delta, "reason": reason})
    trust.history = trust.history[-50:]
    repo.save_trust(trust)
    return trust
