import json
from sqlalchemy.orm import Session

from app.models.audit import AuditLog
from app.models.connection import ERPConnection
from app.services.erpnext.client import ERPNextClient
from app.services.erpnext.companion import try_log_to_erp
from app.services.settings_service import get_merged_settings


async def log_event_async(
    db: Session,
    event_type: str,
    *,
    connection_id: int | None = None,
    chat_id: int | None = None,
    user_label: str | None = None,
    prompt: str | None = None,
    response: str | None = None,
    erp_action: str | None = None,
    payload: dict | None = None,
) -> None:
    log_event(
        db,
        event_type,
        connection_id=connection_id,
        chat_id=chat_id,
        user_label=user_label,
        prompt=prompt,
        response=response,
        erp_action=erp_action,
        payload=payload,
    )
    if connection_id:
        conn = db.query(ERPConnection).filter_by(id=connection_id).first()
        if conn:
            try:
                client = ERPNextClient.from_connection(
                    conn.site_url, conn.api_key, conn.api_secret_encrypted
                )
                await try_log_to_erp(
                    client,
                    event_type,
                    prompt=prompt,
                    response=response,
                    erp_action=erp_action,
                    payload=payload,
                )
            except Exception:
                pass


def log_event(
    db: Session,
    event_type: str,
    *,
    connection_id: int | None = None,
    chat_id: int | None = None,
    user_label: str | None = None,
    prompt: str | None = None,
    response: str | None = None,
    erp_action: str | None = None,
    payload: dict | None = None,
) -> None:
    settings = get_merged_settings(db)
    if not settings.get("audit_logging_enabled", True):
        return
    db.add(
        AuditLog(
            connection_id=connection_id,
            chat_id=chat_id,
            event_type=event_type,
            user_label=user_label,
            prompt=prompt,
            response=response,
            erp_action=erp_action,
            payload_json=json.dumps(payload) if payload else None,
        )
    )
    db.commit()
