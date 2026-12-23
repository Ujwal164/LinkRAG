import { Link, NavLink } from "react-router-dom";

import { api } from "../api.js";
import Stats from "./Stats.jsx";

// Title of the open document, tabs to switch between Ask, Compare and Graph, and the export.
export default function DocBar({ doc }) {
  return (
    <div className="docbar">
      <Link to="/" className="back">← All documents</Link>
      <div>
        <h1>{doc.title}</h1>
        {doc.stats && (
          <div className="doc-meta">
            <Stats stats={doc.stats} />
          </div>
        )}
      </div>
      <div className="docbar-nav">
        <nav className="tabs" aria-label="Document views">
          <NavLink to={`/doc/${doc.id}/ask`}>Ask</NavLink>
          <NavLink to={`/doc/${doc.id}/compare`}>Compare</NavLink>
          <NavLink to={`/doc/${doc.id}/graph`}>Graph</NavLink>
        </nav>
        <a className="button button-small button-quiet export" href={api.exportUrl(doc.id)} download>
          Download OKF notes
        </a>
      </div>
    </div>
  );
}
