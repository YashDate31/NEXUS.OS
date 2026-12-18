import { cva, type VariantProps } from "class-variance-authority";
import type { ButtonHTMLAttributes, ReactNode } from "react";

import { cn } from "@/lib/utils";

const buttonVariants = cva(
  "inline-flex items-center justify-center gap-2 rounded-lg text-sm font-medium transition-all duration-150 disabled:pointer-events-none disabled:opacity-50",
  {
    variants: {
      variant: {
        primary:
          "bg-[#A855F7] text-[#F5F3FF] hover:bg-[#7C3AED] shadow-neon border border-[#C084FC]/30",
        secondary:
          "bg-[#151521] text-[#F5F3FF] border border-[#29263A] hover:border-[#A855F7]/60 hover:bg-[#1B1B2B]",
        ghost:
          "bg-transparent text-[#9693A7] hover:text-[#F5F3FF] hover:bg-[#151521]",
        danger:
          "bg-[#EF4444]/15 text-[#FCA5A5] border border-[#EF4444]/40 hover:bg-[#EF4444]/25",
      },
      size: {
        sm: "h-8 px-3 text-xs",
        md: "h-9 px-4",
        lg: "h-10 px-5 text-base",
        icon: "h-9 w-9 p-0",
      },
    },
    defaultVariants: {
      variant: "primary",
      size: "md",
    },
  },
);

export interface NeonButtonProps
  extends ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {
  children: ReactNode;
  isLoading?: boolean;
}

/** Accessible button styled to match NEXUS.OS cyberpunk controls. */
export function NeonButton({
  children,
  variant,
  size,
  isLoading = false,
  disabled,
  className,
  type = "button",
  ...props
}: NeonButtonProps) {
  return (
    <button
      type={type}
      disabled={disabled || isLoading}
      className={cn(buttonVariants({ variant, size }), className)}
      {...props}
    >
      {isLoading ? (
        <span
          aria-hidden="true"
          className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-current border-t-transparent"
        />
      ) : null}
      {children}
    </button>
  );
}
