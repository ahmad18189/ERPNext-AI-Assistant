# ERPNext AI Assistant Companion App

Optional Frappe custom app to store AI conversations, actions, and audit logs inside ERPNext.

## Install on bench

```bash
cd frappe-bench
bench get-app /path/to/erpnext_companion_app
bench --site your-site install-app erpnext_ai_assistant
```

## DocTypes (create in ERPNext desk)

- **AI Conversation** — title (Data), messages (Long Text / JSON)
- **AI Action** — action_type, doctype, payload, status
- **AI Audit Log** — event_type, prompt, response, erp_action, payload

## API

- `POST /api/method/erpnext_ai_assistant.api.log_audit`
- `POST /api/method/erpnext_ai_assistant.api.store_conversation`

When the companion app is not installed, the desktop app stores logs locally only.
