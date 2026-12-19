# CHANGELOG.md

All notable changes to **NEXUS.OS** are documented in this file.  
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased]

### Added
- **Dockerless Cloud DB & Local Dev DX:**
  - `normalize_asyncpg_url()` in `nexus_api.core.database` and `alembic/env.py` to support Neon/Supabase `postgres://`/`postgresql://` URLs with `?sslmode=require&channel_binding=require` automatically over `asyncpg`
  - Unit tests in `apps/api/tests/test_database_url.py`
  - Cross-platform dev launchers (`scripts/dev.ps1` and `scripts/dev.sh`) and updated `README.md`
- **M9 & M10 (QA, E2E, Docker Worker & Plugin SDK Docs):**
  - Playwright E2E workspace suite (`tests/e2e/nexus.spec.ts`, `playwright.config.ts`)
  - ARQ `worker` service in `docker-compose.yml` and Alembic bundling in `infra/docker/api.Dockerfile`
  - Contributor Plugin & Extension SDK guide (`docs/plugins/README.md`) and updated `README.md`
- **M8 (Automation Studio):**
  - `NodeRegistry`, topological DAG cycle validator, safe `{{node.field}}` interpolation, declarative conditions, and `WorkflowEngine`
  - `/api/v1/automation/*` workflow CRUD, run trigger, step logs, and ARQ worker (`nexus_api.worker.main.WorkerSettings`)
  - `AutomationStudioPage` (`/automation`) with visual node canvas, node inspector, edge connector, and execution history
- **M7 (Data Vault & Document Intelligence):**
  - `ParserRegistry` (PDF, TXT, MD, DOCX), magic-byte validation, `LocalStorageBackend`, and semantic text chunker
  - `/api/v1/vault/*` upload, folder/query listing, preview, download, chunk search, and AI document Q&A with citations
  - `DataVaultPage` (`/vault`) with upload, folder filters, extracted preview, and Q&A drawer
- **M6 (Neural Memory & Semantic Search):**
  - `EmbeddingService` and `RetrievalService` (hybrid FTS + cosine similarity)
  - Auto-embedding on note save, `/api/v1/memory/search`, `/notes/{id}/related`, and `/graph`
  - Live RAG citations in NEXUS AI conversations
  - `NeuralMemoryPage` (`/memory`) with Markdown editor/preview, FTS/Semantic toggle, Related Memory sidebar, and SVG `KnowledgeGraphCanvas`
- **M5 (NEXUS AI Engine & Chat Workspace):**
  - Provider-independent `LLMProvider`/`EmbeddingProvider` adapters (`Mock`, `OpenAI`-compatible, `Ollama`, `Anthropic`, `Gemini`) and `ProviderRegistry`
  - `PromptManager`, `ContextManager`, and confirmation-gated `ToolRegistry`
  - `/api/v1/ai/*` conversations, SSE streaming, regenerate, and tool confirm/reject endpoints
  - `NexusAiPage` (`/ai`) with Markdown/code blocks, copy/regenerate, provider selector, RAG citations, and tool approval cards
- **M4 (Notes, Projects, Tasks & Live Ctrl+K):**
  - Projects & Tasks CRUD, filtering, completion rollups, and cross-user isolation (`/api/v1/projects`, `/api/v1/tasks`)
  - Neural Memory Notes & Tags CRUD + PostgreSQL FTS (`/api/v1/memory/notes`, `/api/v1/memory/tags`)
  - Global cross-module search endpoint (`/api/v1/search`)
  - `TasksPage` (`/tasks`) with Kanban Board, List View, and Calendar View
  - Live `Ctrl+K` Command Palette search and inline Quick Task / Quick Note modals
- **M3 (Command Center):**
  - `/api/v1/health/ready` dependency readiness probe for PostgreSQL and Redis
  - `/api/v1/dashboard` aggregation endpoint with user-scoped telemetry and isolation tests
  - `CommandCenterPage` Bento dashboard with live stats, pending tasks, AI/Vault/activity feeds, quick actions, and system status bar
- **M2 (Auth, Database & Security Core):**
  - 16 SQLAlchemy 2.0 async ORM models (`users`, `user_sessions`, `user_settings`, `activity_logs`, `conversations`, `messages`, `tags`, `notes`, `note_tags`, `projects`, `tasks`, `documents`, `document_chunks`, `workflows`, `workflow_runs`, `workflow_logs`) and Alembic `0001_initial_schema` with pgvector HNSW + GIN indexes
  - Argon2id hashing, JWT access tokens, rotating hashed refresh sessions, Fernet API key encryption, sliding-window rate limiter, and audit logging
  - `/api/v1/auth/*` and `/api/v1/users/me/*` backend endpoints with cross-user ownership tests
  - Frontend `apiRequest` auto-refresh client, `useAuthStore`, `/login`, `/register`, `ProtectedRoute`, and `/settings` module
- **M1 (Frontend Design System & Shell):**
  - Cyberpunk design system tokens, fonts, and `.nexus-glass` / `.nexus-grid-bg` styles
  - Reusable UI primitives (`GlassCard`, `NeonButton`, `StatusBadge`, `Input`, `Textarea`, `Select`, `Modal`, `Tabs`) and feedback components (`LoadingSkeleton`, `EmptyState`, `ErrorPanel`)
  - Declarative `ModuleRegistry`, `CommandRegistry`, and Zustand `useUiStore`
  - Responsive `AppShell` (`Sidebar`, `TopBar`, `CommandPalette` with `Ctrl+K`, `ModuleShellView`) and Vitest component suite (12 tests)
- **M0 (Foundation):**
  - Project governance and contributor manual (`Plan/AGENTS.md`, `CONTRIBUTING.md`, `Plan/LICENSE`, `README.md`, `.github/` templates, `CODEOWNERS`, CI workflow)
  - Full product & open-source specification (`Plan/PROJECT_SPEC.md`, `Plan/ARCHITECTURE.md`, `Plan/TASKS.md`, `Plan/DECISIONS.md`)
  - FastAPI backend foundation (`apps/api`) with `uv`, Pydantic Settings, structured logging, `NexusError` exception handlers, `/api/v1/health`, `ruff`, `mypy`, and `pytest`
  - React + TypeScript + Vite + Tailwind CSS + Vitest frontend foundation (`apps/web`)
  - Dockerfiles, Nginx reverse proxy config, pgvector init SQL, and `docker-compose.yml`
