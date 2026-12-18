"""In-memory repository test doubles strictly for fast, DB-free unit/API tests."""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from nexus_api.modules.ai_chat.models import Conversation, Message
from nexus_api.modules.audit.models import ActivityLog
from nexus_api.modules.auth.models import User, UserSession, UserSettings
from nexus_api.modules.automation.models import Workflow, WorkflowLog, WorkflowRun
from nexus_api.modules.dashboard.schemas import (
    DashboardStats,
    PendingTaskItem,
    RecentConversationItem,
    RecentDocumentItem,
)
from nexus_api.modules.memory.models import Note, Tag
from nexus_api.modules.search.schemas import GlobalSearchItem
from nexus_api.modules.tasks.models import Project, Task
from nexus_api.modules.vault.models import Document, DocumentChunk


class InMemoryAuditRepo:
    """In-memory ActivityLog repository for tests."""

    def __init__(self) -> None:
        self.logs: list[ActivityLog] = []

    async def create(
        self,
        *,
        user_id: UUID,
        action: str,
        resource_type: str,
        summary: str,
        resource_id: str | None = None,
        metadata: dict[str, Any] | None = None,
        ip_address: str | None = None,
    ) -> ActivityLog:
        now = datetime.now(UTC)
        row = ActivityLog(
            id=uuid4(),
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            summary=summary,
            metadata_json=metadata or {},
            ip_address=ip_address,
            created_at=now,
            updated_at=now,
        )
        self.logs.append(row)
        return row

    async def list_recent(self, *, user_id: UUID, limit: int = 20) -> list[ActivityLog]:
        items = [x for x in self.logs if x.user_id == user_id]
        items.sort(key=lambda x: x.created_at, reverse=True)
        return items[:limit]


class InMemoryAuthRepo:
    """In-memory Auth repository matching AuthRepoProtocol."""

    def __init__(self) -> None:
        self.users: dict[UUID, User] = {}
        self.settings: dict[UUID, UserSettings] = {}
        self.sessions: dict[UUID, UserSession] = {}

    async def get_user_by_id(self, user_id: UUID) -> User | None:
        return self.users.get(user_id)

    async def get_user_by_email_or_username(self, identifier: str) -> User | None:
        key = identifier.strip().lower()
        for u in self.users.values():
            if u.email == key or u.username == key:
                return u
        return None

    async def create_user(
        self,
        *,
        email: str,
        username: str,
        password_hash: str,
        display_name: str,
    ) -> User:
        now = datetime.now(UTC)
        user = User(
            id=uuid4(),
            email=email.strip().lower(),
            username=username.strip().lower(),
            password_hash=password_hash,
            display_name=display_name.strip(),
            bio=None,
            timezone="UTC",
            is_active=True,
            role="user",
            created_at=now,
            updated_at=now,
        )
        self.users[user.id] = user
        self.settings[user.id] = UserSettings(
            id=uuid4(),
            user_id=user.id,
            default_provider="mock",
            default_model="nexus-mock-v1",
            system_prompt=None,
            encrypted_api_keys={},
            theme_prefs={
                "accent_intensity": "balanced",
                "glassmorphism": True,
                "density": "comfortable",
            },
            privacy_prefs={
                "audit_logging": True,
                "ai_include_notes": True,
                "ai_include_vault": True,
            },
            created_at=now,
            updated_at=now,
        )
        return user

    async def create_session(
        self,
        *,
        user_id: UUID,
        refresh_token_hash: str,
        expires_at: datetime,
        user_agent: str | None,
        ip_address: str | None,
    ) -> UserSession:
        now = datetime.now(UTC)
        s = UserSession(
            id=uuid4(),
            user_id=user_id,
            refresh_token_hash=refresh_token_hash,
            expires_at=expires_at,
            user_agent=user_agent,
            ip_address=ip_address,
            revoked_at=None,
            last_used_at=now,
            created_at=now,
            updated_at=now,
        )
        self.sessions[s.id] = s
        return s

    async def get_session_by_id_for_user(
        self, *, session_id: UUID, user_id: UUID
    ) -> UserSession | None:
        s = self.sessions.get(session_id)
        if s is None or s.user_id != user_id:
            return None
        return s

    async def get_session_by_refresh_hash(self, refresh_token_hash: str) -> UserSession | None:
        for s in self.sessions.values():
            if s.refresh_token_hash == refresh_token_hash:
                return s
        return None

    async def rotate_session_token(
        self,
        *,
        session_row: UserSession,
        new_refresh_token_hash: str,
        new_expires_at: datetime,
    ) -> UserSession:
        session_row.refresh_token_hash = new_refresh_token_hash
        session_row.expires_at = new_expires_at
        session_row.last_used_at = datetime.now(UTC)
        return session_row

    async def list_sessions_for_user(self, user_id: UUID) -> list[UserSession]:
        items = [s for s in self.sessions.values() if s.user_id == user_id]
        items.sort(key=lambda s: s.created_at, reverse=True)
        return items

    async def revoke_session(self, *, session_id: UUID, user_id: UUID) -> bool:
        s = await self.get_session_by_id_for_user(session_id=session_id, user_id=user_id)
        if s is None:
            return False
        if s.revoked_at is None:
            s.revoked_at = datetime.now(UTC)
        return True

    async def revoke_other_sessions(self, *, user_id: UUID, current_session_id: UUID) -> int:
        count = 0
        now = datetime.now(UTC)
        for s in self.sessions.values():
            if s.user_id == user_id and s.id != current_session_id and s.revoked_at is None:
                s.revoked_at = now
                count += 1
        return count


