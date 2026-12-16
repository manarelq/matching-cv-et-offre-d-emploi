export default function Chips({ items, tone = "neutral", empty = "—", max }) {
  if (!items || items.length === 0) return <span className="muted">{empty}</span>;
  const shown = max ? items.slice(0, max) : items;
  const rest = items.length - shown.length;
  return (
    <span className="chips">
      {shown.map((it) => (
        <span key={it} className={`chip chip-${tone}`}>{it}</span>
      ))}
      {rest > 0 && <span className="chip chip-more">+{rest}</span>}
    </span>
  );
}
