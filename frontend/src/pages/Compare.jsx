import { useState } from "react";
import { useParams } from "react-router-dom";

import { api } from "../api.js";
import Answer from "../components/Answer.jsx";
import DocBar from "../components/DocBar.jsx";
import DocGate from "../components/DocGate.jsx";
import Passages from "../components/Passages.jsx";
import { useDocument } from "../components/useDocument.js";

const TITLES = {
  rag: ["Plain RAG", "Top chunks by similarity"],
  okf: ["OKF", "Best notes, then their links"],
  hybrid: ["LinkRAG hybrid", "Best matches, boosted by links"],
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
              placeholder="One question, three retrieval modes side by side"
              maxLength={500}
              aria-label="Question to compare"
            />
            <button className="button" disabled={busy || question.trim().length < 3}>
              {busy ? "Comparing…" : "Compare"}
            </button>
          </div>
          <p className="muted small">Uses up to 3 free AI requests (cached answers are free).</p>
        </form>

        {failure && <p className="error">{failure}</p>}

        {data && (
          <>
            {data.only_in_hybrid.length > 0 && (
              <p className="insight">
                Hybrid found page{data.only_in_hybrid.length > 1 ? "s" : ""}{" "}
                <strong>{data.only_in_hybrid.join(", ")}</strong> that plain RAG missed. Open “Why these pages” to see how.
              </p>
            )}
            <div className="columns">
              {data.results.map((r) => (
                <section key={r.mode} className={`column column-${r.mode}`}>
                  <header>
                    <h3>{TITLES[r.mode][0]}</h3>
                    <p className="muted small">
                      {TITLES[r.mode][1]} · {r.retrieval_ms} ms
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
