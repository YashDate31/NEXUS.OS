import type { ReactNode } from "react";

import { GlassCard } from "@/components/ui/GlassCard";
import { NeonButton } from "@/components/ui/NeonButton";

export interface EmptyStateProps {
  icon?: ReactNode;
  title: string;
  description: string;
  actionLabel?: string;
  onAction?: () => void;
}

/** Actionable empty state when a user collection has zero records. */
export function EmptyState({
  icon,
  title,
  description,
  actionLabel,
  onAction,
}: EmptyStateProps) {
  return (
    <GlassCard className="flex flex-col items-center justify-center py-12 text-center">
      {icon ? (
        <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-xl border border-[#29263A] bg-[#10101A] text-[#C084FC]">
          {icon}
        </div>
      ) : null}
      <h3 className="text-base font-semibold text-[#F5F3FF]">{title}</h3>
      <p className="mt-1.5 max-w-md text-sm text-[#9693A7]">{description}</p>
      {actionLabel && onAction ? (
        <NeonButton className="mt-5" onClick={onAction}>
          {actionLabel}
        </NeonButton>
      ) : null}
    </GlassCard>
  );
}