class InMemoryUsersRepo:
    """In-memory Users & UserSettings repository matching UsersRepoProtocol."""

    def __init__(self, auth_repo: InMemoryAuthRepo) -> None:
        self._auth = auth_repo

    async def get_settings_for_user(self, user_id: UUID) -> UserSettings:
        row = self._auth.settings.get(user_id)
        if row is None:
            now = datetime.now(UTC)
            row = UserSettings(
                id=uuid4(),
                user_id=user_id,
                default_provider="mock",
                default_model="nexus-mock-v1",
                system_prompt=None,
                encrypted_api_keys={},
                theme_prefs={},
                privacy_prefs={},
                created_at=now,
                updated_at=now,
            )
            self._auth.settings[user_id] = row
        return row

    async def update_profile(
        self,
        *,
        user: User,
        display_name: str | None,
        bio: str | None,
        timezone: str | None,
    ) -> User:
        if display_name is not None:
            user.display_name = display_name.strip()
        if bio is not None:
            user.bio = bio.strip()
        if timezone is not None:
            user.timezone = timezone.strip()
        return user

    async def update_password_hash(self, *, user: User, password_hash: str) -> None:
        user.password_hash = password_hash

    async def update_settings(
        self,
        *,
        settings_row: UserSettings,
        default_provider: str | None = None,
        default_model: str | None = None,
        system_prompt: str | None = None,
        encrypted_api_keys: dict[str, str] | None = None,
        theme_prefs: dict[str, Any] | None = None,
        privacy_prefs: dict[str, Any] | None = None,
    ) -> UserSettings:
        if default_provider is not None:
            settings_row.default_provider = default_provider.strip()
        if default_model is not None:
            settings_row.default_model = default_model.strip()
        if system_prompt is not None:
            settings_row.system_prompt = system_prompt
        if encrypted_api_keys is not None:
            settings_row.encrypted_api_keys = encrypted_api_keys
        if theme_prefs is not None:
            settings_row.theme_prefs = {**settings_row.theme_prefs, **theme_prefs}
        if privacy_prefs is not None:
            settings_row.privacy_prefs = {**settings_row.privacy_prefs, **privacy_prefs}
        return settings_row


