import { useCallback, useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";

import { api } from "../api.js";
import Stats from "../components/Stats.jsx";

export default function Library({ demo, maxMb }) {
  const [docs, setDocs] = useState(null);
  const [error, setError] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [dragging, setDragging] = useState(false);
  const [started, setStarted] = useState(false); // the intro fades away once you go to upload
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
    <div className="page page-home">
      <section className="hero">
        <h1>
          <span>Ask your PDFs.</span> <span>Get the linked pages too.</span>
        </h1>
        <div className={`lead-wrap ${started ? "lead-gone" : ""}`} aria-hidden={started}>
          <p className="lead">
            Answers that follow your document's own links to the pages plain search misses.
          </p>
        </div>
      </section>

      {demo ? (
        <p className="notice">Read-only demo. Open a document below.</p>
      ) : (
        <label
          className={`dropzone ${dragging ? "dropzone-active" : ""}`}
          aria-label="Add a PDF"
          onClick={() => setStarted(true)}
          onDragOver={(e) => {
            e.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragging(false);
            setStarted(true);
            upload(e.dataTransfer.files[0]);
          }}
        >
          <input ref={input} type="file" accept="application/pdf,.pdf" onChange={(e) => upload(e.target.files[0])} hidden />
          <span className="dropzone-icon" aria-hidden="true">
            {uploading ? <span className="spinner" /> : <UploadIcon />}
          </span>
          <span className="dropzone-text">{uploading ? "Uploading…" : `Up to ${maxMb} MB. Free, no AI answers used.`}</span>
        </label>
      )}

      {error && <p className="error" role="alert">{error}</p>}

      <section className="library-section">
        <div className="library-head">
          <h2 className="section-title">
            {docs?.length ? `Your ${docs.length} ${docs.length === 1 ? "document" : "documents"}` : "Your documents"}
          </h2>
        </div>
        <ul className="doc-list">
          {docs === null && !error && <li className="list-empty">Loading…</li>}
          {docs?.length === 0 && <li className="list-empty">No documents yet.</li>}
          {docs?.map((doc) => (
            <li key={doc.id} className="doc-row">
              <div className="doc-main">
                {doc.status === "ready" ? (
                  <Link className="doc-title" to={`/doc/${doc.id}/ask`}>{doc.title}</Link>
                ) : (
                  <span className="doc-title">{doc.title}</span>
                )}
                <div className="doc-meta">
                  {doc.status === "processing" && (
                    <span className="status status-processing"><span className="spinner" aria-hidden="true" /> Reading</span>
                  )}
                  {doc.status === "failed" && <span className="status status-failed">Failed</span>}
                  {doc.stats ? (
                    <Stats stats={doc.stats} />
                  ) : (
                    <span>{doc.status === "failed" ? doc.error : "Reading pages…"}</span>
                  )}
                </div>
              </div>
              <div className="doc-actions">
                {doc.status === "ready" && (
                  <>
                    <Link className="button button-small" to={`/doc/${doc.id}/ask`}>Ask</Link>
                  </>
                )}
                {!demo && (
                  <button className="icon-button icon-danger" onClick={() => remove(doc)} aria-label={`Delete ${doc.title}`} title="Delete">
                    <TrashIcon />
                  </button>
                )}
              </div>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}

function TrashIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M2.5 4h11M6.5 4V2.5h3V4M4 4l.7 9a1 1 0 0 0 1 .9h4.6a1 1 0 0 0 1-.9L12 4M6.8 7v4M9.2 7v4" />
    </svg>
  );
}

function UploadIcon() {
  return (
    <svg width="24" height="24" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <path d="M10 13V3M5.5 7.5 10 3l4.5 4.5M3.5 13.5v2a1.5 1.5 0 0 0 1.5 1.5h10a1.5 1.5 0 0 0 1.5-1.5v-2" />
    </svg>
  );
}
