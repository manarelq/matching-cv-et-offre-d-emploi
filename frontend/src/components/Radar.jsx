// Radar SVG des sous-scores (0-100). Nécessite au moins 3 axes.
export default function Radar({ axes, size = 280 }) {
  const n = axes.length;
  if (n < 3) return null;
  const cx = size / 2;
  const cy = size / 2;
  const R = size / 2 - 40;
  const pt = (i, v) => {
    const a = (Math.PI * 2 * i) / n - Math.PI / 2;
    return [cx + Math.cos(a) * R * (v / 100), cy + Math.sin(a) * R * (v / 100)];
  };
  const poly = (v) => axes.map((_, i) => pt(i, v).join(",")).join(" ");
  const shape = axes.map((a, i) => pt(i, Math.max(0, Math.min(100, a.value))).join(",")).join(" ");
  const short = (s) => (s.length > 16 ? s.slice(0, 15) + "…" : s);
  return (
    <svg className="radar" width="100%" viewBox={`-80 -10 ${size + 160} ${size + 20}`} style={{ maxWidth: size + 160, overflow: "visible" }} role="img" aria-label="Radar des sous-scores">
      {[25, 50, 75, 100].map((l) => <polygon key={l} className="grid-line" points={poly(l)} />)}
      {axes.map((_, i) => { const [x, y] = pt(i, 100); return <line key={i} className="grid-line" x1={cx} y1={cy} x2={x} y2={y} />; })}
      <polygon className="shape" points={shape} />
      {axes.map((a, i) => { const [x, y] = pt(i, Math.max(0, Math.min(100, a.value))); return <circle key={a.label} className="dot" cx={x} cy={y} r="3.5" />; })}
      {axes.map((a, i) => {
        const [x, y] = pt(i, 115);
        const anchor = Math.abs(x - cx) < 6 ? "middle" : x > cx ? "start" : "end";
        return <text key={a.label} x={x} y={y} textAnchor={anchor} dominantBaseline="middle">{short(a.label)}</text>;
      })}
    </svg>
  );
}
