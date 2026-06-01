# Development Guide

## Monorepo Layout

- `backend/app` — FastAPI application
- `frontend/src` — React + Electron UI
- `erpnext_companion_app` — Frappe custom app
- `docs/` — Documentation

## Environment

Create `backend/.env`:

```env
SECRET_KEY=your-32-char-secret-key-here!!!
OLLAMA_BASE_URL=http://127.0.0.1:11434
QDRANT_URL=http://127.0.0.1:6333
OPENAI_API_KEY=
```

Create `frontend/.env`:

```env
VITE_API_URL=http://127.0.0.1:8765
```

## ERPNext Token Setup

1. ERPNext → User → API Access → Generate Keys
2. Use header: `Authorization: token api_key:api_secret`

## API Docs

With backend running: http://127.0.0.1:8765/docs

## Testing Flow

1. Start backend and frontend
2. Complete connection wizard
3. Sync metadata
4. Send a chat message
5. Verify chart rendering and chat persistence
