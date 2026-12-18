export interface ApiErrorPayload {
  error: {
    code: string;
    message: string;
    details?: Record<string, unknown>;
    request_id?: string;
  };
}

export interface UserSummary {
  id: string;
  email: string;
  username: string;
  display_name: string;
  bio: string | null;
  timezone: string;
  role: string;
  created_at: string;
}

export interface AuthTokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user: UserSummary;
}

export interface SessionRead {
  id: string;
  user_agent: string | null;
  ip_address: string | null;
  expires_at: string;
  last_used_at: string | null;
  revoked_at: string | null;
  created_at: string;
  is_current: boolean;
}

export interface SettingsRead {
  default_provider: string;
  default_model: string;
  system_prompt: string | null;
  configured_api_keys: Record<string, string>;
  theme_prefs: {
    accent_intensity?: string;
    glassmorphism?: boolean;
    density?: string;
  };
  privacy_prefs: {
    audit_logging?: boolean;
    ai_include_notes?: boolean;
    ai_include_vault?: boolean;
  };
}

export interface ActivityLogRead {
  id: string;
  action: string;
  resource_type: string;
  resource_id: string | null;
  summary: string;
  metadata_json: Record<string, unknown>;
  ip_address: string | null;
  created_at: string;
}

export interface DashboardSummary {
  stats: {
    tasks_total: number;
    tasks_pending: number;
    tasks_completed_7d: number;
    active_projects: number;
    notes_count: number;
    documents_count: number;
    conversations_count: number;
    active_workflows: number;
  };
  pending_tasks: Array<{
    id: string;
    title: string;
    status: string;
    priority: string;
    due_date: string | null;
    project_id: string | null;
  }>;
  recent_conversations: Array<{
    id: string;
    title: string;
    provider: string;
    model: string;
    updated_at: string;
  }>;
  recent_documents: Array<{
    id: string;
    original_filename: string;
    mime_type: string;
    size_bytes: number;
    status: string;
    created_at: string;
  }>;
  recent_activities: ActivityLogRead[];
  system_status: {
    api_status: string;
    ai_provider: string;
    ai_model: string;
  };
}

export interface ReadinessStatus {
  status: string;
  postgres: string;
  redis: string;
  ai_default_provider: string;
  timestamp: string;
}

export type TaskStatus = "backlog" | "todo" | "in_progress" | "review" | "done";
export type TaskPriority = "low" | "medium" | "high" | "urgent";

export interface ProjectRead {
  id: string;
  name: string;
  description: string | null;
  color: string;
  status: string;
  total_tasks: number;
  completed_tasks: number;
  progress_pct: number;
  created_at: string;
  updated_at: string;
}

export interface TaskRead {
  id: string;
  project_id: string | null;
  title: string;
  description: string | null;
  status: TaskStatus;
  priority: TaskPriority;
  due_date: string | null;
  position: number;
  completed_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface TagRead {
  id: string;
  name: string;
  color: string;
}

export interface NoteRead {
  id: string;
  title: string;
  content: string;
  category: string;
  is_pinned: boolean;
  tags: TagRead[];
  created_at: string;
  updated_at: string;
}

export interface GlobalSearchItem {
  id: string;
  item_type: "task" | "project" | "note" | "document" | "conversation" | "workflow";
  title: string;
  subtitle: string;
  target_path: string;
}

export interface GlobalSearchResponse {
  query: string;
  results: GlobalSearchItem[];
}

export interface ConversationRead {
  id: string;
  title: string;
  provider: string;
  model: string;
  system_prompt: string | null;
  is_pinned: boolean;
  is_archived: boolean;
  created_at: string;
  updated_at: string;
}

export interface ToolCallItem {
  id: string;
  name: string;
  arguments: Record<string, unknown>;
  requires_confirmation: boolean;
  status: "pending_confirmation" | "executed" | "rejected" | "pending";
  result: Record<string, unknown>;
}

export interface CitationItem {
  source_type: string;
  source_id: string;
  title: string;
  excerpt: string;
  score: number;
}

export interface MessageRead {
  id: string;
  conversation_id: string;
  role: "user" | "assistant" | "system";
  content: string;
  tool_calls: ToolCallItem[];
  citations: CitationItem[];
  token_usage: Record<string, number>;
  created_at: string;
}

export interface SemanticSearchHit {
  note: NoteRead;
  score: number;
}

export interface KnowledgeGraphNode {
  id: string;
  node_type: "note" | "tag";
  label: string;
  category: string | null;
}

export interface KnowledgeGraphEdge {
  source: string;
  target: string;
  relation: string;
  weight: number;
}

export interface KnowledgeGraphResponse {
  nodes: KnowledgeGraphNode[];
  edges: KnowledgeGraphEdge[];
}

export interface DocumentRead {
  id: string;
  filename: string;
  original_filename: string;
  mime_type: string;
  size_bytes: number;
  folder: string;
  status: "pending" | "indexed" | "failed";
  extracted_metadata: Record<string, unknown>;
  error_message: string | null;
  created_at: string;
  updated_at: string;
}

export interface DocumentChunkRead {
  id: string;
  chunk_index: number;
  content: string;
  token_count: number;
}

export interface DocumentDetailResponse {
  document: DocumentRead;
  chunks: DocumentChunkRead[];
  preview_text: string;
}

export interface DocumentCitation {
  document_id: string;
  title: string;
  excerpt: string;
  score: number;
}

export interface DocumentAskResponse {
  answer: string;
  citations: DocumentCitation[];
}

export interface NodeTypeRead {
  node_type: string;
  label: string;
  category: string;
  description: string;
  config_schema: Record<string, unknown>;
}

export interface WorkflowNodeDef {
  id: string;
  type: string;
  config: Record<string, unknown>;
}

export interface WorkflowEdgeDef {
  source: string;
  target: string;
  sourceHandle?: string;
}

export interface WorkflowRead {
  id: string;
  name: string;
  description: string | null;
  trigger_type: "manual" | "schedule";
  schedule_cron: string | null;
  is_active: boolean;
  nodes: WorkflowNodeDef[];
  edges: WorkflowEdgeDef[];
  created_at: string;
  updated_at: string;
}

export interface WorkflowLogRead {
  id: string;
  run_id: string;
  node_id: string;
  node_type: string;
  status: string;
  input_data: Record<string, unknown>;
  output_data: Record<string, unknown>;
  error_message: string | null;
  duration_ms: number;
  created_at: string;
}

export interface WorkflowRunRead {
  id: string;
  workflow_id: string;
  status: string;
  trigger_source: string;
  started_at: string | null;
  finished_at: string | null;
  error_message: string | null;
  context: Record<string, unknown>;
  created_at: string;
  logs: WorkflowLogRead[];
}
