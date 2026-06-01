from datetime import datetime

from pydantic import BaseModel, Field


class ChatCreate(BaseModel):
    connection_id: int | None = None
    title: str = "New Chat"


class ChatResponse(BaseModel):
    id: int
    connection_id: int | None
    title: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class MessageResponse(BaseModel):
    id: int
    chat_id: int
    role: str
    content: str
    metadata_json: str | None
    created_at: datetime
    charts: list[dict] = []
    queries: list[dict] = []

    model_config = {"from_attributes": True}


class ChatDetailResponse(ChatResponse):
    messages: list[MessageResponse] = []


class ChatRunRequest(BaseModel):
    message: str = Field(..., min_length=1)
    connection_id: int | None = None
    language: str = "en"


class ChartPayload(BaseModel):
    chart_type: str
    title: str | None = None
    data: dict


class ChatRunResponse(BaseModel):
    message: MessageResponse
    charts: list[ChartPayload] = []
    pending_action_id: int | None = None


class PendingActionResponse(BaseModel):
    id: int
    action_type: str
    doctype: str
    summary: str
    payload: dict
    status: str

    model_config = {"from_attributes": True}


class ActionApproveRequest(BaseModel):
    approved: bool
