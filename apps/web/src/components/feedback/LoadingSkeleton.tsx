import { cn } from "@/lib/utils";

export interface LoadingSkeletonProps {
  lines?: number;
  className?: string;
}

/** Cyberpunk shimmer skeleton for async loading states. */
export function LoadingSkeleton({ lines = 3, className }: LoadingSkeletonProps) {
  return (
    <div
      role="status"
      aria-label="Loading content"
      className={cn("space-y-3 animate-pulse", className)}
    >
      {Array.from({ length: lines }).map((_, idx) => (
        <div
          key={idx}
          className={cn(
            "h-4 rounded-md bg-[#29263A]/70",
            idx === 0 && "w-3/5",
            idx > 0 && idx < lines - 1 && "w-full",
            idx === lines - 1 && lines > 1 && "w-4/5",
          )}
        />
      ))}
    </div>
  );
}
