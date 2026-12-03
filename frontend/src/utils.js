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
