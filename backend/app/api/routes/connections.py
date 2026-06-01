import json
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.connection import ERPConnection
from app.models.metadata import MetadataCache
from app.schemas.connection import (
    ConnectionCreate,
    ConnectionResponse,
    ConnectionTestRequest,
    ConnectionTestResponse,
    ConnectionUpdate,
    MetadataItemResponse,
)
from app.services.erpnext.client import ERPNextClient, ERPNextClientError
from app.services.erpnext.metadata_sync import sync_metadata
from app.utils.crypto import decrypt_secret, encrypt_secret

router = APIRouter(prefix="/api/connections", tags=["connections"])


def _to_response(c: ERPConnection) -> ConnectionResponse:
    return ConnectionResponse(
        id=c.id,
        site_name=c.site_name,
        site_url=c.site_url,
        api_key=c.api_key,
        is_active=c.is_active,
        last_test_success=c.last_test_success,
        last_test_message=c.last_test_message,
        last_test_at=c.last_test_at,
        last_sync_at=c.last_sync_at,
        erp_user=c.erp_user,
        erp_full_name=c.erp_full_name,
        erp_email=c.erp_email,
        is_administrator=c.is_administrator,
        created_at=c.created_at,
    )


@router.get("", response_model=list[ConnectionResponse])
def list_connections(db: Session = Depends(get_db)):
    return [_to_response(c) for c in db.query(ERPConnection).order_by(ERPConnection.id).all()]


@router.post("", response_model=ConnectionResponse)
def create_connection(body: ConnectionCreate, db: Session = Depends(get_db)):
    conn = ERPConnection(
        site_name=body.site_name,
        site_url=body.site_url.rstrip("/"),
        api_key=body.api_key,
        api_secret_encrypted=encrypt_secret(body.api_secret),
    )
    db.add(conn)
    db.commit()
    db.refresh(conn)
    return _to_response(conn)


@router.get("/{connection_id}", response_model=ConnectionResponse)
def get_connection(connection_id: int, db: Session = Depends(get_db)):
    conn = db.query(ERPConnection).filter_by(id=connection_id).first()
    if not conn:
        raise HTTPException(404, "Connection not found")
    return _to_response(conn)


@router.patch("/{connection_id}", response_model=ConnectionResponse)
def update_connection(connection_id: int, body: ConnectionUpdate, db: Session = Depends(get_db)):
    conn = db.query(ERPConnection).filter_by(id=connection_id).first()
    if not conn:
        raise HTTPException(404, "Connection not found")
    if body.site_name is not None:
        conn.site_name = body.site_name
    if body.site_url is not None:
        conn.site_url = body.site_url.rstrip("/")
    if body.api_key is not None:
        conn.api_key = body.api_key
    if body.api_secret is not None:
        conn.api_secret_encrypted = encrypt_secret(body.api_secret)
    if body.is_active is not None:
        conn.is_active = body.is_active
    db.commit()
    db.refresh(conn)
    return _to_response(conn)


@router.delete("/{connection_id}")
def delete_connection(connection_id: int, db: Session = Depends(get_db)):
    conn = db.query(ERPConnection).filter_by(id=connection_id).first()
    if not conn:
        raise HTTPException(404, "Connection not found")
    db.delete(conn)
    db.commit()
    return {"ok": True}


@router.post("/test", response_model=ConnectionTestResponse)
async def test_connection_body(body: ConnectionTestRequest, db: Session = Depends(get_db)):
    if not body.site_url or not body.api_key or not body.api_secret:
        raise HTTPException(400, "site_url, api_key, and api_secret are required")
    client = ERPNextClient(body.site_url.rstrip("/"), body.api_key, body.api_secret)
    try:
        info = await client.test_connection()
        return ConnectionTestResponse(
            success=True,
            message="Connection successful",
            erp_user=info.get("erp_user"),
            erp_full_name=info.get("erp_full_name"),
            erp_email=info.get("erp_email"),
            is_administrator=info.get("is_administrator", False),
        )
    except ERPNextClientError as e:
        detail = getattr(e, "detail", None)
        msg = str(e) + (f" — {detail}" if detail else "")
        return ConnectionTestResponse(success=False, message=msg)


@router.post("/{connection_id}/test", response_model=ConnectionTestResponse)
async def test_connection(connection_id: int, db: Session = Depends(get_db)):
    conn = db.query(ERPConnection).filter_by(id=connection_id).first()
    if not conn:
        raise HTTPException(404, "Connection not found")
    secret = decrypt_secret(conn.api_secret_encrypted)
    client = ERPNextClient(conn.site_url, conn.api_key, secret)
    try:
        info = await client.test_connection()
        conn.last_test_success = True
        conn.last_test_message = "Connection successful"
        conn.last_test_at = datetime.utcnow()
        conn.erp_user = info.get("erp_user")
        conn.erp_full_name = info.get("erp_full_name")
        conn.erp_email = info.get("erp_email")
        conn.is_administrator = info.get("is_administrator", False)
        db.commit()
        return ConnectionTestResponse(
            success=True,
            message="Connection successful",
            erp_user=conn.erp_user,
            erp_full_name=conn.erp_full_name,
            erp_email=conn.erp_email,
            is_administrator=conn.is_administrator,
        )
    except ERPNextClientError as e:
        conn.last_test_success = False
        conn.last_test_message = str(e)
        conn.last_test_at = datetime.utcnow()
        db.commit()
        return ConnectionTestResponse(success=False, message=str(e))


@router.post("/{connection_id}/sync")
async def sync_connection_metadata(connection_id: int, db: Session = Depends(get_db)):
    conn = db.query(ERPConnection).filter_by(id=connection_id).first()
    if not conn:
        raise HTTPException(404, "Connection not found")
    client = ERPNextClient.from_connection(conn.site_url, conn.api_key, conn.api_secret_encrypted)
    try:
        counts = await sync_metadata(db, connection_id, client)
        conn.last_sync_at = datetime.utcnow()
        db.commit()
        return {
            "success": True,
            "counts": counts,
            "synced_at": conn.last_sync_at.isoformat(),
            "rag_indexing": "available_on_demand",
        }
    except ERPNextClientError as e:
        raise HTTPException(400, str(e)) from e


@router.get("/{connection_id}/metadata", response_model=list[MetadataItemResponse])
def list_metadata(
    connection_id: int,
    kind: str | None = None,
    search: str | None = None,
    db: Session = Depends(get_db),
):
    q = db.query(MetadataCache).filter_by(connection_id=connection_id)
    if kind:
        q = q.filter_by(kind=kind)
    rows = q.limit(200).all()
    result = []
    for row in rows:
        if search and search.lower() not in row.name.lower():
            continue
        result.append(
            MetadataItemResponse(
                id=row.id,
                kind=row.kind,
                name=row.name,
                synced_at=row.synced_at,
                payload=json.loads(row.payload_json),
            )
        )
    return result
