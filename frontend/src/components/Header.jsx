import { Link } from "react-router-dom";

export default function Header({ usage }) {
  return (
    <header className="header">
      <Link to="/" className="brand" aria-label="LinkRAG home">
        <img src="/favicon.svg" alt="" width="28" height="28" />
        <span>LinkRAG</span>
      </Link>
      <Usage usage={usage} />
    </header>
  );
}

// A short pill ("38 left"); the details show on hover or keyboard focus.
function Usage({ usage }) {
  if (!usage) return null;

  if (!usage.has_key) {
    return (
      <div className="usage" tabIndex={0} aria-describedby="usage-detail">
        <span className="usage-pill usage-off"><span className="usage-dot" />AI off</span>
        <div id="usage-detail" role="tooltip" className="usage-pop glass">
          <strong>AI answers are off</strong>
          <p>Add OPENROUTER_API_KEY to backend/.env to turn them on. You still see the pages each question finds.</p>
        </div>
      </div>
    );
  }

  const left = Math.max(usage.limit - usage.used, 0);
  const share = left / usage.limit;
  const level = share <= 0.1 ? "low" : share <= 0.4 ? "mid" : "ok";
  const [main, ...fallbacks] = usage.models ?? [usage.model];

  return (
    <div className="usage" tabIndex={0} aria-describedby="usage-detail">
      <span className={`usage-pill usage-${level}`}>
        <span className="usage-dot" />
        {left} left
      </span>
      <div id="usage-detail" role="tooltip" className="usage-pop glass">
        <strong>{left} of {usage.limit} AI answers left today</strong>
        <span className="meter" aria-hidden="true">
          <span className={`meter-fill usage-${level}`} style={{ width: `${share * 100}%` }} />
        </span>
        <dl>
          <dt>Model</dt>
          <dd>{main}</dd>
          {fallbacks.length > 0 && (
            <>
              <dt>Fallback</dt>
              <dd>{fallbacks.join(", ")}</dd>
            </>
          )}
        </dl>
        <p>Free OpenRouter requests. Questions asked before, uploads and graph traces use none.</p>
      </div>
    </div>
  );
}
