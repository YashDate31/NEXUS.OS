import type { LucideIcon } from "lucide-react";
import {
  Bot,
  Brain,
  CheckSquare,
  FolderLock,
  LayoutDashboard,
  Settings,
  Workflow,
} from "lucide-react";

export type SidebarGroup = "core" | "intelligence" | "automation" | "system";

export interface OsModuleDefinition {
  id: string;
  label: string;
  shortLabel: string;
  path: string;
  icon: LucideIcon;
  group: SidebarGroup;
  description: string;
  shortcut?: string;
}

/**
 * Declarative module registry for NEXUS.OS.
 * Contributors add new OS modules here without modifying layout switch blocks.
 */
export const OS_MODULES: OsModuleDefinition[] = [
  {
    id: "command-center",
    label: "Command Center",
    shortLabel: "Command",
    path: "/",
    icon: LayoutDashboard,
    group: "core",
    description: "Telemetry, pending tasks, recent activity, and system status.",
    shortcut: "G C",
  },
  {
    id: "nexus-ai",
    label: "NEXUS AI",
    shortLabel: "AI",
    path: "/ai",
    icon: Bot,
    group: "intelligence",
    description: "Streaming AI workspace with RAG context and controlled tools.",
    shortcut: "G A",
  },
  {
    id: "neural-memory",
    label: "Neural Memory",
    shortLabel: "Memory",
    path: "/memory",
    icon: Brain,
    group: "intelligence",
    description: "Notes, semantic search, related links, and knowledge graph.",
    shortcut: "G M",
  },
  {
    id: "tasks",
    label: "Tasks & Projects",
    shortLabel: "Tasks",
    path: "/tasks",
    icon: CheckSquare,
    group: "core",
    description: "Kanban board, list view, calendar deadlines, and progress.",
    shortcut: "G T",
  },
  {
    id: "data-vault",
    label: "Data Vault",
    shortLabel: "Vault",
    path: "/vault",
    icon: FolderLock,
    group: "intelligence",
    description: "Document uploads, text extraction, search, and source Q&A.",
    shortcut: "G V",
  },
  {
    id: "automation-studio",
    label: "Automation Studio",
    shortLabel: "Automate",
    path: "/automation",
    icon: Workflow,
    group: "automation",
    description: "Visual workflow editor, triggers, AI nodes, and run logs.",
    shortcut: "G W",
  },
  {
    id: "settings",
    label: "Settings",
    shortLabel: "Settings",
    path: "/settings",
    icon: Settings,
    group: "system",
    description: "Profile, AI providers, theme, privacy, and session controls.",
    shortcut: "G S",
  },
];

export function getModuleByPath(pathname: string): OsModuleDefinition {
  return (
    OS_MODULES.find((mod) =>
      mod.path === "/" ? pathname === "/" : pathname.startsWith(mod.path),
    ) ?? OS_MODULES[0]
  );
}
