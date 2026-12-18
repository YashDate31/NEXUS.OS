# PROJECT_SPEC.md — NEXUS.OS Product & Open-Source Specification

**Project:** NEXUS.OS  
**Repository:** `nexus-os`  
**Tagline:** *Think. Connect. Automate. Evolve.*  
**Category:** AI-Powered Personal Productivity Operating System  
**License Model:** Open-Source (MIT / Apache-2.0 — finalized in M0)  

---

## 1. Vision & Philosophy

NEXUS.OS is a unified, self-hostable, extensible personal productivity operating system that unifies:
- **AI Assistance** (NEXUS AI)
- **Personal Knowledge Management & Semantic Graph** (Neural Memory)
- **Tasks & Project Execution** (Task & Project Manager)
- **Document Intelligence & RAG** (Data Vault)
- **Visual Workflow Automation** (Automation Studio)
- **System-Wide Command & Telemetry** (Command Center, Global Command Palette, Settings)

### Why "Never Complete" (Living Open-Source OS)
NEXUS.OS is architected as a **living operating system**, not a closed one-off app. While Milestones `M0`–`M10` deliver the complete, production-grade core OS, the architecture explicitly anticipates continuous daily open-source contributions (`M11+`):
- New AI model providers and local inference backends
- New Automation Studio triggers, conditions, and integration nodes
- New Data Vault file parsers (audio transcripts, spreadsheets, web clips, codebases)
- New Command Center dashboard widgets
- Community modules plugged into the OS shell via declarative manifests

---

## 2. Design Identity & System

### Aesthetic Direction
Premium cyberpunk operating system interface: deep obsidian-black surfaces, subtle glassmorphism, crisp 1px borders, neon-purple focus and telemetry highlights, high-contrast typography, and disciplined motion. **Avoid** muddy gradients, excessive neon bloom, decorative clutter, or illegible low-contrast text.

### Color Palette Tokens
| Token | Hex | Usage |
|---|---|---|
| `--bg-primary` | `#08080D` | Root OS canvas background |
| `--bg-secondary` | `#10101A` | Sidebar, top bar, secondary panels |
| `--bg-card` | `#151521` | Glass cards, modals, elevated containers |
| `--accent-primary` | `#A855F7` | Primary CTAs, active nav, key highlights |
| `--accent-secondary` | `#7C3AED` | Gradients, hover states, secondary badges |
| `--accent-highlight` | `#C084FC` | Focus rings, subtle glow text, active icons |
| `--text-main` | `#F5F3FF` | Primary headings and body copy |
| `--text-muted` | `#9693A7` | Labels, timestamps, secondary metadata |
| `--border-subtle` | `#29263A` | Panel dividers, card borders, input outlines |

Semantic status tokens (harmonized with the dark palette):
- Success: `#10B981` | Warning: `#F59E0B` | Danger: `#EF4444` | Info: `#38BDF8`

### Typography & Layout Principles
- **UI Sans:** `Inter` / `Space Grotesk` for crisp geometric clarity
- **Monospace:** `JetBrains Mono` for code blocks, terminal logs, execution IDs, and keyboard shortcuts (`Ctrl+K`)
- **Shell Geometry:** Fixed/collapsible left OS dock sidebar, top telemetry/command header, responsive fluid workspace viewport (`>= 375px` mobile through `1440px+` widescreen).

---

## 3. Core Modules Specification

### Module A: Command Center (`/`)
The OS home cockpit aggregating live user telemetry:
- **Productivity Statistics:** Tasks completed (7d/30d), active projects, focus completion rate, knowledge items indexed.
- **Pending Tasks:** Priority-sorted actionable tasks with inline quick-complete.
- **Recent Activities:** Real-time feed backed by `activity_logs`.
- **AI Activity:** Recent conversations, token/tool runs, and RAG lookups.
- **Recent Documents:** Latest uploaded/indexed files in Data Vault with processing status.
- **Quick Actions:** One-click Create Task, New Note, Upload Document, Start AI Chat, Run Workflow.
- **System Status:** Backend API health, Database/pgvector status, Redis/Worker queue status, active AI provider indicator.

### Module B: NEXUS AI (`/ai`)
Provider-independent AI workspace:
- Multi-conversation management (create, rename, pin/archive, delete, search).
- Persistent conversation history stored in PostgreSQL.
- Real-time **Server-Sent Events (SSE)** token streaming.
- Rich Markdown rendering with syntax-highlighted code blocks, copy button, and message regeneration.
- **Context-Aware RAG:** Toggleable/automatic retrieval from authorized user Notes (Neural Memory) and Documents (Data Vault) with clickable source citations.
- **Controlled Tool Calling:** Registry-backed tools (e.g., search notes, list/create tasks, summarize document, trigger workflow). Read tools can run seamlessly; **write/mutating tools require explicit user confirmation** in chat before execution.
- **Configurable Provider:** Select provider/model per user settings or conversation override; graceful fallback and clear error messages when API keys are missing, rate-limited, or unreachable.

