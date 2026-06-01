from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.knowledge import KnowledgeDocument
from app.services.rag.service import index_static_documentation

router = APIRouter(prefix="/api/knowledge", tags=["knowledge"])


@router.post("/index-static")
def index_static_docs(db: Session = Depends(get_db)):
    return index_static_documentation(db)


@router.get("/documents")
def list_knowledge_documents(db: Session = Depends(get_db)):
    rows = db.query(KnowledgeDocument).order_by(KnowledgeDocument.created_at.desc()).all()
    return [
        {
            "id": row.id,
            "source_type": row.source_type,
            "title": row.title,
            "created_at": row.created_at,
        }
        for row in rows
    ]
