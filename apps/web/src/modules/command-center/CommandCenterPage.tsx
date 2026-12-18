import { useQuery } from "@tanstack/react-query";
import {
  Activity,
  Bot,
  Brain,
  CheckCircle2,
  FileText,
  FolderKanban,
  Plus,
  Server,
  Upload,
  Workflow,
} from "lucide-react";
import { useNavigate } from "react-router-dom";

import { EmptyState } from "@/components/feedback/EmptyState";
import { ErrorPanel } from "@/components/feedback/ErrorPanel";
import { LoadingSkeleton } from "@/components/feedback/LoadingSkeleton";
import { GlassCard } from "@/components/ui/GlassCard";
import { NeonButton } from "@/components/ui/NeonButton";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { apiRequest } from "@/core/api/client";
import { useAuthStore } from "@/core/stores/authStore";
import type { DashboardSummary, ReadinessStatus } from "@/core/types/api";

/** Personalized NEXUS.OS Command Center cockpit backed by live API telemetry. */
export function CommandCenterPage() {
  const navigate = useNavigate();
  const user = useAuthStore((s) => s.user);

  const dashboardQuery = useQuery({
    queryKey: ["dashboard-summary"],
    queryFn: () => apiRequest<DashboardSummary>("/dashboard"),
  });

  const readinessQuery = useQuery({
    queryKey: ["health-ready"],
    queryFn: () => apiRequest<ReadinessStatus>("/health/ready", { skipAuth: true }),
  });

  if (dashboardQuery.isLoading) {
    return (
      <div className="space-y-6">
        <GlassCard>
          <LoadingSkeleton lines={3} />
        </GlassCard>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {Array.from({ length: 4 }).map((_, i) => (
            <GlassCard key={i}>
              <LoadingSkeleton lines={2} />
            </GlassCard>
          ))}
        </div>
      </div>
    );
  }

  if (dashboardQuery.isError || !dashboardQuery.data) {
    return (
      <ErrorPanel
        title="Command Center Telemetry Unavailable"
        message="Unable to load dashboard metrics from NEXUS.OS API."
        onRetry={() => dashboardQuery.refetch()}
      />
    );
  }

  const { stats, pending_tasks, recent_conversations, recent_documents, recent_activities, system_status } =
    dashboardQuery.data;

  const ready = readinessQuery.data;

  const metricCards = [
    {
      label: "Pending Tasks",
      value: stats.tasks_pending,
      sub: `${stats.tasks_completed_7d} completed (7d)`,
      icon: CheckCircle2,
      path: "/tasks",
    },
    {
      label: "Neural Notes",
      value: stats.notes_count,
      sub: `${stats.active_projects} active projects`,
      icon: Brain,
      path: "/memory",
    },
    {
      label: "Vault Documents",
      value: stats.documents_count,
      sub: "Indexed knowledge assets",
      icon: FileText,
      path: "/vault",
    },
    {
      label: "AI & Automations",
      value: stats.conversations_count,
      sub: `${stats.active_workflows} active workflows`,
      icon: Workflow,
      path: "/automation",
    },
  ];

  return (
    <div className="space-y-6">
      <GlassCard accent>
        <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <p className="font-mono text-xs uppercase tracking-[0.2em] text-[#C084FC]">
              OPERATOR COCKPIT // LIVE TELEMETRY
            </p>
            <h2 className="mt-1 text-2xl font-semibold text-[#F5F3FF]">
              Welcome back, {user?.display_name ?? "Operator"}
            </h2>
            <p className="mt-1 text-sm text-[#9693A7]">
              Active AI Runtime:{" "}
              <span className="font-mono text-[#F5F3FF]">
                {system_status.ai_provider}/{system_status.ai_model}
              </span>
            </p>
          </div>

          <div className="flex flex-wrap gap-2">
            <NeonButton size="sm" onClick={() => navigate("/tasks?action=new")}>
              <Plus className="h-3.5 w-3.5" />
              New Task
            </NeonButton>
            <NeonButton
              size="sm"
              variant="secondary"
              onClick={() => navigate("/memory?action=new")}
            >
              <Brain className="h-3.5 w-3.5" />
              New Note
            </NeonButton>
            <NeonButton
              size="sm"
              variant="secondary"
              onClick={() => navigate("/ai")}
            >
              <Bot className="h-3.5 w-3.5" />
              NEXUS AI
            </NeonButton>
            <NeonButton
              size="sm"
              variant="secondary"
              onClick={() => navigate("/vault")}
            >
              <Upload className="h-3.5 w-3.5" />
              Upload Doc
            </NeonButton>
          </div>
        </div>
      </GlassCard>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {metricCards.map((card) => {
          const Icon = card.icon;
          return (
            <GlassCard
              key={card.label}
              interactive
              className="cursor-pointer"
              onClick={() => navigate(card.path)}
            >
              <div className="flex items-center justify-between">
                <p className="text-xs font-medium uppercase tracking-wider text-[#9693A7]">
                  {card.label}
                </p>
                <Icon className="h-4 w-4 text-[#C084FC]" />
              </div>
              <p className="mt-2 text-3xl font-semibold text-[#F5F3FF]">
                {card.value}
              </p>
              <p className="mt-1 text-xs text-[#9693A7]">{card.sub}</p>
            </GlassCard>
          );
        })}
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <GlassCard>
          <div className="mb-4 flex items-center justify-between">
            <div className="flex items-center gap-2 text-sm font-semibold text-[#F5F3FF]">
              <FolderKanban className="h-4 w-4 text-[#C084FC]" />
              Pending Tasks
            </div>
            <NeonButton
              size="sm"
              variant="ghost"
              onClick={() => navigate("/tasks")}
            >
              View All
            </NeonButton>
          </div>
          {pending_tasks.length === 0 ? (
            <EmptyState
              title="No pending tasks"
              description="Capture your next milestone or deliverable in Task Manager."
              actionLabel="Create Task"
              onAction={() => navigate("/tasks?action=new")}
            />
          ) : (
            <ul className="space-y-2.5">
              {pending_tasks.map((task) => (
                <li
                  key={task.id}
                  className="flex items-center justify-between gap-3 rounded-xl border border-[#29263A] bg-[#10101A] px-3.5 py-2.5"
                >
                  <span className="truncate text-sm text-[#F5F3FF]">
                    {task.title}
                  </span>
                  <StatusBadge
                    tone={
                      task.priority === "urgent" || task.priority === "high"
                        ? "warning"
                        : "neutral"
                    }
                  >
                    {task.priority.toUpperCase()}
                  </StatusBadge>
                </li>
              ))}
            </ul>
          )}
        </GlassCard>

        <GlassCard>
          <div className="mb-4 flex items-center justify-between">
            <div className="flex items-center gap-2 text-sm font-semibold text-[#F5F3FF]">
              <Bot className="h-4 w-4 text-[#C084FC]" />
              Recent AI Activity
            </div>
            <NeonButton
              size="sm"
              variant="ghost"
              onClick={() => navigate("/ai")}
            >
              Open Chat
            </NeonButton>
          </div>
          {recent_conversations.length === 0 ? (
            <EmptyState
              title="No AI conversations yet"
              description="Start a streaming conversation with RAG and controlled tools."
              actionLabel="Launch NEXUS AI"
              onAction={() => navigate("/ai")}
            />
          ) : (
            <ul className="space-y-2.5">
              {recent_conversations.map((conv) => (
                <li
                  key={conv.id}
                  className="flex items-center justify-between gap-3 rounded-xl border border-[#29263A] bg-[#10101A] px-3.5 py-2.5"
                >
                  <span className="truncate text-sm text-[#F5F3FF]">
                    {conv.title}
                  </span>
                  <StatusBadge tone="purple">{conv.provider}</StatusBadge>
                </li>
              ))}
            </ul>
          )}
        </GlassCard>

        <GlassCard>
          <div className="mb-4 flex items-center justify-between">
            <div className="flex items-center gap-2 text-sm font-semibold text-[#F5F3FF]">
              <FileText className="h-4 w-4 text-[#C084FC]" />
              Recent Documents
            </div>
            <NeonButton
              size="sm"
              variant="ghost"
              onClick={() => navigate("/vault")}
            >
              Open Vault
            </NeonButton>
          </div>
          {recent_documents.length === 0 ? (
            <EmptyState
              title="Data Vault is empty"
              description="Upload PDF, DOCX, Markdown, or TXT files for AI document intelligence."
              actionLabel="Upload Document"
              onAction={() => navigate("/vault")}
            />
          ) : (
            <ul className="space-y-2.5">
              {recent_documents.map((doc) => (
                <li
                  key={doc.id}
                  className="flex items-center justify-between gap-3 rounded-xl border border-[#29263A] bg-[#10101A] px-3.5 py-2.5"
                >
                  <span className="truncate text-sm text-[#F5F3FF]">
                    {doc.original_filename}
                  </span>
                  <StatusBadge
                    tone={doc.status === "indexed" ? "success" : "info"}
                  >
                    {doc.status.toUpperCase()}
                  </StatusBadge>
                </li>
              ))}
            </ul>
          )}
        </GlassCard>

        <GlassCard>
          <div className="mb-4 flex items-center gap-2 text-sm font-semibold text-[#F5F3FF]">
            <Activity className="h-4 w-4 text-[#C084FC]" />
            Recent Activity Log
          </div>
          {recent_activities.length === 0 ? (
            <p className="text-sm text-[#9693A7]">
              No audit events recorded yet.
            </p>
          ) : (
            <ul className="space-y-2">
              {recent_activities.map((act) => (
                <li
                  key={act.id}
                  className="flex items-center justify-between gap-3 rounded-xl border border-[#29263A] bg-[#10101A] px-3.5 py-2 text-xs"
                >
                  <span className="truncate text-[#F5F3FF]">{act.summary}</span>
                  <span className="shrink-0 font-mono text-[#9693A7]">
                    {act.action}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </GlassCard>
      </div>

      <GlassCard className="flex flex-wrap items-center justify-between gap-4 py-3.5">
        <div className="flex items-center gap-2 text-xs font-mono text-[#9693A7]">
          <Server className="h-4 w-4 text-[#C084FC]" />
          SYSTEM STATUS
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <StatusBadge tone="success" pulse>
            API: {system_status.api_status.toUpperCase()}
          </StatusBadge>
          <StatusBadge
            tone={ready?.postgres === "connected" ? "success" : "warning"}
          >
            POSTGRES: {(ready?.postgres ?? "checking").toUpperCase()}
          </StatusBadge>
          <StatusBadge
            tone={ready?.redis === "connected" ? "success" : "warning"}
          >
            REDIS: {(ready?.redis ?? "checking").toUpperCase()}
          </StatusBadge>
        </div>
      </GlassCard>
    </div>
  );
}
