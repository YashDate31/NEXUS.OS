import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  FileText,
  FolderLock,
  Search,
  Sparkles,
  Trash2,
  Upload,
} from "lucide-react";
import { useMemo, useState, type ChangeEvent, type FormEvent } from "react";

import { EmptyState } from "@/components/feedback/EmptyState";
import { ErrorPanel } from "@/components/feedback/ErrorPanel";
import { LoadingSkeleton } from "@/components/feedback/LoadingSkeleton";
import { GlassCard } from "@/components/ui/GlassCard";
import { Input } from "@/components/ui/Input";
import { NeonButton } from "@/components/ui/NeonButton";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { apiRequest, ApiClientError } from "@/core/api/client";
import type {
  DocumentAskResponse,
  DocumentCitation,
  DocumentDetailResponse,
  DocumentRead,
} from "@/core/types/api";
import { cn } from "@/lib/utils";

/** Data Vault module: file uploads, preview, semantic search, and AI document Q&A. */
export function DataVaultPage() {
  const queryClient = useQueryClient();

  const [folder, setFolder] = useState("root");
  const [filterFolder, setFilterFolder] = useState("all");
  const [searchText, setSearchText] = useState("");
  const [selectedDocId, setSelectedDocId] = useState<string | null>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);

  const [question, setQuestion] = useState("");
  const [qaResult, setQaResult] = useState<DocumentAskResponse | null>(null);

  const docsQuery = useQuery({
    queryKey: ["vault-documents", filterFolder, searchText],
    queryFn: () => {
      const params = new URLSearchParams();
      if (filterFolder !== "all") params.set("folder", filterFolder);
      if (searchText.trim()) params.set("q", searchText.trim());
      const qs = params.toString();
      return apiRequest<DocumentRead[]>(
        qs ? `/vault/documents?${qs}` : "/vault/documents",
      );
    },
  });

  const docs = useMemo(() => docsQuery.data ?? [], [docsQuery.data]);
  const effectiveDocId = selectedDocId ?? docs[0]?.id ?? null;

  const detailQuery = useQuery({
    queryKey: ["vault-document-detail", effectiveDocId],
    enabled: Boolean(effectiveDocId),
    queryFn: () =>
      apiRequest<DocumentDetailResponse>(`/vault/documents/${effectiveDocId}`),
  });

  const chunkSearchQuery = useQuery({
    queryKey: ["vault-chunk-search", searchText],
    enabled: searchText.trim().length >= 2,
    queryFn: () =>
      apiRequest<DocumentCitation[]>(
        `/vault/search?q=${encodeURIComponent(searchText.trim())}`,
      ),
  });

  const uploadMutation = useMutation({
    mutationFn: (file: File) => {
      const form = new FormData();
      form.append("file", file);
      form.append("folder", folder.trim() || "root");
      return apiRequest<DocumentRead>("/vault/documents", {
        method: "POST",
        body: form,
      });
    },
    onSuccess: (created) => {
      setUploadError(null);
      setSelectedDocId(created.id);
      queryClient.invalidateQueries({ queryKey: ["vault-documents"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    },
    onError: (err) => {
      setUploadError(
        err instanceof ApiClientError ? err.message : "Upload failed.",
      );
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) =>
      apiRequest<void>(`/vault/documents/${id}`, { method: "DELETE" }),
    onSuccess: (_res, deletedId) => {
      if (effectiveDocId === deletedId) setSelectedDocId(null);
      setQaResult(null);
      queryClient.invalidateQueries({ queryKey: ["vault-documents"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    },
  });

  const askMutation = useMutation({
    mutationFn: () =>
      apiRequest<DocumentAskResponse>(`/vault/documents/${effectiveDocId}/ask`, {
        method: "POST",
        body: { question },
      }),
    onSuccess: (res) => {
      setQaResult(res);
    },
  });

  const handleFileChange = (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      uploadMutation.mutate(file);
      e.target.value = "";
    }
  };

  const handleAsk = (e: FormEvent) => {
    e.preventDefault();
    if (!effectiveDocId || !question.trim()) return;
    askMutation.mutate();
  };

  const folders = useMemo(
    () => ["all", ...Array.from(new Set(docs.map((d) => d.folder)))],
    [docs],
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <h2 className="text-xl font-semibold text-[#F5F3FF]">Data Vault</h2>
          <p className="text-sm text-[#9693A7]">
            Upload PDF, TXT, MD, and DOCX files for extraction, semantic search, and AI Q&amp;A.
          </p>
        </div>

        <div className="flex flex-wrap items-end gap-2">
          <Input
            label="Target Folder"
            value={folder}
            onChange={(e) => setFolder(e.target.value)}
            className="w-36"
          />
          <label className="inline-flex h-9 cursor-pointer items-center gap-2 rounded-lg border border-[#C084FC]/30 bg-[#A855F7] px-4 text-sm font-medium text-[#F5F3FF] shadow-neon hover:bg-[#7C3AED]">
            <Upload className="h-4 w-4" />
            {uploadMutation.isPending ? "Indexing..." : "Upload Document"}
            <input
              type="file"
              accept=".pdf,.txt,.md,.markdown,.docx"
              onChange={handleFileChange}
              className="hidden"
            />
          </label>
        </div>
      </div>

      {uploadError ? <ErrorPanel title="Upload Error" message={uploadError} /> : null}

      <GlassCard className="flex flex-col gap-3 p-4 sm:flex-row sm:items-center">
        <div className="flex flex-1 items-center gap-2 rounded-xl border border-[#29263A] bg-[#10101A] px-3 py-2">
          <Search className="h-4 w-4 text-[#C084FC]" />
          <input
            value={searchText}
            onChange={(e) => setSearchText(e.target.value)}
            placeholder="Search filenames or document contents..."
            className="w-full bg-transparent text-xs text-[#F5F3FF] placeholder:text-[#9693A7] focus:outline-none"
          />
        </div>
        <div className="flex flex-wrap gap-1.5">
          {folders.map((f) => (
            <button
              key={f}
              type="button"
              onClick={() => setFilterFolder(f)}
              className={cn(
                "rounded-lg border px-2.5 py-1 font-mono text-xs transition-colors",
                filterFolder === f
                  ? "border-[#A855F7]/50 bg-[#A855F7]/20 text-[#F5F3FF]"
                  : "border-[#29263A] bg-[#10101A] text-[#9693A7]",
              )}
            >
              {f}
            </button>
          ))}
        </div>
      </GlassCard>

      {chunkSearchQuery.data && chunkSearchQuery.data.length > 0 ? (
        <GlassCard className="p-4">
          <p className="mb-2 font-mono text-xs uppercase text-[#C084FC]">
            Semantic Chunk Matches
          </p>
          <div className="grid gap-2 sm:grid-cols-2">
            {chunkSearchQuery.data.map((hit, idx) => (
              <button
                key={idx}
                type="button"
                onClick={() => setSelectedDocId(hit.document_id)}
                className="rounded-xl border border-[#29263A] bg-[#10101A] p-3 text-left hover:border-[#A855F7]/50"
              >
                <p className="text-xs font-semibold text-[#F5F3FF]">
                  {hit.title}
                </p>
                <p className="mt-1 line-clamp-2 text-xs text-[#9693A7]">
                  {hit.excerpt}
                </p>
              </button>
            ))}
          </div>
        </GlassCard>
      ) : null}

      <div className="grid gap-6 lg:grid-cols-[320px_1fr]">
        <GlassCard className="p-4">
          {docsQuery.isLoading ? (
            <LoadingSkeleton lines={4} />
          ) : docsQuery.isError ? (
            <ErrorPanel
              message="Failed to load Data Vault documents."
              onRetry={() => docsQuery.refetch()}
            />
          ) : docs.length === 0 ? (
            <EmptyState
              icon={<FolderLock className="h-6 w-6" />}
              title="Vault is empty"
              description="Upload a PDF, Markdown, TXT, or DOCX document to index it."
            />
          ) : (
            <ul className="space-y-2">
              {docs.map((doc) => (
                <li
                  key={doc.id}
                  className={cn(
                    "flex items-center justify-between gap-2 rounded-xl border p-3 transition-colors",
                    doc.id === effectiveDocId
                      ? "border-[#A855F7]/50 bg-[#A855F7]/15"
                      : "border-[#29263A] bg-[#10101A]/70 hover:border-[#A855F7]/30",
                  )}
                >
                  <button
                    type="button"
                    onClick={() => {
                      setSelectedDocId(doc.id);
                      setQaResult(null);
                    }}
                    className="min-w-0 flex-1 text-left"
                  >
                    <p className="truncate text-xs font-semibold text-[#F5F3FF]">
                      {doc.original_filename}
                    </p>
                    <div className="mt-1 flex items-center gap-2">
                      <StatusBadge
                        tone={
                          doc.status === "indexed"
                            ? "success"
                            : doc.status === "failed"
                              ? "danger"
                              : "info"
                        }
                      >
                        {doc.status.toUpperCase()}
                      </StatusBadge>
                      <span className="font-mono text-[10px] text-[#9693A7]">
                        {doc.folder}
                      </span>
                    </div>
                  </button>
                  <button
                    type="button"
                    aria-label={`Delete ${doc.original_filename}`}
                    onClick={() => deleteMutation.mutate(doc.id)}
                    className="p-1 text-[#9693A7] hover:text-[#F87171]"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </li>
              ))}
            </ul>
          )}
        </GlassCard>

        <div className="space-y-6">
          <GlassCard>
            {!effectiveDocId ? (
              <EmptyState
                icon={<FileText className="h-6 w-6" />}
                title="Select a document"
                description="Choose a document on the left to inspect extracted text and ask AI questions."
              />
            ) : detailQuery.isLoading ? (
              <LoadingSkeleton lines={5} />
            ) : detailQuery.isError || !detailQuery.data ? (
              <ErrorPanel
                message="Could not load document preview."
                onRetry={() => detailQuery.refetch()}
              />
            ) : (
              <div className="space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#29263A] pb-3">
                  <div>
                    <h3 className="text-base font-semibold text-[#F5F3FF]">
                      {detailQuery.data.document.original_filename}
                    </h3>
                    <p className="font-mono text-xs text-[#9693A7]">
                      {detailQuery.data.chunks.length} indexed chunk(s) •{" "}
                      {detailQuery.data.document.size_bytes} bytes
                    </p>
                  </div>
                  <StatusBadge tone="purple">
                    {detailQuery.data.document.folder}
                  </StatusBadge>
                </div>

                <div className="max-h-64 overflow-y-auto rounded-xl border border-[#29263A] bg-[#08080D] p-4 font-mono text-xs leading-relaxed text-[#F5F3FF] whitespace-pre-wrap">
                  {detailQuery.data.preview_text || "No text extracted."}
                </div>

                <form
                  onSubmit={handleAsk}
                  className="space-y-3 border-t border-[#29263A] pt-4"
                >
                  <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-[#C084FC]">
                    <Sparkles className="h-4 w-4" />
                    Ask Document Intelligence
                  </div>
                  <div className="flex gap-2">
                    <div className="flex-1">
                      <Input
                        value={question}
                        onChange={(e) => setQuestion(e.target.value)}
                        placeholder="Ask a question about this document..."
                      />
                    </div>
                    <NeonButton
                      type="submit"
                      isLoading={askMutation.isPending}
                      disabled={!question.trim()}
                    >
                      Ask AI
                    </NeonButton>
                  </div>
                </form>

                {qaResult ? (
                  <div className="rounded-xl border border-[#A855F7]/40 bg-[#10101A] p-4 space-y-3">
                    <p className="text-sm text-[#F5F3FF] whitespace-pre-wrap">
                      {qaResult.answer}
                    </p>
                    {qaResult.citations.length > 0 ? (
                      <div className="flex flex-wrap gap-1.5 border-t border-[#29263A] pt-2.5">
                        {qaResult.citations.map((c, idx) => (
                          <StatusBadge key={idx} tone="info">
                            {c.title}
                          </StatusBadge>
                        ))}
                      </div>
                    ) : null}
                  </div>
                ) : null}
              </div>
            )}
          </GlassCard>
        </div>
      </div>
    </div>
  );
}
