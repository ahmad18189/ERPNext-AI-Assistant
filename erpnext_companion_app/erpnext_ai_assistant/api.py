import frappe
import json


@frappe.whitelist()
def log_audit(event_type, prompt=None, response=None, erp_action=None, payload=None):
    """Log AI audit event to ERPNext if AI Audit Log DocType exists."""
    if not frappe.db.exists("DocType", "AI Audit Log"):
        return {"stored": False, "reason": "companion_app_not_installed"}
    doc = frappe.get_doc(
        {
            "doctype": "AI Audit Log",
            "event_type": event_type,
            "prompt": prompt,
            "response": response,
            "erp_action": erp_action,
            "payload": json.dumps(payload) if payload else None,
        }
    )
    doc.insert(ignore_permissions=True)
    frappe.db.commit()
    return {"stored": True, "name": doc.name}


@frappe.whitelist()
def store_conversation(title, messages_json):
    if not frappe.db.exists("DocType", "AI Conversation"):
        return {"stored": False}
    doc = frappe.get_doc(
        {
            "doctype": "AI Conversation",
            "title": title,
            "messages": messages_json,
        }
    )
    doc.insert(ignore_permissions=True)
    frappe.db.commit()
    return {"stored": True, "name": doc.name}
