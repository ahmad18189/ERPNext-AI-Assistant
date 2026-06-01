import json

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.chat import Chat, GeneratedChart, GeneratedQuery, Message
from app.schemas.chat import ChatCreate, ChatDetailResponse, ChatResponse, ChatRunRequest, ChatRunResponse, MessageResponse
from app.services.chat_service import run_chat

router = APIRouter(prefix="/api/chats", tags=["chats"])


def _message_with_artifacts(db: Session, m: Message) -> MessageResponse:
    charts = [
        json.loads(c.payload_json)
        for c in db.query(GeneratedChart).filter_by(message_id=m.id).all()
    ]
    queries = [
        json.loads(q.payload_json)
        for q in db.query(GeneratedQuery).filter_by(message_id=m.id).all()
    ]
    return MessageResponse(
        id=m.id,
        chat_id=m.chat_id,
        role=m.role,
        content=m.content,
        metadata_json=m.metadata_json,
        created_at=m.created_at,
        charts=charts,
        queries=queries,
    )


@router.get("", response_model=list[ChatResponse])
def list_chats(
    search: str | None = Query(None),
    db: Session = Depends(get_db),
):
    q = db.query(Chat).order_by(Chat.updated_at.desc())
    chats = q.all()
    if search:
        search_lower = search.lower()
        chats = [c for c in chats if search_lower in c.title.lower()]
    return [ChatResponse.model_validate(c) for c in chats]


@router.post("", response_model=ChatResponse)
def create_chat(body: ChatCreate, db: Session = Depends(get_db)):
    chat = Chat(connection_id=body.connection_id, title=body.title)
    db.add(chat)
    db.commit()
    db.refresh(chat)
    return ChatResponse.model_validate(chat)


@router.get("/{chat_id}", response_model=ChatDetailResponse)
def get_chat(chat_id: int, db: Session = Depends(get_db)):
    chat = db.query(Chat).filter_by(id=chat_id).first()
    if not chat:
        raise HTTPException(404, "Chat not found")
    messages = db.query(Message).filter_by(chat_id=chat_id).order_by(Message.id).all()
    return ChatDetailResponse(
        id=chat.id,
        connection_id=chat.connection_id,
        title=chat.title,
        created_at=chat.created_at,
        updated_at=chat.updated_at,
        messages=[_message_with_artifacts(db, m) for m in messages],
    )


@router.delete("/{chat_id}")
def delete_chat(chat_id: int, db: Session = Depends(get_db)):
    chat = db.query(Chat).filter_by(id=chat_id).first()
    if not chat:
        raise HTTPException(404, "Chat not found")
    db.delete(chat)
    db.commit()
    return {"ok": True}


@router.post("/{chat_id}/run", response_model=ChatRunResponse)
async def chat_run(chat_id: int, body: ChatRunRequest, db: Session = Depends(get_db)):
    try:
        return await run_chat(
            db,
            chat_id,
            body.message,
            connection_id=body.connection_id,
            language=body.language,
        )
    except ValueError as e:
        raise HTTPException(404, str(e)) from e
