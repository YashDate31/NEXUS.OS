import { useMutation, useQueryClient } from "@tanstack/react-query";
import { FileSearch, Search } from "lucide-react";
import { useEffect, useMemo, useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";

import { Input } from "@/components/ui/Input";
import { Modal } from "@/components/ui/Modal";
import { NeonButton } from "@/components/ui/NeonButton";
import { Textarea } from "@/components/ui/Textarea";
import { apiRequest } from "@/core/api/client";
import {
  filterCommands,
  getRegisteredCommands,
  type PaletteCommand,
} from "@/core/registry/commands";
import { useAuthStore } from "@/core/stores/authStore";
import { useUiStore } from "@/core/stores/uiStore";
import type { GlobalSearchItem, GlobalSearchResponse } from "@/core/types/api";
import { cn } from "@/lib/utils";

interface PaletteEntry {
  id: string;
  title: string;
  subtitle: string;
  category: string;
  command?: PaletteCommand;
  searchResult?: GlobalSearchItem;
}

/** Global Ctrl+K / Cmd+K Command Palette with live search and Quick Task/Note capture. */
export function CommandPalette() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const accessToken = useAuthStore((s) => s.accessToken);
  const {
    commandPaletteOpen,
    closeCommandPalette,
    toggleCommandPalette,
    toggleSidebar,
  } = useUiStore();

  const [query, setQuery] = useState("");
  const [selectedIndex, setSelectedIndex] = useState(0);
  const [remoteResults, setRemoteResults] = useState<GlobalSearchItem[]>([]);
  const [quickModal, setQuickModal] = useState<"task" | "note" | null>(null);

  const [quickTitle, setQuickTitle] = useState("");
  const [quickBody, setQuickBody] = useState("");

  const allCommands = useMemo(() => getRegisteredCommands(), []);
  const filteredCommands = useMemo(
    () => filterCommands(allCommands, query),
    [allCommands, query],
  );

  useEffect(() => {
    const onGlobalKeyDown = (event: KeyboardEvent) => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        toggleCommandPalette();
      }
    };
    window.addEventListener("keydown", onGlobalKeyDown);
    return () => window.removeEventListener("keydown", onGlobalKeyDown);
  }, [toggleCommandPalette]);

  useEffect(() => {
    if (!commandPaletteOpen) {
      setQuery("");
      setSelectedIndex(0);
      setRemoteResults([]);
      return;
    }
    const q = query.trim();
    if (!accessToken || q.length < 2) {
      setRemoteResults([]);
      return;
    }
    const timer = window.setTimeout(async () => {
      try {
        const res = await apiRequest<GlobalSearchResponse>(
          `/search?q=${encodeURIComponent(q)}`,
        );
        setRemoteResults(res.results);
      } catch {
        setRemoteResults([]);
      }
    }, 180);
    return () => window.clearTimeout(timer);
  }, [accessToken, commandPaletteOpen, query]);

  const entries: PaletteEntry[] = useMemo(() => {
    const cmdEntries: PaletteEntry[] = filteredCommands.map((cmd) => ({
      id: cmd.id,
      title: cmd.title,
      subtitle: cmd.subtitle,
      category: cmd.category,
      command: cmd,
    }));
    const searchEntries: PaletteEntry[] = remoteResults.map((item) => ({
      id: `search:${item.item_type}:${item.id}`,
      title: item.title,
      subtitle: item.subtitle,
      category: item.item_type.toUpperCase(),
      searchResult: item,
    }));
    return [...cmdEntries, ...searchEntries];
  }, [filteredCommands, remoteResults]);

  const quickTaskMutation = useMutation({
    mutationFn: () =>
      apiRequest("/tasks", {
        method: "POST",
        body: { title: quickTitle, description: quickBody || null },
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["tasks"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
      setQuickTitle("");
      setQuickBody("");
      setQuickModal(null);
    },
  });

  const quickNoteMutation = useMutation({
    mutationFn: () =>
      apiRequest("/memory/notes", {
        method: "POST",
        body: { title: quickTitle, content: quickBody },
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["notes"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
      setQuickTitle("");
      setQuickBody("");
      setQuickModal(null);
    },
  });

  const executeEntry = (entry: PaletteEntry) => {
    closeCommandPalette();
    if (entry.searchResult) {
      navigate(entry.searchResult.target_path);
      return;
    }
    const cmd = entry.command;
    if (!cmd) return;
    if (cmd.actionType === "toggle-sidebar") {
      toggleSidebar();
      return;
    }
    if (cmd.actionType === "quick-task") {
      setQuickModal("task");
      return;
    }
    if (cmd.actionType === "quick-note") {
      setQuickModal("note");
      return;
    }
    if (cmd.targetPath) {
      navigate(cmd.targetPath);
    }
  };

  const handleQuickSubmit = (e: FormEvent) => {
    e.preventDefault();
    if (quickModal === "task") quickTaskMutation.mutate();
    if (quickModal === "note") quickNoteMutation.mutate();
  };

  return (
    <>
      {commandPaletteOpen ? (
        <div
          role="dialog"
          aria-modal="true"
          aria-label="Global Command Palette"
          className="fixed inset-0 z-50 flex items-start justify-center bg-black/70 px-4 pt-20 backdrop-blur-sm"
          onClick={closeCommandPalette}
        >
          <div
            className="nexus-glass w-full max-w-xl overflow-hidden rounded-2xl border border-[#A855F7]/40 shadow-neon"
            onClick={(e) => e.stopPropagation()}
            onKeyDown={(e) => {
              if (e.key === "Escape") {
                closeCommandPalette();
              } else if (e.key === "ArrowDown") {
                e.preventDefault();
                setSelectedIndex((prev) =>
                  entries.length === 0 ? 0 : (prev + 1) % entries.length,
                );
              } else if (e.key === "ArrowUp") {
                e.preventDefault();
                setSelectedIndex((prev) =>
                  entries.length === 0
                    ? 0
                    : (prev - 1 + entries.length) % entries.length,
                );
              } else if (e.key === "Enter" && entries[selectedIndex]) {
                e.preventDefault();
                executeEntry(entries[selectedIndex]);
              }
            }}
          >
            <div className="flex items-center gap-3 border-b border-[#29263A] px-4 py-3">
              <Search className="h-4 w-4 text-[#C084FC]" />
              <input
                autoFocus
                value={query}
                onChange={(e) => {
                  setQuery(e.target.value);
                  setSelectedIndex(0);
                }}
                placeholder="Type a command, search tasks/notes/vault, or quick create..."
                className="w-full bg-transparent text-sm text-[#F5F3FF] placeholder:text-[#9693A7] focus:outline-none"
              />
              <kbd className="rounded border border-[#29263A] bg-[#08080D] px-1.5 py-0.5 font-mono text-[10px] text-[#9693A7]">
                ESC
              </kbd>
            </div>

            <ul className="max-h-80 overflow-y-auto p-2" role="listbox">
              {entries.length === 0 ? (
                <li className="px-4 py-8 text-center text-sm text-[#9693A7]">
                  No matching commands or records found for &ldquo;{query}&rdquo;.
                </li>
              ) : (
                entries.map((entry, idx) => {
                  const Icon = entry.command?.icon ?? FileSearch;
                  const active = idx === selectedIndex;
                  return (
                    <li key={entry.id}>
                      <button
                        type="button"
                        role="option"
                        aria-selected={active}
                        onMouseEnter={() => setSelectedIndex(idx)}
                        onClick={() => executeEntry(entry)}
                        className={cn(
                          "flex w-full items-center justify-between gap-3 rounded-xl px-3 py-2.5 text-left transition-colors",
                          active
                            ? "bg-[#A855F7]/20 text-[#F5F3FF] border border-[#A855F7]/40"
                            : "border border-transparent text-[#9693A7] hover:bg-[#151521]",
                        )}
                      >
                        <div className="flex items-center gap-3 min-w-0">
                          <Icon className="h-4 w-4 shrink-0 text-[#C084FC]" />
                          <div className="min-w-0">
                            <p className="truncate text-sm font-medium text-[#F5F3FF]">
                              {entry.title}
                            </p>
                            <p className="truncate text-xs text-[#9693A7]">
                              {entry.subtitle}
                            </p>
                          </div>
                        </div>
                        <span className="shrink-0 font-mono text-[10px] uppercase text-[#9693A7]">
                          {entry.category}
                        </span>
                      </button>
                    </li>
                  );
                })
              )}
            </ul>
          </div>
        </div>
      ) : null}

      <Modal
        open={quickModal !== null}
        onClose={() => setQuickModal(null)}
        title={quickModal === "task" ? "Quick Create Task" : "Quick Create Note"}
        description="Capture directly into your workspace without losing focus."
      >
        <form onSubmit={handleQuickSubmit} className="space-y-4">
          <Input
            label={quickModal === "task" ? "Task Title" : "Note Title"}
            value={quickTitle}
            onChange={(e) => setQuickTitle(e.target.value)}
            required
          />
          <Textarea
            label={quickModal === "task" ? "Details" : "Markdown Content"}
            rows={4}
            value={quickBody}
            onChange={(e) => setQuickBody(e.target.value)}
          />
          <div className="flex justify-end gap-2">
            <NeonButton
              variant="secondary"
              onClick={() => setQuickModal(null)}
            >
              Cancel
            </NeonButton>
            <NeonButton
              type="submit"
              isLoading={
                quickTaskMutation.isPending || quickNoteMutation.isPending
              }
            >
              {quickModal === "task" ? "Save Task" : "Save Note"}
            </NeonButton>
          </div>
        </form>
      </Modal>
    </>
  );
}
