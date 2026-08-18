"""
Policy model. Encodes least-privilege rules: which role may
perform which action on which resource, and under what decision
(ALLOW / CHALLENGE / BLOCK) by default.

This is a simple, explicit, auditable rule table rather than a
generic policy DSL, per the spec's "NOT ML yet" / deterministic
requirement. Layer 2 can extend this later without Layer 1
changing shape.
"""

import enum
from datetime import datetime, timezone

from sqlalchemy import Column, Integer, String, DateTime, Enum as SAEnum

from database.database import Base


class Decision(str, enum.Enum):
    ALLOW = "ALLOW"
    CHALLENGE = "CHALLENGE"
    BLOCK = "BLOCK"


class Policy(Base):
    __tablename__ = "policies"

    id = Column(Integer, primary_key=True, index=True)
    role = Column(String, nullable=False, index=True)       # UserRole value
    resource_name = Column(String, nullable=False, index=True)  # Resource.name
    action = Column(String, nullable=False)                 # e.g. "READ", "WRITE", "ADMIN"
    default_decision = Column(SAEnum(Decision), nullable=False)
    min_trust_score = Column(Integer, default=0)  # minimum trust required for ALLOW
    reason = Column(String, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
