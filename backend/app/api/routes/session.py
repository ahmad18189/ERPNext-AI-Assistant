from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.chat import Chat
from app.models.connection import ERPConnection
from app.schemas.settings import SessionResponse
from app.services.settings_service import get_merged_settings, update_settings
from app.schemas.settings import AppSettingsUpdate

router = APIRouter(prefix="/api/session", tags=["session"])


@router.get("", response_model=SessionResponse)
def get_session(db: Session = Depends(get_db)):
    settings = get_merged_settings(db)
    conn_id = settings.get("active_connection_id")
    connection_data = None
    conn = None
    if conn_id:
        conn = db.query(ERPConnection).filter_by(id=conn_id).first()
        if conn:
            connection_data = {
                "id": conn.id,
                "site_name": conn.site_name,
                "site_url": conn.site_url,
                "erp_user": conn.erp_user,
                "erp_full_name": conn.erp_full_name,
                "erp_email": conn.erp_email,
                "is_administrator": conn.is_administrator,
                "last_sync_at": conn.last_sync_at.isoformat() if conn.last_sync_at else None,
            }
    perms = settings.get("permissions", {})
    write_enabled = perms.get("write_mode_enabled", False) and not perms.get("read_only", True)
    return SessionResponse(
        active_connection_id=conn_id,
        language=settings.get("language", "en"),
        connection=connection_data,
        write_mode_available=bool(conn and conn.is_administrator),
        write_mode_enabled=write_enabled,
    )


@router.post("/logout")
def logout(db: Session = Depends(get_db)):
    db.query(Chat).delete(synchronize_session=False)
    update_settings(db, AppSettingsUpdate(active_connection_id=None))
    db.commit()
    return {"ok": True, "message": "Session cleared"}


@router.post("/activate/{connection_id}")
def activate_connection(connection_id: int, db: Session = Depends(get_db)):
    conn = db.query(ERPConnection).filter_by(id=connection_id).first()
    if not conn:
        from fastapi import HTTPException
        raise HTTPException(404, "Connection not found")
    update_settings(db, AppSettingsUpdate(active_connection_id=connection_id))
    return {"ok": True, "active_connection_id": connection_id}
