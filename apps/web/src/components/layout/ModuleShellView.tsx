import { ArrowRight, Command } from "lucide-react";
import { useNavigate } from "react-router-dom";

import { GlassCard } from "@/components/ui/GlassCard";
import { NeonButton } from "@/components/ui/NeonButton";
import { StatusBadge } from "@/components/ui/StatusBadge";
import type { OsModuleDefinition } from "@/core/registry/modules";
import { useUiStore } from "@/core/stores/uiStore";

export interface ModuleShellViewProps {
  module: OsModuleDefinition;
  milestoneLabel: string;
}

/** Clean M1 OS module shell page before backend-integrated features land in M2–M8. */
export function ModuleShellView({
  module,
  milestoneLabel,
}: ModuleShellViewProps) {
  const navigate = useNavigate();
  const openCommandPalette = useUiStore((s) => s.openCommandPalette);
  const Icon = module.icon;

  return (
    <div className="space-y-6">
      <GlassCard accent>
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-start gap-4">
            <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl border border-[#A855F7]/40 bg-[#A855F7]/15 text-[#C084FC] shadow-neon">
              <Icon className="h-6 w-6" />
            </div>
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <h2 className="text-xl font-semibold text-[#F5F3FF]">
                  {module.label}
                </h2>
                <StatusBadge tone="purple">{milestoneLabel}</StatusBadge>
              </div>
              <p className="mt-1 text-sm text-[#9693A7]">
                {module.description}
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <NeonButton variant="secondary" onClick={openCommandPalette}>
              <Command className="h-4 w-4" />
              Command Palette
            </NeonButton>
            {module.path !== "/" ? (
              <NeonButton onClick={() => navigate("/")}>
                Command Center
                <ArrowRight className="h-4 w-4" />
              </NeonButton>
            ) : (
              <NeonButton onClick={() => navigate("/settings")}>
                Open Settings
                <ArrowRight className="h-4 w-4" />
              </NeonButton>
            )}
          </div>
        </div>
      </GlassCard>
    </div>
  );
}
