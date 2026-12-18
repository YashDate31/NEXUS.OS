import { Outlet } from "react-router-dom";

import { CommandPalette } from "./CommandPalette";
import { Sidebar } from "./Sidebar";
import { TopBar } from "./TopBar";

/** Primary authenticated workspace layout shell for NEXUS.OS. */
export function AppShell() {
  return (
    <div className="flex min-h-screen bg-[#08080D] text-[#F5F3FF]">
      <Sidebar />
      <div className="flex min-w-0 flex-1 flex-col">
        <TopBar />
        <main className="nexus-grid-bg flex-1 overflow-y-auto p-4 sm:p-6">
          <div className="mx-auto max-w-7xl">
            <Outlet />
          </div>
        </main>
      </div>
      <CommandPalette />
    </div>
  );
}
