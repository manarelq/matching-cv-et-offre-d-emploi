import { scoreClass } from "../utils.js";

export default function ScoreBar({ value, label, block = false }) {
  const v = Math.max(0, Math.min(100, Number(value) || 0));
  return (
    <div className={`scorebar ${block ? "scorebar-block" : ""}`} role="img" aria-label={`${label || "Score"} : ${v} sur 100`}>
      <div className={`scorebar-fill ${scoreClass(v)}`} style={{ width: `${v}%` }} />
    </div>
  );
}
