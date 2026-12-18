# TASKS.md — NEXUS.OS Master Milestone & Task Board

Statuses: `TODO` | `IN_PROGRESS` | `BLOCKED` | `TESTING` | `DONE`

---

## Milestone 0 (M0): Repository & Project Foundation

| ID | Task Description | Module | Priority | Status | Dependencies | Completion Criteria |
|---|---|---|---|---|---|---|
| M0-01 | Initialize `.gitignore`, `.env.example`, `LICENSE`, `README.md`, `CONTRIBUTING.md`, GitHub PR/Issue templates | Foundation | P0 | DONE | None | Repo hygiene files exist; `.env` is ignored; contributor guide explains local setup & registry patterns |
| M0-02 | Scaffold `apps/api` Python 3.12 project with `uv`, `pyproject.toml`, `uv.lock`, `ruff`, `mypy`, `pytest` | Backend | P0 | DONE | M0-01 | `uv sync` succeeds; FastAPI `/api/v1/health` responds `200 OK`; `ruff` and `pytest` pass |
| M0-03 | Scaffold `apps/web` React + TypeScript + Vite + Tailwind + shadcn/ui + Vitest | Frontend | P0 | DONE | M0-01 | `npm install`, `npm run build`, `npm run lint`, and `vitest` pass cleanly |
| M0-04 | Configure `infra/` Dockerfiles, `docker-compose.yml` (Postgres+pgvector, Redis, API, Worker, Web) | Infra | P0 | DONE | M0-02, M0-03 | `docker compose config` validates; stack boots when Docker daemon is running |
| M0-05 | Configure GitHub Actions CI (`.github/workflows/ci.yml`) for lint, typecheck, tests, build | CI/CD | P1 | DONE | M0-02, M0-03 | CI workflow covers `apps/api` and `apps/web` on PRs and pushes to `main` |

---

## Milestone 1 (M1): Frontend Design System & Application Shell

| ID | Task Description | Module | Priority | Status | Dependencies | Completion Criteria |
|---|---|---|---|---|---|---|
| M1-01 | Implement cyberpunk design tokens (`#08080D`, `#10101A`, `#151521`, `#A855F7`, etc.) and typography | Design System | P0 | DONE | M0-03 | CSS variables, glass panels, scrollbar, and Tailwind theme tokens verified visually and in tests |
| M1-02 | Build reusable UI primitives (`GlassCard`, `NeonButton`, `StatusBadge`, `LoadingSkeleton`, `EmptyState`, `ErrorPanel`, `Modal`, `Tabs`) | Design System | P0 | DONE | M1-01 | All primitives pass component tests and accessibility contrast checks |
| M1-03 | Build `AppShell` (collapsible sidebar dock, top telemetry bar, mobile drawer, React Router outlet) | Shell | P0 | DONE | M1-02 | Responsive across desktop/tablet/mobile with zero dead navigation items |
| M1-04 | Build Declarative Module & Command Registry (`core/registry/`) and Global Command Palette (`Ctrl+K`) shell | Shell / Cmd+K | P0 | DONE | M1-03 | `Ctrl+K` opens palette anywhere, supports keyboard navigation and route switching |

---

## Milestone 2 (M2): Authentication, Database & Security Core

| ID | Task Description | Module | Priority | Status | Dependencies | Completion Criteria |
|---|---|---|---|---|---|---|
| M2-01 | Implement SQLAlchemy 2.0 async engine, base UUID/timestamp mixins, and Alembic setup | Database | P0 | DONE | M0-02 | `alembic upgrade head` & `downgrade` SQL verified; async engine configured |
| M2-02 | Create core DB models & initial migration for all 16 tables (`users`, `user_sessions`, `user_settings`, `conversations`, `messages`, `tags`, `notes`, `note_tags`, `projects`, `tasks`, `documents`, `document_chunks`, `workflows`, `workflow_runs`, `workflow_logs`, `activity_logs`) | Database | P0 | DONE | M2-01 | Migration creates all tables, FKs, GIN, and pgvector HNSW indexes cleanly |
| M2-03 | Implement Argon2id hashing, JWT access tokens, rotating hashed refresh tokens, and `user_sessions` management | Auth / Security | P0 | DONE | M2-02 | Register, login, refresh, logout, and session revocation endpoints pass tests |
| M2-04 | Implement Redis sliding-window rate limiter, structured error handler, Fernet secret encryption, and `activity_logs` audit service | Security | P1 | DONE | M2-02 | Rate limiting returns `429`; audit logs record auth/CRUD actions |
| M2-05 | Build Frontend Auth pages (`/login`, `/register`), protected route guard, auto token-refresh client, and Settings module (`/settings`) | Auth / Settings | P0 | DONE | M1-03, M2-03 | Users can register, sign in, persist sessions, update profile/AI/theme/privacy settings, and revoke sessions |

