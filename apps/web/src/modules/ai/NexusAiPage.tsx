import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Bot,
  Check,
  Copy,
  MessageSquarePlus,
  RefreshCw,
  Send,
  ShieldAlert,
  Trash2,
  X,
} from "lucide-react";
import { useEffect, useState, type FormEvent } from "react";

import { EmptyState } from "@/components/feedback/EmptyState";
import { ErrorPanel } from "@/components/feedback/ErrorPanel";
import { LoadingSkeleton } from "@/components/feedback/LoadingSkeleton";
import { GlassCard } from "@/components/ui/GlassCard";
import { NeonButton } from "@/components/ui/NeonButton";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { API_BASE_URL, apiRequest } from "@/core/api/client";
import { useAuthStore } from "@/core/stores/authStore";
import type {
  CitationItem,
  ConversationRead,
  MessageRead,
  ToolCallItem,
} from "@/core/types/api";
import { cn } from "@/lib/utils";
import { MarkdownContent } from "./MarkdownContent";

const MODEL_SUGGESTIONS: Record<string, string> = {
  mock: "nexus-mock-v1",
  openai: "gpt-4o-mini",
  anthropic: "claude-3-5-sonnet-latest",
  gemini: "gemini-2.0-flash",
  ollama: "llama3.2",
};

