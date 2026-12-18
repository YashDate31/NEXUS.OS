import { LogOut, Menu, Search } from "lucide-react";
import { useLocation, useNavigate } from "react-router-dom";

import { StatusBadge } from "@/components/ui/StatusBadge";
import { apiRequest } from "@/core/api/client";
import { getModuleByPath } from "@/core/registry/modules";
import { useAuthStore } from "@/core/stores/authStore";
import { useUiStore } from "@/core/stores/uiStore";

/** Top OS telemetry bar with mobile nav toggle, active module title, Ctrl+K launcher, and sign out. */
export function TopBar() {
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const activeModule = getModuleByPath(pathname);
  const { setMobileMenuOpen, openCommandPalette } = useUiStore();
  const { user, clearSession } = useAuthStore();

  const handleLogout = async () => {
    try {
      await apiRequest<void>("/auth/logout", { method: "POST" });
    } catch {
      // Clear client state even if server session already expired
    } finally {
      clearSession();
      navigate("/login", { replace: true });
    }
  };

  return (
    <header className="sticky top-0 z-30 flex h-16 items-center justify-between gap-4 border-b border-[#29263A] bg-[#10101A]/85 px-4 backdrop-blur-xl sm:px-6">
      <div className="flex items-center gap-3 min-w-0">
        <button
          type="button"
          aria-label="Open navigation menu"
          onClick={() => setMobileMenuOpen(true)}
          className="rounded-lg border border-[#29263A] bg-[#151521] p-2 text-[#F5F3FF] hover:border-[#A855F7]/60 lg:hidden"
        >
          <Menu className="h-4 w-4" />
        </button>
        <div className="min-w-0">
          <h1 className="truncate text-base font-semibold text-[#F5F3FF]">
            {activeModule.label}
          </h1>
          <p className="hidden truncate text-xs text-[#9693A7] sm:block">
            {activeModule.description}
          </p>
        </div>
      </div>

      <div className="flex items-center gap-2.5">
        <button
          type="button"
          onClick={openCommandPalette}
          aria-label="Open command palette"
          className="flex items-center gap-2 rounded-xl border border-[#29263A] bg-[#151521] px-3 py-1.5 text-xs text-[#9693A7] transition-colors hover:border-[#A855F7]/60 hover:text-[#F5F3FF]"
        >
          <Search className="h-3.5 w-3.5 text-[#C084FC]" />
          <span className="hidden sm:inline">Search or jump...</span>
          <kbd className="rounded border border-[#29263A] bg-[#08080D] px-1.5 py-0.5 font-mono text-[10px] text-[#C084FC]">
            Ctrl+K
          </kbd>
        </button>

        {user ? (
          <div className="hidden items-center gap-2 md:flex">
            <StatusBadge tone="purple" pulse>
              @{user.username}
            </StatusBadge>
            <button
              type="button"
              aria-label="Sign out"
              onClick={handleLogout}
              className="rounded-lg border border-[#29263A] bg-[#151521] p-2 text-[#9693A7] transition-colors hover:border-[#EF4444]/50 hover:text-[#FCA5A5]"
              title="Sign out"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </div>
        ) : (
          <StatusBadge tone="purple" pulse className="hidden md:inline-flex">
            OS SHELL
          </StatusBadge>
        )}
      </div>
    </header>
  );
}
