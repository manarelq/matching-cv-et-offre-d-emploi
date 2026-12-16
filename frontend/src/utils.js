export const STATUS_LABELS = {
  submitted: "Candidature envoyée",
  pending: "En attente de traitement",
  processing: "En cours de traitement",
  done: "Analyse terminée",
  error: "Erreur de traitement",
};

export const OFFER_STATUS_LABELS = { draft: "Brouillon", published: "Publiée", closed: "Clôturée" };

export const DOC_LABELS = { cv: "CV", diploma: "Diplôme", cin: "CIN" };

// Le backend renvoie des dates UTC sans fuseau : on force le « Z ».
export function fmtDate(value) {
  if (!value) return "—";
  const iso = /Z|[+-]\d\d:\d\d$/.test(value) ? value : value + "Z";
  return new Date(iso).toLocaleString("fr-FR", { dateStyle: "medium", timeStyle: "short" });
}

export const splitList = (text) =>
  text
    .split(/[,;\n]/)
    .map((s) => s.trim())
    .filter(Boolean);

export const scoreClass = (score) => (score >= 75 ? "good" : score >= 55 ? "mid" : "low");

// ---- Dates « jour » (YYYY-MM-DD) : toujours traitées en local, sans décalage de fuseau.
export const pad = (n) => String(n).padStart(2, "0");
export const toIso = (y, m, d) => `${y}-${pad(m + 1)}-${pad(d)}`;
export const todayIso = () => { const t = new Date(); return toIso(t.getFullYear(), t.getMonth(), t.getDate()); };
export function fmtDay(iso, opts = { weekday: "long", day: "numeric", month: "long", year: "numeric" }) {
  if (!iso) return "—";
  const [y, m, d] = iso.split("-").map(Number);
  return new Date(y, m - 1, d).toLocaleDateString("fr-FR", opts);
}
export const fmtDayShort = (iso) => fmtDay(iso, { weekday: "short", day: "numeric", month: "short" });
