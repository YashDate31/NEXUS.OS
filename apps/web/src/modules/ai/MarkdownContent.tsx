import { Check, Copy } from "lucide-react";
import { useState } from "react";

export interface MarkdownContentProps {
  content: string;
}

interface Segment {
  type: "text" | "code";
  lang?: string;
  value: string;
}

function splitMarkdownSegments(raw: string): Segment[] {
  const segments: Segment[] = [];
  const regex = /```([a-zA-Z0-9_-]*)\n([\s\S]*?)```/g;
  let lastIndex = 0;
  let match: RegExpExecArray | null = regex.exec(raw);

  while (match !== null) {
    if (match.index > lastIndex) {
      segments.push({ type: "text", value: raw.slice(lastIndex, match.index) });
    }
    segments.push({
      type: "code",
      lang: match[1] || "text",
      value: match[2].replace(/\n$/, ""),
    });
    lastIndex = match.index + match[0].length;
    match = regex.exec(raw);
  }

  if (lastIndex < raw.length) {
    segments.push({ type: "text", value: raw.slice(lastIndex) });
  }
  return segments;
}

function CodeBlock({ lang, value }: { lang: string; value: string }) {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    try {
      await navigator.clipboard?.writeText(value);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1500);
    } catch {
      // Clipboard API unavailable in restricted contexts
    }
  };

  return (
    <div className="my-2 overflow-hidden rounded-xl border border-[#29263A] bg-[#08080D]">
      <div className="flex items-center justify-between border-b border-[#29263A] bg-[#10101A] px-3 py-1.5">
        <span className="font-mono text-[11px] uppercase text-[#C084FC]">
          {lang}
        </span>
        <button
          type="button"
          onClick={handleCopy}
          aria-label="Copy code block"
          className="inline-flex items-center gap-1 text-[11px] text-[#9693A7] hover:text-[#F5F3FF]"
        >
          {copied ? (
            <>
              <Check className="h-3 w-3 text-[#34D399]" />
              Copied
            </>
          ) : (
            <>
              <Copy className="h-3 w-3" />
              Copy
            </>
          )}
        </button>
      </div>
      <pre className="overflow-x-auto p-3 font-mono text-xs leading-relaxed text-[#F5F3FF]">
        <code>{value}</code>
      </pre>
    </div>
  );
}

/** Safe React Markdown + fenced code block renderer (no raw HTML injection). */
export function MarkdownContent({ content }: MarkdownContentProps) {
  const segments = splitMarkdownSegments(content);

  return (
    <div className="space-y-2 text-sm leading-relaxed text-[#F5F3FF]">
      {segments.map((seg, idx) =>
        seg.type === "code" ? (
          <CodeBlock key={idx} lang={seg.lang ?? "text"} value={seg.value} />
        ) : (
          <div key={idx} className="whitespace-pre-wrap break-words">
            {seg.value.split(/(`[^`]+`)/g).map((part, pIdx) =>
              part.startsWith("`") && part.endsWith("`") && part.length >= 2 ? (
                <code
                  key={pIdx}
                  className="rounded bg-[#08080D] px-1.5 py-0.5 font-mono text-xs text-[#C084FC]"
                >
                  {part.slice(1, -1)}
                </code>
              ) : (
                <span key={pIdx}>{part}</span>
              ),
            )}
          </div>
        ),
      )}
    </div>
  );
}
