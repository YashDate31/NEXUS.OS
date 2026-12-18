import type { InputHTMLAttributes } from "react";

import { cn } from "@/lib/utils";

export interface InputProps extends InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  error?: string;
}

/** Accessible dark-mode input field with optional label and validation error. */
export function Input({
  label,
  error,
  id,
  className,
  ...props
}: InputProps) {
  const inputId = id ?? label?.toLowerCase().replace(/\s+/g, "-");
  return (
    <div className="space-y-1.5">
      {label ? (
        <label
          htmlFor={inputId}
          className="block text-xs font-medium uppercase tracking-wider text-[#9693A7]"
        >
          {label}
        </label>
      ) : null}
      <input
        id={inputId}
        className={cn(
          "w-full rounded-lg border border-[#29263A] bg-[#10101A] px-3 py-2 text-sm text-[#F5F3FF] placeholder:text-[#9693A7]/60 transition-colors focus:border-[#A855F7] focus:outline-none",
          error && "border-[#EF4444]/70 focus:border-[#EF4444]",
          className,
        )}
        {...props}
      />
      {error ? <p className="text-xs text-[#F87171]">{error}</p> : null}
    </div>
  );
}
