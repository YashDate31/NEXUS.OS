"""Central ORM model imports so Alembic and tests discover all 16 tables."""

from nexus_api.core.models_base import Base
from nexus_api.modules.ai_chat.models import Conversation, Message
from nexus_api.modules.audit.models import ActivityLog
from nexus_api.modules.auth.models import User, UserSession, UserSettings
from nexus_api.modules.automation.models import Workflow, WorkflowLog, WorkflowRun
from nexus_api.modules.memory.models import Note, NoteTag, Tag
from nexus_api.modules.tasks.models import Project, Task
from nexus_api.modules.vault.models import Document, DocumentChunk

__all__ = [
    "ActivityLog",
    "Base",
    "Conversation",
    "Document",
    "DocumentChunk",
    "Message",
    "Note",
    "NoteTag",
    "Project",
    "Tag",
    "Task",
    "User",
    "UserSession",
    "UserSettings",
    "Workflow",
    "WorkflowLog",
    "WorkflowRun",
]
