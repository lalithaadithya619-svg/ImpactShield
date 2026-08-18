"""
Access control service: the core Zero Trust decision engine.

Given a request context (user, device, resource, action), this
combines:
  1. Identity verification (does the user exist / is active)
  2. Device lookup (is the device known)
  3. Policy lookup (what does least-privilege say for this role)
  4. Trust scoring (does the request meet the policy's trust bar)

...to produce a final ALLOW / CHALLENGE / BLOCK decision, and
writes both an AccessEvent (raw request record) and an AuditLog
(decision record) as a side effect, per spec.
"""

from datetime import datetime, timezone
from typing import Optional
from sqlalchemy.orm import Session

from models.user import User
from models.device import Device
from models.resource import Resource
from models.policy import Decision
from models.access_event import AccessEvent
from models.audit_log import AuditLog
from models.schemas import AccessCheckRequest, AccessCheckResponse

from services import policy_service
from services.trust_service import trust_engine


def _resolve_user(db: Session, username: str) -> Optional[User]:
    return db.query(User).filter(User.username == username).first()


def _resolve_device(db: Session, device_name: str) -> Optional[Device]:
    if not device_name:
        return None
    return db.query(Device).filter(Device.device_name == device_name).first()


def _resolve_resource(db: Session, resource_name: str) -> Optional[Resource]:
    return db.query(Resource).filter(Resource.name == resource_name).first()


def check_access(db: Session, request: AccessCheckRequest) -> AccessCheckResponse:
    now = request.timestamp or datetime.now(timezone.utc)

    user = _resolve_user(db, request.user)
    device = _resolve_device(db, request.device)
    resource = _resolve_resource(db, request.resource)

    # --- Identity gate --------------------------------------------------
    if user is None or not user.is_active:
        decision, reason, trust_score = Decision.BLOCK, "Unknown or inactive user identity.", 0.0
    elif resource is None:
        decision, reason, trust_score = Decision.BLOCK, f"Unknown resource '{request.resource}'.", 0.0
    else:
        # --- Trust scoring ------------------------------------------------
        trust_score, factors = trust_engine.score(
            db=db,
            user=user,
            device=device,
            resource_name=request.resource,
            context=request.context,
        )

        # --- Policy lookup (least privilege) -------------------------------
        policy = policy_service.find_policy(db, role=user.role.value, resource_name=request.resource, action=request.action)

        if policy is None:
            decision, reason, min_trust = policy_service.default_deny_policy(
                user.role.value, request.resource, request.action
            )
        else:
            decision = policy.default_decision
            reason = policy.reason or f"Policy match: {user.role.value} {request.action} {request.resource} -> {decision.value}"
            min_trust = policy.min_trust_score

        # --- Trust downgrade: even an ALLOW-by-policy can be downgraded
        #     if trust score is too low. Never upgrades a BLOCK.
        if decision == Decision.ALLOW and trust_score < min_trust:
            decision = Decision.CHALLENGE
            reason = f"{reason} (downgraded to CHALLENGE: trust_score {trust_score} below required {min_trust})"

    # --- Persist AccessEvent (raw request record) ---------------------------
    event = AccessEvent(
        source="access_check",
        user=request.user,
        device=request.device,
        resource=request.resource,
        action=request.action,
        context=request.context,
        timestamp=now,
    )
    db.add(event)

    # --- Persist AuditLog (decision record) ---------------------------------
    audit = AuditLog(
        timestamp=now,
        actor=request.user,
        device=request.device,
        resource=request.resource,
        action=request.action,
        decision=decision.value,
        reason=reason,
        trust_score=trust_score,
    )
    db.add(audit)

    db.commit()

    return AccessCheckResponse(
        decision=decision,
        reason=reason,
        trust_score=trust_score,
        user=request.user,
        device=request.device or "",
        resource=request.resource,
        action=request.action,
        timestamp=now,
    )