class InMemoryDashboardRepo:
    """In-memory Command Center repository matching DashboardRepoProtocol."""

    def __init__(
        self,
        auth_repo: InMemoryAuthRepo,
        audit_repo: InMemoryAuditRepo,
    ) -> None:
        self._auth = auth_repo
        self._audit = audit_repo
        self.pending_tasks_by_user: dict[UUID, list[PendingTaskItem]] = {}
        self.stats_overrides: dict[UUID, DashboardStats] = {}

    async def get_stats(self, *, user_id: UUID) -> DashboardStats:
        if user_id in self.stats_overrides:
            return self.stats_overrides[user_id]
        pending = len(self.pending_tasks_by_user.get(user_id, []))
        return DashboardStats(
            tasks_total=pending,
            tasks_pending=pending,
            tasks_completed_7d=0,
            active_projects=0,
            notes_count=0,
            documents_count=0,
            conversations_count=0,
            active_workflows=0,
        )

    async def get_pending_tasks(self, *, user_id: UUID, limit: int = 6) -> list[PendingTaskItem]:
        return self.pending_tasks_by_user.get(user_id, [])[:limit]

    async def get_recent_conversations(
        self, *, user_id: UUID, limit: int = 5
    ) -> list[RecentConversationItem]:
        return []

    async def get_recent_documents(
        self, *, user_id: UUID, limit: int = 5
    ) -> list[RecentDocumentItem]:
        return []

    async def get_recent_activities(self, *, user_id: UUID, limit: int = 8) -> list[ActivityLog]:
        return await self._audit.list_recent(user_id=user_id, limit=limit)

    async def get_ai_defaults(self, *, user_id: UUID) -> tuple[str, str]:
        row = self._auth.settings.get(user_id)
        if row is None:
            return ("mock", "nexus-mock-v1")
        return (row.default_provider, row.default_model)


class InMemoryTasksRepo:
    """In-memory Projects & Tasks repository matching TasksRepoProtocol."""

    def __init__(self) -> None:
        self.projects: dict[UUID, Project] = {}
        self.tasks: dict[UUID, Task] = {}

    async def list_projects(self, *, user_id: UUID) -> list[tuple[Project, int, int]]:
        user_projects = [p for p in self.projects.values() if p.user_id == user_id]
        user_projects.sort(key=lambda p: p.created_at, reverse=True)
        out: list[tuple[Project, int, int]] = []
        for p in user_projects:
            proj_tasks = [
                t for t in self.tasks.values() if t.user_id == user_id and t.project_id == p.id
            ]
            completed = sum(1 for t in proj_tasks if t.status == "done")
            out.append((p, len(proj_tasks), completed))
        return out

    async def get_project(self, *, user_id: UUID, project_id: UUID) -> Project | None:
        p = self.projects.get(project_id)
        return p if p and p.user_id == user_id else None

    async def create_project(
        self, *, user_id: UUID, name: str, description: str | None, color: str
    ) -> Project:
        now = datetime.now(UTC)
        p = Project(
            id=uuid4(),
            user_id=user_id,
            name=name.strip(),
            description=description.strip() if description else None,
            color=color,
            status="active",
            created_at=now,
            updated_at=now,
        )
        self.projects[p.id] = p
        return p

    async def update_project(
        self,
        *,
        project: Project,
        name: str | None = None,
        description: str | None = None,
        color: str | None = None,
        status: str | None = None,
    ) -> Project:
        if name is not None:
            project.name = name.strip()
        if description is not None:
            project.description = description.strip() or None
        if color is not None:
            project.color = color
        if status is not None:
            project.status = status
        project.updated_at = datetime.now(UTC)
        return project

    async def delete_project(self, *, project: Project) -> None:
        self.projects.pop(project.id, None)

    async def list_tasks(
        self,
        *,
        user_id: UUID,
        status: str | None = None,
        priority: str | None = None,
        project_id: UUID | None = None,
        search: str | None = None,
    ) -> list[Task]:
        items = [t for t in self.tasks.values() if t.user_id == user_id]
        if status is not None:
            items = [t for t in items if t.status == status]
        if priority is not None:
            items = [t for t in items if t.priority == priority]
        if project_id is not None:
            items = [t for t in items if t.project_id == project_id]
        if search:
            q = search.strip().lower()
            items = [t for t in items if q in t.title.lower()]
        items.sort(key=lambda t: (t.position, -t.created_at.timestamp()))
        return items

    async def get_task(self, *, user_id: UUID, task_id: UUID) -> Task | None:
        t = self.tasks.get(task_id)
        return t if t and t.user_id == user_id else None

    async def create_task(
        self,
        *,
        user_id: UUID,
        title: str,
        description: str | None,
        project_id: UUID | None,
        status: str,
        priority: str,
        due_date: datetime | None,
    ) -> Task:
        now = datetime.now(UTC)
        t = Task(
            id=uuid4(),
            user_id=user_id,
            project_id=project_id,
            title=title.strip(),
            description=description.strip() if description else None,
            status=status,
            priority=priority,
            due_date=due_date,
            position=0,
            completed_at=now if status == "done" else None,
            created_at=now,
            updated_at=now,
        )
        self.tasks[t.id] = t
        return t

    async def update_task(
        self,
        *,
        task: Task,
        title: str | None = None,
        description: str | None = None,
        project_id: UUID | None = None,
        update_project_id: bool = False,
        status: str | None = None,
        priority: str | None = None,
        due_date: datetime | None = None,
        update_due_date: bool = False,
        position: int | None = None,
    ) -> Task:
        if title is not None:
            task.title = title.strip()
        if description is not None:
            task.description = description.strip() or None
        if update_project_id:
            task.project_id = project_id
        if status is not None:
            task.status = status
            task.completed_at = datetime.now(UTC) if status == "done" else None
        if priority is not None:
            task.priority = priority
        if update_due_date:
            task.due_date = due_date
        if position is not None:
            task.position = position
        task.updated_at = datetime.now(UTC)
        return task

    async def delete_task(self, *, task: Task) -> None:
        self.tasks.pop(task.id, None)


