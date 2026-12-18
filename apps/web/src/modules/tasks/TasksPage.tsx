import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Calendar, FolderPlus, Plus, Trash2 } from "lucide-react";
import { useEffect, useMemo, useState, type FormEvent } from "react";
import { useSearchParams } from "react-router-dom";

import { EmptyState } from "@/components/feedback/EmptyState";
import { ErrorPanel } from "@/components/feedback/ErrorPanel";
import { LoadingSkeleton } from "@/components/feedback/LoadingSkeleton";
import { GlassCard } from "@/components/ui/GlassCard";
import { Input } from "@/components/ui/Input";
import { Modal } from "@/components/ui/Modal";
import { NeonButton } from "@/components/ui/NeonButton";
import { Select } from "@/components/ui/Select";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { Tabs } from "@/components/ui/Tabs";
import { Textarea } from "@/components/ui/Textarea";
import { apiRequest } from "@/core/api/client";
import type {
  ProjectRead,
  TaskPriority,
  TaskRead,
  TaskStatus,
} from "@/core/types/api";

type ViewMode = "kanban" | "list" | "calendar";

const STATUS_COLUMNS: Array<{ id: TaskStatus; label: string }> = [
  { id: "backlog", label: "Backlog" },
  { id: "todo", label: "To Do" },
  { id: "in_progress", label: "In Progress" },
  { id: "review", label: "Review" },
  { id: "done", label: "Done" },
];

const PRIORITY_TONE: Record<TaskPriority, "neutral" | "info" | "warning" | "danger"> = {
  low: "neutral",
  medium: "info",
  high: "warning",
  urgent: "danger",
};

