import { useEffect, useState } from "react";

import { api } from "../api.js";

// Everything about the selected note: summary, keywords, links with reasons, raw OKF Markdown.
export default function NotePanel({ docId, noteId, titles, onSelect }) {
  const [note, setNote] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    let cancelled = false;
    setNote(null);
    setError(null);
    api
      .note(docId, noteId)
      .then((n) => !cancelled && setNote(n))
      .catch((e) => !cancelled && setError(e.message));
    return () => {
      cancelled = true;
    };
  }, [docId, noteId]);

  if (error) return <p className="error">{error}</p>;
  if (!note) return <p className="muted">Loading…</p>;

  return (
    <>
      <header>
        <h2>{note.title}</h2>
        <p className="muted small">{note.pages.length > 1 ? "Pages" : "Page"} {note.pages.join(", ")} in the PDF, saved as {note.id}.md</p>
      </header>
      <p className="note-summary">{note.summary}</p>
      <div className="chips">
        {note.keywords.map((k) => <span key={k} className="chip">{k}</span>)}
      </div>
      <h3 className="section-title">Links ({note.related.length})</h3>
      {note.related.length === 0 && <p className="muted">No other note is connected to this one.</p>}
      <ul className="link-list">
        {note.related.map((link) => (
          <li key={link.id}>
            <button className="link-button" onClick={() => onSelect(link.id)}>{titles.get(link.id) ?? link.id}</button>
            <p className="muted small">{link.reasons.join("; ")}</p>
          </li>
        ))}
      </ul>
      <details>
        <summary>Show the OKF note</summary>
        <pre className="markdown">{note.markdown}</pre>
      </details>
    </>
  );
}
