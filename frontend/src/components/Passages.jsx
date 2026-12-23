import { useState } from "react";

// The pages a mode used, each with the reason it was included.
// `highlight` marks pages that only this mode found.
export default function Passages({ passages, highlight = [], open = false }) {
  const [expanded, setExpanded] = useState(open);
  const marked = new Set(highlight);

  return (
    <div className="passages">
      <button className="link-button" onClick={() => setExpanded(!expanded)} aria-expanded={expanded}>
        {expanded ? "Hide" : "Why these pages"} ({passages.length})
      </button>
      <div className="chips">
        {passages.map((p, i) => (
          <span key={i} className={`chip ${p.pages.some((n) => marked.has(n)) ? "chip-new" : ""}`}>
            p. {p.pages.join(", ")}
          </span>
        ))}
      </div>
      {expanded && (
        <ol className="passage-list">
          {passages.map((p, i) => (
            <li key={i} className={p.pages.some((n) => marked.has(n)) ? "passage-new" : ""}>
              <div className="passage-head">
                <span className="chip">p. {p.pages.join(", ")}</span>
                <strong>{p.title}</strong>
                <span className="score">{p.score.toFixed(2)}</span>
              </div>
              <p className="reason">{p.reason}</p>
              <p className="passage-text">{p.text}</p>
            </li>
          ))}
        </ol>
      )}
    </div>
  );
}
