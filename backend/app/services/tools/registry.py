import json
import re
from typing import Any

from sqlalchemy.orm import Session

from app.models.connection import ERPConnection
from app.models.pending_action import PendingAction
from app.services.erpnext.client import ERPNextClient
from app.services.rag.service import retrieve
from app.services.settings_service import get_merged_settings

HRMS_EMPLOYEE_DOCTYPES = {
    "Attendance",
    "Employee Checkin",
    "Shift Assignment",
    "Attendance Request",
    "Leave Application",
    "Leave Allocation",
    "Leave Ledger Entry",
    "Salary Slip",
    "Salary Structure Assignment",
    "Payroll Entry",
    "Additional Salary",
    "Expense Claim",
    "Employee Advance",
    "Appraisal",
    "Goal",
    "Training Event Employee",
}

INACTIVE_EMPLOYEE_OVERRIDE_KEYS = {"allow_inactive_employee", "inactive_employee_reason"}


class ToolContext:
    def __init__(
        self,
        db: Session,
        client: ERPNextClient | None,
        connection: ERPConnection | None,
        connection_id: int | None,
        language: str = "en",
        chat_id: int | None = None,
    ):
        self.db = db
        self.client = client
        self.connection = connection
        self.connection_id = connection_id
        self.language = language
        self.chat_id = chat_id
        self.settings = get_merged_settings(db)


async def tool_metadata_search(ctx: ToolContext, query: str) -> str:
    return retrieve(ctx.db, query, ctx.connection_id)


async def tool_erp_query(
    ctx: ToolContext, doctype: str, fields: list[str] | None = None, filters: list | None = None, limit: int = 20
) -> str:
    if not ctx.client:
        return "No ERP connection active."
    rows = await ctx.client.get_list(doctype, fields=fields or ["name"], filters=filters, limit=limit)
    return json.dumps(rows, default=str)[:8000]


async def tool_erp_report(ctx: ToolContext, report_name: str, filters: dict | None = None) -> str:
    if not ctx.client:
        return "No ERP connection active."
    result = await ctx.client.run_report(report_name, filters)
    return json.dumps(result, default=str)[:8000]


def _strip_internal_action_flags(data: dict) -> dict:
    return {key: value for key, value in data.items() if key not in INACTIVE_EMPLOYEE_OVERRIDE_KEYS}


async def _employee_status_guard(
    client: ERPNextClient,
    *,
    doctype: str,
    data: dict,
    existing_doc: dict | None = None,
) -> dict | None:
    if doctype not in HRMS_EMPLOYEE_DOCTYPES and "employee" not in data and not (existing_doc or {}).get("employee"):
        return None

    employee = data.get("employee") or (existing_doc or {}).get("employee")
    if not employee:
        return None

    try:
        employee_doc = await client.get_doc("Employee", str(employee))
    except Exception as e:
        return {
            "error": "Could not verify employee status before HRMS action.",
            "detail": str(e),
            "employee": employee,
        }

    status = employee_doc.get("status")
    if status == "Active":
        return None

    if data.get("allow_inactive_employee") is True and data.get("inactive_employee_reason"):
        return {
            "warning": "Inactive employee override accepted.",
            "employee": employee,
            "employee_status": status or "Unknown",
            "reason": data.get("inactive_employee_reason"),
        }

    return {
        "error": "HRMS action blocked because the employee is not Active.",
        "employee": employee,
        "employee_status": status or "Unknown",
        "required_override": {
            "allow_inactive_employee": True,
            "inactive_employee_reason": "Explain why this action should include an inactive employee.",
        },
    }


def tool_build_chart(chart_type: str, title: str, labels: list, values: list) -> dict:
    return {
        "chart_type": chart_type,
        "title": title,
        "data": {
            "labels": labels,
            "datasets": [{"label": title, "data": values}],
        },
    }


async def tool_create_document(
    ctx: ToolContext, doctype: str, data: dict, summary: str
) -> dict[str, Any]:
    perms = ctx.settings.get("permissions", {})
    if perms.get("read_only", True) or not perms.get("write_mode_enabled", False):
        return {"error": "Write mode is disabled. Enable write mode in settings (Administrator only)."}
    if not ctx.connection or not ctx.connection.is_administrator:
        return {"error": "Write mode requires Administrator ERP user."}
    if ctx.client:
        employee_guard = await _employee_status_guard(ctx.client, doctype=doctype, data=data)
        if employee_guard and employee_guard.get("error"):
            return employee_guard

    action = PendingAction(
        connection_id=ctx.connection_id,
        chat_id=ctx.chat_id,
        action_type="create",
        doctype=doctype,
        payload_json=json.dumps(data),
        summary=summary,
        status="pending",
    )
    ctx.db.add(action)
    ctx.db.commit()
    ctx.db.refresh(action)
    return {"pending_action_id": action.id, "summary": summary, "requires_approval": True}


async def execute_pending_action(db: Session, action_id: int, approved: bool) -> dict:
    action = db.query(PendingAction).filter_by(id=action_id).first()
    if not action:
        return {"error": "Action not found"}
    if action.status != "pending":
        return {"error": f"Action already {action.status}"}

    from datetime import datetime

    if not approved:
        action.status = "rejected"
        action.resolved_at = datetime.utcnow()
        db.commit()
        return {"status": "rejected"}

    conn = db.query(ERPConnection).filter_by(id=action.connection_id).first()
    if not conn:
        return {"error": "Connection not found"}

    client = ERPNextClient.from_connection(conn.site_url, conn.api_key, conn.api_secret_encrypted)
    data = json.loads(action.payload_json)

    try:
        existing_doc = None
        if action.action_type == "update" and data.get("name"):
            try:
                existing_doc = await client.get_doc(action.doctype, data["name"])
            except Exception:
                existing_doc = None

        employee_guard = await _employee_status_guard(
            client,
            doctype=action.doctype,
            data=data,
            existing_doc=existing_doc,
        )
        if employee_guard and employee_guard.get("error"):
            return employee_guard

        clean_data = _strip_internal_action_flags(data)
        if action.action_type == "create":
            result = await client.create_doc(action.doctype, clean_data)
        elif action.action_type == "update":
            name = clean_data.pop("name", None)
            if not name:
                return {"error": "Update requires document name"}
            result = await client.update_doc(action.doctype, name, clean_data)
        else:
            result = await client.run_method(action.doctype, params=clean_data, post=True)

        action.status = "approved"
        action.resolved_at = datetime.utcnow()
        db.commit()
        response = {"status": "approved", "result": result}
        if employee_guard and employee_guard.get("warning"):
            response["warning"] = employee_guard
        return response
    except Exception as e:
        return {"error": str(e)}
