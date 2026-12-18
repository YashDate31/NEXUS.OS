"""Topological DAG validator, safe template resolver, and workflow execution engine."""

import re
import time
from collections import defaultdict, deque
from typing import Any
from uuid import UUID

from nexus_api.ai.providers.base import ChatMessageInput
from nexus_api.ai.providers.registry import provider_registry
from nexus_api.core.config import get_settings
from nexus_api.core.exceptions import NexusError
from nexus_api.modules.automation.nodes.registry import node_registry
from nexus_api.modules.memory.schemas import NoteCreate
from nexus_api.modules.memory.service import MemoryService
from nexus_api.modules.tasks.schemas import TaskCreate
from nexus_api.modules.tasks.service import TasksService

_TEMPLATE_PATTERN = re.compile(r"\{\{\s*([a-zA-Z0-9_.-]+)\s*\}\}")


def validate_dag(nodes: list[dict[str, Any]], edges: list[dict[str, Any]]) -> list[str]:
    """Validate node types, edge endpoints, and return topological node order."""
    node_ids: set[str] = set()
    for node in nodes:
        nid = str(node.get("id", "")).strip()
        ntype = str(node.get("type", "")).strip()
        if not nid:
            raise NexusError("Every workflow node must have an 'id'.", "INVALID_DAG", 400)
        if nid in node_ids:
            raise NexusError(f"Duplicate node ID '{nid}'.", "INVALID_DAG", 400)
        if node_registry.get(ntype) is None:
            raise NexusError(f"Unknown node type '{ntype}'.", "UNKNOWN_NODE_TYPE", 400)
        node_ids.add(nid)

    adj: dict[str, list[str]] = defaultdict(list)
    indegree: dict[str, int] = {nid: 0 for nid in node_ids}
    for edge in edges:
        src = str(edge.get("source", "")).strip()
        dst = str(edge.get("target", "")).strip()
        if src not in node_ids or dst not in node_ids:
            raise NexusError(
                f"Edge '{src} -> {dst}' references an unknown node.",
                "INVALID_DAG",
                400,
            )
        adj[src].append(dst)
        indegree[dst] += 1

    queue: deque[str] = deque(nid for nid, deg in indegree.items() if deg == 0)
    order: list[str] = []
    while queue:
        cur = queue.popleft()
        order.append(cur)
        for nxt in adj[cur]:
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                queue.append(nxt)

    if len(order) != len(node_ids):
        raise NexusError(
            "Workflow contains a cycle and cannot be executed as a DAG.",
            "WORKFLOW_CYCLE",
            400,
        )
    return order


def resolve_template(template: str, context: dict[str, Any]) -> str:
    """Safely interpolate {{node_id.field}} references from workflow context."""

    def _replace(match: re.Match[str]) -> str:
        path = match.group(1).split(".")
        cur: Any = context
        for part in path:
            if isinstance(cur, dict) and part in cur:
                cur = cur[part]
            else:
                return ""
        return str(cur)

    return _TEMPLATE_PATTERN.sub(_replace, template)


def evaluate_condition(left: str, operator: str, right: str) -> bool:
    """Safely evaluate declarative condition operators without eval()."""
    if operator == "contains":
        return right.lower() in left.lower()
    if operator == "equals":
        return left.strip() == right.strip()
    if operator == "not_equals":
        return left.strip() != right.strip()
    if operator == "non_empty":
        return bool(left.strip())
    raise NexusError(
        f"Unsupported condition operator '{operator}'.",
        "INVALID_CONDITION",
        400,
    )


