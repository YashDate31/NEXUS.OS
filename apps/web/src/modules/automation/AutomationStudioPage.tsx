import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { History, Link2, Play, Plus, Save, Trash2, Workflow } from "lucide-react";
import { useEffect, useMemo, useState } from "react";

import { EmptyState } from "@/components/feedback/EmptyState";
import { ErrorPanel } from "@/components/feedback/ErrorPanel";
import { LoadingSkeleton } from "@/components/feedback/LoadingSkeleton";
import { GlassCard } from "@/components/ui/GlassCard";
import { Input } from "@/components/ui/Input";
import { NeonButton } from "@/components/ui/NeonButton";
import { Select } from "@/components/ui/Select";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { Tabs } from "@/components/ui/Tabs";
import { Textarea } from "@/components/ui/Textarea";
import { apiRequest, ApiClientError } from "@/core/api/client";
import type {
  NodeTypeRead,
  WorkflowEdgeDef,
  WorkflowNodeDef,
  WorkflowRead,
  WorkflowRunRead,
} from "@/core/types/api";
import { cn } from "@/lib/utils";
import { WorkflowCanvas } from "./WorkflowCanvas";

type StudioTab = "editor" | "runs";

/** Automation Studio: visual node workflows, DAG validation, triggers, and execution logs. */
export function AutomationStudioPage() {
  const queryClient = useQueryClient();

  const [tab, setTab] = useState<StudioTab>("editor");
  const [selectedWfId, setSelectedWfId] = useState<string | null>(null);
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);
  const [statusError, setStatusError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  const [wfName, setWfName] = useState("");
  const [triggerType, setTriggerType] = useState<"manual" | "schedule">("manual");
  const [scheduleCron, setScheduleCron] = useState("0 9 * * *");
  const [nodes, setNodes] = useState<WorkflowNodeDef[]>([]);
  const [edges, setEdges] = useState<WorkflowEdgeDef[]>([]);

  const [edgeSource, setEdgeSource] = useState("");
  const [edgeTarget, setEdgeTarget] = useState("");
  const [edgeHandle, setEdgeHandle] = useState("");

  const nodeTypesQuery = useQuery({
    queryKey: ["automation-node-types"],
    queryFn: () =>
      apiRequest<NodeTypeRead[]>("/automation/node-types", { skipAuth: true }),
  });

  const workflowsQuery = useQuery({
    queryKey: ["automation-workflows"],
    queryFn: () => apiRequest<WorkflowRead[]>("/automation/workflows"),
  });

  const workflows = useMemo(
    () => workflowsQuery.data ?? [],
    [workflowsQuery.data],
  );
  const effectiveWfId = selectedWfId ?? workflows[0]?.id ?? null;
  const activeWf = workflows.find((w) => w.id === effectiveWfId) ?? null;

  useEffect(() => {
    if (!activeWf) return;
    setWfName(activeWf.name);
    setTriggerType(activeWf.trigger_type);
    setScheduleCron(activeWf.schedule_cron ?? "0 9 * * *");
    setNodes(activeWf.nodes);
    setEdges(activeWf.edges);
    setSelectedNodeId(activeWf.nodes[0]?.id ?? null);
  }, [activeWf]);

  const runsQuery = useQuery({
    queryKey: ["automation-runs", effectiveWfId],
    enabled: Boolean(effectiveWfId),
    queryFn: () =>
      apiRequest<WorkflowRunRead[]>(`/automation/workflows/${effectiveWfId}/runs`),
  });

  const createWfMutation = useMutation({
    mutationFn: () =>
      apiRequest<WorkflowRead>("/automation/workflows", {
        method: "POST",
        body: {
          name: "New Automation Workflow",
          trigger_type: "manual",
          nodes: [
            { id: "trig_1", type: "trigger.manual", config: {} },
            {
              id: "ai_1",
              type: "ai.prompt",
              config: { prompt: "Summarize daily priorities" },
            },
            {
              id: "task_1",
              type: "task.create",
              config: { title: "Review AI Summary", priority: "medium" },
            },
          ],
          edges: [
            { source: "trig_1", target: "ai_1" },
            { source: "ai_1", target: "task_1" },
          ],
        },
      }),
    onSuccess: (created) => {
      setSelectedWfId(created.id);
      setStatusError(null);
      setFeedback("Created workflow template.");
      queryClient.invalidateQueries({ queryKey: ["automation-workflows"] });
    },
  });

  const saveWfMutation = useMutation({
    mutationFn: () =>
      apiRequest<WorkflowRead>(`/automation/workflows/${effectiveWfId}`, {
        method: "PATCH",
        body: {
          name: wfName,
          trigger_type: triggerType,
          schedule_cron: triggerType === "schedule" ? scheduleCron : null,
          nodes,
          edges,
        },
      }),
    onSuccess: () => {
      setStatusError(null);
      setFeedback("Workflow DAG saved.");
      queryClient.invalidateQueries({ queryKey: ["automation-workflows"] });
    },
    onError: (err) => {
      setFeedback(null);
      setStatusError(
        err instanceof ApiClientError ? err.message : "Failed to save workflow.",
      );
    },
  });

  const runWfMutation = useMutation({
    mutationFn: () =>
      apiRequest<WorkflowRunRead>(`/automation/workflows/${effectiveWfId}/run`, {
        method: "POST",
        body: { input_payload: { source: "studio-ui" } },
      }),
    onSuccess: (run) => {
      setStatusError(null);
      setFeedback(`Run finished with status: ${run.status}`);
      setTab("runs");
      queryClient.invalidateQueries({
        queryKey: ["automation-runs", effectiveWfId],
      });
      queryClient.invalidateQueries({ queryKey: ["tasks"] });
      queryClient.invalidateQueries({ queryKey: ["notes"] });
    },
    onError: (err) => {
      setFeedback(null);
      setStatusError(
        err instanceof ApiClientError ? err.message : "Execution failed.",
      );
    },
  });

  const deleteWfMutation = useMutation({
    mutationFn: (id: string) =>
      apiRequest<void>(`/automation/workflows/${id}`, { method: "DELETE" }),
    onSuccess: (_res, deletedId) => {
      if (effectiveWfId === deletedId) setSelectedWfId(null);
      queryClient.invalidateQueries({ queryKey: ["automation-workflows"] });
    },
  });

  const addNode = (nodeType: string) => {
    const newId = `${nodeType.split(".")[0]}_${nodes.length + 1}`;
    const defaultConfig: Record<string, unknown> =
      nodeType === "ai.prompt"
        ? { prompt: "Summarize {{trigger}}" }
        : nodeType === "task.create"
          ? { title: "Automated Task", priority: "medium" }
          : nodeType === "note.save"
            ? { title: "Automated Note", content: "{{ai_1.output}}" }
            : nodeType === "condition.branch"
              ? { left: "{{ai_1.output}}", operator: "non_empty", right: "" }
              : {};
    setNodes((prev) => [...prev, { id: newId, type: nodeType, config: defaultConfig }]);
    setSelectedNodeId(newId);
  };

  const removeNode = (id: string) => {
    setNodes((prev) => prev.filter((n) => n.id !== id));
    setEdges((prev) => prev.filter((e) => e.source !== id && e.target !== id));
    if (selectedNodeId === id) setSelectedNodeId(null);
  };

  const addEdge = () => {
    if (!edgeSource || !edgeTarget || edgeSource === edgeTarget) return;
    setEdges((prev) => [
      ...prev,
      {
        source: edgeSource,
        target: edgeTarget,
        ...(edgeHandle ? { sourceHandle: edgeHandle } : {}),
      },
    ]);
  };

  const selectedNode = nodes.find((n) => n.id === selectedNodeId) ?? null;

  const updateSelectedNodeConfig = (rawJson: string) => {
    if (!selectedNode) return;
    try {
      const parsed = JSON.parse(rawJson) as Record<string, unknown>;
      setNodes((prev) =>
        prev.map((n) =>
          n.id === selectedNode.id ? { ...n, config: parsed } : n,
        ),
      );
      setStatusError(null);
    } catch {
      setStatusError("Node config must be valid JSON.");
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <h2 className="text-xl font-semibold text-[#F5F3FF]">
            Automation Studio
          </h2>
          <p className="text-sm text-[#9693A7]">
            Design DAG workflows with AI, conditional branches, tasks, notes, and schedules.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Tabs
            value={tab}
            onChange={setTab}
            items={[
              { id: "editor", label: "Visual Editor" },
              { id: "runs", label: "Execution History" },
            ]}
          />
          <NeonButton
            size="sm"
            variant="secondary"
            isLoading={createWfMutation.isPending}
            onClick={() => createWfMutation.mutate()}
          >
            <Plus className="h-4 w-4" />
            New Workflow
          </NeonButton>
          {effectiveWfId ? (
            <NeonButton
              size="sm"
              isLoading={runWfMutation.isPending}
              onClick={() => runWfMutation.mutate()}
            >
              <Play className="h-4 w-4" />
              Run Now
            </NeonButton>
          ) : null}
        </div>
      </div>

      {feedback ? (
        <div className="rounded-xl border border-[#10B981]/40 bg-[#10101A] px-4 py-2.5 text-sm text-[#34D399]">
          {feedback}
        </div>
      ) : null}
      {statusError ? <ErrorPanel message={statusError} /> : null}

      <div className="grid gap-6 lg:grid-cols-[260px_1fr]">
        <GlassCard className="space-y-3 p-4">
          <p className="font-mono text-xs uppercase text-[#C084FC]">
            Workflows
          </p>
          {workflowsQuery.isLoading ? (
            <LoadingSkeleton lines={4} />
          ) : workflows.length === 0 ? (
            <p className="py-4 text-xs text-[#9693A7]">
              No workflows created yet.
            </p>
          ) : (
            <ul className="space-y-2">
              {workflows.map((wf) => (
                <li
                  key={wf.id}
                  className={cn(
                    "flex items-center justify-between gap-2 rounded-xl border p-2.5 text-xs",
                    wf.id === effectiveWfId
                      ? "border-[#A855F7]/50 bg-[#A855F7]/15 text-[#F5F3FF]"
                      : "border-[#29263A] bg-[#10101A]/70 text-[#9693A7]",
                  )}
                >
                  <button
                    type="button"
                    onClick={() => setSelectedWfId(wf.id)}
                    className="min-w-0 flex-1 text-left"
                  >
                    <p className="truncate font-semibold text-[#F5F3FF]">
                      {wf.name}
                    </p>
                    <p className="font-mono text-[10px] text-[#C084FC]">
                      {wf.trigger_type} • {wf.nodes.length} nodes
                    </p>
                  </button>
                  <button
                    type="button"
                    aria-label={`Delete workflow ${wf.name}`}
                    onClick={() => deleteWfMutation.mutate(wf.id)}
                    className="text-[#9693A7] hover:text-[#F87171]"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </li>
              ))}
            </ul>
          )}
        </GlassCard>

        {!activeWf ? (
          <GlassCard>
            <EmptyState
              icon={<Workflow className="h-6 w-6" />}
              title="No workflow selected"
              description="Create a workflow template to build and run visual automations."
              actionLabel="Create Workflow"
              onAction={() => createWfMutation.mutate()}
            />
          </GlassCard>
        ) : tab === "editor" ? (
          <div className="space-y-5">
            <GlassCard className="space-y-4 p-5">
              <div className="grid gap-3 sm:grid-cols-3">
                <Input
                  label="Workflow Name"
                  value={wfName}
                  onChange={(e) => setWfName(e.target.value)}
                />
                <Select
                  label="Trigger Mode"
                  value={triggerType}
                  onChange={(e) =>
                    setTriggerType(e.target.value as "manual" | "schedule")
                  }
                  options={[
                    { label: "Manual", value: "manual" },
                    { label: "Schedule (Cron)", value: "schedule" },
                  ]}
                />
                {triggerType === "schedule" ? (
                  <Input
                    label="Cron Expression"
                    value={scheduleCron}
                    onChange={(e) => setScheduleCron(e.target.value)}
                  />
                ) : (
                  <div className="flex items-end">
                    <NeonButton
                      isLoading={saveWfMutation.isPending}
                      onClick={() => saveWfMutation.mutate()}
                      className="w-full"
                    >
                      <Save className="h-4 w-4" />
                      Save Workflow
                    </NeonButton>
                  </div>
                )}
              </div>

              {triggerType === "schedule" ? (
                <NeonButton
                  isLoading={saveWfMutation.isPending}
                  onClick={() => saveWfMutation.mutate()}
                >
                  <Save className="h-4 w-4" />
                  Save Scheduled Workflow
                </NeonButton>
              ) : null}

              <div className="flex flex-wrap items-center gap-1.5 border-t border-[#29263A] pt-3">
                <span className="mr-1 font-mono text-[11px] uppercase text-[#9693A7]">
                  Add Node:
                </span>
                {(nodeTypesQuery.data ?? []).map((nt) => (
                  <NeonButton
                    key={nt.node_type}
                    size="sm"
                    variant="secondary"
                    onClick={() => addNode(nt.node_type)}
                  >
                    + {nt.label}
                  </NeonButton>
                ))}
              </div>

              <WorkflowCanvas
                nodes={nodes}
                edges={edges}
                selectedNodeId={selectedNodeId}
                onSelectNode={setSelectedNodeId}
                onDeleteNode={removeNode}
              />

              <div className="grid gap-3 rounded-xl border border-[#29263A] bg-[#10101A] p-3 sm:grid-cols-4 sm:items-end">
                <Select
                  label="Connect From"
                  value={edgeSource}
                  onChange={(e) => setEdgeSource(e.target.value)}
                  options={[
                    { label: "Select source", value: "" },
                    ...nodes.map((n) => ({ label: n.id, value: n.id })),
                  ]}
                />
                <Select
                  label="Connect To"
                  value={edgeTarget}
                  onChange={(e) => setEdgeTarget(e.target.value)}
                  options={[
                    { label: "Select target", value: "" },
                    ...nodes.map((n) => ({ label: n.id, value: n.id })),
                  ]}
                />
                <Select
                  label="Branch Handle"
                  value={edgeHandle}
                  onChange={(e) => setEdgeHandle(e.target.value)}
                  options={[
                    { label: "Default", value: "" },
                    { label: "true", value: "true" },
                    { label: "false", value: "false" },
                  ]}
                />
                <NeonButton variant="secondary" onClick={addEdge}>
                  <Link2 className="h-4 w-4" />
                  Connect
                </NeonButton>
              </div>
            </GlassCard>

            {selectedNode ? (
              <GlassCard className="p-5">
                <h3 className="text-sm font-semibold text-[#F5F3FF]">
                  Node Inspector —{" "}
                  <span className="font-mono text-[#C084FC]">
                    {selectedNode.id} ({selectedNode.type})
                  </span>
                </h3>
                <div className="mt-3">
                  <Textarea
                    label="Node Config (JSON)"
                    rows={5}
                    key={selectedNode.id}
                    defaultValue={JSON.stringify(selectedNode.config, null, 2)}
                    onBlur={(e) => updateSelectedNodeConfig(e.target.value)}
                    className="font-mono text-xs"
                  />
                </div>
              </GlassCard>
            ) : null}
          </div>
        ) : (
          <GlassCard className="space-y-4">
            <div className="flex items-center gap-2 text-sm font-semibold text-[#F5F3FF]">
              <History className="h-4 w-4 text-[#C084FC]" />
              Execution History &amp; Step Logs
            </div>
            {runsQuery.isLoading ? (
              <LoadingSkeleton lines={4} />
            ) : (runsQuery.data ?? []).length === 0 ? (
              <EmptyState
                title="No workflow runs yet"
                description="Click 'Run Now' to execute this workflow and inspect step logs."
              />
            ) : (
              <div className="space-y-4">
                {(runsQuery.data ?? []).map((run) => (
                  <div
                    key={run.id}
                    className="rounded-xl border border-[#29263A] bg-[#10101A] p-4 space-y-3"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <StatusBadge
                        tone={run.status === "completed" ? "success" : "danger"}
                      >
                        {run.status.toUpperCase()}
                      </StatusBadge>
                      <span className="font-mono text-xs text-[#9693A7]">
                        Trigger: {run.trigger_source} •{" "}
                        {new Date(run.created_at).toLocaleString()}
                      </span>
                    </div>
                    {run.error_message ? (
                      <p className="text-xs text-[#F87171]">
                        {run.error_message}
                      </p>
                    ) : null}
                    <div className="space-y-1.5">
                      {run.logs.map((log) => (
                        <div
                          key={log.id}
                          className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-[#29263A] bg-[#08080D] px-3 py-2 text-xs"
                        >
                          <span className="font-mono text-[#F5F3FF]">
                            {log.node_id} ({log.node_type})
                          </span>
                          <div className="flex items-center gap-2">
                            <span className="font-mono text-[#9693A7]">
                              {log.duration_ms}ms
                            </span>
                            <StatusBadge
                              tone={
                                log.status === "completed"
                                  ? "success"
                                  : log.status === "skipped"
                                    ? "warning"
                                    : "danger"
                              }
                            >
                              {log.status}
                            </StatusBadge>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </GlassCard>
        )}
      </div>
    </div>
  );
}
