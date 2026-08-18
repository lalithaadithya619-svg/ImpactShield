"""
AccessEvent model. Two uses:

1. Stores the raw request context for every /api/access/check call
   (user, device, resource, action, context) before a decision is made.
2. Stores inbound security events POSTed by Layer 2 via /api/events,
   per the Integration Contract. Layer 2 is loosely coupled: it only
   needs to send event_type/user/device/resource/action/metadata/timestamp,
   it does not need to know how Layer 1 processes them internally.
"""

from datetime import datetime, timezone

from sqlalchemy import Column, Integer, String, DateTime, JSON

from database.database import Base


class AccessEvent(Base):
    __tablename__ = "access_events"

    id = Column(Integer, primary_key=True, index=True)
    source = Column(String, default="access_check")  # "access_check" | "layer2_event"
    event_type = Column(String, nullable=True)        # populated for Layer 2 events
    user = Column(String, nullable=False)
    device = Column(String, nullable=True)
    resource = Column(String, nullable=False)
    action = Column(String, nullable=False)
    context = Column(JSON, nullable=True)
    event_metadata = Column(JSON, nullable=True)       # for Layer 2 events specifically
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))
