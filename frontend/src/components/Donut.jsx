// Donut SVG : segments = [{ label, value, color }]
export default function Donut({ segments, size = 140, stroke = 18, center }) {
  const total = segments.reduce((s, x) => s + x.value, 0);
  const r = (size - stroke) / 2;
  const c = 2 * Math.PI * r;
  let offset = 0;
  return (
    <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} role="img" aria-label="Répartition">
      <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="var(--ring-track)" strokeWidth={stroke} />
      {total > 0 && segments.filter((s) => s.value > 0).map((s) => {
        const len = (s.value / total) * c;
        const el = (
          <circle key={s.label} cx={size / 2} cy={size / 2} r={r} fill="none" stroke={s.color} strokeWidth={stroke}
            strokeDasharray={`${Math.max(len - 2, 0)} ${c - Math.max(len - 2, 0)}`} strokeDashoffset={-offset}
            transform={`rotate(-90 ${size / 2} ${size / 2})`} />
        );
        offset += len;
        return el;
      })}
      {center && (
        <>
          <text x="50%" y="47%" textAnchor="middle" dominantBaseline="middle" style={{ font: "700 26px var(--font-display)", fill: "var(--text)" }}>{center.value}</text>
          <text x="50%" y="63%" textAnchor="middle" dominantBaseline="middle" style={{ font: "600 11px var(--font-body)", fill: "var(--muted)" }}>{center.label}</text>
        </>
      )}
    </svg>
  );
}
