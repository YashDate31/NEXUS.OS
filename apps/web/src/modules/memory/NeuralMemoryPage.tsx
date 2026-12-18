import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Brain, Network, Plus, Search, Sparkles, Trash2 } from "lucide-react";
import { useEffect, useMemo, useState, type FormEvent } from "react";
import { useSearchParams } from "react-router-dom";

import { EmptyState } from "@/components/feedback/EmptyState";
import { ErrorPanel } from "@/components/feedback/ErrorPanel";
import { LoadingSkeleton } from "@/components/feedback/LoadingSkeleton";
import { GlassCard } from "@/components/ui/GlassCard";
import { Input } from "@/components/ui/Input";
import { NeonButton } from "@/components/ui/NeonButton";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { Tabs } from "@/components/ui/Tabs";
import { Textarea } from "@/components/ui/Textarea";
import { apiRequest } from "@/core/api/client";
import type {
  KnowledgeGraphResponse,
  NoteRead,
  SemanticSearchHit,
} from "@/core/types/api";
import { cn } from "@/lib/utils";
import { MarkdownContent } from "@/modules/ai/MarkdownContent";
import { KnowledgeGraphCanvas } from "./KnowledgeGraphCanvas";

type MemoryTab = "editor" | "graph";

/** Neural Memory workspace: Markdown notes, tags, FTS/Semantic search, and Knowledge Graph. */
export function NeuralMemoryPage() {
  const queryClient = useQueryClient();
  const [searchParams, setSearchParams] = useSearchParams();

  const [tab, setTab] = useState<MemoryTab>("editor");
  const [searchMode, setSearchMode] = useState<"fts" | "semantic">("fts");
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedNoteId, setSelectedNoteId] = useState<string | null>(null);
  const [isCreatingNew, setIsCreatingNew] = useState(false);

  const [title, setTitle] = useState("");
  const [category, setCategory] = useState("general");
  const [tagsText, setTagsText] = useState("");
  const [content, setContent] = useState("");
  const [previewMode, setPreviewMode] = useState(false);

  useEffect(() => {
    if (searchParams.get("action") === "new") {
      setIsCreatingNew(true);
      setSelectedNoteId(null);
      setTitle("");
      setContent("");
      setTagsText("");
      searchParams.delete("action");
      setSearchParams(searchParams, { replace: true });
    }
  }, [searchParams, setSearchParams]);

  const notesQuery = useQuery({
    queryKey: ["notes", searchMode, searchQuery],
    queryFn: async (): Promise<NoteRead[]> => {
      if (searchMode === "semantic" && searchQuery.trim()) {
        const hits = await apiRequest<SemanticSearchHit[]>(
          `/memory/search?q=${encodeURIComponent(searchQuery.trim())}`,
        );
        return hits.map((h) => h.note);
      }
      const qs = searchQuery.trim()
        ? `?q=${encodeURIComponent(searchQuery.trim())}`
        : "";
      return apiRequest<NoteRead[]>(`/memory/notes${qs}`);
    },
  });

  const notes = useMemo(() => notesQuery.data ?? [], [notesQuery.data]);
  const effectiveSelectedId = isCreatingNew
    ? null
    : (selectedNoteId ?? notes[0]?.id ?? null);
  const selectedNote = notes.find((n) => n.id === effectiveSelectedId) ?? null;

  const relatedQuery = useQuery({
    queryKey: ["memory-related", effectiveSelectedId],
    enabled: Boolean(effectiveSelectedId) && !isCreatingNew,
    queryFn: () =>
      apiRequest<SemanticSearchHit[]>(
        `/memory/notes/${effectiveSelectedId}/related`,
      ),
  });

  const graphQuery = useQuery({
    queryKey: ["memory-graph"],
    enabled: tab === "graph",
    queryFn: () => apiRequest<KnowledgeGraphResponse>("/memory/graph"),
  });

  useEffect(() => {
    if (selectedNote && !isCreatingNew) {
      setTitle(selectedNote.title);
      setCategory(selectedNote.category);
      setTagsText(selectedNote.tags.map((t) => t.name).join(", "));
      setContent(selectedNote.content);
    }
  }, [isCreatingNew, selectedNote]);

  const refreshMemory = () => {
    queryClient.invalidateQueries({ queryKey: ["notes"] });
    queryClient.invalidateQueries({ queryKey: ["memory-related"] });
    queryClient.invalidateQueries({ queryKey: ["memory-graph"] });
    queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
  };

  const saveMutation = useMutation({
    mutationFn: () => {
      const tag_names = tagsText
        .split(",")
        .map((t) => t.trim())
        .filter(Boolean);
      if (isCreatingNew || !effectiveSelectedId) {
        return apiRequest<NoteRead>("/memory/notes", {
          method: "POST",
          body: { title, content, category, tag_names },
        });
      }
      return apiRequest<NoteRead>(`/memory/notes/${effectiveSelectedId}`, {
        method: "PATCH",
        body: { title, content, category, tag_names },
      });
    },
    onSuccess: (saved) => {
      setIsCreatingNew(false);
      setSelectedNoteId(saved.id);
      refreshMemory();
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) =>
      apiRequest<void>(`/memory/notes/${id}`, { method: "DELETE" }),
    onSuccess: () => {
      setSelectedNoteId(null);
      setTitle("");
      setContent("");
      setTagsText("");
      refreshMemory();
    },
  });

  const handleSave = (e: FormEvent) => {
    e.preventDefault();
    saveMutation.mutate();
  };

  const startNewNote = () => {
    setTab("editor");
    setIsCreatingNew(true);
    setSelectedNoteId(null);
    setTitle("");
    setCategory("general");
    setTagsText("");
    setContent("");
    setPreviewMode(false);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-xl font-semibold text-[#F5F3FF]">
            Neural Memory
          </h2>
          <p className="text-sm text-[#9693A7]">
            Knowledge notes, pgvector semantic recall, related links, and graph view.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Tabs
            value={tab}
            onChange={setTab}
            items={[
              { id: "editor", label: "Notes & Editor" },
              { id: "graph", label: "Knowledge Graph" },
            ]}
          />
          <NeonButton size="sm" onClick={startNewNote}>
            <Plus className="h-4 w-4" />
            New Note
          </NeonButton>
        </div>
      </div>

      {tab === "graph" ? (
        <GlassCard>
          <div className="mb-4 flex items-center gap-2 text-sm font-semibold text-[#F5F3FF]">
            <Network className="h-4 w-4 text-[#C084FC]" />
            Knowledge Graph Visualization
          </div>
          {graphQuery.isLoading ? (
            <LoadingSkeleton lines={5} />
          ) : graphQuery.isError || !graphQuery.data ? (
            <ErrorPanel
              message="Failed to load Knowledge Graph."
              onRetry={() => graphQuery.refetch()}
            />
          ) : (
            <KnowledgeGraphCanvas
              graph={graphQuery.data}
              onSelectNoteId={(id) => {
                setIsCreatingNew(false);
                setSelectedNoteId(id);
                setTab("editor");
              }}
            />
          )}
        </GlassCard>
      ) : (
        <div className="grid gap-6 lg:grid-cols-[280px_1fr_260px]">
          <GlassCard className="space-y-4 p-4">
            <div className="flex items-center gap-2 rounded-xl border border-[#29263A] bg-[#10101A] px-3 py-2">
              <Search className="h-4 w-4 text-[#C084FC]" />
              <input
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search notes..."
                className="w-full bg-transparent text-xs text-[#F5F3FF] placeholder:text-[#9693A7] focus:outline-none"
              />
            </div>

            <div className="flex items-center justify-between gap-2 text-xs">
              <span className="text-[#9693A7]">Search Mode:</span>
              <div className="inline-flex rounded-lg border border-[#29263A] bg-[#10101A] p-0.5">
                <button
                  type="button"
                  onClick={() => setSearchMode("fts")}
                  className={cn(
                    "rounded-md px-2 py-1 text-[11px]",
                    searchMode === "fts"
                      ? "bg-[#A855F7]/25 text-[#F5F3FF]"
                      : "text-[#9693A7]",
                  )}
                >
                  Full-Text
                </button>
                <button
                  type="button"
                  onClick={() => setSearchMode("semantic")}
                  className={cn(
                    "rounded-md px-2 py-1 text-[11px]",
                    searchMode === "semantic"
                      ? "bg-[#A855F7]/25 text-[#F5F3FF]"
                      : "text-[#9693A7]",
                  )}
                >
                  Semantic
                </button>
              </div>
            </div>

            {notesQuery.isLoading ? (
              <LoadingSkeleton lines={4} />
            ) : notes.length === 0 ? (
              <p className="py-6 text-center text-xs text-[#9693A7]">
                No notes found.
              </p>
            ) : (
              <ul className="space-y-1.5 max-h-[55vh] overflow-y-auto">
                {notes.map((n) => (
                  <li key={n.id}>
                    <button
                      type="button"
                      onClick={() => {
                        setIsCreatingNew(false);
                        setSelectedNoteId(n.id);
                      }}
                      className={cn(
                        "w-full rounded-xl border px-3 py-2 text-left transition-colors",
                        n.id === effectiveSelectedId && !isCreatingNew
                          ? "border-[#A855F7]/50 bg-[#A855F7]/15 text-[#F5F3FF]"
                          : "border-transparent bg-[#10101A]/70 text-[#9693A7] hover:border-[#29263A] hover:text-[#F5F3FF]",
                      )}
                    >
                      <p className="truncate text-xs font-medium text-[#F5F3FF]">
                        {n.title}
                      </p>
                      <p className="mt-0.5 truncate font-mono text-[10px] text-[#C084FC]">
                        {n.category}
                      </p>
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </GlassCard>

          <GlassCard className="p-5">
            {!isCreatingNew && !selectedNote ? (
              <EmptyState
                icon={<Brain className="h-6 w-6" />}
                title="Select or create a note"
                description="Capture knowledge in Markdown; NEXUS.OS automatically indexes full-text and pgvector embeddings."
                actionLabel="Create First Note"
                onAction={startNewNote}
              />
            ) : (
              <form onSubmit={handleSave} className="space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <StatusBadge tone="purple">
                    {isCreatingNew ? "NEW NOTE" : "EDITING NOTE"}
                  </StatusBadge>
                  <div className="flex items-center gap-2">
                    <NeonButton
                      size="sm"
                      variant="ghost"
                      onClick={() => setPreviewMode((p) => !p)}
                    >
                      {previewMode ? "Edit" : "Preview"}
                    </NeonButton>
                    {!isCreatingNew && effectiveSelectedId ? (
                      <NeonButton
                        size="sm"
                        variant="danger"
                        onClick={() => deleteMutation.mutate(effectiveSelectedId)}
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </NeonButton>
                    ) : null}
                  </div>
                </div>

                <Input
                  label="Title"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="Architecture Decision Notes"
                  required
                />

                <div className="grid gap-3 sm:grid-cols-2">
                  <Input
                    label="Category"
                    value={category}
                    onChange={(e) => setCategory(e.target.value)}
                    placeholder="architecture"
                  />
                  <Input
                    label="Tags (comma-separated)"
                    value={tagsText}
                    onChange={(e) => setTagsText(e.target.value)}
                    placeholder="pgvector, rag, ai"
                  />
                </div>

                {previewMode ? (
                  <div className="min-h-[220px] rounded-xl border border-[#29263A] bg-[#10101A] p-4">
                    <MarkdownContent content={content || "*Empty note*"} />
                  </div>
                ) : (
                  <Textarea
                    label="Markdown Content"
                    rows={10}
                    value={content}
                    onChange={(e) => setContent(e.target.value)}
                    placeholder="Write structured knowledge in Markdown..."
                  />
                )}

                <NeonButton type="submit" isLoading={saveMutation.isPending}>
                  {isCreatingNew ? "Save Note & Embed" : "Update Note"}
                </NeonButton>
              </form>
            )}
          </GlassCard>

          <GlassCard className="space-y-3 p-4">
            <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-[#F5F3FF]">
              <Sparkles className="h-4 w-4 text-[#C084FC]" />
              Related Memory
            </div>
            {!effectiveSelectedId || isCreatingNew ? (
              <p className="text-xs text-[#9693A7]">
                Select a saved note to surface semantically related notes.
              </p>
            ) : relatedQuery.isLoading ? (
              <LoadingSkeleton lines={3} />
            ) : (relatedQuery.data ?? []).length === 0 ? (
              <p className="text-xs text-[#9693A7]">
                No related notes discovered yet.
              </p>
            ) : (
              <ul className="space-y-2">
                {(relatedQuery.data ?? []).map((hit) => (
                  <li key={hit.note.id}>
                    <button
                      type="button"
                      onClick={() => {
                        setIsCreatingNew(false);
                        setSelectedNoteId(hit.note.id);
                      }}
                      className="w-full rounded-xl border border-[#29263A] bg-[#10101A] p-2.5 text-left hover:border-[#A855F7]/50"
                    >
                      <p className="truncate text-xs font-medium text-[#F5F3FF]">
                        {hit.note.title}
                      </p>
                      <p className="mt-1 font-mono text-[10px] text-[#C084FC]">
                        Similarity: {(hit.score * 100).toFixed(0)}%
                      </p>
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </GlassCard>
        </div>
      )}
    </div>
  );
}
