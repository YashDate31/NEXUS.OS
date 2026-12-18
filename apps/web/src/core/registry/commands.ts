import { Plus, Sparkles, Terminal } from "lucide-react";
import type { LucideIcon } from "lucide-react";

import { OS_MODULES } from "./modules";

export type CommandCategory = "Navigation" | "Quick Actions" | "System";

export interface PaletteCommand {
  id: string;
  title: string;
  subtitle: string;
  category: CommandCategory;
  icon: LucideIcon;
  keywords: string[];
  shortcut?: string;
  actionType: "navigate" | "quick-task" | "quick-note" | "toggle-sidebar";
  targetPath?: string;
}

/** Build the default declarative command registry for the Ctrl+K palette. */
export function getRegisteredCommands(): PaletteCommand[] {
  const navCommands: PaletteCommand[] = OS_MODULES.map((mod) => ({
    id: `nav:${mod.id}`,
    title: `Open ${mod.label}`,
    subtitle: mod.description,
    category: "Navigation",
    icon: mod.icon,
    keywords: [mod.id, mod.label.toLowerCase(), mod.path],
    shortcut: mod.shortcut,
    actionType: "navigate",
    targetPath: mod.path,
  }));

  const actionCommands: PaletteCommand[] = [
    {
      id: "action:quick-task",
      title: "Quick Create Task",
      subtitle: "Navigate to Tasks & Projects to capture a new task",
      category: "Quick Actions",
      icon: Plus,
      keywords: ["task", "todo", "create", "new"],
      actionType: "quick-task",
      targetPath: "/tasks?action=new",
    },
    {
      id: "action:quick-note",
      title: "Quick Create Note",
      subtitle: "Open Neural Memory to record a new knowledge note",
      category: "Quick Actions",
      icon: Sparkles,
      keywords: ["note", "memory", "knowledge", "new"],
      actionType: "quick-note",
      targetPath: "/memory?action=new",
    },
    {
      id: "system:toggle-sidebar",
      title: "Toggle Navigation Dock",
      subtitle: "Collapse or expand the left OS navigation sidebar",
      category: "System",
      icon: Terminal,
      keywords: ["sidebar", "dock", "collapse", "layout"],
      actionType: "toggle-sidebar",
    },
  ];

  return [...navCommands, ...actionCommands];
}

export function filterCommands(
  commands: PaletteCommand[],
  query: string,
): PaletteCommand[] {
  const q = query.trim().toLowerCase();
  if (!q) return commands;
  return commands.filter(
    (cmd) =>
      cmd.title.toLowerCase().includes(q) ||
      cmd.subtitle.toLowerCase().includes(q) ||
      cmd.keywords.some((kw) => kw.includes(q)),
  );
}
