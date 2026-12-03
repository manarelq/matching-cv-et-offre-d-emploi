// Pastille colorée dérivée du texte (stable d'un affichage à l'autre).
const PALETTE = ["#2347d9", "#0c8f61", "#7a3df0", "#d4530a", "#0a7ea4", "#b5276e", "#4b5bd6", "#8a6100"];
const hash = (s) => [...s].reduce((h, ch) => (h * 31 + ch.charCodeAt(0)) >>> 0, 7);

export default function Monogram({ text = "?", className = "" }) {
  const letter = (text.trim()[0] || "?").toUpperCase();
  return <span className={`monogram ${className}`} style={{ background: PALETTE[hash(text) % PALETTE.length] }} aria-hidden="true">{letter}</span>;
}

export function Avatar({ first = "", last = "", large = false }) {
  const initials = `${first[0] || ""}${last[0] || ""}`.toUpperCase() || "?";
  return <span className={`avatar ${large ? "avatar-lg" : ""}`} aria-hidden="true">{initials}</span>;
}
