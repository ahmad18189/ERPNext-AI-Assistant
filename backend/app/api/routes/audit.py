from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.audit import AuditLog
from app.schemas.settings import AuditLogResponse

router = APIRouter(prefix="/api/audit", tags=["audit"])


@router.get("", response_model=list[AuditLogResponse])
def list_audit_logs(
    limit: int = Query(100, le=500),
    db: Session = Depends(get_db),
):
    rows = db.query(AuditLog).order_by(AuditLog.id.desc()).limit(limit).all()
    return [
        AuditLogResponse(
            id=r.id,
            event_type=r.event_type,
            user_label=r.user_label,
            prompt=r.prompt,
            response=r.response,
            erp_action=r.erp_action,
            created_at=r.created_at.isoformat(),
        )
        for r in rows
    ]
