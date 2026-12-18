import { cn } from "@/lib/utils";

export interface TabItem<T extends string = string> {
  id: T;
  label: string;
}

export interface TabsProps<T extends string = string> {
  items: TabItem<T>[];
  value: T;
  onChange: (value: T) => void;
  className?: string;
}

/** Segmented tab switcher with neon purple active indicator. */
export function Tabs<T extends string = string>({
  items,
  value,
  onChange,
  className,
}: TabsProps<T>) {
  return (
    <div
      role="tablist"
      className={cn(
        "inline-flex rounded-xl border border-[#29263A] bg-[#10101A] p-1",
        className,
      )}
    >
      {items.map((item) => {
        const active = item.id === value;
        return (
          <button
            key={item.id}
            type="button"
            role="tab"
            aria-selected={active}
            onClick={() => onChange(item.id)}
            className={cn(
              "rounded-lg px-3 py-1.5 text-xs font-medium transition-all",
              active
                ? "bg-[#A855F7]/20 text-[#F5F3FF] border border-[#A855F7]/40 shadow-neon"
                : "text-[#9693A7] hover:text-[#F5F3FF]",
            )}
          >
            {item.label}
          </button>
        );
      })}
    </div>
  );
}
