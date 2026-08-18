"""
Resource model. A Resource is something a user/device requests
access to (e.g. "customer_data", "payroll_system", "backup_admin").
Distinct from Asset: an Asset is infrastructure; a Resource is a
protected data or capability endpoint that lives on an asset.
"""

import enum
from datetime import datetime, timezone

from sqlalchemy import Column, Integer, String, DateTime, Enum as SAEnum, ForeignKey

from database.database import Base


class DataClassification(str, enum.Enum):
    PUBLIC = "PUBLIC"
    INTERNAL = "INTERNAL"
    CONFIDENTIAL = "CONFIDENTIAL"
    RESTRICTED = "RESTRICTED"  # e.g. payroll, secrets, backups


class Resource(Base):
    __tablename__ = "resources"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True, nullable=False)  # e.g. "customer_data"
    description = Column(String, nullable=True)
    classification = Column(SAEnum(DataClassification), nullable=False, default=DataClassification.INTERNAL)
    asset_id = Column(Integer, ForeignKey("assets.id"), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
