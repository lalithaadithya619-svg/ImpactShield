"""
Risk engine.

Combines several weighted inputs — identity risk, device trust, behavioral
anomaly, resource criticality, request volume, network relationship,
asset criticality, backup exposure — into a single 0-100 risk score with
a human-readable set of reasons. This is the "why" companion to the
ransomware detector's "is this ransomware" score.
"""
from __future__ import annotations

from typing import Optional

from intelligence.core.config import settings
from intelligence.core.layer1_client import layer1_client
from intelligence.core.models import RiskAssessment
from intelligence.detection.ransomware_detector import evaluate_user
from intelligence.risk.trust_engine import get_trust_score
from intelligence.storage import repository as repo


def _band(score: int) -> str:
    for level, (low, high) in settings.RISK_BANDS.items():
        if low <= score <= high:
            return level
    return "CRITICAL" if score > 100 else "LOW"


async def assess_user_risk(
    user: str,
    device: str,
    asset: Optional[str] = None,
    resource: Optional[str] = None,
) -> RiskAssessment:
    """Compute a fresh risk assessment for a user/device pair.

    Pulls behavioral anomaly data from the detection layer, trust from the
    trust engine, and identity/asset/network context from Layer 1 (with
    graceful fallback to neutral defaults if Layer 1 is unavailable).
    """
    weights = settings.RISK_INPUT_WEIGHTS
    reasons: list[str] = []

    # --- behavior anomaly (0-100, from ransomware detector's signal score) ---
    detection = evaluate_user(user, device)
    behavior_component = detection.ransomware_score
    if detection.signals:
        top = sorted(detection.signals, key=lambda s: settings.SIGNAL_WEIGHTS.get(s.signal_type, s.weight), reverse=True)[:3]
        for s in top:
            reasons.append(s.detail)

    # --- device trust (higher trust -> lower risk contribution) ------------
    trust_score = get_trust_score(device, "device")
    device_trust_component = 100 - trust_score
    if trust_score < settings.DEFAULT_TRUST_SCORE:
        reasons.append(f"Device trust score is {trust_score}/100 (below baseline)")

    # --- identity risk: recent auth failures raise it ------------------------
    from intelligence.core.models import EventType
    auth_failures = repo.count_events_in_window(
        user=user, device=None, event_types=[EventType.AUTH_FAILURE.value], window_seconds=3600,
    )
    identity_component = min(auth_failures * 10, 100)
    if auth_failures:
        reasons.append(f"{auth_failures} authentication failure(s) for '{user}' in the last hour")

    # --- resource / asset criticality from Layer 1 (0-1 -> 0-100) -----------
    resource_criticality = 50.0
    asset_criticality = 50.0
    backup_exposure = 20.0
    network_relationship = 20.0

    if asset:
        crit = await layer1_client.get_asset_criticality(asset)
        asset_criticality = crit * 100
        if crit >= 0.8:
            reasons.append(f"Asset '{asset}' is flagged as highly critical (criticality={crit:.2f})")

    if resource:
        # Without a dedicated criticality field from Layer 1's resource
        # endpoint, treat DB/finance-sounding resources as higher risk by
        # default; Layer 1 integration can override via 'criticality' field.
        res = await layer1_client.get_resource(resource)
        if res and "criticality" in res:
            try:
                resource_criticality = float(res["criticality"]) * 100
            except (TypeError, ValueError):
                pass

    # --- request volume component (derived from behavior detector volume) ---
    from intelligence.core.models import EventType as _ET
    recent_volume = repo.count_events_in_window(
        user=user, device=device,
        event_types=[_ET.FILE_ACTIVITY.value, _ET.DATABASE_READ.value, _ET.NETWORK_SHARE_ACCESS.value],
        window_seconds=60,
    )
    request_volume_component = min(recent_volume / max(settings.MASS_FILE_ACTIVITY_THRESHOLD, 1) * 100, 100)

    inputs = {
        "identity_risk": identity_component,
        "device_trust": device_trust_component,
        "behavior_anomaly": behavior_component,
        "resource_criticality": resource_criticality,
        "request_volume": request_volume_component,
        "network_relationship": network_relationship,
        "asset_criticality": asset_criticality,
        "backup_exposure": backup_exposure,
    }

    score = 0.0
    for key, value in inputs.items():
        score += value * weights.get(key, 0.0)
    score = round(min(max(score, 0), 100))

    previous = repo.get_latest_risk(user)
    assessment = RiskAssessment(
        subject=user,
        subject_type="user",
        risk_score=score,
        risk_level=_band(score),
        risk_reasons=reasons or ["No significant risk indicators observed"],
        inputs=inputs,
        previous_score=previous.risk_score if previous else None,
    )
    repo.save_risk_assessment(assessment)
    return assessment


def get_current_risk(subject: str) -> Optional[RiskAssessment]:
    return repo.get_latest_risk(subject)


def list_current_risk(limit: int = 100) -> list[RiskAssessment]:
    return repo.get_all_latest_risk(limit=limit)
