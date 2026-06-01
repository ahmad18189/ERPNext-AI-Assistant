# Architecture

## Overview

```mermaid
flowchart TB
  subgraph desktop [Electron Desktop]
    UI[React UI en/ar]
    Zustand[Zustand State]
    RQ[React Query]
  end
  subgraph backend [FastAPI Backend]
    API[REST API]
    Tools[Tool Layer]
    RAG[RAG Qdrant]
    Providers[AI Providers]
    ERP[ERPNext Client]
  end
  subgraph storage [Local Storage]
    SQLite[(SQLite)]
    Qdrant[(Qdrant)]
  end
  subgraph remote [Remote]
    ERPNext[ERPNext Site]
    Ollama[Ollama]
    CloudAI[OpenAI OpenRouter]
  end
  UI --> RQ --> API
  API --> Tools
  Tools --> ERP
  Tools --> RAG
  Tools --> Providers
  API --> SQLite
  RAG --> Qdrant
  ERP --> ERPNext
  Providers --> Ollama
  Providers --> CloudAI
```

## Layers

| Layer | Responsibility |
|-------|----------------|
| Frontend | Chat UI, connections, settings, i18n, charts |
| API | REST endpoints, session, permissions |
| ERP Client | Token auth, CRUD, reports, metadata |
| AI Providers | Ollama, OpenAI-compatible, Anthropic stub |
| RAG | Embeddings, Qdrant, metadata retrieval |
| Tools | Query, report, chart, create (guarded) |
| SQLite | Chats, settings, metadata cache, audit |

## Security

- Default read-only mode
- Write requires Administrator + settings toggle + user approval
- API secrets encrypted at rest (Fernet)
