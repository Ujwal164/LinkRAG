import { useEffect, useMemo, useRef, useState } from "react";

import { forceLayout } from "./forceLayout.js";

const LABEL_ALL_UP_TO = 24; // bigger graphs only label the notes in focus

// The drawing. `steps` maps note id -> rank for a traced question,
// `followed` holds the "a|b" pairs whose link was used by that question.
export default function NoteGraph({ nodes, edges, selected, onSelect, steps, followed }) {
  const box = useRef(null);
  const [width, setWidth] = useState(0);
  const [hovered, setHovered] = useState(null);

  useEffect(() => {
    const observer = new ResizeObserver(([entry]) => setWidth(entry.contentRect.width));
    observer.observe(box.current);
    return () => observer.disconnect();
  }, []);

  const layout = useMemo(() => forceLayout(nodes, edges), [nodes, edges]);

  const crowded = nodes.length > LABEL_ALL_UP_TO;
  const radius = (n) => (steps?.has(n.id) ? 11 : crowded ? 4 + Math.min(n.links, 10) * 0.5 : 8 + Math.min(n.links, 10));
  // SVG paints in order, so the notes of a traced question go last to stay on top.
  const painted = steps ? [...nodes].sort((a, b) => steps.has(a.id) - steps.has(b.id)) : nodes;

  const height = Math.max(380, Math.min(620, width * 0.75));
  const padX = Math.min(80, width * 0.16);
  const at = (id) => [padX + layout[id][0] * (width - 2 * padX), 36 + layout[id][1] * (height - 88)];

  const focus = hovered ?? selected;
  const near = useMemo(() => {
    if (!focus) return null;
    const ids = new Set([focus]);
    for (const e of edges) {
      if (e.source === focus) ids.add(e.target);
      if (e.target === focus) ids.add(e.source);
    }
    return ids;
  }, [focus, edges]);

  const nodeDim = (id) => (steps ? !steps.has(id) && id !== focus : near && !near.has(id));
  const edgeDim = (e) => (steps ? !followed.has(pairKey(e.source, e.target)) : near && e.source !== focus && e.target !== focus);
  const labelled = (id) => !crowded || near?.has(id) || steps?.has(id);

  return (
    <div className="graph-box" ref={box}>
      {width > 0 && (
        <svg width={width} height={height} role="group" aria-label={`Graph of ${nodes.length} notes and ${edges.length} links`}>
          {edges.map((e) => {
            const [x1, y1] = at(e.source);
            const [x2, y2] = at(e.target);
            const used = steps && followed.has(pairKey(e.source, e.target));
            return (
              <line
                key={pairKey(e.source, e.target)}
                className={`edge edge-${e.kind} ${edgeDim(e) ? "dim" : ""} ${used ? "edge-used" : ""}`}
                x1={x1} y1={y1} x2={x2} y2={y2}
              >
                <title>{e.reasons.join("; ")}</title>
              </line>
            );
          })}
          {painted.map((n) => {
            const [x, y] = at(n.id);
            const r = radius(n);
            return (
              <g
                key={n.id}
                className={`node ${n.id === selected ? "node-selected" : ""} ${steps?.has(n.id) ? "node-step" : ""} ${nodeDim(n.id) ? "dim" : ""}`}
                transform={`translate(${x} ${y})`}
                role="button"
                tabIndex={0}
                aria-label={`${n.title}, ${n.links} links`}
                aria-pressed={n.id === selected}
                onClick={() => onSelect(n.id)}
                onKeyDown={(e) => {
                  if (e.key !== "Enter" && e.key !== " ") return;
                  e.preventDefault();
                  onSelect(n.id);
                }}
                onMouseEnter={() => setHovered(n.id)}
                onMouseLeave={() => setHovered(null)}
              >
                <circle r={r} />
                {steps?.has(n.id) && <text className="node-rank" dy="0.35em">{steps.get(n.id)}</text>}
                {labelled(n.id) && <text className="node-label" y={r + 15}>{shorten(n.title)}</text>}
              </g>
            );
          })}
        </svg>
      )}
    </div>
  );
}

export function pairKey(a, b) {
  return [a, b].sort().join("|");
}

function shorten(title) {
  return title.length > 24 ? `${title.slice(0, 23).trimEnd()}…` : title;
}
