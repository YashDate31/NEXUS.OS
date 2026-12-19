# NEXUS.OS

> **Think. Connect. Automate. Evolve.**  
> An open-source, self-hostable AI-powered Personal Productivity Operating System.

![License: MIT](https://img.shields.io/badge/License-MIT-A855F7.svg)
![Python](https://img.shields.io/badge/Python-3.12+-7C3AED.svg)
![React](https://img.shields.io/badge/React-TypeScript-C084FC.svg)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16%20%2B%20pgvector-38BDF8.svg)

---

## Overview

**NEXUS.OS** unifies AI assistance, personal knowledge management, document intelligence, task/project execution, and visual workflow automation inside a cohesive cyberpunk workspace.

### Core Modules
- **Command Center** — Personalized productivity telemetry, pending tasks, AI activity, recent documents, quick actions, and live system status.
- **NEXUS AI** — Provider-independent AI chat with SSE streaming, Markdown/code rendering, RAG context citations, and confirmation-gated tool execution.
- **Neural Memory** — Markdown knowledge base with tags, PostgreSQL full-text search, `pgvector` semantic search, related notes, and an interactive Knowledge Graph.
- **Task & Project Manager** — Projects, priorities, deadlines, Kanban board, List view, Calendar view, and completion progress tracking.
- **Data Vault** — Secure upload and async ingestion (`PDF`, `TXT`, `MD`, `DOCX`), chunking, embeddings, preview, search, and source-cited AI Q&A.
- **Automation Studio** — Visual node-based workflow editor with manual/scheduled triggers, AI processing, safe conditional branching, task/note actions, and execution logs.
- **Global Command Palette (`Ctrl + K`)** — Instant navigation, cross-module search, quick task creation, and quick note creation.
- **Settings** — Profile, encrypted AI key configuration, theme preferences, privacy toggles, and active session revocation.

---

## Technology Stack

- **Frontend (`apps/web`):** React, TypeScript, Vite, Tailwind CSS, shadcn/ui, React Router, TanStack Query, Zustand, Vitest, Playwright
- **Backend (`apps/api`):** Python 3.12+, FastAPI, Pydantic v2, SQLAlchemy 2.0 (async), Alembic, `uv`, Pytest
- **Data & Background Jobs:** PostgreSQL 16 + `pgvector`, Redis + ARQ Worker
- **Infrastructure:** Docker, Docker Compose, GitHub Actions CI

---

## Quick Start (Local Development)

### 1. Prerequisites
- Python `3.12+` and [`uv`](https://docs.astral.sh/uv/)
- Node.js `20+` and `npm`
- Docker & Docker Compose (for PostgreSQL + `pgvector` and Redis)

### 2. Configure Environment
```bash
cp .env.example .env
```

### 3. Start Infrastructure (Choose One)

#### Option A: Full Stack with Docker Compose
```bash
docker compose up --build
```
This boots:
- **PostgreSQL 16 + `pgvector`** (`postgres:5432`)
- **Redis 7** (`redis:6379`)
- **FastAPI Backend** (`api:8000`)
- **ARQ Background Worker** (`nexus-worker`)
- **Nginx + React SPA** (`web:3000`)

#### Option B: Without Docker (WSL2 Ubuntu on Windows)
```powershell
wsl --install -d Ubuntu
```
Inside Ubuntu:
```bash
sudo apt update && sudo apt install -y postgresql postgresql-16-pgvector redis-server
sudo service postgresql start && sudo service redis-server start
sudo -u postgres psql -c "CREATE USER nexus WITH PASSWORD 'nexus_dev_password';"
sudo -u postgres psql -c "CREATE DATABASE nexus_os OWNER nexus;"
sudo -u postgres psql -d nexus_os -c "CREATE EXTENSION IF NOT EXISTS vector;"
```

#### Option C: Zero Local Services (Free Cloud Neon + Upstash)
Create a free `pgvector`-enabled Postgres database on **Neon** (or **Supabase**) and a free Redis instance on **Upstash**, then set `DATABASE_URL` and `REDIS_URL` in `.env` (standard `postgresql://...sslmode=require` and `rediss://` URLs are supported automatically).

### 4. One-Command Local Dev Launchers (No Docker Required)
After installing dependencies (`cd apps/api && uv sync` and `cd apps/web && npm install`) and configuring `.env`:
```powershell
# Windows PowerShell
.\scripts\dev.ps1
```
```bash
# macOS / Linux / WSL2
./scripts/dev.sh
```

### 5. Manual Backend Setup (`apps/api`)
```bash
cd apps/api
uv sync
uv run alembic upgrade head
uv run uvicorn nexus_api.main:app --reload --port 8000
# Optional scheduled automation worker:
uv run arq nexus_api.worker.main.WorkerSettings
```

### 6. Manual Frontend Setup (`apps/web`)
```bash
cd apps/web
npm install
npm run dev
```

### 7. End-to-End Tests (`tests/e2e`)
```bash
cd tests/e2e
npm install
npx playwright test
```

---

## Repository Structure

```text
nexus-os/
├── apps/
│   ├── api/        # FastAPI backend, Alembic migrations, ARQ worker, Pytest
│   └── web/        # React + TypeScript + Vite frontend, Vitest
├── scripts/        # Cross-platform local development launchers (dev.ps1, dev.sh)
├── infra/          # Dockerfiles & PostgreSQL pgvector init scripts
├── docs/plugins/   # Open-source Plugin & Extension SDK guides
├── tests/e2e/      # Playwright end-to-end tests
└── Plan/           # AGENTS.md, ARCHITECTURE.md, PROJECT_SPEC.md, TASKS.md, PROGRESS.md, DECISIONS.md
```

---

## Contributing

NEXUS.OS is designed as a living open-source operating system with clean registry-based extension points so multiple contributors can ship features daily without stepping on each other.

Read [CONTRIBUTING.md](CONTRIBUTING.md), [Plan/AGENTS.md](Plan/AGENTS.md), and the [Plugin & Extension SDK Guide](docs/plugins/README.md) before opening a pull request.
