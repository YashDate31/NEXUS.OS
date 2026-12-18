# AGENTS.md — Contributor & AI Agent Operating Manual for NEXUS.OS

> **Tagline:** Think. Connect. Automate. Evolve.  
> **Repository:** `nexus-os` (Open-Source Personal Productivity Operating System)

This document governs every human contributor and AI coding agent working on **NEXUS.OS**. Because this is a living, continuously evolving open-source repository receiving frequent parallel contributions, strict adherence to these rules keeps `main` stable, secure, and extensible.

---

## 1. Mandatory Session Protocol

Before writing or modifying any code:
1. Read `PROJECT_SPEC.md`, `ARCHITECTURE.md`, `TASKS.md`, `PROGRESS.md`, `DECISIONS.md`, and `BUGS.md`.
2. Inspect the target directories and existing code before making changes. Never assume a file, symbol, or schema exists without reading it.
3. Check the current milestone in `PROGRESS.md`. Follow the milestone dependency order (`M0` -> `M10` -> `M11+`). Do not mark any task `DONE` unless all Definition of Done criteria pass.
4. Update `TASKS.md`, `PROGRESS.md`, `DECISIONS.md` (if an architectural choice was made), `BUGS.md` (if a bug was found/fixed), and `CHANGELOG.md` after every meaningful session.

---

## 2. Non-Negotiable Engineering Rules

1. **No Fake Production Logic:** Never ship hardcoded mock data in production code paths. Test doubles belong strictly in `tests/` or explicit `MockProvider` implementations selectable via config for offline development/CI.
2. **No Dead UI Elements:** Every button, menu item, filter, and modal trigger must execute a real action, navigate to a working route, or display a clear status/feedback state.
3. **Strict Ownership Isolation:** Every user-owned database query MUST filter by `user_id == current_user.id` at the repository layer. Never trust client-supplied `user_id`.
4. **Never Expose Secrets:** Database URLs, JWT secrets, encryption keys, and AI provider API keys must stay strictly on the backend. Never embed secrets in `apps/web`, never commit `.env` files, and never return raw API keys from API responses.
5. **Respect Layer Boundaries:**
   - `router.py`: Request/response schemas, HTTP status codes, dependency injection, SSE streaming. Zero direct SQLAlchemy queries.
   - `service.py`: Business logic, authorization checks, audit event emission, orchestration.
   - `repository.py`: Pure data access with SQLAlchemy async sessions and mandatory `user_id` scoping.
   - `models.py`: ORM definitions only.
6. **Extension Over Modification (Open/Closed Principle):**
   - Adding an AI provider? Implement the provider contract and register it in `ai/providers/registry.py`.
   - Adding an AI tool? Register it in `ai/tools/registry.py` with an explicit risk level and confirmation policy.
   - Adding an Automation node? Register it in `automation/nodes/registry.py`.
   - Adding a Document parser? Register it in `vault/parsers/registry.py`.
   - Adding a Frontend module? Register its route, sidebar entry, and `Ctrl+K` commands in `apps/web/src/core/registry/`.
   Avoid editing central switch/if-else blocks so parallel PRs do not conflict.
7. **Error, Loading, and Empty States:** Every API call in the frontend must handle loading skeletons, empty states with actionable next steps, and structured error feedback. Every backend error must log context cleanly and return structured JSON errors without leaking stack traces in production.
8. **Migrations Required:** Any change to `models.py` MUST include a corresponding Alembic migration verified with `alembic upgrade head` and `alembic downgrade -1`.
9. **Controlled AI Tool Execution:** Any AI tool that mutates data (`write` or `destructive` risk level) MUST require explicit user confirmation before execution. Never auto-execute generated code.

---

## 3. Code Quality & Tooling Standards

### Backend (`apps/api`)
- Python 3.12+, managed via `uv` (`pyproject.toml` + `uv.lock`).
- Formatting & Linting: `ruff format` and `ruff check`.
- Type Checking: `mypy` (strict mode on core modules).
- Testing: `pytest` with `pytest-asyncio` and `httpx.AsyncClient`.

### Frontend (`apps/web`)
- React + TypeScript (strict mode) + Vite + Tailwind CSS + shadcn/ui.
- Data fetching: TanStack Query (`@tanstack/react-query`) for server state; Zustand for ephemeral/UI/auth client state.
- Formatting & Linting: `eslint` + `prettier` + `tsc --noEmit`.
- Testing: `vitest` + `@testing-library/react`, plus Playwright E2E tests in `tests/e2e/`.

---

## 4. Pull Request & Definition of Done Checklist

A feature or fix is **DONE** only when:
- [ ] Frontend and backend integration works end-to-end (where applicable).
- [ ] Data persists in PostgreSQL/pgvector and survives restarts.
- [ ] Ownership and authentication checks are verified by tests (including negative cross-user access tests).
- [ ] Loading, empty, and error states are implemented in the UI.
- [ ] Unit/integration tests pass (`pytest`, `vitest`, `tsc --noEmit`, `ruff`).
- [ ] Environment variables (if added) are documented in `.env.example` and `ARCHITECTURE.md`.
- [ ] Tracking docs (`TASKS.md`, `PROGRESS.md`, `CHANGELOG.md`) are updated.

---

## 5. Escalation & External Services Policy

If a feature requires a new external paid API, third-party SaaS dependency, or breaking schema change:
1. Document the requirement and alternatives in `DECISIONS.md`.
2. Ensure the platform degrades gracefully when optional external API keys are absent.
3. Request maintainer/user approval before introducing mandatory paid services.
