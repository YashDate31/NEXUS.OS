"""Registry of AI tools with explicit risk levels and confirmation policies."""

from dataclasses import dataclass
from typing import Any, Literal

RiskLevel = Literal["read", "write", "destructive"]


@dataclass(frozen=True)
class ToolDefinition:
    """Declarative AI tool metadata and JSON schema."""

    name: str
    description: str
    risk_level: RiskLevel
    parameters_schema: dict[str, Any]

    @property
    def requires_confirmation(self) -> bool:
        return self.risk_level in {"write", "destructive"}

    def to_openai_schema(self) -> dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters_schema,
            },
        }


class ToolRegistry:
    """Open/Closed registry of AI tools callable by NEXUS AI."""

    def __init__(self) -> None:
        self._tools: dict[str, ToolDefinition] = {}
        self._register_defaults()

    def _register_defaults(self) -> None:
        self.register(
            ToolDefinition(
                name="list_pending_tasks",
                description="List the user's pending tasks.",
                risk_level="read",
                parameters_schema={"type": "object", "properties": {}, "required": []},
            )
        )
        self.register(
            ToolDefinition(
                name="search_notes",
                description="Search the user's Neural Memory notes by keyword.",
                risk_level="read",
                parameters_schema={
                    "type": "object",
                    "properties": {"query": {"type": "string"}},
                    "required": ["query"],
                },
            )
        )
        self.register(
            ToolDefinition(
                name="create_task",
                description="Create a new task in the user's Task Manager.",
                risk_level="write",
                parameters_schema={
                    "type": "object",
                    "properties": {
                        "title": {"type": "string"},
                        "priority": {"type": "string", "enum": ["low", "medium", "high", "urgent"]},
                    },
                    "required": ["title"],
                },
            )
        )
        self.register(
            ToolDefinition(
                name="save_note",
                description="Save a new Markdown note into Neural Memory.",
                risk_level="write",
                parameters_schema={
                    "type": "object",
                    "properties": {
                        "title": {"type": "string"},
                        "content": {"type": "string"},
                        "category": {"type": "string"},
                    },
                    "required": ["title", "content"],
                },
            )
        )

    def register(self, tool: ToolDefinition) -> None:
        self._tools[tool.name] = tool

    def get(self, name: str) -> ToolDefinition | None:
        return self._tools.get(name)

    def list_tools(self) -> list[ToolDefinition]:
        return list(self._tools.values())

    def to_openai_tools(self) -> list[dict[str, Any]]:
        return [t.to_openai_schema() for t in self._tools.values()]


tool_registry = ToolRegistry()
