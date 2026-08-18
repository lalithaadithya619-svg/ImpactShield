from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database.database import get_db
from models.user import User
from models.schemas import TrustScoreResponse
from services.trust_service import trust_engine

router = APIRouter(prefix="/api/trust", tags=["Trust"])


@router.get("/{user_id}", response_model=TrustScoreResponse)
def get_trust_score(user_id: int, db: Session = Depends(get_db)):
    """
    Computes a current trust score for the user with no specific
    resource/device context (a general standing-trust snapshot).
    For a request-specific score, use POST /api/access/check.
    """
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise HTTPException(status_code=404, detail=f"User {user_id} not found")

    score, factors = trust_engine.score(
        db=db,
        user=user,
        device=None,
        resource_name="__general__",
    )
    return TrustScoreResponse(
        user_id=user.id,
        username=user.username,
        trust_score=score,
        factors=factors,
    )