---

## Milestone 3 (M3): Command Center

| ID | Task Description | Module | Priority | Status | Dependencies | Completion Criteria |
|---|---|---|---|---|---|---|
| M3-01 | Build backend `/api/v1/dashboard` aggregation endpoint (stats, pending tasks, AI activity, recent docs, activity feed, `/health/ready`) | Command Center | P0 | DONE | M2-03 | Endpoint returns live user-scoped aggregates verified by integration tests |
| M3-02 | Build Command Center UI (`/`) with Bento glass cards, charts, quick actions, and live system status bar | Command Center | P0 | DONE | M3-01, M1-02 | Real database telemetry renders with loading/empty/error states and working quick actions |

---

## Milestone 4 (M4): Notes, Projects & Tasks

| ID | Task Description | Module | Priority | Status | Dependencies | Completion Criteria |
|---|---|---|---|---|---|---|
| M4-01 | Implement Projects & Tasks backend CRUD, filtering, status transitions, deadlines, and progress stats | Tasks & Projects | P0 | DONE | M2-02 | Cross-user isolation and status/priority filters pass pytest |
| M4-02 | Implement Notes & Tags backend CRUD + PostgreSQL `tsvector` full-text search | Memory (Core) | P0 | DONE | M2-02 | Notes persist with tags, FTS works, cross-user access returns `404` |
| M4-03 | Build Task & Project Manager UI (`/tasks`) with Kanban Board, List View, Calendar View, and project progress bars | Tasks & Projects | P0 | DONE | M4-01 | All 3 views update live state and persist changes to Postgres |
| M4-04 | Wire Global Command Palette (`Ctrl+K`) live backend search (`/api/v1/search`) + Quick Task & Quick Note creation modals | Command Palette | P1 | DONE | M4-01, M4-02, M1-04 | `Ctrl+K` searches across modules and creates tasks/notes from any page |

---

## Milestone 5 (M5): NEXUS AI Engine & Chat Workspace

| ID | Task Description | Module | Priority | Status | Dependencies | Completion Criteria |
|---|---|---|---|---|---|---|
| M5-01 | Build provider-independent AI core (`LLMProvider` interface, `ProviderRegistry`, OpenAI-compatible, Anthropic, Gemini, Ollama, Mock adapters) | AI Engine | P0 | DONE | M2-04 | Providers swap cleanly via config/user settings; missing keys/errors handled gracefully |
| M5-02 | Build `PromptManager`, `ContextManager`, Conversation/Message persistence, and SSE streaming endpoint | NEXUS AI | P0 | DONE | M5-01, M2-02 | Multiple conversations persist; SSE streams tokens reliably |
| M5-03 | Implement `ToolRegistry` with read tools & confirmation-gated write tools (`create_task`, `save_note`, etc.) | AI Engine | P0 | DONE | M5-02, M4-01, M4-02 | Write tools pause for explicit user confirmation via API before mutating DB |
| M5-04 | Build NEXUS AI Frontend (`/ai`) with conversation sidebar, Markdown/code highlighting, copy/regenerate, provider switcher, and tool approval cards | NEXUS AI | P0 | DONE | M5-02, M5-03 | Streaming chat, code copy, regenerate, and tool confirmation work end-to-end |

---

## Milestone 6 (M6): Neural Memory & Semantic Search

| ID | Task Description | Module | Priority | Status | Dependencies | Completion Criteria |
|---|---|---|---|---|---|---|
| M6-01 | Implement `EmbeddingService` (configurable model + ARQ background embedding job on note save) and `RetrievalService` (Hybrid FTS + pgvector RRF) | Neural Memory | P0 | DONE | M4-02, M5-01 | Notes auto-embed in background; semantic & hybrid search return ranked results |
| M6-02 | Build Related Notes & Knowledge Graph backend endpoint (`/api/v1/memory/graph`) | Neural Memory | P1 | DONE | M6-01 | Returns nodes (notes/tags) and edges (tags/semantic similarity) scoped to user |
| M6-03 | Build Neural Memory Frontend (`/memory`) with Markdown editor, tags/categories, semantic search toggle, related panel, and interactive Knowledge Graph | Neural Memory | P0 | DONE | M6-01, M6-02 | Users can edit notes, switch FTS/Semantic search, and explore the knowledge graph |
| M6-04 | Integrate Neural Memory RAG into NEXUS AI conversations with source citations | AI + Memory | P0 | DONE | M5-02, M6-01 | AI responses cite relevant authorized user notes |

