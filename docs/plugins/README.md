# NEXUS.OS Contributor & Plugin Extension Guide

**NEXUS.OS** is engineered as a living open-source operating system (`M11+`). Every major subsystem uses a **self-contained registry** so daily pull requests from multiple contributors never collide on central routing or switch statements.

---

## 1. Adding a Custom AI Provider

1. Create `apps/api/src/nexus_api/ai/providers/my_provider.py` implementing `LLMProvider` (and optionally `EmbeddingProvider`) from `nexus_api.ai.providers.base`.
2. Register your instance in `apps/api/src/nexus_api/ai/providers/registry.py`:
   ```python
   self.register_llm(MyProvider())
   ```
3. Add unit tests in `apps/api/tests/`.

---

## 2. Adding a Custom AI Tool

1. Register a `ToolDefinition` in `apps/api/src/nexus_api/ai/tools/registry.py`.
2. Declare `risk_level`:
   - `"read"`: Executes immediately with user scoping.
   - `"write"` or `"destructive"`: Automatically gated behind explicit user confirmation (`tool_confirmation_required` SSE event).
3. Implement execution handling in `AIChatService._execute_read_tool` or `_execute_write_tool`.

---

## 3. Adding an Automation Studio Node

1. Register a `NodeTypeDefinition` in `apps/api/src/nexus_api/modules/automation/nodes/registry.py`.
   The Automation Studio frontend automatically loads `/api/v1/automation/node-types` and renders new nodes in the palette!
2. Implement execution logic in `WorkflowEngine._run_node` (`apps/api/src/nexus_api/modules/automation/engine.py`).

---

## 4. Adding a Data Vault Document Parser

1. Subclass `DocumentParser` in `apps/api/src/nexus_api/modules/vault/parsers/`.
2. Register in `ParserRegistry` (`apps/api/src/nexus_api/modules/vault/parsers/registry.py`).
3. Add extension to `ALLOWED_EXTENSIONS` in `modules/vault/service.py` with appropriate magic-byte / format validation.

---

## 5. Adding a Frontend OS Module

1. Create your module folder under `apps/web/src/modules/<your-module>/`.
2. Register its metadata (`id`, `label`, `path`, `icon`, `group`, `description`) in `apps/web/src/core/registry/modules.ts`.
3. Add quick commands in `apps/web/src/core/registry/commands.ts` (`Ctrl+K` palette updates automatically).
4. Mount the component in `apps/web/src/App.tsx` and include Vitest tests.
