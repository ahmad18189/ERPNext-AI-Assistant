import json
from sqlalchemy.orm import Session

from app.models.settings import AppSettings as AppSettingsModel
from app.schemas.settings import AISettings, AppSettingsResponse, AppSettingsUpdate, PermissionSettings

DEFAULTS = {
    "language": "en",
    "ai": {
        "provider": "ollama",
        "model": "llama3.1:8b",
        "temperature": 0.7,
        "max_tokens": 4096,
    },
    "permissions": {"read_only": True, "write_mode_enabled": False},
    "chat_retention_days": 365,
    "audit_logging_enabled": True,
    "active_connection_id": None,
}


def _get(db: Session, key: str) -> dict | None:
    row = db.query(AppSettingsModel).filter_by(key=key).first()
    if row:
        return json.loads(row.value_json)
    return None


def _set(db: Session, key: str, value: dict) -> None:
    row = db.query(AppSettingsModel).filter_by(key=key).first()
    data = json.dumps(value)
    if row:
        row.value_json = data
    else:
        db.add(AppSettingsModel(key=key, value_json=data))
    db.commit()


def get_merged_settings(db: Session) -> dict:
    stored = _get(db, "app") or {}
    merged = {**DEFAULTS, **stored}
    merged["ai"] = {**DEFAULTS["ai"], **stored.get("ai", {})}
    merged["permissions"] = {**DEFAULTS["permissions"], **stored.get("permissions", {})}
    return merged


def get_settings_response(db: Session) -> AppSettingsResponse:
    m = get_merged_settings(db)
    return AppSettingsResponse(
        language=m["language"],
        ai=AISettings(**m["ai"]),
        permissions=PermissionSettings(**m["permissions"]),
        chat_retention_days=m["chat_retention_days"],
        audit_logging_enabled=m["audit_logging_enabled"],
        active_connection_id=m.get("active_connection_id"),
    )


def update_settings(db: Session, update: AppSettingsUpdate) -> AppSettingsResponse:
    m = get_merged_settings(db)
    if update.language is not None:
        m["language"] = update.language
    if update.ai is not None:
        m["ai"].update(update.ai.model_dump(exclude_none=True))
    if update.permissions is not None:
        m["permissions"].update(update.permissions.model_dump(exclude_none=True))
    if update.chat_retention_days is not None:
        m["chat_retention_days"] = update.chat_retention_days
    if update.audit_logging_enabled is not None:
        m["audit_logging_enabled"] = update.audit_logging_enabled
    # Important: allow explicit null to clear active connection on logout.
    if "active_connection_id" in update.model_fields_set:
        m["active_connection_id"] = update.active_connection_id
    _set(db, "app", m)
    return get_settings_response(db)
