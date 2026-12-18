import type { HTMLAttributes, ReactNode } from "react";

import { cn } from "@/lib/utils";

export interface GlassCardProps extends HTMLAttributes<HTMLDivElement> {
  children: ReactNode;
  accent?: boolean;
  interactive?: boolean;
}

/** Elevated cyberpunk glassmorphism card container. */
export function GlassCard({
  children,
  accent = false,
  interactive = false,
  className,
  ...props
}: GlassCardProps) {
  return (
    <div
      className={cn(
        "nexus-glass rounded-xl p-5 shadow-glass transition-all duration-200",
        accent && "border-[#A855F7]/45 shadow-neon",
        interactive && "hover:border-[#A855F7]/60 hover:bg-[#151521]/95",
        className,
      )}
      {...props}
    >
      {children}
    </div>
  );
}
