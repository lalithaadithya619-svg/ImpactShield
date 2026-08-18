from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from datetime import datetime, timezone

from database.database import get_db
from models.access_event import AccessEvent
from models.schemas import SecurityEventIn, SecurityEventOut

router = APIRouter(prefix="/api/events", tags=["Events (Layer 2 Integration)"])


@router.post("", response_model=SecurityEventOut)
def receive_event(event: SecurityEventIn, db: Session = Depends(get_db)):
    """
    Ingest a security event from Layer 2. Layer 1 only stores these;
    it does not act on them synchronously, keeping the two layers
    loosely coupled per the Integration Contract. Layer 2 (or a
    future consumer) can read them back via querying this table
    through a future GET endpoint, or directly against the DB.
    """
    record = AccessEvent(
        source="layer2_event",
        event_type=event.event_type,
        user=event.user,
        device=event.device,
        resource=event.resource,
        action=event.action,
        event_metadata=event.metadata,
        timestamp=event.timestamp or datetime.now(timezone.utc),
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return SecurityEventOut(id=record.id, status="stored")
