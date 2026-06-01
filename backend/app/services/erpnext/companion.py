import json
from typing import Any

from app.services.erpnext.client import ERPNextClient, ERPNextClientError


async def try_log_to_erp(
    client: ERPNextClient,
    event_type: str,
    *,
    prompt: str | None = None,
    response: str | None = None,
    erp_action: str | None = None,
    payload: dict | None = None,
) -> bool:
    try:
        result = await client.run_method(
            "erpnext_ai_assistant.api.log_audit",
            params={
                "event_type": event_type,
                "prompt": prompt,
                "response": response,
                "erp_action": erp_action,
                "payload": json.dumps(payload) if payload else None,
            },
            post=True,
        )
        return bool(result and (result.get("stored") if isinstance(result, dict) else True))
    except ERPNextClientError:
        return False
