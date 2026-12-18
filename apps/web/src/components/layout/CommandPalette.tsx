import { Search } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";

import {
  filterCommands,
  getRegisteredCommands,
  type PaletteCommand,
} from "@/core/registry/commands";
import { useUiStore } from "@/core/stores/uiStore";
import { cn } from "@/lib/utils";

/** Global Ctrl+K / Cmd+K Command Palette with keyboard navigation. */
export function CommandPalette() {
  const navigate = useNavigate();
  const {
    commandPaletteOpen,
    closeCommandPalette,
    toggleCommandPalette,
    toggleSidebar,
  } = useUiStore();

  const [query, setQuery] = useState("");
  const [selectedIndex, setSelectedIndex] = useState(0);

  const allCommands = useMemo(() => getRegisteredCommands(), []);
  const filtered = useMemo(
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
    }
  }, [commandPaletteOpen]);

  const executeCommand = (cmd: PaletteCommand) => {
    closeCommandPalette();
    if (cmd.actionType === "toggle-sidebar") {
      toggleSidebar();
      return;
    }
    if (cmd.targetPath) {
      navigate(cmd.targetPath);
    }
  };

  if (!commandPaletteOpen) return null;

  return (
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
              filtered.length === 0 ? 0 : (prev + 1) % filtered.length,
            );
          } else if (e.key === "ArrowUp") {
            e.preventDefault();
            setSelectedIndex((prev) =>
              filtered.length === 0
                ? 0
                : (prev - 1 + filtered.length) % filtered.length,
            );
          } else if (e.key === "Enter" && filtered[selectedIndex]) {
            e.preventDefault();
            executeCommand(filtered[selectedIndex]);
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
            placeholder="Type a command, module, or quick action..."
            className="w-full bg-transparent text-sm text-[#F5F3FF] placeholder:text-[#9693A7] focus:outline-none"
          />
          <kbd className="rounded border border-[#29263A] bg-[#08080D] px-1.5 py-0.5 font-mono text-[10px] text-[#9693A7]">
            ESC
          </kbd>
        </div>

        <ul className="max-h-80 overflow-y-auto p-2" role="listbox">
          {filtered.length === 0 ? (
            <li className="px-4 py-8 text-center text-sm text-[#9693A7]">
              No matching commands found for &ldquo;{query}&rdquo;.
            </li>
          ) : (
            filtered.map((cmd, idx) => {
              const Icon = cmd.icon;
              const active = idx === selectedIndex;
              return (
                <li key={cmd.id}>
                  <button
                    type="button"
                    role="option"
                    aria-selected={active}
                    onMouseEnter={() => setSelectedIndex(idx)}
                    onClick={() => executeCommand(cmd)}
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
                          {cmd.title}
                        </p>
                        <p className="truncate text-xs text-[#9693A7]">
                          {cmd.subtitle}
                        </p>
                      </div>
                    </div>
                    <span className="shrink-0 font-mono text-[10px] uppercase text-[#9693A7]">
                      {cmd.category}
                    </span>
                  </button>
                </li>
              );
            })
          )}
        </ul>
      </div>
    </div>
  );
}
