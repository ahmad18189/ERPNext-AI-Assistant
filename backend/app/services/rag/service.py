import json
import uuid
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.knowledge import KnowledgeChunk, KnowledgeDocument
from app.models.metadata import MetadataCache

_embedding_model = None
_qdrant = None


def _get_embedding_model():
    global _embedding_model
    if _embedding_model is None:
        from sentence_transformers import SentenceTransformer

        settings = get_settings()
        _embedding_model = SentenceTransformer(settings.embedding_model)
    return _embedding_model


def _get_qdrant():
    global _qdrant
    if _qdrant is None:
        from qdrant_client import QdrantClient
        from qdrant_client.models import Distance, VectorParams

        settings = get_settings()
        try:
            _qdrant = QdrantClient(url=settings.qdrant_url)
            dim = _get_embedding_model().get_sentence_embedding_dimension()
            collections = [c.name for c in _qdrant.get_collections().collections]
            if settings.qdrant_collection not in collections:
                _qdrant.create_collection(
                    collection_name=settings.qdrant_collection,
                    vectors_config=VectorParams(size=dim, distance=Distance.COSINE),
                )
        except Exception:
            _qdrant = None
    return _qdrant


def embed_texts(texts: list[str]) -> list[list[float]]:
    model = _get_embedding_model()
    return model.encode(texts, show_progress_bar=False).tolist()


def chunk_text(text: str, chunk_size: int = 800, overlap: int = 120) -> list[str]:
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start = end - overlap
    return chunks or [text]


def index_metadata_cache(db: Session, connection_id: int) -> int:
    rows = db.query(MetadataCache).filter_by(connection_id=connection_id).all()
    indexed = 0
    for row in rows:
        text = f"{row.kind}: {row.name}\n{row.payload_json[:4000]}"
        doc = KnowledgeDocument(
            connection_id=connection_id,
            source_type="metadata",
            title=f"{row.kind}/{row.name}",
            content=text,
        )
        db.add(doc)
        db.flush()
        for i, chunk in enumerate(chunk_text(text)):
            point_id = str(uuid.uuid4())
            db.add(
                KnowledgeChunk(
                    document_id=doc.id,
                    chunk_index=i,
                    content=chunk,
                    qdrant_point_id=point_id,
                )
            )
            _upsert_point(point_id, chunk)
        indexed += 1
    db.commit()
    return indexed


def _project_root() -> Path:
    return Path(__file__).resolve().parents[4]


def index_static_documentation(db: Session) -> dict[str, Any]:
    docs_dir = _project_root() / "docs" / "knowledge"
    if not docs_dir.exists():
        return {"indexed_documents": 0, "indexed_chunks": 0, "documents": []}

    indexed_documents = 0
    indexed_chunks = 0
    titles: list[str] = []

    for path in sorted(docs_dir.glob("*.md")):
        content = path.read_text(encoding="utf-8")
        title = f"documentation/{path.stem}"
        existing = (
            db.query(KnowledgeDocument)
            .filter_by(connection_id=None, source_type="documentation", title=title)
            .first()
        )
        if existing:
            db.query(KnowledgeChunk).filter_by(document_id=existing.id).delete()
            existing.content = content
            doc = existing
        else:
            doc = KnowledgeDocument(
                connection_id=None,
                source_type="documentation",
                title=title,
                content=content,
            )
            db.add(doc)
            db.flush()

        for i, chunk in enumerate(chunk_text(content, chunk_size=1000, overlap=160)):
            point_id = str(uuid.uuid5(uuid.NAMESPACE_URL, f"{title}:{i}:{chunk[:120]}"))
            db.add(
                KnowledgeChunk(
                    document_id=doc.id,
                    chunk_index=i,
                    content=f"{title}\n{chunk}",
                    qdrant_point_id=point_id,
                )
            )
            _upsert_point(point_id, f"{title}\n{chunk}")
            indexed_chunks += 1

        indexed_documents += 1
        titles.append(title)

    db.commit()
    return {
        "indexed_documents": indexed_documents,
        "indexed_chunks": indexed_chunks,
        "documents": titles,
    }


def _upsert_point(point_id: str, text: str) -> None:
    client = _get_qdrant()
    if not client:
        return
    settings = get_settings()
    vector = embed_texts([text])[0]
    from qdrant_client.models import PointStruct

    client.upsert(
        collection_name=settings.qdrant_collection,
        points=[PointStruct(id=point_id, vector=vector, payload={"text": text})],
    )


def retrieve(db: Session, query: str, connection_id: int | None = None, top_k: int = 5) -> str:
    client = _get_qdrant()
    if client:
        settings = get_settings()
        try:
            vector = embed_texts([query])[0]
            results = client.search(
                collection_name=settings.qdrant_collection,
                query_vector=vector,
                limit=top_k,
            )
            parts = [hit.payload.get("text", "") for hit in results if hit.payload]
            if parts:
                return "\n---\n".join(parts)
        except Exception:
            pass

    # Fallback: SQLite keyword search on metadata and static knowledge docs.
    q = db.query(MetadataCache)
    if connection_id:
        q = q.filter_by(connection_id=connection_id)
    rows = q.limit(50).all()
    query_lower = query.lower()
    matches = []
    for row in rows:
        if query_lower in row.name.lower() or query_lower in row.payload_json.lower():
            matches.append(f"{row.kind} {row.name}: {row.payload_json[:500]}")
        if len(matches) >= top_k:
            break

    knowledge_rows = db.query(KnowledgeChunk).limit(500).all()
    query_terms = [term for term in query_lower.split() if len(term) > 2]
    for row in knowledge_rows:
        content_lower = row.content.lower()
        if query_lower in content_lower or any(term in content_lower for term in query_terms):
            matches.append(row.content[:1000])
        if len(matches) >= top_k:
            break

    return "\n---\n".join(matches) if matches else "No relevant metadata or documentation found."
