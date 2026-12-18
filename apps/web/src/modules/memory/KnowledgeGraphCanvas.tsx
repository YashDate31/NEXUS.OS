import type { KnowledgeGraphResponse } from "@/core/types/api";

export interface KnowledgeGraphCanvasProps {
  graph: KnowledgeGraphResponse;
  onSelectNoteId: (noteId: string) => void;
}

/** Interactive SVG cyberpunk knowledge graph plotting Notes, Tags, and semantic links. */
export function KnowledgeGraphCanvas({
  graph,
  onSelectNoteId,
}: KnowledgeGraphCanvasProps) {
  const width = 680;
  const height = 380;
  const cx = width / 2;
  const cy = height / 2;

  const noteNodes = graph.nodes.filter((n) => n.node_type === "note");
  const tagNodes = graph.nodes.filter((n) => n.node_type === "tag");

  const positions = new Map<string, { x: number; y: number }>();

  noteNodes.forEach((node, idx) => {
    const angle = (2 * Math.PI * idx) / Math.max(1, noteNodes.length);
    const radius = noteNodes.length <= 1 ? 0 : 120;
    positions.set(node.id, {
      x: cx + radius * Math.cos(angle),
      y: cy + radius * Math.sin(angle),
    });
  });

  tagNodes.forEach((node, idx) => {
    const angle = (2 * Math.PI * idx) / Math.max(1, tagNodes.length) + 0.35;
    const radius = 165;
    positions.set(node.id, {
      x: cx + radius * Math.cos(angle),
      y: cy + radius * Math.sin(angle),
    });
  });

  if (graph.nodes.length === 0) {
    return (
      <p className="py-12 text-center text-sm text-[#9693A7]">
        Create notes and tags to populate your Knowledge Graph.
      </p>
    );
  }

  return (
    <div className="overflow-hidden rounded-xl border border-[#29263A] bg-[#08080D]">
      <svg
        viewBox={`0 0 ${width} ${height}`}
        className="h-[360px] w-full"
        role="img"
        aria-label="Neural Memory Knowledge Graph"
      >
        {graph.edges.map((edge, idx) => {
          const src = positions.get(edge.source);
          const dst = positions.get(edge.target);
          if (!src || !dst) return null;
          const isSemantic = edge.relation === "semantically_related";
          return (
            <line
              key={idx}
              x1={src.x}
              y1={src.y}
              x2={dst.x}
              y2={dst.y}
              stroke={isSemantic ? "#A855F7" : "#29263A"}
              strokeWidth={isSemantic ? 2 : 1.2}
              strokeDasharray={isSemantic ? "4 3" : undefined}
              opacity={0.8}
            />
          );
        })}

        {graph.nodes.map((node) => {
          const pos = positions.get(node.id);
          if (!pos) return null;
          const isNote = node.node_type === "note";
          return (
            <g
              key={node.id}
              transform={`translate(${pos.x}, ${pos.y})`}
              className={isNote ? "cursor-pointer" : undefined}
              onClick={() => {
                if (isNote) {
                  onSelectNoteId(node.id.replace("note:", ""));
                }
              }}
            >
              <circle
                r={isNote ? 14 : 9}
                fill={isNote ? "#7C3AED" : "#151521"}
                stroke={isNote ? "#C084FC" : "#38BDF8"}
                strokeWidth={2}
              />
              <text
                y={isNote ? 26 : 20}
                textAnchor="middle"
                fill="#F5F3FF"
                fontSize={10}
                fontFamily="JetBrains Mono, monospace"
              >
                {node.label.length > 18
                  ? `${node.label.slice(0, 17)}…`
                  : node.label}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}
