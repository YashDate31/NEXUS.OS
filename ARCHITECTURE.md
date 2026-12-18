# ARCHITECTURE.md — NEXUS.OS Technical Architecture

This document defines the system architecture, repository structure, backend/frontend boundaries, database schema, AI & Automation engines, and open-source extensibility contracts for **NEXUS.OS**.

---

## 1. High-Level System Topology

```text
+-------------------------------------------------------------------+
|                        Browser (React + Vite)                     |
|  AppShell | Command Center | NEXUS AI | Memory | Tasks | Vault    |
|  Automation Studio | Global Command Palette (Ctrl+K) | Settings   |
+---------------------------------+---------------------------------+
                                  | HTTPS / REST (/api/v1) + SSE
                                  v
+-------------------------------------------------------------------+
|                     FastAPI Backend (apps/api)                    |
|  Auth & Sessions | Rate Limiter | Routers | Services | Repos      |
|  AI Engine (Providers, RAG, Tools) | Automation DAG Validator     |
+----------------+--------------------------------+-----------------+
                 |                                |
                 | SQLAlchemy Async               | Redis (ARQ Queue,
                 |                                | Rate Limit, PubSub)
                 v                                v
+--------------------------------+  +-------------------------------+
|   PostgreSQL 16 + pgvector     |  |  Background Worker (ARQ)      |
|   Relational + FTS + HNSW      |  |  - Vault Parse & Chunk        |
|   14 Core Multi-Tenant Tables  |  |  - Async Embeddings           |
+--------------------------------+  |  - Scheduled & Async Workflows|
                                    +-------------------------------+
```

---

## 2. Monorepo Directory Structure

```text
nexus-os/
├── .github/
│   ├── workflows/ci.yml              # Lint, typecheck, unit/integration, build gates
│   ├── ISSUE_TEMPLATE/               # Bug, Feature, Module/Plugin proposal
│   ├── PULL_REQUEST_TEMPLATE.md
│   └── CODEOWNERS
├── apps/
│   ├── web/                          # React + TypeScript + Vite + Tailwind + shadcn/ui
│   │   ├── src/
│   │   │   ├── app/                  # Router, providers (QueryClient, Theme, Auth)
│   │   │   ├── core/
│   │   │   │   ├── api/              # Typed HTTP + SSE client, token refresh interceptor
│   │   │   │   ├── registry/         # Open-source Module, Widget, Command registries
│   │   │   │   ├── stores/           # Zustand stores (auth, ui, commandPalette)
│   │   │   │   └── types/            # Shared API & domain TypeScript types
│   │   │   ├── components/
│   │   │   │   ├── ui/               # shadcn/ui + cyberpunk glass primitives
│   │   │   │   ├── layout/           # AppShell, Sidebar, TopBar, CommandPalette
│   │   │   │   └── feedback/         # LoadingSkeleton, EmptyState, ErrorPanel
│   │   │   └── modules/              # Feature modules (command-center, ai, memory, tasks, vault, automation, settings, auth)
│   │   ├── tests/
│   │   ├── package.json
│   │   └── vite.config.ts
│   └── api/                          # Python 3.12 + FastAPI + SQLAlchemy + Alembic + ARQ
│       ├── src/nexus_api/
│       │   ├── core/                 # config, database, security, encryption, rate_limit, audit, exceptions
│       │   ├── ai/                   # provider interface, implementations, context, prompt, retrieval, tools
│       │   ├── worker/               # ARQ worker entrypoint, cron scheduler, background jobs
│       │   └── modules/              # Domain slices: auth, users, dashboard, ai_chat, memory, tasks, vault, automation, search
│       │       └── <module>/
│       │           ├── router.py
│       │           ├── service.py
│       │           ├── repository.py
│       │           ├── schemas.py
│       │           └── models.py
│       ├── alembic/                  # Database migrations
│       ├── tests/                    # Pytest unit + integration suites
│       ├── pyproject.toml
│       └── uv.lock
├── tests/e2e/                        # Playwright end-to-end tests
├── infra/
│   ├── docker/                       # api.Dockerfile, worker.Dockerfile, web.Dockerfile
│   └── postgres/                     # init-pgvector.sql
├── docker-compose.yml                # Full stack: postgres, redis, api, worker, web
├── .env.example
├── CONTRIBUTING.md
├── AGENTS.md
├── PROJECT_SPEC.md
├── ARCHITECTURE.md
├── TASKS.md
├── PROGRESS.md
├── DECISIONS.md
├── BUGS.md
└── CHANGELOG.md
```

---

## 3. Backend Modular & Plugin Architecture

