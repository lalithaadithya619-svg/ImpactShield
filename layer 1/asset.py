"""
Asset model. Represents infrastructure assets under management
(servers, firewalls, workstations, etc.) as specified in the
Asset Management section of the spec.
"""

import enum
from datetime import datetime, timezone

from sqlalchemy import Column, Integer, String, DateTime, Float, Enum as SAEnum

from database.database import Base


class AssetType(str, enum.Enum):
    FIREWALL = "FIREWALL"
    WEB_SERVER = "WEB_SERVER"
    APPLICATION_SERVER = "APPLICATION_SERVER"
    DATABASE_SERVER = "DATABASE_SERVER"
    FILE_SERVER = "FILE_SERVER"
    BACKUP_SERVER = "BACKUP_SERVER"
    WORKSTATION = "WORKSTATION"
    DOMAIN_CONTROLLER = "DOMAIN_CONTROLLER"


class AssetCriticality(str, enum.Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class AssetStatus(str, enum.Enum):
    ONLINE = "ONLINE"
    OFFLINE = "OFFLINE"
    MAINTENANCE = "MAINTENANCE"
    COMPROMISED = "COMPROMISED"


class Asset(Base):
    __tablename__ = "assets"

    id = Column(Integer, primary_key=True, index=True)
    hostname = Column(String, unique=True, index=True, nullable=False)
    ip = Column(String, nullable=False)
    type = Column(SAEnum(AssetType), nullable=False)
    owner = Column(String, nullable=False)  # role or team name, e.g. "IT Ops"
    criticality = Column(SAEnum(AssetCriticality), nullable=False, default=AssetCriticality.MEDIUM)
    status = Column(SAEnum(AssetStatus), default=AssetStatus.ONLINE)
    trust_score = Column(Float, default=70.0)
    last_activity = Column(DateTime, default=lambda: datetime.now(timezone.utc))
