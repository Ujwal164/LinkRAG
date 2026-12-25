import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

export default function Header({ usage }) {
  return (
    <header className="header">
      <Link to="/" className="brand" aria-label="LinkRAG home">
        <img src="/favicon.svg" alt="" width="28" height="28" />
        <span>LinkRAG</span>
      </Link>
      <div className="header-right">
        <ThemeToggle />
        <Usage usage={usage} />
      </div>
    </header>
  );
}

// Sun in dark mode (go light), moon in light mode (go dark). The choice is
// saved; until you pick one, the app follows the OS setting.
function ThemeToggle() {
  const [theme, setTheme] = useState(() => document.documentElement.dataset.theme || "light");

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
  }, [theme]);

  useEffect(() => {
    const query = window.matchMedia("(prefers-color-scheme: dark)");
    const follow = (e) => {
      if (!localStorage.getItem("theme")) setTheme(e.matches ? "dark" : "light");
    };
    query.addEventListener("change", follow);
    return () => query.removeEventListener("change", follow);
  }, []);

  const next = theme === "dark" ? "light" : "dark";
  function toggle() {
    try { localStorage.setItem("theme", next); } catch { /* private mode */ }
    setTheme(next);
  }

  return (
    <button type="button" className="theme-toggle" onClick={toggle} aria-label={`Switch to ${next} mode`} title={`Switch to ${next} mode`}>
      {theme === "dark" ? <SunIcon /> : <MoonIcon />}
    </button>
  );
}

function SunIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" aria-hidden="true">
      <circle cx="8" cy="8" r="3" />
      <path d="M8 1.5v1.5M8 13v1.5M1.5 8H3M13 8h1.5M3.4 3.4l1 1M11.6 11.6l1 1M3.4 12.6l1-1M11.6 4.4l1-1" />
    </svg>
  );
}

function MoonIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round" aria-hidden="true">
      <path d="M13.5 9.6A5.5 5.5 0 0 1 6.4 2.5a5.5 5.5 0 1 0 7.1 7.1Z" />
    </svg>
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
          <p>Add OPENROUTER_API_KEY to backend/.env.</p>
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
        <p>Repeat questions, uploads and graph traces are free.</p>
      </div>
    </div>
  );
}