### 3.1 Strict Layering & Multi-User Isolation
Every domain module follows `Router -> Service -> Repository -> Model`:
- **Authentication Dependency:** `get_current_user` validates JWT access token, verifies session validity where required, and injects `User`.
- **Repository Enforcement:** All repository queries accept `user_id: UUID` and include `.where(Model.user_id == user_id)` (or join through an owned parent like `Conversation` / `Project` / `Workflow`). Cross-user IDs always return `404 Not Found` (preventing ID enumeration).

### 3.2 API Versioning & Standard Envelopes
- Prefix: `/api/v1`
- Health endpoints: `/api/v1/health` (liveness) and `/api/v1/health/ready` (DB + Redis checks).
- Error format:
  ```json
  {
    "error": {
      "code": "VALIDATION_ERROR",
      "message": "Human-readable message",
      "details": {},
      "request_id": "uuid"
    }
  }
  ```

### 3.3 AI Engine Architecture (`apps/api/src/nexus_api/ai/`)
Designed to remain 100% provider-independent and contributor-extensible:
- `providers/base.py`: `LLMProvider` and `EmbeddingProvider` abstract interfaces (`generate`, `stream`, `embed`, `list_models`).
- `providers/registry.py`: Maps provider IDs (`openai`, `anthropic`, `gemini`, `ollama`, `openai_compatible`, `mock`) to adapters.
- `prompt_manager.py`: Versioned system prompt templates with injection-safe delimiters around retrieved context and tool outputs.
- `context_manager.py`: Token-budgeted assembly of system prompt + conversation window + RAG snippets + active tool schemas.
- `embedding_service.py`: Generates vectors with model/dimension tracking (`embedding_model`, `embedding_dim`) so mismatched dimensions are never compared.
- `retrieval_service.py`: Hybrid search across `notes` and `document_chunks` filtered strictly by `user_id`, returning citations (`source_type`, `source_id`, `title`, `excerpt`, `score`).
- `tools/registry.py`: Typed tool registry using Pydantic schemas. Each tool declares `name`, `description`, `risk_level` (`read` | `write` | `destructive`), and `requires_confirmation`.
  - When the model requests a `write` or `destructive` tool, the service persists a pending tool-call record and emits an SSE `tool_confirmation_required` event. Execution proceeds only after `POST /api/v1/ai/conversations/{id}/tool-calls/{call_id}/confirm` (or `/reject`).

### 3.4 Data Vault Ingestion Pipeline
1. Upload (`POST /api/v1/vault/documents`): Validate extension (`pdf`, `txt`, `md`, `docx`), MIME type, magic bytes, and size limit (`MAX_UPLOAD_MB`). Store raw file via pluggable `StorageBackend` (`LocalStorageBackend` default, S3-compatible extensible).
2. Create `documents` row (`status = "pending"`), enqueue ARQ job `process_document(document_id)`.
3. Worker runs `ParserRegistry.parse(file)` -> extracts clean text + metadata (page count, word count, headings).
4. Semantic chunker splits text with overlap -> persists `document_chunks` -> generates embeddings via `EmbeddingService` -> updates `documents.status = "indexed"` (or `"failed"` with `error_message`).

### 3.5 Automation Studio DAG Engine
- Workflows store `nodes` and `edges` (JSONB) validated server-side as a Directed Acyclic Graph (cycle detection before saving/running).
- `NodeRegistry` exposes node metadata + JSON schemas via `GET /api/v1/automation/node-types` so the frontend canvas dynamically renders node forms without hardcoding every node in UI code.
- Execution (`WorkflowEngine`):
  1. Creates `workflow_runs` (`status = "running"`).
  2. Executes nodes in topological order, resolving `{{node_id.field}}` template expressions from prior node outputs.
  3. Conditional nodes evaluate safe declarative expressions (no `eval()` / arbitrary Python execution!) to route active branches.
  4. Persists `workflow_logs` per node (`started_at`, `finished_at`, `status`, `input_snapshot`, `output_snapshot`, `error`).
  5. Supports manual trigger (`POST /api/v1/automation/workflows/{id}/run`) and scheduled triggers (ARQ cron poller checking `is_active` + `schedule_cron`).

---

## 4. Database Schema (PostgreSQL 16 + pgvector)

All tables use `UUID` primary keys, `created_at` (`TIMESTAMPTZ`), and `updated_at` (`TIMESTAMPTZ`).