class InMemoryMemoryRepo:
    """In-memory Neural Memory repository matching MemoryRepoProtocol."""

    def __init__(self) -> None:
        self.notes: dict[UUID, Note] = {}
        self.tags: dict[UUID, Tag] = {}

    async def list_tags(self, *, user_id: UUID) -> list[Tag]:
        items = [t for t in self.tags.values() if t.user_id == user_id]
        items.sort(key=lambda t: t.name)
        return items

    async def _upsert_tags(self, *, user_id: UUID, names: list[str]) -> list[Tag]:
        cleaned = list(dict.fromkeys(n.strip().lower() for n in names if n.strip()))
        existing = {t.name: t for t in self.tags.values() if t.user_id == user_id}
        now = datetime.now(UTC)
        out: list[Tag] = []
        for name in cleaned:
            tag = existing.get(name)
            if tag is None:
                tag = Tag(
                    id=uuid4(),
                    user_id=user_id,
                    name=name,
                    color="#A855F7",
                    created_at=now,
                    updated_at=now,
                )
                self.tags[tag.id] = tag
            out.append(tag)
        return out

    async def list_notes(
        self,
        *,
        user_id: UUID,
        category: str | None = None,
        tag_name: str | None = None,
        query: str | None = None,
    ) -> list[Note]:
        items = [n for n in self.notes.values() if n.user_id == user_id]
        if category:
            items = [n for n in items if n.category == category]
        if tag_name:
            target = tag_name.strip().lower()
            items = [n for n in items if any(t.name == target for t in n.tags)]
        if query and query.strip():
            q = query.strip().lower()
            items = [n for n in items if q in n.title.lower() or q in n.content.lower()]
        items.sort(key=lambda n: (n.is_pinned, n.updated_at), reverse=True)
        return items

    async def get_note(self, *, user_id: UUID, note_id: UUID) -> Note | None:
        n = self.notes.get(note_id)
        return n if n and n.user_id == user_id else None

    async def create_note(
        self,
        *,
        user_id: UUID,
        title: str,
        content: str,
        category: str,
        is_pinned: bool,
        tag_names: list[str],
    ) -> Note:
        now = datetime.now(UTC)
        tags = await self._upsert_tags(user_id=user_id, names=tag_names)
        note = Note(
            id=uuid4(),
            user_id=user_id,
            title=title.strip(),
            content=content,
            category=category.strip(),
            is_pinned=is_pinned,
            tags=tags,
            created_at=now,
            updated_at=now,
        )
        self.notes[note.id] = note
        return note

    async def update_note(
        self,
        *,
        note: Note,
        user_id: UUID,
        title: str | None = None,
        content: str | None = None,
        category: str | None = None,
        is_pinned: bool | None = None,
        tag_names: list[str] | None = None,
    ) -> Note:
        if title is not None:
            note.title = title.strip()
        if content is not None:
            note.content = content
        if category is not None:
            note.category = category.strip()
        if is_pinned is not None:
            note.is_pinned = is_pinned
        if tag_names is not None:
            note.tags = await self._upsert_tags(user_id=user_id, names=tag_names)
        note.updated_at = datetime.now(UTC)
        return note

    async def delete_note(self, *, note: Note) -> None:
        self.notes.pop(note.id, None)

    async def set_note_embedding(
        self, *, note: Note, embedding: list[float], embedding_model: str
    ) -> Note:
        note.embedding = embedding
        note.embedding_model = embedding_model
        return note

    async def list_notes_for_user(self, *, user_id: UUID) -> list[Note]:
        return await self.list_notes(user_id=user_id)

    async def list_chunks_for_user(
        self, *, user_id: UUID, document_id: UUID | None = None
    ) -> list[tuple[DocumentChunk, Document]]:
        return []


