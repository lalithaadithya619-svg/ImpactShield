"""
Policy service: looks up the least-privilege rule for a given
(role, resource, action) triple. This is the deterministic rule
table described in the spec's Resource Access examples.

Lookup falls back to a safe default (BLOCK) when no explicit
policy exists, which is the correct Zero Trust default posture:
deny by default, allow by explicit rule.
"""

from typing import Optional
from sqlalchemy.orm import Session

from models.policy import Policy, Decision


def find_policy(db: Session, role: str, resource_name: str, action: str) -> Optional[Policy]:
    return (
        db.query(Policy)
        .filter(
            Policy.role == role,
            Policy.resource_name == resource_name,
            Policy.action == action,
        )
        .first()
    )


def list_policies(db: Session) -> list[Policy]:
    return db.query(Policy).order_by(Policy.role, Policy.resource_name).all()


def default_deny_policy(role: str, resource_name: str, action: str) -> tuple[Decision, str, int]:
    """
    Zero Trust default: if no explicit policy exists for this
    (role, resource, action), deny. Returns (decision, reason, min_trust_score).
    """
    return (
        Decision.BLOCK,
        f"No policy grants role '{role}' permission to {action} on '{resource_name}' (default deny).",
        0,
    )