/** Full Task & Project Manager with Kanban, List, and Calendar views. */
export function TasksPage() {
  const queryClient = useQueryClient();
  const [searchParams, setSearchParams] = useSearchParams();

  const [viewMode, setViewMode] = useState<ViewMode>("kanban");
  const [selectedProjectId, setSelectedProjectId] = useState<string>("all");
  const [priorityFilter, setPriorityFilter] = useState<string>("all");
  const [searchText, setSearchText] = useState("");

  const [taskModalOpen, setTaskModalOpen] = useState(false);
  const [projectModalOpen, setProjectModalOpen] = useState(false);

  const [taskTitle, setTaskTitle] = useState("");
  const [taskDesc, setTaskDesc] = useState("");
  const [taskPriority, setTaskPriority] = useState<TaskPriority>("medium");
  const [taskStatus, setTaskStatus] = useState<TaskStatus>("todo");
  const [taskProjectId, setTaskProjectId] = useState<string>("");
  const [taskDueDate, setTaskDueDate] = useState<string>("");

  const [projName, setProjName] = useState("");
  const [projDesc, setProjDesc] = useState("");
  const [projColor, setProjColor] = useState("#A855F7");

  useEffect(() => {
    if (searchParams.get("action") === "new") {
      setTaskModalOpen(true);
      searchParams.delete("action");
      setSearchParams(searchParams, { replace: true });
    }
  }, [searchParams, setSearchParams]);

  const projectsQuery = useQuery({
    queryKey: ["projects"],
    queryFn: () => apiRequest<ProjectRead[]>("/projects"),
  });

  const tasksQuery = useQuery({
    queryKey: ["tasks", selectedProjectId, priorityFilter, searchText],
    queryFn: () => {
      const params = new URLSearchParams();
      if (selectedProjectId !== "all") params.set("project_id", selectedProjectId);
      if (priorityFilter !== "all") params.set("priority", priorityFilter);
      if (searchText.trim()) params.set("search", searchText.trim());
      const qs = params.toString();
      return apiRequest<TaskRead[]>(qs ? `/tasks?${qs}` : "/tasks");
    },
  });

  const refreshAll = () => {
    queryClient.invalidateQueries({ queryKey: ["tasks"] });
    queryClient.invalidateQueries({ queryKey: ["projects"] });
    queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
  };

  const createProjectMutation = useMutation({
    mutationFn: () =>
      apiRequest<ProjectRead>("/projects", {
        method: "POST",
        body: { name: projName, description: projDesc || null, color: projColor },
      }),
    onSuccess: () => {
      setProjName("");
      setProjDesc("");
      setProjectModalOpen(false);
      refreshAll();
    },
  });

  const createTaskMutation = useMutation({
    mutationFn: () =>
      apiRequest<TaskRead>("/tasks", {
        method: "POST",
        body: {
          title: taskTitle,
          description: taskDesc || null,
          priority: taskPriority,
          status: taskStatus,
          project_id: taskProjectId || null,
          due_date: taskDueDate ? new Date(taskDueDate).toISOString() : null,
        },
      }),
    onSuccess: () => {
      setTaskTitle("");
      setTaskDesc("");
      setTaskDueDate("");
      setTaskModalOpen(false);
      refreshAll();
    },
  });

  const updateTaskMutation = useMutation({
    mutationFn: ({ id, status }: { id: string; status: TaskStatus }) =>
      apiRequest<TaskRead>(`/tasks/${id}`, {
        method: "PATCH",
        body: { status },
      }),
    onSuccess: refreshAll,
  });

  const deleteTaskMutation = useMutation({
    mutationFn: (id: string) =>
      apiRequest<void>(`/tasks/${id}`, { method: "DELETE" }),
    onSuccess: refreshAll,
  });

  const tasks = useMemo(() => tasksQuery.data ?? [], [tasksQuery.data]);
  const projects = useMemo(() => projectsQuery.data ?? [], [projectsQuery.data]);

  const tasksWithDeadlines = useMemo(
    () =>
      [...tasks]
        .filter((t) => t.due_date !== null)
        .sort(
          (a, b) =>
            new Date(a.due_date ?? 0).getTime() -
            new Date(b.due_date ?? 0).getTime(),
        ),
    [tasks],
  );

  const handleCreateProject = (e: FormEvent) => {
    e.preventDefault();
    createProjectMutation.mutate();
  };

  const handleCreateTask = (e: FormEvent) => {
    e.preventDefault();
    createTaskMutation.mutate();
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <h2 className="text-xl font-semibold text-[#F5F3FF]">
            Task &amp; Project Manager
          </h2>
          <p className="text-sm text-[#9693A7]">
            Organize projects, track completion progress, and switch between Kanban, List, and Calendar.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Tabs
            value={viewMode}
            onChange={setViewMode}
            items={[
              { id: "kanban", label: "Kanban" },
              { id: "list", label: "List" },
              { id: "calendar", label: "Calendar" },
            ]}
          />
          <NeonButton
            size="sm"
            variant="secondary"
            onClick={() => setProjectModalOpen(true)}
          >
            <FolderPlus className="h-4 w-4" />
            New Project
          </NeonButton>
          <NeonButton size="sm" onClick={() => setTaskModalOpen(true)}>
            <Plus className="h-4 w-4" />
            New Task
          </NeonButton>
        </div>
      </div>

      {projects.length > 0 ? (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <GlassCard
            interactive
            accent={selectedProjectId === "all"}
            className="cursor-pointer p-4"
            onClick={() => setSelectedProjectId("all")}
          >
            <p className="text-xs font-mono uppercase text-[#C084FC]">
              ALL WORKSPACE
            </p>
            <p className="mt-1 text-lg font-semibold text-[#F5F3FF]">
              {tasks.length} Tasks
            </p>
          </GlassCard>
          {projects.map((proj) => (
            <GlassCard
              key={proj.id}
              interactive
              accent={selectedProjectId === proj.id}
              className="cursor-pointer p-4"
              onClick={() => setSelectedProjectId(proj.id)}
            >
              <div className="flex items-center justify-between gap-2">
                <p className="truncate text-sm font-semibold text-[#F5F3FF]">
                  {proj.name}
                </p>
                <span className="font-mono text-xs text-[#C084FC]">
                  {proj.progress_pct}%
                </span>
              </div>
              <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-[#29263A]">
                <div
                  className="h-full rounded-full bg-[#A855F7] transition-all"
                  style={{ width: `${proj.progress_pct}%` }}
                />
              </div>
              <p className="mt-1.5 text-xs text-[#9693A7]">
                {proj.completed_tasks} / {proj.total_tasks} completed
              </p>
            </GlassCard>
          ))}
        </div>
      ) : null}

      <GlassCard className="flex flex-col gap-3 p-4 sm:flex-row sm:items-end">
        <div className="flex-1">
          <Input
            label="Search Tasks"
            value={searchText}
            onChange={(e) => setSearchText(e.target.value)}
            placeholder="Filter by title..."
          />
        </div>
        <div className="w-full sm:w-44">
          <Select
            label="Priority"
            value={priorityFilter}
            onChange={(e) => setPriorityFilter(e.target.value)}
            options={[
              { label: "All Priorities", value: "all" },
              { label: "Urgent", value: "urgent" },
              { label: "High", value: "high" },
              { label: "Medium", value: "medium" },
              { label: "Low", value: "low" },
            ]}
          />
        </div>
      </GlassCard>

      {tasksQuery.isLoading ? (
        <GlassCard>
          <LoadingSkeleton lines={5} />
        </GlassCard>
      ) : tasksQuery.isError ? (
        <ErrorPanel
          message="Could not load tasks from NEXUS.OS API."
          onRetry={() => tasksQuery.refetch()}
        />
      ) : tasks.length === 0 ? (
        <EmptyState
          title="No tasks match your filters"
          description="Create a task or adjust your project/priority filters to start tracking execution."
          actionLabel="Create Task"
          onAction={() => setTaskModalOpen(true)}
        />
      ) : viewMode === "kanban" ? (
        <div className="grid gap-4 md:grid-cols-3 xl:grid-cols-5">
          {STATUS_COLUMNS.map((col) => {
            const colTasks = tasks.filter((t) => t.status === col.id);
            return (
              <GlassCard key={col.id} className="flex flex-col gap-3 p-3.5">
                <div className="flex items-center justify-between border-b border-[#29263A] pb-2">
                  <span className="text-xs font-semibold uppercase tracking-wider text-[#F5F3FF]">
                    {col.label}
                  </span>
                  <StatusBadge tone="purple">{colTasks.length}</StatusBadge>
                </div>
                <div className="space-y-2.5">
                  {colTasks.map((task) => (
                    <div
                      key={task.id}
                      className="rounded-xl border border-[#29263A] bg-[#10101A] p-3"
                    >
                      <div className="flex items-start justify-between gap-2">
                        <p className="text-sm font-medium text-[#F5F3FF]">
                          {task.title}
                        </p>
                        <button
                          type="button"
                          aria-label={`Delete task ${task.title}`}
                          onClick={() => deleteTaskMutation.mutate(task.id)}
                          className="text-[#9693A7] hover:text-[#F87171]"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                      <div className="mt-2 flex items-center justify-between gap-2">
                        <StatusBadge tone={PRIORITY_TONE[task.priority]}>
                          {task.priority}
                        </StatusBadge>
                        <select
                          aria-label={`Status for ${task.title}`}
                          value={task.status}
                          onChange={(e) =>
                            updateTaskMutation.mutate({
                              id: task.id,
                              status: e.target.value as TaskStatus,
                            })
                          }
                          className="rounded border border-[#29263A] bg-[#08080D] px-1.5 py-0.5 text-[11px] text-[#F5F3FF]"
                        >
                          {STATUS_COLUMNS.map((s) => (
                            <option key={s.id} value={s.id}>
                              {s.label}
                            </option>
                          ))}
                        </select>
                      </div>
                    </div>
                  ))}
                </div>
              </GlassCard>
            );
          })}
        </div>
      ) : viewMode === "list" ? (
        <GlassCard className="overflow-x-auto p-0">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-[#29263A] bg-[#10101A] text-xs uppercase text-[#9693A7]">
              <tr>
                <th className="px-4 py-3">Title</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Priority</th>
                <th className="px-4 py-3">Due Date</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#29263A]">
              {tasks.map((task) => (
                <tr key={task.id} className="hover:bg-[#151521]/60">
                  <td className="px-4 py-3 font-medium text-[#F5F3FF]">
                    {task.title}
                  </td>
                  <td className="px-4 py-3">
                    <select
                      aria-label={`List status for ${task.title}`}
                      value={task.status}
                      onChange={(e) =>
                        updateTaskMutation.mutate({
                          id: task.id,
                          status: e.target.value as TaskStatus,
                        })
                      }
                      className="rounded border border-[#29263A] bg-[#10101A] px-2 py-1 text-xs text-[#F5F3FF]"
                    >
                      {STATUS_COLUMNS.map((s) => (
                        <option key={s.id} value={s.id}>
                          {s.label}
                        </option>
                      ))}
                    </select>
                  </td>
                  <td className="px-4 py-3">
                    <StatusBadge tone={PRIORITY_TONE[task.priority]}>
                      {task.priority}
                    </StatusBadge>
                  </td>
                  <td className="px-4 py-3 font-mono text-xs text-[#9693A7]">
                    {task.due_date
                      ? new Date(task.due_date).toLocaleDateString()
                      : "No deadline"}
                  </td>
                  <td className="px-4 py-3 text-right">
                    <NeonButton
                      size="sm"
                      variant="ghost"
                      aria-label={`Delete ${task.title}`}
                      onClick={() => deleteTaskMutation.mutate(task.id)}
                    >
                      <Trash2 className="h-4 w-4 text-[#F87171]" />
                    </NeonButton>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </GlassCard>
      ) : (
        <GlassCard>
          <div className="mb-4 flex items-center gap-2 text-sm font-semibold text-[#F5F3FF]">
            <Calendar className="h-4 w-4 text-[#C084FC]" />
            Upcoming Deadlines Timeline
          </div>
          {tasksWithDeadlines.length === 0 ? (
            <p className="text-sm text-[#9693A7]">
              No tasks have due dates assigned yet. Set a due date when creating a task to track it on the calendar.
            </p>
          ) : (
            <div className="space-y-2.5">
              {tasksWithDeadlines.map((task) => (
                <div
                  key={task.id}
                  className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#29263A] bg-[#10101A] px-4 py-3"
                >
                  <div>
                    <p className="font-medium text-[#F5F3FF]">{task.title}</p>
                    <p className="font-mono text-xs text-[#C084FC]">
                      Due: {new Date(task.due_date ?? "").toLocaleDateString()}
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <StatusBadge tone={PRIORITY_TONE[task.priority]}>
                      {task.priority}
                    </StatusBadge>
                    <StatusBadge tone="purple">{task.status}</StatusBadge>
                  </div>
                </div>
              ))}
            </div>
          )}
        </GlassCard>
      )}

      <Modal
        open={taskModalOpen}
        onClose={() => setTaskModalOpen(false)}
        title="Create Task"
        description="Add an actionable item to your workspace."
      >
        <form onSubmit={handleCreateTask} className="space-y-4">
          <Input
            label="Task Title"
            value={taskTitle}
            onChange={(e) => setTaskTitle(e.target.value)}
            placeholder="Implement semantic vector indexing"
            required
          />
          <Textarea
            label="Description"
            rows={3}
            value={taskDesc}
            onChange={(e) => setTaskDesc(e.target.value)}
          />
          <div className="grid gap-3 sm:grid-cols-2">
            <Select
              label="Priority"
              value={taskPriority}
              onChange={(e) => setTaskPriority(e.target.value as TaskPriority)}
              options={[
                { label: "Low", value: "low" },
                { label: "Medium", value: "medium" },
                { label: "High", value: "high" },
                { label: "Urgent", value: "urgent" },
              ]}
            />
            <Select
              label="Status"
              value={taskStatus}
              onChange={(e) => setTaskStatus(e.target.value as TaskStatus)}
              options={STATUS_COLUMNS.map((c) => ({
                label: c.label,
                value: c.id,
              }))}
            />
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <Select
              label="Project"
              value={taskProjectId}
              onChange={(e) => setTaskProjectId(e.target.value)}
              options={[
                { label: "No Project", value: "" },
                ...projects.map((p) => ({ label: p.name, value: p.id })),
              ]}
            />
            <Input
              label="Due Date"
              type="date"
              value={taskDueDate}
              onChange={(e) => setTaskDueDate(e.target.value)}
            />
          </div>
          <div className="flex justify-end gap-2">
            <NeonButton
              variant="secondary"
              onClick={() => setTaskModalOpen(false)}
            >
              Cancel
            </NeonButton>
            <NeonButton type="submit" isLoading={createTaskMutation.isPending}>
              Create Task
            </NeonButton>
          </div>
        </form>
      </Modal>

      <Modal
        open={projectModalOpen}
        onClose={() => setProjectModalOpen(false)}
        title="Create Project"
        description="Group related tasks and track milestone completion."
      >
        <form onSubmit={handleCreateProject} className="space-y-4">
          <Input
            label="Project Name"
            value={projName}
            onChange={(e) => setProjName(e.target.value)}
            placeholder="NEXUS AI Engine"
            required
          />
          <Textarea
            label="Description"
            rows={2}
            value={projDesc}
            onChange={(e) => setProjDesc(e.target.value)}
          />
          <Input
            label="Accent Color"
            value={projColor}
            onChange={(e) => setProjColor(e.target.value)}
          />
          <div className="flex justify-end gap-2">
            <NeonButton
              variant="secondary"
              onClick={() => setProjectModalOpen(false)}
            >
              Cancel
            </NeonButton>
            <NeonButton
              type="submit"
              isLoading={createProjectMutation.isPending}
            >
              Create Project
            </NeonButton>
          </div>
        </form>
      </Modal>
    </div>
  );
}
