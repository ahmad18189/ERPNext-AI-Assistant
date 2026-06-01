from datetime import datetime

from pydantic import BaseModel, Field, HttpUrl


class ConnectionCreate(BaseModel):
    site_name: str = Field(..., min_length=1, max_length=255)
    site_url: str = Field(..., min_length=1)
    api_key: str = Field(..., min_length=1)
    api_secret: str = Field(..., min_length=1)


class ConnectionUpdate(BaseModel):
    site_name: str | None = None
    site_url: str | None = None
    api_key: str | None = None
    api_secret: str | None = None
    is_active: bool | None = None


class ConnectionResponse(BaseModel):
    id: int
    site_name: str
    site_url: str
    api_key: str
    is_active: bool
    last_test_success: bool | None
    last_test_message: str | None
    last_test_at: datetime | None
    last_sync_at: datetime | None
    erp_user: str | None
    erp_full_name: str | None
    erp_email: str | None
    is_administrator: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class ConnectionTestRequest(BaseModel):
    site_url: str | None = None
    api_key: str | None = None
    api_secret: str | None = None


class ConnectionTestResponse(BaseModel):
    success: bool
    message: str
    erp_user: str | None = None
    erp_full_name: str | None = None
    erp_email: str | None = None
    is_administrator: bool = False


class MetadataItemResponse(BaseModel):
    id: int
    kind: str
    name: str
    synced_at: datetime
    payload: dict

    model_config = {"from_attributes": True}
