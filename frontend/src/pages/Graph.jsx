import { useEffect, useMemo, useState } from "react";
import { useParams } from "react-router-dom";

import { api } from "../api.js";
import DocBar from "../components/DocBar.jsx";
import DocGate from "../components/DocGate.jsx";
import NoteGraph, { pairKey } from "../components/NoteGraph.jsx";
import NotePanel from "../components/NotePanel.jsx";
import QueryDock from "../components/QueryDock.jsx";
import { useDocument } from "../components/useDocument.js";

const KINDS = [
  ["reference", "Cites", "One note says “see Section 6”"],
  ["shared", "Same code", "Both notes mention a code like UV-30"],
  ["similar", "Similar meaning", "The notes talk about similar things"],
];

export default function Graph() {
  const { id } = useParams();
  const { doc, error } = useDocument(id);
  const ready = doc?.status === "ready";

  const [graph, setGraph] = useState(null);
  const [failure, setFailure] = useState(null);
  const [hidden, setHidden] = useState([]);
  const [selected, setSelected] = useState(null);
  const [question, setQuestion] = useState("");
  const [trace, setTrace] = useState(null);

  useEffect(() => {
    if (!ready) return;
    api.graph(id).then(setGraph).catch((e) => setFailure(e.message));
  }, [id, ready]);

  const edges = useMemo(() => graph?.edges.filter((e) => !hidden.includes(e.kind)) ?? [], [graph, hidden]);
  const titles = useMemo(() => new Map(graph?.nodes.map((n) => [n.id, n.title])), [graph]);

  function toggle(kind) {
    setHidden((h) => (h.includes(kind) ? h.filter((k) => k !== kind) : [...h, kind]));
  }

  async function runTrace(e) {
    e.preventDefault();
    const q = question.trim();
    if (q.length < 3) return;
    setFailure(null);
    try {
      const { passages } = await api.ask(id, q, "hybrid", false);
      setTrace(readTrace(q, passages));
    } catch (err) {
      setFailure(err.message);
    }
  }

  return (
    <div className="page page-wide">
      <DocGate doc={doc} error={error}>
        {doc && <DocBar doc={doc} />}

        <QueryDock
          active={Boolean(trace)}
          title="Trace"
          intro="Trace which notes a question reaches."
          side={trace && (
            <section className="trace">
              <h2>“{trace.question}”</h2>
              <ol>
                {trace.passages.map((p, i) => (
                  <li key={p.note_id}>
                    <span className="rank" aria-hidden="true">{i + 1}</span>
                    <button className="link-button" onClick={() => setSelected(p.note_id)}>{p.title}</button>
                    <p className="muted small">{p.reason}</p>
                  </li>
                ))}
              </ol>
            </section>
          )}
          form={
        <form className={`composer ${trace ? "composer-inline" : ""}`} onSubmit={runTrace}>
          <div className="composer-row">
            <input
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="Ask a question"
              maxLength={500}
              aria-label="Question to trace"
            />
            <button className="button" disabled={question.trim().length < 3}>Trace</button>
            {trace && <button type="button" className="button button-quiet" onClick={() => setTrace(null)}>Clear</button>}
          </div>
          <p className="muted small">Shows the notes hybrid picks, in order. Free.</p>
        </form>
          }
        >

        {failure && <p className="error" role="alert">{failure}</p>}

        {graph && (
          <div className="graph-layout">
            <section className="graph-card">
              <div className="legend" role="group" aria-label="Link types to show">
                {KINDS.map(([kind, label, hint]) => (
                  <label key={kind} title={hint}>
                    <input type="checkbox" checked={!hidden.includes(kind)} onChange={() => toggle(kind)} />
                    <svg width="26" height="8" aria-hidden="true"><line className={`edge edge-${kind}`} x1="1" y1="4" x2="25" y2="4" /></svg>
                    {label} ({graph.edges.filter((e) => e.kind === kind).length})
                  </label>
                ))}
              </div>
              <NoteGraph
                nodes={graph.nodes}
                edges={edges}
                selected={selected}
                onSelect={setSelected}
                steps={trace?.steps}
                followed={trace?.followed}
              />
            </section>

            <aside className="note-panel">
              {selected ? (
                <NotePanel docId={id} noteId={selected} titles={titles} onSelect={setSelected} />
              ) : (
                <p className="panel-hint">Click a note to read it.</p>
              )}
            </aside>
          </div>
        )}
        </QueryDock>
      </DocGate>
    </div>
  );
}

// "linked from error-codes: ..." tells us which link brought a note in.
function readTrace(question, passages) {
  const followed = new Set();
  for (const p of passages) {
    const from = p.reason.match(/^linked from ([^:]+):/);
    if (from) followed.add(pairKey(from[1], p.note_id));
  }
  return { question, passages, followed, steps: new Map(passages.map((p, i) => [p.note_id, i + 1])) };
}
