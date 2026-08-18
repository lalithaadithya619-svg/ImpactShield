from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from database.database import get_db
from models.audit_log import AuditLog
from models.schemas import AuditLogOut

router = APIRouter(prefix="/api/audit", tags=["Audit"])


@router.get("", response_model=list[AuditLogOut])
def list_audit_logs(
    db: Session = Depends(get_db),
    actor: str | None = Query(default=None, description="Filter by actor username"),
    resource: str | None = Query(default=None, description="Filter by resource name"),
    decision: str | None = Query(default=None, description="Filter by decision: ALLOW/CHALLENGE/BLOCK"),
    limit: int = Query(default=100, le=1000),
):
    query = db.query(AuditLog)
    if actor:
        query = query.filter(AuditLog.actor == actor)
    if resource:
        query = query.filter(AuditLog.resource == resource)
    if decision:
        query = query.filter(AuditLog.decision == decision.upper())
    return query.order_by(AuditLog.timestamp.desc()).limit(limit).all()
