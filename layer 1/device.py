"""
Device model. Tracks device identity and trust posture, which
feeds into the Trust Engine (services/trust_service.py).
"""

import enum
from datetime import datetime, timezone

from sqlalchemy import Column, Integer, String, DateTime, Float, ForeignKey, Enum as SAEnum
from sqlalchemy.orm import relationship

from database.database import Base


class DeviceStatus(str, enum.Enum):
    TRUSTED = "TRUSTED"
    UNVERIFIED = "UNVERIFIED"
    QUARANTINED = "QUARANTINED"


class Device(Base):
    __tablename__ = "devices"

    id = Column(Integer, primary_key=True, index=True)
    device_name = Column(String, nullable=False)
    device_type = Column(String, nullable=False)  # e.g. "Laptop", "Server", "Mobile"
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    os = Column(String, nullable=True)
    status = Column(SAEnum(DeviceStatus), default=DeviceStatus.UNVERIFIED)
    trust_score = Column(Float, default=50.0)
    last_seen = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    registered_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    owner_user = relationship("User", back_populates="devices")
