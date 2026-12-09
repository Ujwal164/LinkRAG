import { useEffect, useRef, useState } from "react";
import { useParams } from "react-router-dom";

import { api } from "../api.js";
import Answer from "../components/Answer.jsx";
import DocBar from "../components/DocBar.jsx";
import DocGate from "../components/DocGate.jsx";
import Passages from "../components/Passages.jsx";
import { useDocument } from "../components/useDocument.js";

const MODES = [
  { id: "hybrid", label: "Hybrid", hint: "RAG start + follow OKF links" },
  { id: "rag", label: "RAG", hint: "Most similar chunks only" },
  { id: "okf", label: "OKF", hint: "Best notes + their links" },
];

export default function Ask({ onAnswered }) {
  const { id } = useParams();
  const { doc, error } = useDocument(id);
  const [mode, setMode] = useState("hybrid");
  const [question, setQuestion] = useState("");
  const [turns, setTurns] = useState([]);
  const [busy, setBusy] = useState(false);
  const end = useRef(null);

  // Effects must return nothing or a cleanup function, so these use braces
  // (newer browsers make scrollIntoView return a Promise).
  useEffect(() => {
    setTurns([]);
  }, [id]);
  useEffect(() => {
    end.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [turns]);

  async function submit(e) {
    e.preventDefault();
    const q = question.trim();
    if (q.length < 3 || busy) return;
    setBusy(true);
    setQuestion("");
    setTurns((t) => [...t, { question: q, mode, pending: true }]);
    try {
      const result = await api.ask(id, q, mode);
      setTurns((t) => t.map((turn, i) => (i === t.length - 1 ? { ...turn, pending: false, result } : turn)));
      onAnswered();
    } catch (err) {
      setTurns((t) => t.map((turn, i) => (i === t.length - 1 ? { ...turn, pending: false, error: err.message } : turn)));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="page">
      <DocGate doc={doc} error={error}>
        {doc && <DocBar doc={doc} />}

        <div className="thread">
          {turns.length === 0 && (
            <div className="empty">
              <p>Ask anything about this document. Every answer cites its pages and shows why each page was used.</p>
            </div>
          )}
          {turns.map((turn, i) => (
            <article key={i} className="turn">
              <div className="question">
                <span className={`mode-badge mode-${turn.mode}`}>{turn.mode}</span>
                <p>{turn.question}</p>
              </div>
              {turn.pending && <p className="muted thinking"><span className="spinner" aria-hidden="true" /> Finding pages and writing the answer…</p>}
              {turn.error && <p className="error">{turn.error}</p>}
              {turn.result && (
                <div className="reply">
                  <Answer result={turn.result} />
                  <Passages passages={turn.result.passages} open={!turn.result.answer} />
                </div>
              )}
            </article>
          ))}
          <div ref={end} />
        </div>

        <form className="composer" onSubmit={submit}>
          <div className="mode-switch" role="radiogroup" aria-label="Retrieval mode">
            {MODES.map((m) => (
              <button
                key={m.id}
                type="button"
                role="radio"
                aria-checked={mode === m.id}
                className={mode === m.id ? "active" : ""}
                onClick={() => setMode(m.id)}
                title={m.hint}
              >
                {m.label}
              </button>
            ))}
          </div>
          <div className="composer-row">
            <input
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="e.g. The red light is blinking, what should I do?"
              maxLength={500}
              aria-label="Your question"
            />
            <button className="button" disabled={busy || question.trim().length < 3}>
              {busy ? "Asking…" : "Ask"}
            </button>
          </div>
        </form>
      </DocGate>
    </div>
  );
}
