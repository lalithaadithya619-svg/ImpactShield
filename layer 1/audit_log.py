"""
AuditLog model. Every access decision made by the platform
(via /api/access/check) generates exactly one AuditLog row.
This table is intended to be append-only from the application's
perspective — there is no UPDATE/DELETE endpoint exposed for it.
"""

from datetime import datetime, timezone

from sqlalchemy import Column, Integer, String, DateTime, Float

from database.database import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc), index=True)
    actor = Column(String, nullable=False, index=True)   # username
    device = Column(String, nullable=True)
    resource = Column(String, nullable=False, index=True)
    action = Column(String, nullable=False)
    decision = Column(String, nullable=False, index=True)  # ALLOW / CHALLENGE / BLOCK
    reason = Column(String, nullable=False)
    trust_score = Column(Float, nullable=False)
