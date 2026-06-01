# Windows Installation

## Prerequisites

- Windows 10/11
- [Python 3.11+](https://www.python.org/downloads/)
- [Node.js 20+](https://nodejs.org/)
- [Ollama](https://ollama.com/) (optional, for local AI)
- [Qdrant](https://qdrant.tech/documentation/quick-start/) (optional, for vector RAG)

## Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --host 127.0.0.1 --port 8765
```

## Frontend

```powershell
cd frontend
npm install
npm run dev
```

## Qdrant (optional)

```powershell
docker run -p 6333:6333 qdrant/qdrant
```

Set `QDRANT_URL=http://127.0.0.1:6333` in `backend/.env`.

## Production Installer

```powershell
cd frontend
npm run build
npm run build:electron
```

Installer output: `frontend/release/`
