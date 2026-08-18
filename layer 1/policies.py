from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database.database import get_db
from services import policy_service
from models.schemas import PolicyOut

router = APIRouter(prefix="/api/policies", tags=["Policies"])


@router.get("", response_model=list[PolicyOut])
def list_policies(db: Session = Depends(get_db)):
    """
    Returns the current least-privilege rule table. Useful for
    Layer 2 / an admin dashboard to display "what's allowed" without
    having to probe /api/access/check for every combination.
    """
    return policy_service.list_policies(db)
