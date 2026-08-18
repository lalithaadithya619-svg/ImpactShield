from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database.database import get_db
from services import access_service
from models.schemas import AccessCheckRequest, AccessCheckResponse

router = APIRouter(prefix="/api/access", tags=["Access Control"])


@router.post("/check", response_model=AccessCheckResponse)
def check_access(request: AccessCheckRequest, db: Session = Depends(get_db)):
    """
    Zero Trust access decision endpoint. Evaluates identity, device
    trust, least-privilege policy, and computed trust score to
    return ALLOW / CHALLENGE / BLOCK. Every call is recorded as
    both an AccessEvent and an AuditLog entry.
    """
    return access_service.check_access(db, request)
