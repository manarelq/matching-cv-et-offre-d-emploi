import { useEffect, useState } from "react";
import { scoreClass } from "../utils.js";

// Anneau de progression animé : le score s'affiche au centre, l'arc se dessine à l'arrivée.
export default function ScoreRing({ value, size = 120, stroke = 10, label = "/100", fontSize }) {
  const v = Math.max(0, Math.min(100, Number(value) || 0));
  const [shown, setShown] = useState(0);
  useEffect(() => {
    const t = requestAnimationFrame(() => setShown(v));
    return () => cancelAnimationFrame(t);
  }, [v]);
  const r = (size - stroke) / 2;
  const c = 2 * Math.PI * r;
  return (
    <div className="ring" style={{ width: size, height: size, "--ring-font": fontSize || `${size * 0.3}px` }} role="img" aria-label={`Score ${v} sur 100`}>
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`}>
        <circle className="ring-track" cx={size / 2} cy={size / 2} r={r} fill="none" strokeWidth={stroke} />
        <circle
          className={`ring-arc ${scoreClass(v)}`}
          cx={size / 2} cy={size / 2} r={r} fill="none" strokeWidth={stroke}
          strokeDasharray={c} strokeDashoffset={c * (1 - shown / 100)}
        />
      </svg>
      <div className="ring-label">
        <strong className="num">{Math.round(v * 10) / 10}</strong>
        {label && <span>{label}</span>}
      </div>
    </div>
  );
}