class InMemorySearchRepo:
    """In-memory cross-module search repository matching SearchRepoProtocol."""

    def __init__(self, tasks_repo: InMemoryTasksRepo, memory_repo: InMemoryMemoryRepo) -> None:
        self._tasks = tasks_repo
        self._memory = memory_repo

    async def search(
        self, *, user_id: UUID, query: str, limit_per_type: int = 5
    ) -> list[GlobalSearchItem]:
        q = query.strip().lower()
        results: list[GlobalSearchItem] = []
        for t in self._tasks.tasks.values():
            if t.user_id == user_id and q in t.title.lower():
                results.append(
                    GlobalSearchItem(
                        id=t.id,
                        item_type="task",
                        title=t.title,
                        subtitle=f"Task • {t.status} • {t.priority}",
                        target_path="/tasks",
                    )
                )
        for n in self._memory.notes.values():
            if n.user_id == user_id and (q in n.title.lower() or q in n.content.lower()):
                results.append(
                    GlobalSearchItem(
                        id=n.id,
                        item_type="note",
                        title=n.title,
                        subtitle=f"Neural Note • {n.category}",
                        target_path="/memory",
                    )
                )
        return results[: limit_per_type * 2]


class InMemoryVaultRepo:
    """In-memory Data Vault repository matching VaultRepoProtocol."""

    def __init__(self) -> None:
        self.documents: dict[UUID, Document] = {}
        self.chunks: dict[UUID, list[DocumentChunk]] = {}

    async def list_documents(
        self, *, user_id: UUID, folder: str | None = None, query: str | None = None
    ) -> list[Document]:
        items = [d for d in self.documents.values() if d.user_id == user_id]
        if folder and folder != "all":
            items = [d for d in items if d.folder == folder]
        if query and query.strip():
            q = query.strip().lower()
            items = [d for d in items if q in d.original_filename.lower() or q in d.folder.lower()]
        items.sort(key=lambda d: d.created_at, reverse=True)
        return items

    async def get_document(self, *, user_id: UUID, document_id: UUID) -> Document | None:
        d = self.documents.get(document_id)
        return d if d and d.user_id == user_id else None

    async def create_document(
        self,
        *,
        user_id: UUID,
        filename: str,
        original_filename: str,
        mime_type: str,
        size_bytes: int,
        storage_key: str,
        folder: str,
    ) -> Document:
        now = datetime.now(UTC)
        doc = Document(
            id=uuid4(),
            user_id=user_id,
            filename=filename,
            original_filename=original_filename,
            mime_type=mime_type,
            size_bytes=size_bytes,
            storage_key=storage_key,
            folder=folder,
            status="pending",
            extracted_metadata={},
            error_message=None,
            created_at=now,
            updated_at=now,
        )
        self.documents[doc.id] = doc
        self.chunks[doc.id] = []
        return doc

    async def mark_indexed(
        self,
        *,
        doc: Document,
        metadata: dict[str, object],
        chunks: list[tuple[int, str, list[float], str]],
    ) -> Document:
        now = datetime.now(UTC)
        doc.status = "indexed"
        doc.extracted_metadata = dict(metadata)
        doc.error_message = None
        doc.updated_at = now
        self.chunks[doc.id] = [
            DocumentChunk(
                id=uuid4(),
                document_id=doc.id,
                user_id=doc.user_id,
                chunk_index=idx,
                content=text,
                token_count=len(text.split()),
                metadata_json={},
                embedding=vec,
                embedding_model=model,
                created_at=now,
                updated_at=now,
            )
            for idx, text, vec, model in chunks
        ]
        return doc

    async def mark_failed(self, *, doc: Document, error_message: str) -> Document:
        doc.status = "failed"
        doc.error_message = error_message
        return doc

    async def list_chunks_for_document(
        self, *, user_id: UUID, document_id: UUID
    ) -> list[DocumentChunk]:
        return [c for c in self.chunks.get(document_id, []) if c.user_id == user_id]

    async def list_chunks_for_user(
        self, *, user_id: UUID, document_id: UUID | None = None
    ) -> list[tuple[DocumentChunk, Document]]:
        out: list[tuple[DocumentChunk, Document]] = []
        for doc_id, chunk_list in self.chunks.items():
            if document_id is not None and doc_id != document_id:
                continue
            doc = self.documents.get(doc_id)
            if doc and doc.user_id == user_id:
                for c in chunk_list:
                    out.append((c, doc))
        return out

    async def delete_document(self, *, doc: Document) -> None:
        self.documents.pop(doc.id, None)
        self.chunks.pop(doc.id, None)


