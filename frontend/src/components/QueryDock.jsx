import { useState } from "react";

/*
  The question box for Compare and Graph. Before there is a result it sits
  small and centred. Once results arrive it moves to a left sidebar, which can
  be folded down to a thin rail so the results get the full width.
  `side` holds extra sidebar content (the graph's trace list, for example).
  `intro` is an optional line shown above the centred box, like the Ask page.
*/
export default function QueryDock({ active, title, form, side, intro, children }) {
  const [min, setMin] = useState(false);

  if (!active) {
    return (
      <>
        {intro && <p className="dock-intro">{intro}</p>}
        <div className={`dock dock-center ${intro ? "dock-hero" : ""}`}>{form}</div>
        {children}
      </>
    );
  }

  return (
    <div className={`workspace ${min ? "workspace-min" : ""}`}>
      <aside className="dock dock-side" aria-label={title}>
        {min ? (
          <button type="button" className="icon-button dock-toggle" onClick={() => setMin(false)} aria-label={`Show ${title.toLowerCase()}`} title={`Show ${title.toLowerCase()}`}>
            <PanelIcon open={false} />
          </button>
        ) : (
          <>
            <div className="dock-head">
              <span className="section-title">{title}</span>
              <button type="button" className="icon-button dock-toggle" onClick={() => setMin(true)} aria-label={`Minimize ${title.toLowerCase()}`} title="Minimize">
                <PanelIcon open />
              </button>
            </div>
            {form}
            {side}
          </>
        )}
      </aside>
      <div className="workspace-main">{children}</div>
    </div>
  );
}

function PanelIcon({ open }) {
  return (
    <svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <rect x="2" y="2.5" width="12" height="11" rx="2" />
      <path d="M6 2.5v11" />
      <path d={open ? "M10.5 6.5 9 8l1.5 1.5" : "M9 6.5 10.5 8 9 9.5"} />
    </svg>
  );
}