/** NEXUS AI streaming workspace with multi-conversation threads, RAG citations, and tool confirmations. */
export function NexusAiPage() {
  const queryClient = useQueryClient();
  const accessToken = useAuthStore((s) => s.accessToken);

  const [activeConvId, setActiveConvId] = useState<string | null>(null);
  const [prompt, setPrompt] = useState("");
  const [useRag, setUseRag] = useState(true);
  const [isStreaming, setIsStreaming] = useState(false);
  const [streamingText, setStreamingText] = useState("");
  const [streamingTools, setStreamingTools] = useState<ToolCallItem[]>([]);
  const [streamingCitations, setStreamingCitations] = useState<CitationItem[]>([]);
  const [streamError, setStreamError] = useState<string | null>(null);
  const [copiedMsgId, setCopiedMsgId] = useState<string | null>(null);

  const providersQuery = useQuery({
    queryKey: ["ai-providers"],
    queryFn: () => apiRequest<string[]>("/ai/providers", { skipAuth: true }),
  });

  const conversationsQuery = useQuery({
    queryKey: ["ai-conversations"],
    queryFn: () => apiRequest<ConversationRead[]>("/ai/conversations"),
  });

  useEffect(() => {
    const list = conversationsQuery.data ?? [];
    if (!activeConvId && list.length > 0) {
      setActiveConvId(list[0].id);
    }
  }, [activeConvId, conversationsQuery.data]);

  const messagesQuery = useQuery({
    queryKey: ["ai-messages", activeConvId],
    enabled: Boolean(activeConvId),
    queryFn: () =>
      apiRequest<MessageRead[]>(`/ai/conversations/${activeConvId}/messages`),
  });

  const activeConv = (conversationsQuery.data ?? []).find(
    (c) => c.id === activeConvId,
  );

  const createConvMutation = useMutation({
    mutationFn: () =>
      apiRequest<ConversationRead>("/ai/conversations", {
        method: "POST",
        body: {
          title: "New Conversation",
          provider: "mock",
          model: "nexus-mock-v1",
        },
      }),
    onSuccess: (created) => {
      queryClient.invalidateQueries({ queryKey: ["ai-conversations"] });
      setActiveConvId(created.id);
    },
  });

  const updateProviderMutation = useMutation({
    mutationFn: ({
      id,
      provider,
      model,
    }: {
      id: string;
      provider: string;
      model: string;
    }) =>
      apiRequest<ConversationRead>(`/ai/conversations/${id}`, {
        method: "PATCH",
        body: { provider, model },
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["ai-conversations"] });
    },
  });

  const deleteConvMutation = useMutation({
    mutationFn: (id: string) =>
      apiRequest<void>(`/ai/conversations/${id}`, { method: "DELETE" }),
    onSuccess: (_res, deletedId) => {
      if (activeConvId === deletedId) setActiveConvId(null);
      queryClient.invalidateQueries({ queryKey: ["ai-conversations"] });
    },
  });

  const toolDecisionMutation = useMutation({
    mutationFn: ({
      convId,
      callId,
      approve,
    }: {
      convId: string;
      callId: string;
      approve: boolean;
    }) =>
      apiRequest(
        `/ai/conversations/${convId}/tool-calls/${callId}/${approve ? "confirm" : "reject"}`,
        { method: "POST" },
      ),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["ai-messages", activeConvId] });
      queryClient.invalidateQueries({ queryKey: ["tasks"] });
      queryClient.invalidateQueries({ queryKey: ["notes"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    },
  });

  const consumeSseStream = async (
    url: string,
    body?: Record<string, unknown>,
  ) => {
    setStreamError(null);
    setStreamingText("");
    setStreamingTools([]);
    setStreamingCitations([]);
    setIsStreaming(true);

    try {
      const response = await fetch(`${API_BASE_URL}${url}`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          ...(accessToken ? { Authorization: `Bearer ${accessToken}` } : {}),
        },
        body: body ? JSON.stringify(body) : undefined,
      });

      if (!response.ok || !response.body) {
        setStreamError(`Streaming failed with status ${response.status}`);
        return;
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const frames = buffer.split("\n\n");
        buffer = frames.pop() ?? "";

        for (const frame of frames) {
          const lines = frame.split("\n");
          const eventLine = lines.find((l) => l.startsWith("event: "));
          const dataLine = lines.find((l) => l.startsWith("data: "));
          if (!eventLine || !dataLine) continue;

          const eventName = eventLine.slice(7).trim();
          const data = JSON.parse(dataLine.slice(6)) as Record<string, unknown>;

          if (eventName === "token") {
            setStreamingText((prev) => prev + String(data.delta ?? ""));
          } else if (eventName === "citation") {
            setStreamingCitations((data.citations as CitationItem[]) ?? []);
          } else if (eventName === "tool_confirmation_required") {
            setStreamingTools((prev) => [
              ...prev,
              data as unknown as ToolCallItem,
            ]);
          } else if (eventName === "error") {
            setStreamError(String(data.message ?? "AI provider error"));
          }
        }
      }
    } catch {
      setStreamError("Connection lost while streaming AI response.");
    } finally {
      setIsStreaming(false);
      setStreamingText("");
      setStreamingTools([]);
      setStreamingCitations([]);
      queryClient.invalidateQueries({ queryKey: ["ai-messages", activeConvId] });
      queryClient.invalidateQueries({ queryKey: ["ai-conversations"] });
    }
  };

  const handleSend = async (e: FormEvent) => {
    e.preventDefault();
    if (!prompt.trim() || isStreaming) return;

    let targetId = activeConvId;
    if (!targetId) {
      const created = await createConvMutation.mutateAsync();
      targetId = created.id;
    }

    const content = prompt.trim();
    setPrompt("");
    await consumeSseStream(`/ai/conversations/${targetId}/messages/stream`, {
      content,
      use_rag: useRag,
      enable_tools: true,
    });
  };

  const handleCopyMessage = async (id: string, text: string) => {
    try {
      await navigator.clipboard?.writeText(text);
      setCopiedMsgId(id);
      window.setTimeout(() => setCopiedMsgId(null), 1500);
    } catch {
      // Clipboard API unavailable
    }
  };

  const conversations = conversationsQuery.data ?? [];
  const messages = messagesQuery.data ?? [];

  return (
    <div className="grid gap-6 lg:grid-cols-[280px_1fr]">
      <GlassCard className="flex flex-col gap-4 p-4">
        <NeonButton
          onClick={() => createConvMutation.mutate()}
          isLoading={createConvMutation.isPending}
          className="w-full"
        >
          <MessageSquarePlus className="h-4 w-4" />
          New Conversation
        </NeonButton>

        {conversationsQuery.isLoading ? (
          <LoadingSkeleton lines={4} />
        ) : conversations.length === 0 ? (
          <p className="py-6 text-center text-xs text-[#9693A7]">
            No conversations yet. Start a thread above.
          </p>
        ) : (
          <ul className="space-y-1.5 overflow-y-auto max-h-[60vh]">
            {conversations.map((conv) => (
              <li
                key={conv.id}
                className={cn(
                  "group flex items-center justify-between gap-2 rounded-xl border px-3 py-2 text-xs transition-colors",
                  conv.id === activeConvId
                    ? "border-[#A855F7]/50 bg-[#A855F7]/15 text-[#F5F3FF]"
                    : "border-transparent bg-[#10101A]/70 text-[#9693A7] hover:border-[#29263A] hover:text-[#F5F3FF]",
                )}
              >
                <button
                  type="button"
                  onClick={() => setActiveConvId(conv.id)}
                  className="min-w-0 flex-1 text-left"
                >
                  <p className="truncate font-medium">{conv.title}</p>
                  <p className="truncate font-mono text-[10px] text-[#C084FC]">
                    {conv.provider}/{conv.model}
                  </p>
                </button>
                <button
                  type="button"
                  aria-label={`Delete conversation ${conv.title}`}
                  onClick={() => deleteConvMutation.mutate(conv.id)}
                  className="opacity-70 hover:text-[#F87171] hover:opacity-100"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </li>
            ))}
          </ul>
        )}
      </GlassCard>

      <GlassCard className="flex min-h-[70vh] flex-col p-0 overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#29263A] bg-[#10101A]/90 px-5 py-3.5">
          <div className="flex items-center gap-2.5">
            <Bot className="h-5 w-5 text-[#C084FC]" />
            <div>
              <h2 className="text-sm font-semibold text-[#F5F3FF]">
                {activeConv?.title ?? "NEXUS AI Workspace"}
              </h2>
              <p className="text-xs text-[#9693A7]">
                Streaming responses • Confirmation-gated tools
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <label className="flex items-center gap-1.5 text-xs text-[#9693A7]">
              <input
                type="checkbox"
                checked={useRag}
                onChange={(e) => setUseRag(e.target.checked)}
                className="accent-[#A855F7]"
              />
              RAG Context
            </label>
            {activeConv ? (
              <select
                aria-label="AI Provider"
                value={activeConv.provider}
                onChange={(e) => {
                  const nextProvider = e.target.value;
                  updateProviderMutation.mutate({
                    id: activeConv.id,
                    provider: nextProvider,
                    model: MODEL_SUGGESTIONS[nextProvider] ?? activeConv.model,
                  });
                }}
                className="rounded-lg border border-[#29263A] bg-[#08080D] px-2.5 py-1 text-xs text-[#F5F3FF]"
              >
                {(providersQuery.data ?? ["mock", "openai", "anthropic", "gemini", "ollama"]).map(
                  (p) => (
                    <option key={p} value={p}>
                      {p}
                    </option>
                  ),
                )}
              </select>
            ) : null}
          </div>
        </div>

        <div className="flex-1 space-y-4 overflow-y-auto p-5">
          {streamError ? <ErrorPanel message={streamError} /> : null}

          {!activeConvId ? (
            <EmptyState
              icon={<Bot className="h-6 w-6" />}
              title="Ready for NEXUS AI"
              description="Send a prompt below or start a new conversation thread."
            />
          ) : messagesQuery.isLoading ? (
            <LoadingSkeleton lines={4} />
          ) : messages.length === 0 && !isStreaming ? (
            <EmptyState
              icon={<Bot className="h-6 w-6" />}
              title="Start the conversation"
              description="Ask a question, query your Neural Memory & Data Vault, or propose a task."
            />
          ) : (
            messages.map((msg) => (
              <div
                key={msg.id}
                className={cn(
                  "rounded-2xl border p-4",
                  msg.role === "user"
                    ? "ml-auto max-w-2xl border-[#A855F7]/40 bg-[#A855F7]/15"
                    : "mr-auto max-w-3xl border-[#29263A] bg-[#10101A]/90",
                )}
              >
                <div className="mb-2 flex items-center justify-between gap-2">
                  <StatusBadge
                    tone={msg.role === "user" ? "purple" : "neutral"}
                  >
                    {msg.role.toUpperCase()}
                  </StatusBadge>
                  {msg.role === "assistant" ? (
                    <div className="flex items-center gap-1.5">
                      <button
                        type="button"
                        aria-label="Copy response"
                        onClick={() => handleCopyMessage(msg.id, msg.content)}
                        className="rounded p-1 text-[#9693A7] hover:bg-[#151521] hover:text-[#F5F3FF]"
                      >
                        {copiedMsgId === msg.id ? (
                          <Check className="h-3.5 w-3.5 text-[#34D399]" />
                        ) : (
                          <Copy className="h-3.5 w-3.5" />
                        )}
                      </button>
                      <button
                        type="button"
                        aria-label="Regenerate response"
                        disabled={isStreaming}
                        onClick={() =>
                          activeConvId &&
                          consumeSseStream(
                            `/ai/conversations/${activeConvId}/regenerate`,
                          )
                        }
                        className="rounded p-1 text-[#9693A7] hover:bg-[#151521] hover:text-[#F5F3FF] disabled:opacity-40"
                      >
                        <RefreshCw className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  ) : null}
                </div>

                <MarkdownContent content={msg.content} />

                {msg.citations.length > 0 ? (
                  <div className="mt-3 flex flex-wrap gap-1.5 border-t border-[#29263A] pt-2.5">
                    {msg.citations.map((cit, idx) => (
                      <StatusBadge key={idx} tone="info">
                        {cit.source_type}: {cit.title}
                      </StatusBadge>
                    ))}
                  </div>
                ) : null}

                {msg.tool_calls.map((tc) => (
                  <div
                    key={tc.id}
                    className="mt-3 rounded-xl border border-[#F59E0B]/40 bg-[#F59E0B]/10 p-3 text-xs"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <div className="flex items-center gap-2 font-mono text-[#FBBF24]">
                        <ShieldAlert className="h-4 w-4" />
                        TOOL: {tc.name}
                      </div>
                      <StatusBadge
                        tone={
                          tc.status === "executed"
                            ? "success"
                            : tc.status === "rejected"
                              ? "danger"
                              : "warning"
                        }
                      >
                        {tc.status.toUpperCase()}
                      </StatusBadge>
                    </div>
                    <pre className="mt-2 overflow-x-auto font-mono text-[11px] text-[#F5F3FF]">
                      {JSON.stringify(tc.arguments, null, 2)}
                    </pre>
                    {tc.status === "pending_confirmation" && activeConvId ? (
                      <div className="mt-3 flex gap-2">
                        <NeonButton
                          size="sm"
                          onClick={() =>
                            toolDecisionMutation.mutate({
                              convId: activeConvId,
                              callId: tc.id,
                              approve: true,
                            })
                          }
                        >
                          <Check className="h-3.5 w-3.5" />
                          Approve &amp; Execute
                        </NeonButton>
                        <NeonButton
                          size="sm"
                          variant="danger"
                          onClick={() =>
                            toolDecisionMutation.mutate({
                              convId: activeConvId,
                              callId: tc.id,
                              approve: false,
                            })
                          }
                        >
                          <X className="h-3.5 w-3.5" />
                          Reject
                        </NeonButton>
                      </div>
                    ) : null}
                  </div>
                ))}
              </div>
            ))
          )}

          {isStreaming ? (
            <div className="mr-auto max-w-3xl rounded-2xl border border-[#A855F7]/40 bg-[#10101A]/90 p-4">
              <div className="mb-2 flex items-center gap-2">
                <StatusBadge tone="purple" pulse>
                  STREAMING
                </StatusBadge>
              </div>
              <MarkdownContent content={streamingText || "..."} />
              {streamingCitations.length > 0 ? (
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {streamingCitations.map((c, idx) => (
                    <StatusBadge key={idx} tone="info">
                      {c.title}
                    </StatusBadge>
                  ))}
                </div>
              ) : null}
              {streamingTools.map((tc) => (
                <p key={tc.id} className="mt-2 font-mono text-xs text-[#FBBF24]">
                  Awaiting confirmation for tool: {tc.name}
                </p>
              ))}
            </div>
          ) : null}
        </div>

        <form
          onSubmit={handleSend}
          className="flex items-end gap-3 border-t border-[#29263A] bg-[#10101A]/90 p-4"
        >
          <textarea
            rows={2}
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            placeholder="Ask NEXUS AI anything, or say 'create task ...' to test confirmation-gated tools..."
            className="flex-1 resize-none rounded-xl border border-[#29263A] bg-[#08080D] px-3.5 py-2.5 text-sm text-[#F5F3FF] placeholder:text-[#9693A7]/60 focus:border-[#A855F7] focus:outline-none"
          />
          <NeonButton type="submit" isLoading={isStreaming} disabled={!prompt.trim()}>
            <Send className="h-4 w-4" />
            Send
          </NeonButton>
        </form>
      </GlassCard>
    </div>
  );
}
