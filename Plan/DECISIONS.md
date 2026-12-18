# DECISIONS.md — Architectural Decision Records (ADRs)

This file records major engineering and product architecture decisions for **NEXUS.OS**, including context, options considered, rationale, and consequences so future contributors understand *why* the system is built this way.

---

## ADR-001: Monorepo Layout with Registry-Based Extension Points
- **Date:** 2026-12-18
- **Status:** Accepted
- **Context:** NEXUS.OS is an open-source project expecting frequent parallel PRs from multiple contributors across frontend modules, AI providers, document parsers, and automation nodes.
- **Decision:** Organize as a clean monorepo (`apps/web`, `apps/api`, `infra/`, `tests/e2e/`) and enforce **registry-driven extensibility** (`ProviderRegistry`, `ToolRegistry`, `NodeRegistry`, `ParserRegistry`, and frontend `ModuleRegistry` / `CommandRegistry`).
- **Rationale:** Contributors add new capabilities by adding isolated files and registering them rather than modifying central routing/switch-case files, drastically reducing merge conflicts and keeping modules decoupled.
- **Consequences:** Slightly more upfront interface design in M0/M1, huge long-term velocity and stability for daily contributors.

---

## ADR-002: Python Dependency & Lockfile Management with `uv`
- **Date:** 2026-12-18
- **Status:** Accepted
- **Context:** The environment has Python 3.12.10, `pip`, and `uv` (0.12.11), while `poetry` is not installed. The spec requires lockfiles and reproducible builds.
- **Decision:** Use `uv` with PEP 621 `pyproject.toml` and `uv.lock` for `apps/api`.
- **Rationale:** `uv` is dramatically faster than pip/poetry, produces deterministic cross-platform `uv.lock` files, integrates natively with Docker multi-stage builds, and works identically for contributors on Windows, macOS, and Linux.
- **Consequences:** Contributors use `uv sync` and `uv run pytest` (or standard `.venv` activation).

---

## ADR-003: PostgreSQL 16 + `pgvector` for Relational, Full-Text, and Semantic Search
- **Date:** 2026-12-18
- **Status:** Accepted
- **Context:** Neural Memory and Data Vault require relational integrity, full-text search, and vector similarity search with strict per-user multi-tenant isolation.
- **Decision:** Standardize on PostgreSQL 16 with `pgvector` (`HNSW` cosine index) + native `TSVECTOR` (`GIN` index) inside a single database, combined via Reciprocal Rank Fusion (RRF) for hybrid search.
- **Rationale:** Avoids operational split-brain between a separate vector DB and Postgres, guarantees transactional consistency between notes/chunks and their embeddings, and enforces `user_id` filtering in the same SQL query.
- **Consequences:** Local execution requires PostgreSQL with the `vector` extension (provided automatically via `docker-compose.yml` using `pgvector/pgvector:pg16`). Track `embedding_model` alongside vectors to prevent cross-model cosine corruption.

---

## ADR-004: Redis + ARQ for Background Worker & Scheduled Automations
- **Date:** 2026-12-18
- **Status:** Accepted
- **Context:** Document parsing (PDF/DOCX), chunking, embedding generation, and scheduled/long-running Automation Studio workflows must not block FastAPI HTTP request threads.
- **Decision:** Use Redis + **ARQ** (async Redis queue built on `asyncio` and Pydantic) rather than heavyweight sync Celery.
- **Rationale:** FastAPI and SQLAlchemy 2.0 are fully `asyncio`-native. ARQ shares the exact same async DB repositories, AI services, and Pydantic settings without sync/async event-loop hacks, and includes built-in cron scheduling and retries.
- **Consequences:** Worker runs as `apps/api` entrypoint `arq nexus_api.worker.WorkerSettings` in a dedicated container/process.

---

## ADR-005: Argon2id + Short-Lived JWT Access + Rotating Hashed Refresh Sessions
- **Date:** 2026-12-18
- **Status:** Accepted
- **Context:** Settings requires real Session Management (view and revoke active sessions), and security requires strong password hashing and safe session handling.
- **Decision:** Hash passwords with Argon2id; issue short-lived JWT access tokens (e.g., 15 min) paired with opaque/signed refresh tokens whose SHA-256 hash is stored in `user_sessions` (supporting rotation and revocation).
- **Rationale:** Pure stateless JWTs cannot be individually revoked; storing hashed refresh sessions in `user_sessions` gives instant session listing, per-device revocation, and stolen-token detection while keeping API requests fast.
- **Consequences:** Refresh token rotation must handle concurrent tab refreshes gracefully (short grace window or frontend refresh mutex).

---

## ADR-006: Provider-Independent AI Engine with Encrypted User Keys & Confirmation-Gated Tools
- **Date:** 2026-12-18
- **Status:** Accepted
- **Context:** Users may use OpenAI, Anthropic, Google Gemini, local Ollama, or custom OpenAI-compatible endpoints, or run tests/dev without any paid API key.
- **Decision:**
  1. Implement unified `LLMProvider` and `EmbeddingProvider` protocols with a `MockProvider` for offline dev/CI.
  2. Store optional user-supplied API keys encrypted with Fernet (`NEXUS_ENCRYPTION_KEY`) in `user_settings`, falling back to server environment config when permitted.
  3. Enforce `requires_confirmation = True` on any `write` or `destructive` AI tool call via explicit user approval API before execution.
- **Rationale:** Prevents vendor lock-in, protects secrets, guarantees tests never depend on paid external APIs, and ensures AI cannot silently delete or mutate user workspace state without approval.
- **Consequences:** Streaming chat protocol uses structured SSE event types (`token`, `citation`, `tool_call`, `tool_confirmation_required`, `done`, `error`).

---

## ADR-007: Safe Declarative Automation Expressions (No `eval`/`exec`)
- **Date:** 2026-12-18
- **Status:** Accepted
- **Context:** Automation Studio supports conditional branching and template variable substitution (`{{node_id.output}}`), and this is an open-source multi-user platform.
- **Decision:** Implement a strict, sandboxed expression/template evaluator using safe AST/operator parsing (`==`, `!=`, `>`, `<`, `contains`, `in`, `and`, `or`) and dotted-path lookup—never Python `eval()` or `exec()`.
- **Rationale:** Eliminates remote code execution (RCE) vulnerabilities in user-authored workflows and AI-assisted workflow configurations.
- **Consequences:** Condition operators are explicitly documented in the node schema so the visual builder offers guided condition dropdowns.

---

## ADR-008: Strict CI Gates for Daily Open-Source Contributions
- **Date:** 2026-12-18
- **Status:** Accepted
- **Context:** Multiple contributors will push changes daily. `main` must stay runnable and unbroken.
- **Decision:** Configure GitHub Actions CI (`ruff`, `mypy`, `pytest`, `alembic` migration check, `eslint`, `tsc --noEmit`, `vitest`, `vite build`) plus `CODEOWNERS` and PR templates.
- **Rationale:** Automated verification catches regressions before merge so incomplete or broken code never lands on `main`.
- **Consequences:** Contributors must pass local lint/typecheck/tests before PR approval.