class WorkflowEngine:
    """Executes validated workflow DAGs and captures step-level logs."""

    def __init__(self, tasks_service: TasksService, memory_service: MemoryService) -> None:
        self._tasks = tasks_service
        self._memory = memory_service

    async def execute_dag(
        self,
        *,
        user_id: UUID,
        nodes: list[dict[str, Any]],
        edges: list[dict[str, Any]],
        input_payload: dict[str, Any],
    ) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        order = validate_dag(nodes, edges)
        node_map = {str(n["id"]): n for n in nodes}

        incoming_edges: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for edge in edges:
            incoming_edges[str(edge["target"])].append(edge)

        context: dict[str, Any] = {"trigger": input_payload}
        step_logs: list[dict[str, Any]] = []
        active_outputs: dict[str, Any] = {}

        for nid in order:
            node = node_map[nid]
            ntype = str(node["type"])
            config = dict(node.get("config", {}))

            # Check whether conditional incoming edges skip this node
            parents = incoming_edges.get(nid, [])
            if parents:
                any_parent_active = False
                for edge in parents:
                    src = str(edge["source"])
                    src_out = active_outputs.get(src)
                    if src_out is None:
                        continue
                    handle = edge.get("sourceHandle")
                    if (
                        isinstance(src_out, dict)
                        and "passed" in src_out
                        and handle in {"true", "false"}
                    ):
                        expected = handle == "true"
                        if bool(src_out["passed"]) == expected:
                            any_parent_active = True
                    else:
                        any_parent_active = True
                if not any_parent_active:
                    step_logs.append(
                        {
                            "node_id": nid,
                            "node_type": ntype,
                            "status": "skipped",
                            "input_data": config,
                            "output_data": {},
                            "error_message": None,
                            "duration_ms": 0,
                        }
                    )
                    continue

            t0 = time.perf_counter()
            try:
                output = await self._run_node(
                    user_id=user_id,
                    node_type=ntype,
                    config=config,
                    context=context,
                    input_payload=input_payload,
                )
                duration_ms = int((time.perf_counter() - t0) * 1000)
                context[nid] = output
                active_outputs[nid] = output
                step_logs.append(
                    {
                        "node_id": nid,
                        "node_type": ntype,
                        "status": "completed",
                        "input_data": config,
                        "output_data": output,
                        "error_message": None,
                        "duration_ms": duration_ms,
                    }
                )
            except Exception as exc:
                duration_ms = int((time.perf_counter() - t0) * 1000)
                step_logs.append(
                    {
                        "node_id": nid,
                        "node_type": ntype,
                        "status": "failed",
                        "input_data": config,
                        "output_data": {},
                        "error_message": str(exc),
                        "duration_ms": duration_ms,
                    }
                )
                raise

        return context, step_logs

    async def _run_node(
        self,
        *,
        user_id: UUID,
        node_type: str,
        config: dict[str, Any],
        context: dict[str, Any],
        input_payload: dict[str, Any],
    ) -> dict[str, Any]:
        if node_type in {"trigger.manual", "trigger.schedule"}:
            return {"triggered": True, "payload": input_payload}

        if node_type == "ai.prompt":
            settings = get_settings()
            prompt_text = resolve_template(str(config.get("prompt", "")), context)
            prov_id = str(config.get("provider", settings.ai_default_provider))
            model = str(config.get("model", settings.ai_default_model))
            provider = provider_registry.get_llm(prov_id)
            parts: list[str] = []
            async for chunk in provider.stream_chat(
                messages=[ChatMessageInput(role="user", content=prompt_text)],
                model=model,
            ):
                if chunk.text_delta:
                    parts.append(chunk.text_delta)
            return {"output": "".join(parts), "prompt": prompt_text}

        if node_type == "condition.branch":
            left = resolve_template(str(config.get("left", "")), context)
            operator = str(config.get("operator", "non_empty"))
            right = resolve_template(str(config.get("right", "")), context)
            passed = evaluate_condition(left, operator, right)
            return {"passed": passed, "left": left, "right": right}

        if node_type == "task.create":
            raw_title = resolve_template(str(config.get("title", "Automated Task")), context)
            title = raw_title.strip()[:240] or "Automated Task"
            priority = str(config.get("priority", "medium"))
            if priority not in {"low", "medium", "high", "urgent"}:
                priority = "medium"
            task = await self._tasks.create_task(
                user_id=user_id,
                payload=TaskCreate(title=title, priority=priority),  # type: ignore[arg-type]
            )
            return {"task_id": str(task.id), "title": task.title}

        if node_type == "note.save":
            raw_title = resolve_template(str(config.get("title", "Automated Note")), context)
            title = raw_title.strip()[:300] or "Automated Note"
            content = resolve_template(str(config.get("content", "")), context)
            category = str(config.get("category", "automation"))
            note = await self._memory.create_note(
                user_id=user_id,
                payload=NoteCreate(title=title, content=content, category=category),
            )
            return {"note_id": str(note.id), "title": note.title}

        raise NexusError(f"Unsupported node type '{node_type}'.", "UNKNOWN_NODE_TYPE", 400)
