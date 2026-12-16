import { useState } from "react";
import { api } from "../api.js";
import Icon from "./Icon.jsx";
import { fmtDayShort } from "../utils.js";

export function DecisionBadge({ app }) {
  if (app.decision === "accepted") {
    return (
      <div>
        <span className="badge badge-done">Accepté</span>
        <div className="small muted" style={{ marginTop: 4 }}>
          {app.interview_date ? <><Icon name="calendar" size={12} /> Entretien le {fmtDayShort(app.interview_date)}</> : "Date d’entretien en attente"}
        </div>
      </div>
    );
  }
  if (app.decision === "rejected") return <span className="badge badge-error">Refusé</span>;
  return <span className="muted">—</span>;
}

// Boutons Accepter / Refuser. L'acceptation envoie automatiquement le calendrier d'entretien au candidat.
export function DecisionActions({ app, onDone, onError }) {
  const [busy, setBusy] = useState(false);
  if (app.status === "processing") return null;

  const decide = async (kind) => {
    const msg = kind === "accept"
      ? `Accepter ${app.candidate.name} ?\nUn email avec le calendrier pour choisir la date d’entretien lui sera envoyé automatiquement.`
      : `Refuser ${app.candidate.name} ? Un email de refus lui sera envoyé.`;
    if (!window.confirm(msg)) return;
    setBusy(true);
    try {
      const updated = await api.post(`/admin/applications/${app.id}/${kind}`);
      onDone?.(updated, kind === "accept" ? `${app.candidate.name} accepté(e) : le calendrier d’entretien lui a été envoyé.` : `${app.candidate.name} refusé(e).`);
    } catch (err) {
      onError?.(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      {app.decision !== "accepted" && <button className="btn btn-sm btn-accept" disabled={busy} onClick={() => decide("accept")}><Icon name="check" size={14} /> Accepter</button>}
      {app.decision !== "rejected" && <button className="btn btn-sm btn-reject" disabled={busy} onClick={() => decide("reject")}><Icon name="close" size={14} /> Refuser</button>}
    </>
  );
}
