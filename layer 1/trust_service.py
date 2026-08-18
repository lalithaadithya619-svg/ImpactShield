"""
Trust Engine.

Deterministic (NOT ML) trust scoring, per spec. Produces a
0-100 score from a fixed set of signals. Each signal is scored
independently and combined with fixed weights, so the whole
service is easy to reason about and audit.

Extensibility for Layer 2: TrustEngine.score() accepts an
optional `extra_signals` dict. Layer 2 can pass additional risk
signals (e.g. from ML-based anomaly detection) without Layer 1's
core scoring logic changing shape. Any keys in extra_signals that
match `EXTRA_SIGNAL_WEIGHTS` are blended in; unrecognized keys are
ignored so Layer 2 can add new signal types over time without
Layer 1 needing a matching code change for each one.
"""

from datetime import datetime, timezone
from typing import Optional
from sqlalchemy.orm import Session

from models.user import User
from models.device import Device, DeviceStatus


# Base signal weights. Sum to 1.0 across the seven spec'd inputs.
WEIGHTS = {
    "known_user": 0.15,
    "known_device": 0.15,
    "normal_location": 0.15,
    "normal_time": 0.10,
    "normal_resource": 0.20,
    "request_volume": 0.10,
    "historical_behavior": 0.15,
}

# Reserved weight budget for Layer 2 extra signals. Kept separate
# from WEIGHTS so a Layer-2-free deployment still sums to exactly
# 1.0 and is fully deterministic/self-contained.
EXTRA_SIGNAL_WEIGHTS = {
    "layer2_risk_signal": 0.0,  # placeholder: 0 impact until Layer 2 opts in
}

NORMAL_BUSINESS_HOURS = range(7, 20)  # 07:00-19:59 local/server time


class TrustEngine:
    """
    Modular, deterministic trust scoring service.
    """

    def score(
        self,
        db: Session,
        user: User,
        device: Optional[Device],
        resource_name: str,
        context: Optional[dict] = None,
        extra_signals: Optional[dict] = None,
    ) -> tuple[float, dict]:
        """
        Returns (trust_score, factors) where factors is a dict of
        each signal's raw 0-1 contribution, useful for audit logging
        and for surfacing via GET /api/trust/{user_id}.
        """
        context = context or {}
        factors: dict[str, float] = {}

        factors["known_user"] = 1.0 if user is not None else 0.0
        factors["known_device"] = self._score_known_device(device)
        factors["normal_location"] = self._score_location(context)
        factors["normal_time"] = self._score_time(context)
        factors["normal_resource"] = self._score_resource_familiarity(user, resource_name, context)
        factors["request_volume"] = self._score_request_volume(context)
        factors["historical_behavior"] = self._score_historical_behavior(user, device)

        score = sum(factors[k] * WEIGHTS[k] for k in WEIGHTS)

        if extra_signals:
            for key, weight in EXTRA_SIGNAL_WEIGHTS.items():
                if key in extra_signals and weight > 0:
                    factors[key] = float(extra_signals[key])
                    score += factors[key] * weight

        score = max(0.0, min(100.0, score * 100))
        return round(score, 2), factors

    # ----------------------------------------------------------------
    # Individual signal scorers. Each returns a 0.0-1.0 contribution.
    # ----------------------------------------------------------------

    def _score_known_device(self, device: Optional[Device]) -> float:
        if device is None:
            return 0.0
        if device.status == DeviceStatus.TRUSTED:
            return 1.0
        if device.status == DeviceStatus.UNVERIFIED:
            return 0.4
        return 0.0  # QUARANTINED

    def _score_location(self, context: dict) -> float:
        # Caller may pass context={"location": "expected"|"unexpected"}
        # Default to neutral-positive when not provided, since most
        # deployments won't have geo-IP wired up in Layer 1.
        location = context.get("location")
        if location is None:
            return 0.7
        return 1.0 if location == "expected" else 0.2

    def _score_time(self, context: dict) -> float:
        ts = context.get("request_hour")
        if ts is None:
            now = datetime.now(timezone.utc)
            ts = now.hour
        return 1.0 if ts in NORMAL_BUSINESS_HOURS else 0.5

    def _score_resource_familiarity(self, user: User, resource_name: str, context: dict) -> float:
        # Caller may pass context={"resource_familiar": True|False} if
        # Layer 2 tracks per-user resource access history in more
        # detail than Layer 1 does. Otherwise default neutral.
        familiar = context.get("resource_familiar")
        if familiar is None:
            return 0.7
        return 1.0 if familiar else 0.3

    def _score_request_volume(self, context: dict) -> float:
        # Caller may pass context={"requests_last_hour": N}
        count = context.get("requests_last_hour", 0)
        if count <= 10:
            return 1.0
        if count <= 30:
            return 0.6
        return 0.2  # possible automated/abnormal burst

    def _score_historical_behavior(self, user: User, device: Optional[Device]) -> float:
        # Baseline on account age as a simple deterministic proxy
        # for "established behavioral history". A brand-new account
        # has no track record yet.
        if user is None or user.created_at is None:
            return 0.5
        age_days = (datetime.now(timezone.utc) - user.created_at.replace(tzinfo=timezone.utc)).days
        if age_days >= 30:
            return 1.0
        if age_days >= 7:
            return 0.7
        return 0.4


trust_engine = TrustEngine()