| # | Table | Key Columns & Relationships | Indexes |
|---|---|---|---|
| 1 | `users` | `id`, `email` (unique), `username` (unique), `password_hash`, `display_name`, `is_active`, `role` | `email`, `username` |
| 2 | `user_sessions` | `id`, `user_id` FK -> `users`, `refresh_token_hash`, `user_agent`, `ip_address`, `expires_at`, `revoked_at` | `(user_id, revoked_at)` |
| 3 | `user_settings` | `id`, `user_id` FK -> `users` (unique), `default_provider`, `default_model`, `encrypted_api_keys` (JSONB), `theme_prefs` (JSONB), `privacy_prefs` (JSONB) | `user_id` |
| 4 | `conversations` | `id`, `user_id` FK -> `users`, `title`, `provider`, `model`, `system_prompt`, `is_pinned`, `is_archived` | `(user_id, updated_at)` |
| 5 | `messages` | `id`, `conversation_id` FK -> `conversations`, `user_id` FK -> `users`, `role`, `content`, `tool_calls` (JSONB), `citations` (JSONB), `token_usage` (JSONB) | `(conversation_id, created_at)` |
| 6 | `tags` | `id`, `user_id` FK -> `users`, `name`, `color`, unique `(user_id, name)` | `(user_id, name)` |
| 7 | `notes` | `id`, `user_id` FK -> `users`, `title`, `content`, `category`, `is_pinned`, `search_vector` (`TSVECTOR`), `embedding` (`vector(1536)`), `embedding_model` | GIN(`search_vector`), HNSW(`embedding`), `(user_id, updated_at)` |
| 8 | `note_tags` | `note_id` FK -> `notes`, `tag_id` FK -> `tags` (composite PK) | `tag_id` |
| 9 | `projects` | `id`, `user_id` FK -> `users`, `name`, `description`, `color`, `status` | `(user_id, status)` |
| 10 | `tasks` | `id`, `user_id` FK -> `users`, `project_id` FK -> `projects` (nullable), `title`, `description`, `status`, `priority`, `due_date`, `position`, `completed_at` | `(user_id, status)`, `(user_id, due_date)`, `project_id` |
| 11 | `documents` | `id`, `user_id` FK -> `users`, `filename`, `original_filename`, `mime_type`, `size_bytes`, `storage_key`, `folder`, `status`, `extracted_metadata` (JSONB), `error_message` | `(user_id, created_at)`, `(user_id, status)` |
| 12 | `document_chunks` | `id`, `document_id` FK -> `documents`, `user_id` FK -> `users`, `chunk_index`, `content`, `token_count`, `metadata` (JSONB), `search_vector` (`TSVECTOR`), `embedding` (`vector(1536)`), `embedding_model` | `(document_id, chunk_index)`, GIN(`search_vector`), HNSW(`embedding`) |
| 13 | `workflows` | `id`, `user_id` FK -> `users`, `name`, `description`, `trigger_type`, `schedule_cron`, `is_active`, `nodes` (JSONB), `edges` (JSONB) | `(user_id, is_active)` |
| 14 | `workflow_runs` | `id`, `workflow_id` FK -> `workflows`, `user_id` FK -> `users`, `status`, `trigger_source`, `started_at`, `finished_at`, `error_message`, `context` (JSONB) | `(workflow_id, created_at)`, `(user_id, status)` |
| 15 | `workflow_logs` | `id`, `run_id` FK -> `workflow_runs`, `user_id` FK -> `users`, `node_id`, `node_type`, `status`, `input_data` (JSONB), `output_data` (JSONB), `error_message`, `duration_ms` | `(run_id, created_at)` |
| 16 | `activity_logs` | `id`, `user_id` FK -> `users`, `action`, `resource_type`, `resource_id`, `summary`, `metadata` (JSONB), `ip_address` | `(user_id, created_at)` |

*(Note: `user_sessions` and `note_tags` supplement the 14 core logical tables to provide real revocable session management and normalized many-to-many tags.)*

---

## 5. Frontend Architecture & Open-Source Registry

To prevent daily merge conflicts when contributors add modules, widgets, or command actions:
- **Module Manifest (`ModuleDefinition`):** Each module exports a descriptor `{ id, label, path, icon, sidebarGroup, component, commands }`.
- **Command Palette Registry:** Aggregates navigation commands, static quick-create actions, and live backend global search (`/api/v1/search?q=...`).
- **Design System Components:** Built in `apps/web/src/components/ui/` with strict CSS variables defined in `index.css` so theme tweaks propagate globally.

---

## 6. Security & Deployment Architecture

- **Environment Variables:** Managed via `.env` (gitignored) and documented in `.env.example`.
- **Secrets at Rest:** User AI provider API keys are encrypted with `NEXUS_ENCRYPTION_KEY` (Fernet symmetric encryption) before DB storage.
- **File Uploads:** Stored outside `/static` under `STORAGE_LOCAL_PATH` (or Docker volume `vault_data`) with randomized UUID keys and served only through authenticated endpoints after `user_id` verification.
- **Reverse Proxy / CORS:** Strict `CORS_ORIGINS` allowlist in FastAPI; Nginx serves the built SPA in production Docker Compose and proxies `/api/` to `api:8000`.
