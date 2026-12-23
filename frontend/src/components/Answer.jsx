// Renders the model's answer: paragraphs, bullet lists, **bold**,
// and citations like [p.6] or [p.6, p.7] as page chips.

const CITATION = /\[p\.\s*\d+(?:\s*[,;]\s*p?\.?\s*\d+)*\]/g;
const BOLD = /\*\*(.+?)\*\*/g;

export default function Answer({ result }) {
  if (result.answer) {
    return (
      <div className="answer">
        {blocks(result.answer)}
        <div className="answer-meta">
          {result.source === "cache" && <span className="tag">Saved answer, no request used</span>}
          {result.model && <span className="tag">{result.model}</span>}
        </div>
      </div>
    );
  }
  if (result.notice) {
    return <p className="notice">{result.notice}</p>;
  }
  return null;
}

function blocks(text) {
  const out = [];
  let list = [];
  const flush = () => {
    if (list.length) out.push(<ul key={`ul${out.length}`}>{list}</ul>);
    list = [];
  };
  text.split("\n").forEach((raw, i) => {
    const line = raw.trim();
    const bullet = line.match(/^([-*•]|\d+[.)])\s+(.*)$/);
    if (bullet) {
      list.push(<li key={i}>{inline(bullet[2])}</li>);
    } else {
      flush();
      if (line) out.push(<p key={i}>{inline(line.replace(/^#+\s*/, ""))}</p>);
    }
  });
  flush();
  return out;
}

function inline(text) {
  const parts = [];
  let last = 0;
  for (const match of text.matchAll(CITATION)) {
    parts.push(...bold(text.slice(last, match.index), parts.length));
    const pages = match[0].match(/\d+/g);
    parts.push(
      <span key={`c${parts.length}`} className="cite">
        p. {pages.join(", ")}
      </span>,
    );
    last = match.index + match[0].length;
  }
  parts.push(...bold(text.slice(last), parts.length));
  return parts;
}

function bold(text, offset) {
  return text.split(BOLD).map((piece, i) => (i % 2 ? <strong key={`b${offset}-${i}`}>{piece}</strong> : piece));
}
