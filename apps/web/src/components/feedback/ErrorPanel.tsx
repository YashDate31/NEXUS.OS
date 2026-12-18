import { AlertTriangle } from "lucide-react";

import { GlassCard } from "@/components/ui/GlassCard";
import { NeonButton } from "@/components/ui/NeonButton";

export interface ErrorPanelProps {
  title?: string;
  message: string;
  requestId?: string;
  onRetry?: () => void;
}

/** Structured error feedback panel with optional retry action. */
export function ErrorPanel({
  title = "Operation Failed",
  message,
  requestId,
  onRetry,
}: ErrorPanelProps) {
  return (
    <GlassCard
      role="alert"
      className="border-[#EF4444]/40 bg-[#EF4444]/10 p-5"
    >
      <div className="flex items-start gap-3">
        <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-[#F87171]" />
        <div className="flex-1">
          <h3 className="text-sm font-semibold text-[#F5F3FF]">{title}</h3>
          <p className="mt-1 text-sm text-[#FCA5A5]">{message}</p>
          {requestId ? (
            <p className="mt-2 font-mono text-xs text-[#9693A7]">
              Request ID: {requestId}
            </p>
          ) : null}
          {onRetry ? (
            <NeonButton
              variant="secondary"
              size="sm"
              className="mt-3"
              onClick={onRetry}
            >
              Retry
            </NeonButton>
          ) : null}
        </div>
      </div>
    </GlassCard>
  );
}
