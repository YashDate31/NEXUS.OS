# Contributing to NEXUS.OS

Thank you for helping build **NEXUS.OS**! Because multiple contributors push changes daily, please follow these conventions so `main` stays stable, secure, and conflict-free.

---

## 1. Before You Start

1. Read [AGENTS.md](AGENTS.md), [ARCHITECTURE.md](ARCHITECTURE.md), and [TASKS.md](TASKS.md).
2. Check [PROGRESS.md](PROGRESS.md) and open issues/PRs to avoid duplicating work.
3. For major architectural changes or new external paid services, propose an ADR update in `DECISIONS.md` first.

---

## 2. Extension Points (Avoid Merge Conflicts!)

NEXUS.OS uses declarative registries so your feature stays isolated:
- **New AI Provider:** Implement `LLMProvider` / `EmbeddingProvider` and register in `apps/api/src/nexus_api/ai/providers/registry.py`.
- **New AI Tool:** Define a typed tool with explicit `risk_level` (`read` | `write` | `destructive`) and register in `apps/api/src/nexus_api/ai/tools/registry.py`.
- **New Automation Node:** Implement the node contract and register in `apps/api/src/nexus_api/modules/automation/nodes/registry.py`.
- **New Document Parser:** Implement the parser interface and register in `apps/api/src/nexus_api/modules/vault/parsers/registry.py`.
- **New Frontend Module / Command:** Register routes, sidebar items, and `Ctrl+K` actions in `apps/web/src/core/registry/`.

---

## 3. Code Quality & Verification

Before opening a Pull Request:

### Backend (`apps/api`)
```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy src
uv run pytest
```

### Frontend (`apps/web`)
```bash
npm run lint
npm run typecheck
npm run test
npm run build
```

---

## 4. Commit & PR Conventions

Use Conventional Commits:
- `feat(scope): ...`
- `fix(scope): ...`
- `docs(scope): ...`
- `test(scope): ...`
- `chore(scope): ...`
- `ci(scope): ...`

Every PR must:
- Include tests for new behavior (and negative cross-user ownership tests for backend endpoints).
- Include an Alembic migration if SQLAlchemy models changed.
- Never commit `.env` files, API keys, or secrets.
- Update `TASKS.md`, `PROGRESS.md`, and `CHANGELOG.md` when completing a milestone task.
