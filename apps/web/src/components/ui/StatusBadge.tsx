import { cva, type VariantProps } from "class-variance-authority";
import type { ReactNode } from "react";

import { cn } from "@/lib/utils";

const badgeVariants = cva(
  "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium font-mono",
  {
    variants: {
      tone: {
        neutral: "border-[#29263A] bg-[#10101A] text-[#9693A7]",
        purple: "border-[#A855F7]/40 bg-[#A855F7]/15 text-[#C084FC]",
        success: "border-[#10B981]/40 bg-[#10B981]/15 text-[#34D399]",
        warning: "border-[#F59E0B]/40 bg-[#F59E0B]/15 text-[#FBBF24]",
        danger: "border-[#EF4444]/40 bg-[#EF4444]/15 text-[#F87171]",
        info: "border-[#38BDF8]/40 bg-[#38BDF8]/15 text-[#7DD3FC]",
      },
    },
    defaultVariants: {
      tone: "neutral",
    },
  },
);

export interface StatusBadgeProps extends VariantProps<typeof badgeVariants> {
  children: ReactNode;
  pulse?: boolean;
  className?: string;
}

/** Semantic status pill with optional live telemetry dot. */
export function StatusBadge({
  children,
  tone,
  pulse = false,
  className,
}: StatusBadgeProps) {
  return (
    <span className={cn(badgeVariants({ tone }), className)}>
      {pulse ? (
        <span className="h-1.5 w-1.5 rounded-full bg-current animate-pulse" />
      ) : null}
      {children}
    </span>
  );
}
