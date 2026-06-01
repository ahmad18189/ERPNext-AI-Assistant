import hashlib
import json
from datetime import datetime

from sqlalchemy.orm import Session

from app.models.metadata import MetadataCache
from app.services.erpnext.client import ERPNextClient

METADATA_DOCTYPES = [
    ("doctype", "DocType"),
    ("report", "Report"),
    ("dashboard", "Dashboard"),
    ("workspace", "Workspace"),
    ("print_format", "Print Format"),
]

CORE_DOCTYPES = {
    "Customer",
    "Supplier",
    "Item",
    "Sales Invoice",
    "Purchase Invoice",
    "Sales Order",
    "Purchase Order",
    "Quotation",
    "Project",
    "Task",
    "Issue",
    "Employee",
    "Company",
    "Account",
    "GL Entry",
}


async def sync_metadata(db: Session, connection_id: int, client: ERPNextClient) -> dict:
    counts: dict[str, int] = {}

    for kind, doctype in METADATA_DOCTYPES:
        fields = ["name", "modified"]
        if doctype == "DocType":
            fields = ["name", "module", "istable", "issingle", "modified"]
        items = await client.get_list(doctype, fields=fields, limit=500)
        counts[kind] = 0

        for index, item in enumerate(items, start=1):
            name = item.get("name")
            if not name:
                continue
            payload = item
            if kind == "doctype" and doctype == "DocType" and name in CORE_DOCTYPES:
                try:
                    meta = await client.get_doctype_meta(name)
                    payload = {"summary": item, "meta": meta}
                except Exception:
                    payload = item

            content = json.dumps(payload, sort_keys=True, default=str)
            content_hash = hashlib.sha256(content.encode()).hexdigest()

            existing = (
                db.query(MetadataCache)
                .filter_by(connection_id=connection_id, kind=kind, name=name)
                .first()
            )
            if existing:
                existing.content_hash = content_hash
                existing.payload_json = content
                existing.synced_at = datetime.utcnow()
            else:
                db.add(
                    MetadataCache(
                        connection_id=connection_id,
                        kind=kind,
                        name=name,
                        content_hash=content_hash,
                        payload_json=content,
                    )
                )
            counts[kind] += 1
            if index % 25 == 0:
                db.commit()

    db.commit()
    return counts
