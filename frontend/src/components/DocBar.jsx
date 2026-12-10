import { Link, NavLink } from "react-router-dom";

import { api } from "../api.js";

// Title of the open document plus tabs to switch between Ask, Compare and Graph.
export default function DocBar({ doc }) {
  return (
    <div className="docbar">
      <div className="docbar-title">
        <Link to="/" className="back" aria-label="Back to library">←</Link>
        <div>
          <h1>{doc.title}</h1>
          {doc.stats && (
            <p className="muted">
              {doc.stats.pages} pages · {doc.stats.notes} OKF notes · {doc.stats.links} links
            </p>
          )}
        </div>
      </div>
      <nav className="tabs">
        <NavLink to={`/doc/${doc.id}/ask`}>Ask</NavLink>
        <NavLink to={`/doc/${doc.id}/compare`}>Compare</NavLink>
        <NavLink to={`/doc/${doc.id}/graph`}>Graph</NavLink>
        <a href={api.exportUrl(doc.id)} download>Export OKF</a>
      </nav>
    </div>
  );
}
