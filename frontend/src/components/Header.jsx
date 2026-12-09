import { Link } from "react-router-dom";

export default function Header({ usage }) {
  return (
    <header className="header">
      <Link to="/" className="brand" aria-label="LinkRAG home">
        <img src="/favicon.svg" alt="" width="28" height="28" />
        <span>LinkRAG</span>
      </Link>
      <BudgetMeter usage={usage} />
    </header>
  );
}

function BudgetMeter({ usage }) {
  if (!usage) return null;
  if (!usage.has_key) {
    return <span className="budget budget-off" title="Add OPENROUTER_API_KEY to backend/.env">AI answers off · no key</span>;
  }
  const share = Math.min(usage.used / usage.limit, 1);
  const level = share >= 0.9 ? "high" : share >= 0.6 ? "mid" : "low";
  return (
    <div className="budget" title={`Free OpenRouter requests used today. Model: ${usage.models?.join(", ") ?? usage.model}`}>
      <span>
        <strong>{usage.used}</strong> / {usage.limit} AI answers today
      </span>
      <span className="meter" aria-hidden="true">
        <span className={`meter-fill meter-${level}`} style={{ width: `${share * 100}%` }} />
      </span>
    </div>
  );
}
