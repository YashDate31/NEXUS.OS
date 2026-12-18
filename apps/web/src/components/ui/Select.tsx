import type { SelectHTMLAttributes } from "react";

import { cn } from "@/lib/utils";

export interface SelectOption {
  label: string;
  value: string;
}

export interface SelectProps extends SelectHTMLAttributes<HTMLSelectElement> {
  label?: string;
  options: SelectOption[];
}

/** Accessible dark-mode select control. */
export function Select({
  label,
  options,
  id,
  className,
  ...props
}: SelectProps) {
  const selectId = id ?? label?.toLowerCase().replace(/\s+/g, "-");
  return (
    <div className="space-y-1.5">
      {label ? (
        <label
          htmlFor={selectId}
          className="block text-xs font-medium uppercase tracking-wider text-[#9693A7]"
        >
          {label}
        </label>
      ) : null}
      <select
        id={selectId}
        className={cn(
          "w-full rounded-lg border border-[#29263A] bg-[#10101A] px-3 py-2 text-sm text-[#F5F3FF] transition-colors focus:border-[#A855F7] focus:outline-none",
          className,
        )}
        {...props}
      >
        {options.map((opt) => (
          <option key={opt.value} value={opt.value} className="bg-[#10101A]">
            {opt.label}
          </option>
        ))}
      </select>
    </div>
  );
}
