import { ChevronLeft, ChevronRight, Cpu, X } from "lucide-react";
import { NavLink } from "react-router-dom";

import { OS_MODULES } from "@/core/registry/modules";
import { useUiStore } from "@/core/stores/uiStore";
import { cn } from "@/lib/utils";

/** Persistent cyberpunk left navigation dock with mobile drawer support. */
export function Sidebar() {
  const { sidebarCollapsed, mobileMenuOpen, toggleSidebar, setMobileMenuOpen } =
    useUiStore();

  return (
    <>
      {mobileMenuOpen ? (
        <div
          aria-hidden="true"
          className="fixed inset-0 z-40 bg-black/60 backdrop-blur-sm lg:hidden"
          onClick={() => setMobileMenuOpen(false)}
        />
      ) : null}

      <aside
        aria-label="NEXUS.OS Navigation"
        className={cn(
          "fixed inset-y-0 left-0 z-50 flex flex-col border-r border-[#29263A] bg-[#10101A]/95 backdrop-blur-xl transition-all duration-200 lg:static lg:z-auto",
          sidebarCollapsed ? "lg:w-20" : "lg:w-64",
          mobileMenuOpen
            ? "w-64 translate-x-0"
            : "-translate-x-full lg:translate-x-0",
        )}
      >
        <div className="flex h-16 items-center justify-between border-b border-[#29263A] px-4">
          <div className="flex items-center gap-2.5 overflow-hidden">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-[#A855F7]/50 bg-[#A855F7]/15 text-[#C084FC] shadow-neon">
              <Cpu className="h-5 w-5" />
            </div>
            {!sidebarCollapsed ? (
              <div className="min-w-0">
                <p className="truncate text-sm font-semibold tracking-wider text-[#F5F3FF]">
                  NEXUS.OS
                </p>
                <p className="truncate font-mono text-[10px] uppercase tracking-widest text-[#9693A7]">
                  v0.1 // CORE
                </p>
              </div>
            ) : null}
          </div>

          <button
            type="button"
            aria-label="Close mobile navigation"
            onClick={() => setMobileMenuOpen(false)}
            className="rounded-lg p-1.5 text-[#9693A7] hover:bg-[#151521] hover:text-[#F5F3FF] lg:hidden"
          >
            <X className="h-4 w-4" />
          </button>

          <button
            type="button"
            aria-label={sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
            onClick={toggleSidebar}
            className="hidden rounded-lg p-1.5 text-[#9693A7] hover:bg-[#151521] hover:text-[#F5F3FF] lg:inline-flex"
          >
            {sidebarCollapsed ? (
              <ChevronRight className="h-4 w-4" />
            ) : (
              <ChevronLeft className="h-4 w-4" />
            )}
          </button>
        </div>

        <nav className="flex-1 space-y-1 overflow-y-auto p-3">
          {OS_MODULES.map((mod) => {
            const Icon = mod.icon;
            return (
              <NavLink
                key={mod.id}
                to={mod.path}
                end={mod.path === "/"}
                onClick={() => setMobileMenuOpen(false)}
                className={({ isActive }) =>
                  cn(
                    "group flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-all",
                    isActive
                      ? "border border-[#A855F7]/40 bg-[#A855F7]/15 text-[#F5F3FF] shadow-neon"
                      : "border border-transparent text-[#9693A7] hover:border-[#29263A] hover:bg-[#151521] hover:text-[#F5F3FF]",
                    sidebarCollapsed && "lg:justify-center lg:px-2",
                  )
                }
                title={sidebarCollapsed ? mod.label : undefined}
              >
                <Icon className="h-4 w-4 shrink-0 text-[#C084FC]" />
                {!sidebarCollapsed ? (
                  <span className="truncate">{mod.label}</span>
                ) : null}
              </NavLink>
            );
          })}
        </nav>

        <div className="border-t border-[#29263A] p-3">
          <div
            className={cn(
              "rounded-xl border border-[#29263A] bg-[#151521]/70 px-3 py-2",
              sidebarCollapsed && "lg:px-2 lg:text-center",
            )}
          >
            <p className="font-mono text-[10px] uppercase tracking-widest text-[#C084FC]">
              {sidebarCollapsed ? "SYNC" : "NEURAL BUS"}
            </p>
            {!sidebarCollapsed ? (
              <p className="mt-0.5 text-xs text-[#9693A7]">
                Think. Connect. Automate.
              </p>
            ) : null}
          </div>
        </div>
      </aside>
    </>
  );
}