### Module C: Neural Memory (`/memory`)
Personal knowledge management & semantic brain:
- Rich Markdown note editor with titles, categories, and tags.
- Full-text search (`tsvector` + `GIN`) and **Semantic Search** (`pgvector` cosine similarity) plus Hybrid Search.
- Automatic async vector embedding generation on note create/update (and dimension-aware re-indexing).
- **Related Information Panel:** Automatically surfaces semantically related notes and documents while viewing/editing a note.
- **Knowledge Graph Visualization:** Interactive force-directed / node-edge graph linking notes by shared tags, explicit links, and semantic similarity thresholds.

### Module D: Task & Project Manager (`/tasks`)
Structured execution & planning system:
- **Projects:** Color/icon metadata, description, status, progress rollup (`completed / total tasks`).
- **Tasks:** Title, description, priority (`low`, `medium`, `high`, `urgent`), status (`backlog`, `todo`, `in_progress`, `review`, `done`), deadline, project assignment, tags.
- **Views:**
  1. **Kanban Board** (drag-and-drop or keyboard status transitions)
  2. **List View** (sortable, filterable table)
  3. **Calendar View** (month/week timeline by task deadlines)
- **Progress Tracking:** Live completion percentages per project and overall workload metrics.

### Module E: Data Vault (`/vault`)
Intelligent document repository & RAG pipeline:
- Secure file upload supporting **PDF, TXT, MD, DOCX** (with extension, MIME, and magic-byte checks).
- Folder/category/tag organization.
- Async worker pipeline: text extraction -> metadata extraction -> semantic chunking -> embedding generation -> `document_chunks` indexing.
- **Document Preview:** In-app viewer for extracted text/markdown and file metadata, plus safe download.
- **Document Search:** Full-text and semantic chunk search across user's vault.
- **AI Document Understanding & Source References:** Ask questions over specific documents or the entire vault with chunk-level source references (`document_id`, `chunk_index`, page/section metadata).

### Module F: Automation Studio (`/automation`)
Visual workflow engine for personal automation:
- **Visual Node Editor:** Canvas powered by React Flow (`@xyflow/react`) for creating, connecting, and configuring DAG workflows.
- **Core Node Types:**
  - Triggers: `Manual Trigger`, `Schedule Trigger (Cron/Interval)`
  - Processing: `AI Prompt Node`, `Conditional Branch Node`
  - Actions: `Create Task Node`, `Save Note Node`
- **Execution Engine:** Server-side topological DAG execution with variable/context passing (`{{node_id.output}}`), per-node input/output snapshots, error handling, and retries.
- **Execution History & Logs:** Inspect past `workflow_runs` and step-by-step `workflow_logs` with status, duration, and failure diagnostics.

### Module G: Global Command Palette (`Ctrl + K` / `Cmd + K`)
OS-wide keyboard command center:
- Accessible from anywhere via `Ctrl+K` (or top bar trigger).
- Debounced global search across Notes, Tasks, Projects, Documents, Conversations, and Workflows.
- Instant navigation actions (`Go to Command Center`, `Open NEXUS AI`, etc.).
- Inline Quick Task creation and Quick Note creation without leaving the current page.
- Full keyboard navigation (`ArrowUp`, `ArrowDown`, `Enter`, `Escape`).

### Module H: Settings (`/settings`)
User & system control panel:
- **User Profile:** Display name, avatar/initials, bio, timezone.
- **Account Management:** Password change, account export/deletion controls.
- **AI Configuration:** Default provider, model selection, temperature/system prompt preferences, encrypted user-scoped API key management (stored encrypted, never returned in plaintext).
- **Theme Settings:** Cyberpunk accent intensity, glassmorphism blur toggle, compact/comfortable density.
- **Privacy Settings:** Telemetry/activity logging preferences, AI context sharing toggles (include notes / include vault docs).
- **Session Management:** View active authenticated sessions (device/IP/last active) and revoke individual or all other sessions.

---

## 4. Non-Functional Requirements

- **Security:** Argon2id password hashing, JWT access tokens + rotating hashed refresh tokens, strict `user_id` ownership enforcement, Redis-backed rate limiting, encrypted secrets at rest, audit logging.
- **Performance:** Sub-100ms P95 for standard CRUD APIs, streaming first-token latency limited only by LLM provider, async background worker for heavy parsing/embedding/workflow jobs.
- **Accessibility:** WCAG AA contrast on `#08080D` / `#151521` cards (`#F5F3FF` primary text, `#9693A7` secondary text), full keyboard navigation for Command Palette and modals, `aria-label` on icon buttons.
- **Resilience:** Graceful degradation when AI keys are missing or Redis/worker is momentarily unavailable; clear health checks (`/api/v1/health`, `/api/v1/health/ready`).
