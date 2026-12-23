// "232 pages  8 notes  4 links", as separate items so they wrap cleanly.
export default function Stats({ stats }) {
  const n = (count, word) => `${count} ${word}${count === 1 ? "" : "s"}`;
  return (
    <>
      <span>{n(stats.pages, "page")}</span>
      <span>{n(stats.notes, "note")}</span>
      <span>{n(stats.links, "link")}</span>
    </>
  );
}
