from pydantic import BaseModel, Field


class AISettings(BaseModel):
    provider: str = "ollama"
    model: str = "llama3.2"
    temperature: float = 0.7
    max_tokens: int = 4096
    ollama_base_url: str | None = None
    openai_api_key: str | None = None
    openai_base_url: str | None = None


class PermissionSettings(BaseModel):
    read_only: bool = True
    write_mode_enabled: bool = False


class AppSettingsResponse(BaseModel):
    language: str = "en"
    ai: AISettings
    permissions: PermissionSettings
    chat_retention_days: int = 365
    audit_logging_enabled: bool = True
    active_connection_id: int | None = None


class AppSettingsUpdate(BaseModel):
    language: str | None = None
    ai: AISettings | None = None
    permissions: PermissionSettings | None = None
    chat_retention_days: int | None = None
    audit_logging_enabled: bool | None = None
    active_connection_id: int | None = None


class SessionResponse(BaseModel):
    active_connection_id: int | None
    language: str
    connection: dict | None = None
    write_mode_available: bool = False
    write_mode_enabled: bool = False


class ProviderInfo(BaseModel):
    id: str
    name: str
    models: list[str] = []


class ProviderTestRequest(BaseModel):
    ai: AISettings


class AuditLogResponse(BaseModel):
    id: int
    event_type: str
    user_label: str | None
    prompt: str | None
    response: str | None
    erp_action: str | None
    created_at: str

    model_config = {"from_attributes": True}
