import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../../api.js";
import { StatusBadge } from "../../components/Badge.jsx";
import { DecisionActions, DecisionBadge } from "../../components/Decision.jsx";
import Icon from "../../components/Icon.jsx";
import { Alert, Empty, Loading } from "../../components/Feedback.jsx";
import { scoreClass } from "../../utils.js";

// Tous les candidats qui ont postulé à UNE offre, avec décision et date d'entretien.
export default function OfferCandidates() {
  const { id } = useParams();
  const [offer, setOffer] = useState(null);
  const [apps, setApps] = useState(null);
  const [info, setInfo] = useState(null);

  const load = useCallback(async () => {
    try {
      const [o, list] = await Promise.all([api.get(`/admin/offers/${id}`), api.get(`/admin/applications?offer_id=${id}`)]);
      setOffer(o);
      // Meilleurs scores d'abord ; les dossiers non analysés ensuite.
      setApps([...list].sort((a, b) => (b.global_score ?? -1) - (a.global_score ?? -1)));
    } catch (err) {
      setInfo({ ok: false, text: err.message });
    }
  }, [id]);
  useEffect(() => { load(); }, [load]);

  if (!offer && info) return <Alert>{info.text}</Alert>;
  if (!offer || !apps) return <Loading />;

  const accepted = apps.filter((a) => a.decision === "accepted").length;
  const booked = apps.filter((a) => a.interview_date).length;

  return (
    <>
      <Link to="/admin/offers" className="back"><Icon name="arrowLeft" size={16} /> Gestion des offres</Link>
      <div className="page-head">
        <div>
          <h1>{offer.title}</h1>
          <p>{offer.location ? `${offer.location} · ` : ""}Candidats ayant postulé à cette offre.</p>
        </div>
      </div>

      <div className="kpis">
        <div className="kpi"><div><span className="kpi-label">Candidats</span><span className="kpi-value num">{apps.length}</span></div><span className="kpi-icon"><Icon name="users" /></span></div>
        <div className="kpi" style={{ "--kpi": "var(--good)" }}><div><span className="kpi-label">Acceptés</span><span className="kpi-value num">{accepted}</span></div><span className="kpi-icon"><Icon name="checkCircle" /></span></div>
        <div className="kpi" style={{ "--kpi": "var(--accent)" }}><div><span className="kpi-label">Entretiens planifiés</span><span className="kpi-value num">{booked}</span></div><span className="kpi-icon"><Icon name="calendar" /></span></div>
      </div>

      {info && <Alert ok={info.ok}>{info.text}</Alert>}
      {apps.length === 0 ? (
        <Empty icon="inbox" title="Aucun candidat pour cette offre.">Les candidatures apparaîtront ici dès qu’un candidat postule.</Empty>
      ) : (
        <div className="table-card responsive-table wrap-actions">
          <div className="table-wrap">
            <table>
              <thead><tr><th>Candidat</th><th>Statut</th><th>Score</th><th>Documents</th><th>Décision / entretien</th><th></th></tr></thead>
              <tbody>
                {apps.map((a) => (
                  <tr key={a.id}>
                    <td data-label="Candidat">
                      <div className="cell-person">
                        <span className="avatar" style={{ width: 34, height: 34 }}>{(a.candidate.name || "?").split(" ").map((p) => p[0]).slice(0, 2).join("").toUpperCase()}</span>
                        <div><strong>{a.candidate.name}</strong><div className="muted small">{a.candidate.email}</div></div>
                      </div>
                    </td>
                    <td data-label="Statut"><StatusBadge status={a.status} /></td>
                    <td data-label="Score">{a.global_score != null ? <span className={`score-pill ${scoreClass(a.global_score)}`}>{a.global_score}</span> : <span className="muted">—</span>}</td>
                    <td data-label="Documents">{a.conformity_level ? <span className={`badge badge-conf-${a.conformity_level.replace(" ", "-")}`}>{a.conformity_level}</span> : <span className="muted">—</span>}</td>
                    <td data-label="Décision"><DecisionBadge app={a} /></td>
                    <td className="actions">
                      <DecisionActions app={a} onDone={(_, text) => { setInfo({ ok: true, text }); load(); }} onError={(text) => setInfo({ ok: false, text })} />
                      <Link className="btn btn-sm" to={`/admin/applications/${a.id}`}>{a.status === "done" ? "Rapport" : "Détail"}</Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </>
  );
}
