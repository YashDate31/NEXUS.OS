import { ArrowRight, Trash2 } from "lucide-react";

import { StatusBadge } from "@/components/ui/StatusBadge";
import type { WorkflowEdgeDef, WorkflowNodeDef } from "@/core/types/api";
import { cn } from "@/lib/utils";

export interface WorkflowCanvasProps {
  nodes: WorkflowNodeDef[];
  edges: WorkflowEdgeDef[];
  selectedNodeId: string | null;
  onSelectNode: (id: string) => void;
  onDeleteNode: (id: string) => void;
}

/** Visual cyberpunk node pipeline canvas showing connected workflow steps and branches. */
export function WorkflowCanvas({
  nodes,
  edges,
  selectedNodeId,
  onSelectNode,
  onDeleteNode,
}: WorkflowCanvasProps) {
  if (nodes.length === 0) {
    return (
      <div className="rounded-xl border border-dashed border-[#29263A] bg-[#08080D] p-10 text-center text-sm text-[#9693A7]">
        Add nodes from the Node Palette above to design your automation DAG.
      </div>
    );
  }

  return (
    <div className="space-y-4 rounded-xl border border-[#29263A] bg-[#08080D] p-4">
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
        {nodes.map((node, idx) => {
          const outgoing = edges.filter((e) => e.source === node.id);
          const isSelected = node.id === selectedNodeId;
          return (
            <div
              key={node.id}
              onClick={() => onSelectNode(node.id)}
              className={cn(
                "cursor-pointer rounded-xl border p-3.5 transition-all",
                isSelected
                  ? "border-[#A855F7] bg-[#A855F7]/15 shadow-neon"
                  : "border-[#29263A] bg-[#151521]/90 hover:border-[#A855F7]/50",
              )}
            >
              <div className="flex items-center justify-between gap-2">
                <StatusBadge tone="purple">
                  #{idx + 1} {node.type}
                </StatusBadge>
                <button
                  type="button"
                  aria-label={`Remove node ${node.id}`}
                  onClick={(e) => {
                    e.stopPropagation();
                    onDeleteNode(node.id);
                  }}
                  className="text-[#9693A7] hover:text-[#F87171]"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
              <p className="mt-2 font-mono text-xs text-[#F5F3FF]">
                ID: {node.id}
              </p>
              {outgoing.length > 0 ? (
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {outgoing.map((edge, eIdx) => (
                    <span
                      key={eIdx}
                      className="inline-flex items-center gap-1 rounded border border-[#29263A] bg-[#10101A] px-1.5 py-0.5 font-mono text-[10px] text-[#C084FC]"
                    >
                      <ArrowRight className="h-2.5 w-2.5" />
                      {edge.target}
                      {edge.sourceHandle ? ` (${edge.sourceHandle})` : ""}
                    </span>
                  ))}
                </div>
              ) : (
                <p className="mt-2 font-mono text-[10px] text-[#9693A7]">
                  Terminal node
                </p>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