class InMemoryAutomationRepo:
    """In-memory Automation Studio repository matching AutomationRepoProtocol."""

    def __init__(self) -> None:
        self.workflows: dict[UUID, Workflow] = {}
        self.runs: dict[UUID, WorkflowRun] = {}

    async def list_workflows(self, *, user_id: UUID) -> list[Workflow]:
        items = [w for w in self.workflows.values() if w.user_id == user_id]
        items.sort(key=lambda w: w.updated_at, reverse=True)
        return items

    async def get_workflow(self, *, user_id: UUID, workflow_id: UUID) -> Workflow | None:
        w = self.workflows.get(workflow_id)
        return w if w and w.user_id == user_id else None

    async def create_workflow(
        self,
        *,
        user_id: UUID,
        name: str,
        description: str | None,
        trigger_type: str,
        schedule_cron: str | None,
        is_active: bool,
        nodes: list[dict[str, Any]],
        edges: list[dict[str, Any]],
    ) -> Workflow:
        now = datetime.now(UTC)
        wf = Workflow(
            id=uuid4(),
            user_id=user_id,
            name=name.strip(),
            description=description.strip() if description else None,
            trigger_type=trigger_type,
            schedule_cron=schedule_cron,
            is_active=is_active,
            nodes=nodes,
            edges=edges,
            created_at=now,
            updated_at=now,
        )
        self.workflows[wf.id] = wf
        return wf

    async def update_workflow(
        self,
        *,
        wf: Workflow,
        name: str | None = None,
        description: str | None = None,
        trigger_type: str | None = None,
        schedule_cron: str | None = None,
        is_active: bool | None = None,
        nodes: list[dict[str, Any]] | None = None,
        edges: list[dict[str, Any]] | None = None,
    ) -> Workflow:
        if name is not None:
            wf.name = name.strip()
        if description is not None:
            wf.description = description.strip() or None
        if trigger_type is not None:
            wf.trigger_type = trigger_type
        if schedule_cron is not None:
            wf.schedule_cron = schedule_cron
        if is_active is not None:
            wf.is_active = is_active
        if nodes is not None:
            wf.nodes = nodes
        if edges is not None:
            wf.edges = edges
        wf.updated_at = datetime.now(UTC)
        return wf

    async def delete_workflow(self, *, wf: Workflow) -> None:
        self.workflows.pop(wf.id, None)

    async def create_run(
        self, *, workflow: Workflow, user_id: UUID, trigger_source: str
    ) -> WorkflowRun:
        now = datetime.now(UTC)
        run = WorkflowRun(
            id=uuid4(),
            workflow_id=workflow.id,
            user_id=user_id,
            status="running",
            trigger_source=trigger_source,
            started_at=now,
            finished_at=None,
            error_message=None,
            context={},
            logs=[],
            created_at=now,
            updated_at=now,
        )
        self.runs[run.id] = run
        return run

    async def finalize_run(
        self,
        *,
        run: WorkflowRun,
        status: str,
        context: dict[str, Any],
        logs: list[dict[str, Any]],
        error_message: str | None = None,
    ) -> WorkflowRun:
        now = datetime.now(UTC)
        run.status = status
        run.finished_at = now
        run.context = context
        run.error_message = error_message
        run.logs = [
            WorkflowLog(
                id=uuid4(),
                run_id=run.id,
                user_id=run.user_id,
                node_id=str(entry["node_id"]),
                node_type=str(entry["node_type"]),
                status=str(entry["status"]),
                input_data=dict(entry.get("input_data", {})),
                output_data=dict(entry.get("output_data", {})),
                error_message=entry.get("error_message"),
                duration_ms=int(entry.get("duration_ms", 0)),
                created_at=now,
                updated_at=now,
            )
            for entry in logs
        ]
        return run

    async def list_runs(self, *, user_id: UUID, workflow_id: UUID) -> list[WorkflowRun]:
        items = [
            r for r in self.runs.values() if r.workflow_id == workflow_id and r.user_id == user_id
        ]
        items.sort(key=lambda r: r.created_at, reverse=True)
        return items