---

## Milestone 7 (M7): Data Vault & Document Intelligence

| ID | Task Description | Module | Priority | Status | Dependencies | Completion Criteria |
|---|---|---|---|---|---|---|
| M7-01 | Build secure upload API + `StorageBackend` + `ParserRegistry` (PDF, TXT, MD, DOCX) + ARQ chunk/embed worker pipeline | Data Vault | P0 | DONE | M6-01 | Uploaded PDF/TXT/MD/DOCX files validate, parse, chunk, and index asynchronously |
| M7-02 | Build document search & document-scoped RAG Q&A with chunk-level source references | Data Vault | P0 | DONE | M7-01, M5-02 | Document Q&A returns grounded answers with file + chunk citations |
| M7-03 | Build Data Vault Frontend (`/vault`) with drag-drop uploader, folder/tag organization, document previewer, search, and AI document Q&A drawer | Data Vault | P0 | DONE | M7-01, M7-02 | Users can upload, preview, search, and interrogate documents with citations |

---

## Milestone 8 (M8): Automation Studio

| ID | Task Description | Module | Priority | Status | Dependencies | Completion Criteria |
|---|---|---|---|---|---|---|
| M8-01 | Implement `NodeRegistry` (`trigger.manual`, `trigger.schedule`, `ai.prompt`, `condition.branch`, `task.create`, `note.save`) & DAG cycle validator | Automation | P0 | DONE | M5-01, M4-01, M4-02 | Node metadata serves via API; invalid cycles rejected on save |
| M8-02 | Build `WorkflowEngine` execution service, `workflow_runs`/`workflow_logs` persistence, and ARQ scheduled trigger runner | Automation | P0 | DONE | M8-01 | Manual and scheduled runs execute nodes, pass variables, and log per-step IO/errors |
| M8-03 | Build Automation Studio Frontend (`/automation`) with React Flow visual canvas, node config inspector, run trigger, and execution history/logs viewer | Automation | P0 | DONE | M8-01, M8-02 | Users can visually design, save, trigger, and debug workflows |

---

## Milestone 9 (M9): Testing, Responsiveness & UI Polish

| ID | Task Description | Module | Priority | Status | Dependencies | Completion Criteria |
|---|---|---|---|---|---|---|
| M9-01 | Expand backend pytest coverage (auth, multi-user isolation, RAG, AI tools, Vault parsers, Workflow DAG engine) | QA | P0 | DONE | M8-02 | 23 pytest tests + mypy strict + ruff pass cleanly |
| M9-02 | Expand frontend Vitest component tests and Playwright E2E suite across all 8 modules | QA | P0 | TESTING | M8-03 | 23 Vitest tests pass; Playwright E2E spec authored (`tests/e2e/nexus.spec.ts`), awaiting live Docker stack run |
| M9-03 | Responsive audit (`375px` to `1920px`), accessibility audit (keyboard nav, ARIA, contrast), and animation polish | Polish | P1 | DONE | M9-02 | Mobile drawer, keyboard palette/modals, focus-visible rings, and WCAG AA contrast implemented |

---

## Milestone 10 (M10): Docker, Deployment & Open-Source Release Readiness

| ID | Task Description | Module | Priority | Status | Dependencies | Completion Criteria |
|---|---|---|---|---|---|---|
| M10-01 | Finalize production Docker Compose, Nginx SPA config, healthchecks, and Alembic auto-migration entrypoint | Deployment | P0 | TESTING | M9-01, M9-02 | `docker compose config` passes with `worker` service; awaiting running Docker daemon for `up --build` |
| M10-02 | Complete `README.md`, API documentation, Plugin/Contributor SDK guides (`docs/plugins/`), and release checklist | Docs | P0 | DONE | M10-01 | `README.md`, `CONTRIBUTING.md`, and `docs/plugins/README.md` complete |

---

## Milestone 11+ (M11+): Living Open-Source Ecosystem (Ongoing)

| ID | Task Description | Module | Priority | Status | Dependencies | Completion Criteria |
|---|---|---|---|---|---|---|
| M11-01 | Plugin SDK manifest spec for external community modules, custom AI providers, and custom Automation nodes | Ecosystem | P2 | TODO | M10-02 | Community plugins load dynamically via manifest |
| M11-02 | Webhook / OAuth external integrations (GitHub, Calendar, Slack/Discord notifications) as opt-in Automation nodes | Ecosystem | P2 | TODO | M10-02 | Opt-in connector nodes documented and sandboxed |
| M11-03 | Local-first privacy mode enhancements (one-click Ollama + local embedding model presets) | Ecosystem | P2 | TODO | M10-02 | Zero-cloud local AI mode verified |
