# ERPNext AI Assistant

ERPNext AI Assistant is a local desktop AI assistant for ERPNext, Frappe, HRMS, and CRM. It connects to one or more ERPNext sites, syncs metadata, understands DocTypes/reports/workspaces, and answers business questions using real ERP data instead of invented examples.

The project is built as a Windows-friendly Electron desktop app with a FastAPI backend.

## What This Project Does

- Connects to ERPNext/Frappe sites using API Key + API Secret token authentication.
- Saves multiple ERP connections locally.
- Syncs ERP metadata such as DocTypes, Reports, Dashboards, Workspaces, and Print Formats.
- Lets users chat with ERP data in English or Arabic.
- Supports Arabic UI direction and Arabic business questions.
- Uses local or cloud AI providers:
  - Ollama
  - OpenAI-compatible APIs
  - OpenRouter
  - Anthropic placeholder for future support
- Uses a RAG knowledge layer for:
  - Synced ERP metadata
  - ERPNext documentation
  - Frappe HR / HRMS documentation
  - Frappe CRM documentation
  - Custom app and custom DocType scenarios
- Fetches real ERPNext data for operational questions such as:
  - Latest projects
  - Latest purchase invoices
  - Supplier invoice analytics
  - Highest salary from HRMS payroll data
  - Income vs expense charts
- Generates simple charts and business summaries in chat.
- Stores conversations, messages, generated charts, generated queries, settings, and audit logs in SQLite.
- Provides a safety layer for write actions:
  - Default read-only mode
  - Administrator verification for write mode
  - Explicit confirmation before create/update/workflow actions
- Includes an optional ERPNext companion app skeleton for storing AI conversations/actions/audit logs inside ERPNext.

## Screens and Features

- ChatGPT-style desktop layout
  - Left sidebar: New Chat, history, ERP Connections, Settings
  - Main panel: chat messages, charts, tables, generated answers
  - Right context panel: active ERP site, DocType/report/provider context
- ERP connection wizard
- Sync status dialog
- AI provider settings
- Temperature/max-token settings
- Profile menu with ERP user/site information
- English/Arabic support
- Business-friendly output formatting for non-technical users
- Collapsible technical details for queries and diagnostics

## Architecture

```text
Electron Desktop App
  -> React + TypeScript UI
  -> FastAPI backend
  -> SQLite local database
  -> ERPNext/Frappe REST API
  -> AI provider layer
  -> RAG/knowledge layer
```

### Frontend

- Electron
- React
- TypeScript
- TailwindCSS
- Zustand
- React Query
- i18next
- Recharts / Plotly
- Electron Builder

### Backend

- Python
- FastAPI
- SQLAlchemy
- Pydantic
- Alembic
- SQLite by default
- PostgreSQL optional
- httpx
- cryptography

### AI and RAG

- Ollama
- OpenAI-compatible APIs
- OpenRouter
- Qdrant
- Sentence Transformers
- LangChain packages

## Repository Layout

```text
.
├── backend/
│   ├── app/
│   │   ├── api/routes/          # FastAPI route modules
│   │   ├── models/              # SQLAlchemy models
│   │   ├── schemas/             # Pydantic schemas
│   │   ├── services/            # ERPNext, AI, RAG, audit, chat services
│   │   └── utils/
│   ├── alembic/                 # Database migration setup
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── electron/                # Electron main/preload scripts
│   ├── src/
│   │   ├── api/
│   │   ├── components/
│   │   ├── i18n/
│   │   └── store/
│   ├── package.json
│   └── .env.example
├── docs/
│   ├── knowledge/               # RAG docs for ERPNext, HRMS, CRM, custom apps
│   ├── architecture.md
│   ├── development.md
│   ├── deployment.md
│   ├── installation.md
│   └── erpnext-permissions.md
├── erpnext_companion_app/        # Optional Frappe custom app skeleton
└── scripts/
```

## Requirements

### Required

- Windows 10/11
- Python 3.11 or newer
- Node.js 20 or newer
- npm
- ERPNext/Frappe site with API access

### Recommended

- Ollama installed locally for offline/local AI
- At least one local Ollama model, for example:

```powershell
ollama pull llama3.1:8b
```

### Optional

- Qdrant for vector search
- PostgreSQL for production-style deployment

## ERPNext API Requirements

Create or use an ERPNext user with the needed read permissions.

Minimum common permissions:

- DocType metadata read permissions
- Report read permissions
- Customer/Supplier/Item read permissions as needed
- Sales Invoice / Purchase Invoice read permissions
- Project read permissions
- HRMS permissions for Employee, Salary Slip, Payroll Entry if using HR/payroll questions
- CRM permissions for Lead, Opportunity, Customer, Contact, CRM Deal if using CRM questions

For write actions, use a restricted admin-approved flow. The assistant is read-only by default.

## Environment Setup

### Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

Edit `backend/.env` as needed.

