import { useState } from "react";
import { useParams } from "react-router-dom";

import { api } from "../api.js";
import Answer from "../components/Answer.jsx";
import DocBar from "../components/DocBar.jsx";
import DocGate from "../components/DocGate.jsx";
import Passages from "../components/Passages.jsx";
import { useDocument } from "../components/useDocument.js";

const TITLES = {
  rag: ["Plain RAG", "The passages closest to the question"],
  okf: ["OKF notes", "The best notes and the notes they link to"],
  hybrid: ["LinkRAG hybrid", "Closest passages, plus the pages their links lead to"],
};

export default function Compare({ onAnswered }) {
  const { id } = useParams();
  const { doc, error } = useDocument(id);
  const [question, setQuestion] = useState("");
  const [data, setData] = useState(null);
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState(null);

  async function submit(e) {
    e.preventDefault();
    const q = question.trim();
    if (q.length < 3 || busy) return;
    setBusy(true);
    setFailure(null);
    try {
      setData(await api.compare(id, q));
      onAnswered();
    } catch (err) {
      setFailure(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="page page-wide">
      <DocGate doc={doc} error={error}>
        {doc && <DocBar doc={doc} />}

        <form className="composer composer-inline" onSubmit={submit}>
          <div className="composer-row">
            <input
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="Ask one question and see all three answers side by side"
              maxLength={500}
              aria-label="Question to compare"
            />
            <button className="button" disabled={busy || question.trim().length < 3}>
              {busy ? "Comparing…" : "Compare"}
            </button>
          </div>
          <p className="muted small">Uses up to 3 AI answers. Questions asked before cost nothing.</p>
        </form>

        {failure && <p className="error">{failure}</p>}

        {data && (
          <>
            {data.only_in_hybrid.length > 0 && (
              <div className="insight">
                <svg className="insight-mark" width="18" height="18" viewBox="0 0 18 18" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" aria-hidden="true">
                  <path d="M3 12c3 0 3-6 6-6s3 6 6 6" /><circle cx="3" cy="12" r="1.6" fill="currentColor" /><circle cx="15" cy="12" r="1.6" fill="currentColor" />
                </svg>
                <p>
                  Following links, hybrid found page{data.only_in_hybrid.length > 1 ? "s" : ""}{" "}
                  <strong>{data.only_in_hybrid.join(", ")}</strong>, which plain RAG missed. They are marked in violet;
                  open “Why these pages” to see which link led to each.
                </p>
              </div>
            )}
            <div className="columns">
              {data.results.map((r) => (
                <section key={r.mode} className={`column column-${r.mode}`}>
                  <header>
                    <h3>{TITLES[r.mode][0]}</h3>
                    <p className="muted small">
                      {TITLES[r.mode][1]}, in {r.retrieval_ms} ms
                    </p>
                  </header>
                  <Answer result={r} />
                  <Passages passages={r.passages} highlight={r.mode === "hybrid" ? data.only_in_hybrid : []} />
                </section>
              ))}
            </div>
          </>
        )}
      </DocGate>
    </div>
  );
}
