"""
Ransomware behavior detection.

IMPORTANT: this module never inspects, executes, or contains real malware.
It reasons only over abstract behavioral signals (rates of file activity,
renames, share access, privilege changes) that were already produced by
anomaly_detector.py from event telemetry — real or synthetic.

The detector aggregates recent signals for a user into a weighted score
using the weights defined in Settings.SIGNAL_WEIGHTS, and classifies the
result into LOW/MEDIUM/HIGH/CRITICAL bands. It draws its own conclusion
from the telemetry; nothing upstream tells it "this is ransomware."
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from intelligence.core.config import settings
from intelligence.core.models import DetectionResult
from intelligence.storage import repository as repo


def _level_for_score(score: int) -> str:
    for level, (low, high) in settings.RISK_BANDS.items():
        if low <= score <= high:
            return level
    return "CRITICAL" if score > 100 else "LOW"


def evaluate_user(user: str, device: str, window_seconds: int = 60) -> DetectionResult:
    """Aggregate recent anomaly signals for a user into a ransomware score.

    A signal_type can only contribute once per evaluation window so a burst
    of many small events doesn't let one category dominate the score —
    the *strongest* instance of each signal type within the window counts.
    """
    now = datetime.now(timezone.utc)
    window_start = now - timedelta(seconds=window_seconds)
    recent_signals = repo.get_recent_signals(user, window_seconds=window_seconds, now=now)

    best_per_type: dict[str, int] = {}
    contributing = []
    for sig in recent_signals:
        weight = settings.SIGNAL_WEIGHTS.get(sig.signal_type, sig.weight)
        if weight > best_per_type.get(sig.signal_type, 0):
            best_per_type[sig.signal_type] = weight
        contributing.append(sig)

    score = min(sum(best_per_type.values()), 100)
    level = _level_for_score(score)
    is_pattern = score >= settings.RISK_BANDS["HIGH"][0] and len(best_per_type) >= 2

    return DetectionResult(
        user=user,
        device=device,
        window_start=window_start,
        window_end=now,
        signals=contributing,
        ransomware_score=score,
        ransomware_level=level,
        is_ransomware_pattern=is_pattern,
    )
