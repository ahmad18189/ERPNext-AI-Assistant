import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.pending_action import PendingAction
from app.schemas.chat import ActionApproveRequest, PendingActionResponse
from app.services.audit_service import log_event
from app.services.tools.registry import execute_pending_action

router = APIRouter(prefix="/api/actions", tags=["actions"])


@router.get("/pending/{action_id}", response_model=PendingActionResponse)
def get_pending(action_id: int, db: Session = Depends(get_db)):
    action = db.query(PendingAction).filter_by(id=action_id).first()
    if not action:
        raise HTTPException(404, "Action not found")
    return PendingActionResponse(
        id=action.id,
        action_type=action.action_type,
        doctype=action.doctype,
        summary=action.summary,
        payload=json.loads(action.payload_json),
        status=action.status,
    )


@router.post("/approve/{action_id}")
async def approve_action(action_id: int, body: ActionApproveRequest, db: Session = Depends(get_db)):
    result = await execute_pending_action(db, action_id, body.approved)
    log_event(
        db,
        "action_approved" if body.approved else "action_rejected",
        erp_action=str(result),
        payload={"action_id": action_id},
    )
    return result
