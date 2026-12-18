# CHANGELOG.md

All notable changes to **NEXUS.OS** are documented in this file.  
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased]

### Added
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
