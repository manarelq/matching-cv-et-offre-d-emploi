import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../../api.js";
import { OfferBadge } from "../../components/Badge.jsx";
import Icon from "../../components/Icon.jsx";
import Monogram from "../../components/Monogram.jsx";
import { Alert, Empty, Loading } from "../../components/Feedback.jsx";
import { fmtDay } from "../../utils.js";

export default function AdminOffers() {
  const [offers, setOffers] = useState(null);
  const [error, setError] = useState("");
  const [applicants, setApplicants] = useState({});

  const load = () => api.get("/admin/offers").then(setOffers).catch((e) => setError(e.message));
  useEffect(() => { load(); api.get("/admin/offers/applicants").then(setApplicants).catch(() => {}); }, []);

  const act = async (id, action) => {
    try {
      await api.post(`/admin/offers/${id}/${action}`);
      setError("");
      load();
    } catch (err) {
      setError(err.message);
    }
  };

  const count = (s) => (offers || []).filter((o) => o.status === s).length;

  return (
    <>
      <div className="page-head">
        <div>
          <h1>Gestion des offres</h1>
          <p>Créez, publiez et clôturez vos offres d’emploi.</p>
        </div>
        <div className="head-actions">
          <Link className="btn btn-primary" to="/admin/offers/new"><Icon name="plus" size={16} /> Nouvelle offre</Link>
        </div>
      </div>

      {offers && offers.length > 0 && (
        <div className="kpis">
          <div className="kpi" style={{ "--kpi": "var(--good)" }}><div><span className="kpi-label">Publiées</span><span className="kpi-value num">{count("published")}</span></div><span className="kpi-icon"><Icon name="checkCircle" /></span></div>
          <div className="kpi" style={{ "--kpi": "var(--accent)" }}><div><span className="kpi-label">Brouillons</span><span className="kpi-value num">{count("draft")}</span></div><span className="kpi-icon"><Icon name="edit" /></span></div>
          <div className="kpi" style={{ "--kpi": "var(--low)" }}><div><span className="kpi-label">Clôturées</span><span className="kpi-value num">{count("closed")}</span></div><span className="kpi-icon"><Icon name="xCircle" /></span></div>
        </div>
      )}

      {error && <Alert>{error}</Alert>}
      {offers === null && !error && <Loading />}
      {offers?.length === 0 && <Empty icon="briefcase" title="Aucune offre pour le moment.">Créez votre première offre pour recevoir des candidatures.</Empty>}
      {offers?.length > 0 && (
        <div className="table-card responsive-table">
          <div className="table-wrap">
            <table>
              <thead>
                <tr><th>Titre</th><th>Statut</th><th>Candidats</th><th>Lieu</th><th>Créée le</th><th>Actions</th></tr>
              </thead>
              <tbody>
                {[...offers].sort((a, b) => (applicants[b.id]?.count || 0) - (applicants[a.id]?.count || 0)).map((o) => (
                  <tr key={o.id}>
                    <td data-label="Titre"><div className="cell-person"><Monogram text={o.title} className="monogram-sm" /><strong>{o.title}</strong></div></td>
                    <td data-label="Statut"><OfferBadge status={o.status} /></td>
                    <td data-label="Candidats">
                      {applicants[o.id] ? (
                        <Link className="applicants" to={`/admin/offers/${o.id}/candidates`} title={applicants[o.id].preview.join(", ")}>
                          <span className="avatar-stack">
                            {applicants[o.id].preview.slice(0, 3).map((n) => <span key={n} className="avatar">{n.split(" ").map((p) => p[0]).slice(0, 2).join("").toUpperCase()}</span>)}
                          </span>
                          <span><strong>{applicants[o.id].count}</strong> candidat{applicants[o.id].count > 1 ? "s" : ""}{applicants[o.id].accepted > 0 && <span className="muted small"> · {applicants[o.id].accepted} accepté{applicants[o.id].accepted > 1 ? "s" : ""}</span>}</span>
                        </Link>
                      ) : <span className="muted">Aucun</span>}
                    </td>
                    <td data-label="Lieu">{o.location || "—"}</td>
                    <td data-label="Créée le" className="muted">{fmtDay(o.created_at?.slice(0, 10), { day: "numeric", month: "short", year: "numeric" })}</td>
                    <td data-label="Actions" className="actions">
                      <Link className="btn btn-ghost btn-sm" to={`/admin/offers/${o.id}/edit`}><Icon name="edit" size={14} /> Modifier</Link>
                      {o.status !== "published" && <button className="btn btn-sm" onClick={() => act(o.id, "publish")}>Publier</button>}
                      {o.status === "published" && <button className="btn btn-sm" onClick={() => act(o.id, "close")}>Clôturer</button>}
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
