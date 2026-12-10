import { useCallback, useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";

import { api } from "../api.js";

export default function Library({ demo, maxMb }) {
  const [docs, setDocs] = useState(null);
  const [error, setError] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [dragging, setDragging] = useState(false);
  const input = useRef(null);

  const load = useCallback(() => {
    api.listDocuments().then(setDocs).catch((e) => setError(e.message));
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  // Poll while anything is still processing.
  useEffect(() => {
    if (!docs?.some((d) => d.status === "processing")) return;
    const timer = setTimeout(load, 2000);
    return () => clearTimeout(timer);
  }, [docs, load]);

  async function upload(file) {
    if (!file) return;
    setError(null);
    if (!file.name.toLowerCase().endsWith(".pdf")) {
      setError("Please choose a PDF file.");
      return;
    }
    if (file.size > maxMb * 1024 * 1024) {
      setError(`This PDF is ${Math.ceil(file.size / 1024 / 1024)} MB. The limit is ${maxMb} MB.`);
      return;
    }
    setUploading(true);
    try {
      await api.upload(file);
      load();
    } catch (e) {
      setError(e.message);
    } finally {
      setUploading(false);
      if (input.current) input.current.value = "";
    }
  }

  async function remove(doc) {
    if (!window.confirm(`Delete "${doc.title}" and its index?`)) return;
    try {
      await api.deleteDocument(doc.id);
      load();
    } catch (e) {
      setError(e.message);
    }
  }

  return (
    <div className="page">
      <section className="hero">
        <h1>Ask your PDFs. Get the connected pages too.</h1>
        <p className="lead">
          LinkRAG finds the best matching passage with RAG, then follows Open Knowledge Format links to the pages
          that continue the answer: the error code a warning points to, the fix that error code points to.
        </p>
      </section>

      {demo ? (
        <p className="notice">This public demo is read-only. Open a document below, or run LinkRAG yourself to use your own PDFs.</p>
      ) : (
      <label
        className={`dropzone ${dragging ? "dropzone-active" : ""}`}
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          upload(e.dataTransfer.files[0]);
        }}
      >
        <input ref={input} type="file" accept="application/pdf,.pdf" onChange={(e) => upload(e.target.files[0])} hidden />
        <span className="dropzone-icon" aria-hidden="true">⬆</span>
        <strong>{uploading ? "Uploading…" : "Drop a PDF here or click to choose"}</strong>
        <span className="muted">Up to {maxMb} MB. Long documents take several minutes. No AI requests used.</span>
      </label>
      )}

      {error && <p className="error" role="alert">{error}</p>}

      <section>
        <h2 className="section-title">Library</h2>
        {docs === null && !error && <p className="muted">Loading…</p>}
        {docs?.length === 0 && <p className="muted">No documents yet. Upload a PDF to start.</p>}
        <ul className="doc-list">
          {docs?.map((doc) => (
            <li key={doc.id} className="doc-card">
              <div className="doc-main">
                <span className={`status status-${doc.status}`}>{doc.status}</span>
                <div>
                  <h3>{doc.title}</h3>
                  <p className="muted">
                    {doc.stats
                      ? `${doc.stats.pages} pages · ${doc.stats.notes} notes · ${doc.stats.links} links`
                      : doc.status === "failed"
                        ? doc.error
                        : "Reading pages and building notes…"}
                  </p>
                </div>
              </div>
              <div className="doc-actions">
                {doc.status === "ready" && (
                  <>
                    <Link className="button" to={`/doc/${doc.id}/ask`}>Ask</Link>
                    <Link className="button button-ghost" to={`/doc/${doc.id}/compare`}>Compare</Link>
                    <Link className="button button-ghost" to={`/doc/${doc.id}/graph`}>Graph</Link>
                  </>
                )}
                {!demo && <button className="button button-ghost button-danger" onClick={() => remove(doc)} aria-label={`Delete ${doc.title}`}>
                  Delete
                </button>}
              </div>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
