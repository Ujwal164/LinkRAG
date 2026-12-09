import { Link } from "react-router-dom";

// Shows loading / processing / failed states, and the page only when the document is ready.
export default function DocGate({ doc, error, children }) {
  if (error) return <Message title="Could not open this document" text={error} />;
  if (!doc) return <p className="muted center">Loading…</p>;
  if (doc.status === "processing")
    return <Message title="Processing…" text="Reading pages, building the RAG index and OKF notes. This page updates by itself." spinner />;
  if (doc.status === "failed") return <Message title="Processing failed" text={doc.error} />;
  return children;
}

function Message({ title, text, spinner }) {
  return (
    <div className="message">
      {spinner && <span className="spinner" aria-hidden="true" />}
      <h2>{title}</h2>
      <p className="muted">{text}</p>
      <Link to="/">Back to library</Link>
    </div>
  );
}
