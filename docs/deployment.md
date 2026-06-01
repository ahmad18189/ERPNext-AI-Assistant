# Deployment

## Desktop (Windows)

1. Build frontend: `npm run build` in `frontend/`
2. Package with Electron Builder: `npm run build:electron`
3. Distribute NSIS installer from `frontend/release/`

## Backend as Service

Run FastAPI with a process manager:

```powershell
uvicorn app.main:app --host 127.0.0.1 --port 8765
```

For production, use `gunicorn` with uvicorn workers on Linux or bundle with PyInstaller alongside Electron.

## PostgreSQL (optional)

Set in `backend/.env`:

```env
DATABASE_URL=postgresql://user:pass@localhost/erp_ai
```

Run Alembic migrations against the new database.

## Qdrant Production

Use Qdrant Cloud or a self-hosted cluster. Update `QDRANT_URL` and `QDRANT_API_KEY` if required.