Important backend variables:

```env
DATABASE_URL=sqlite:///./data/erp_ai.db
SECRET_KEY=change-me-in-production-use-32-byte-key!!
OLLAMA_BASE_URL=http://127.0.0.1:11434
QDRANT_URL=http://127.0.0.1:6333
QDRANT_COLLECTION=erp_knowledge
```

Run the backend:

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --host 127.0.0.1 --port 8765
```

For development with reload:

```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8765 --reload
```

### Frontend

```powershell
cd frontend
npm install
copy .env.example .env
```

Important frontend variable:

```env
VITE_API_BASE_URL=http://127.0.0.1:8765
```

Run the Electron app in development:

```powershell
cd frontend
npm run dev
```

## Development Workflow

Start the backend in one terminal:

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --host 127.0.0.1 --port 8765 --reload
```

Start the desktop app in another terminal:

```powershell
cd frontend
npm run dev
```

Open the app, create an ERP connection, test it, sync metadata, choose an AI provider, then start a chat.

## Build the Electron App

The Electron app is built from `frontend/` using Electron Builder.

### 1. Build React/Vite Assets

```powershell
cd frontend
npm run build
```

This runs TypeScript checks and creates the Vite production build in `frontend/dist/`.

### 2. Build Windows Installer

```powershell
cd frontend
npm run build:electron
```

This runs:

```powershell
npm run build
electron-builder
```

The Windows installer/output is generated in:

```text
frontend/release/
```

The current Electron Builder config targets NSIS for Windows:

```json
"win": {
  "target": ["nsis"],
  "icon": "public/icon.ico"
}
```

### 3. Backend Requirement for Packaged App

The current desktop app expects the FastAPI backend to be running at:

```text
http://127.0.0.1:8765
```

Before opening the packaged Electron app, start the backend:

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --host 127.0.0.1 --port 8765
```

Future packaging work can bundle or auto-start the backend, but the current MVP keeps backend and desktop shell separate.

## Knowledge Base and Documentation Index

Static knowledge files live in:

```text
docs/knowledge/
```

Included knowledge documents:

- ERPNext modules and DocTypes
- HRMS/payroll/attendance/leave scenarios
- CRM and sales pipeline scenarios
- Original DocType catalog for Frappe, ERPNext, HRMS, CRM
- Custom app/custom DocType scenarios

Index static docs into the local RAG knowledge base:

```powershell
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8765/api/knowledge/index-static"
```

List indexed documents:

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8765/api/knowledge/documents"
```

## Useful API Endpoints

```text
GET  /api/settings
PUT  /api/settings
GET  /api/providers
POST /api/providers/test
GET  /api/connections
POST /api/connections
POST /api/connections/{id}/test
POST /api/connections/{id}/sync
GET  /api/chats
POST /api/chats
GET  /api/chats/{id}
POST /api/chats/{id}/run
POST /api/knowledge/index-static
GET  /api/knowledge/documents
GET  /api/audit
```

## GitHub Setup

Initialize and push to GitHub:

```powershell
git init
git remote add origin https://github.com/ahmad18189/ERPNext-AI-Assistant.git
git branch -M main
git add .
git commit -m "Initial ERPNext AI Assistant MVP"
git push -u origin main
```

If the remote already exists:

```powershell
git remote set-url origin https://github.com/ahmad18189/ERPNext-AI-Assistant.git
git branch -M main
git push -u origin main
```

## Security Notes

- Do not commit `.env` files.
- Do not commit ERPNext API secrets.
- Do not commit local SQLite databases.
- Do not commit generated Electron installers.
- Do not commit local model/vector database storage.
- Use a strong `SECRET_KEY` in production.
- Use least-privilege ERPNext API users.
- Keep write mode disabled unless explicitly needed.

## Ignored Local Files

The repository intentionally ignores:

- Python virtual environments
- Node dependencies
- Build outputs
- Electron release outputs
- SQLite databases and local data
- Environment files
- Logs
- Qdrant local storage
- Temporary/cache files
- Planning/scratch files such as `*plan*.md`

## Documentation

More details:

- `docs/architecture.md`
- `docs/development.md`
- `docs/installation.md`
- `docs/deployment.md`
- `docs/erpnext-permissions.md`
- `docs/knowledge/README.md`

## Status

This is an MVP. It is intended for local testing and controlled ERPNext environments before production hardening.

---

## Author

Built by **Ahmed Abdelrahman** (أحمد عبد الرحمن), CTO and business, technology & AI consultant. I help companies turn business problems into working systems: AI agents and assistants, operations platforms, integrations, automation and fractional CTO leadership.

Need help with this project or something similar? [Website](https://ahmad18189.github.io/) · [LinkedIn](https://www.linkedin.com/in/ahmad18189/) · [GitHub](https://github.com/ahmad18189) · [ahmad18189@gmail.com](mailto:ahmad18189@gmail.com)