class InMemoryAIChatRepo:
    """In-memory AI Conversation & Message repository matching AIChatRepoProtocol."""

    def __init__(self) -> None:
        self.conversations: dict[UUID, Conversation] = {}
        self.messages: dict[UUID, list[Message]] = {}

    async def list_conversations(self, *, user_id: UUID) -> list[Conversation]:
        items = [
            c for c in self.conversations.values() if c.user_id == user_id and not c.is_archived
        ]
        items.sort(key=lambda c: (c.is_pinned, c.updated_at), reverse=True)
        return items

    async def get_conversation(
        self, *, user_id: UUID, conversation_id: UUID
    ) -> Conversation | None:
        c = self.conversations.get(conversation_id)
        return c if c and c.user_id == user_id else None

    async def create_conversation(
        self,
        *,
        user_id: UUID,
        title: str,
        provider: str,
        model: str,
        system_prompt: str | None,
    ) -> Conversation:
        now = datetime.now(UTC)
        conv = Conversation(
            id=uuid4(),
            user_id=user_id,
            title=title.strip(),
            provider=provider.strip().lower(),
            model=model.strip(),
            system_prompt=system_prompt,
            is_pinned=False,
            is_archived=False,
            created_at=now,
            updated_at=now,
        )
        self.conversations[conv.id] = conv
        self.messages[conv.id] = []
        return conv

    async def update_conversation(
        self,
        *,
        conv: Conversation,
        title: str | None = None,
        provider: str | None = None,
        model: str | None = None,
        is_pinned: bool | None = None,
        is_archived: bool | None = None,
    ) -> Conversation:
        if title is not None:
            conv.title = title.strip()
        if provider is not None:
            conv.provider = provider.strip().lower()
        if model is not None:
            conv.model = model.strip()
        if is_pinned is not None:
            conv.is_pinned = is_pinned
        if is_archived is not None:
            conv.is_archived = is_archived
        conv.updated_at = datetime.now(UTC)
        return conv

    async def delete_conversation(self, *, conv: Conversation) -> None:
        self.conversations.pop(conv.id, None)
        self.messages.pop(conv.id, None)

    async def list_messages(self, *, user_id: UUID, conversation_id: UUID) -> list[Message]:
        return [m for m in self.messages.get(conversation_id, []) if m.user_id == user_id]

    async def create_message(
        self,
        *,
        conversation: Conversation,
        user_id: UUID,
        role: str,
        content: str,
        tool_calls: list[dict[str, Any]] | None = None,
        citations: list[dict[str, Any]] | None = None,
        token_usage: dict[str, Any] | None = None,
    ) -> Message:
        now = datetime.now(UTC)
        msg = Message(
            id=uuid4(),
            conversation_id=conversation.id,
            user_id=user_id,
            role=role,
            content=content,
            tool_calls=tool_calls or [],
            citations=citations or [],
            token_usage=token_usage or {},
            created_at=now,
            updated_at=now,
        )
        self.messages.setdefault(conversation.id, []).append(msg)
        conversation.updated_at = now
        return msg

    async def update_message_tool_calls(
        self, *, message: Message, tool_calls: list[dict[str, Any]]
    ) -> Message:
        message.tool_calls = tool_calls
        return message
