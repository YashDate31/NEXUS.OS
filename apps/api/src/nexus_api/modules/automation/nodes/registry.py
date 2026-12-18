"""Open/Closed registry of Automation Studio node types and JSON config schemas."""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class NodeTypeDefinition:
    """Metadata and configuration schema served to the visual Automation Studio editor."""

    node_type: str
    label: str
    category: str
    description: str
    config_schema: dict[str, Any]


class NodeRegistry:
    """Registry of supported workflow triggers, conditions, AI nodes, and actions."""

    def __init__(self) -> None:
        self._nodes: dict[str, NodeTypeDefinition] = {}
        self._register_defaults()

    def _register_defaults(self) -> None:
        self.register(
            NodeTypeDefinition(
                node_type="trigger.manual",
                label="Manual Trigger",
                category="trigger",
                description="Starts the workflow manually with optional JSON payload.",
                config_schema={"payload": {"type": "object"}},
            )
        )
        self.register(
            NodeTypeDefinition(
                node_type="trigger.schedule",
                label="Schedule Trigger",
                category="trigger",
                description="Runs automatically on a cron expression via ARQ worker.",
                config_schema={"cron": {"type": "string", "default": "0 9 * * *"}},
            )
        )
        self.register(
            NodeTypeDefinition(
                node_type="ai.prompt",
                label="AI Processing",
                category="ai",
                description="Prompts configured LLM provider with {{node_id.field}} context.",
                config_schema={
                    "prompt": {"type": "string", "required": True},
                    "provider": {"type": "string", "default": "mock"},
                    "model": {"type": "string", "default": "nexus-mock-v1"},
                },
            )
        )
        self.register(
            NodeTypeDefinition(
                node_type="condition.branch",
                label="Condition",
                category="logic",
                description="Evaluates safe declarative comparison (contains, equals, gt, lt).",
                config_schema={
                    "left": {"type": "string", "required": True},
                    "operator": {
                        "type": "string",
                        "enum": ["contains", "equals", "not_equals", "non_empty"],
                    },
                    "right": {"type": "string", "default": ""},
                },
            )
        )
        self.register(
            NodeTypeDefinition(
                node_type="task.create",
                label="Create Task",
                category="action",
                description="Creates a task in Task Manager using workflow output.",
                config_schema={
                    "title": {"type": "string", "required": True},
                    "priority": {"type": "string", "default": "medium"},
                },
            )
        )
        self.register(
            NodeTypeDefinition(
                node_type="note.save",
                label="Save Note",
                category="action",
                description="Saves a note into Neural Memory with automatic embedding.",
                config_schema={
                    "title": {"type": "string", "required": True},
                    "content": {"type": "string", "required": True},
                    "category": {"type": "string", "default": "automation"},
                },
            )
        )

    def register(self, definition: NodeTypeDefinition) -> None:
        self._nodes[definition.node_type] = definition

    def get(self, node_type: str) -> NodeTypeDefinition | None:
        return self._nodes.get(node_type)

    def list_types(self) -> list[NodeTypeDefinition]:
        return list(self._nodes.values())


node_registry = NodeRegistry()
