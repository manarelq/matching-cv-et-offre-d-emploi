import { useCallback, useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../../api.js";
import { StatusBadge } from "../../components/Badge.jsx";
import { DecisionActions, DecisionBadge } from "../../components/Decision.jsx";
import Donut from "../../components/Donut.jsx";
import Icon from "../../components/Icon.jsx";
import { Alert, Empty, Loading } from "../../components/Feedback.jsx";
import { STATUS_LABELS, fmtDay, scoreClass } from "../../utils.js";

const ELIGIBLE = ["pending", "error"];
const STATUS_COLOR = {
  submitted: "var(--border-strong)", pending: "#e8a13a", processing: "var(--primary)", done: "var(--good)", error: "var(--low)",
};

export default function AdminApplications() {
  const [apps, setApps] = useState(null);
  const [offers, setOffers] = useState([]);
  const [stats, setStats] = useState(null);
  const [filters, setFilters] = useState({ status: "", offer_id: "" });
  const [selected, setSelected] = useState(new Set());
  const [info, setInfo] = useState(null);

  const load = useCallback(async () => {
    const params = new URLSearchParams();
    if (filters.status) params.set("status", filters.status);
    if (filters.offer_id) params.set("offer_id", filters.offer_id);
    try {
      const [list, st] = await Promise.all([api.get(`/admin/applications?${params}`), api.get("/admin/stats")]);
      setApps(list);
      setStats(st);
    } catch (err) {
      setInfo({ ok: false, text: err.message });
    }
  }, [filters]);

  useEffect(() => { load(); }, [load]);
  useEffect(() => { api.get("/admin/offers").then(setOffers).catch(() => {}); }, []);

  // Actualisation automatique tant qu'une analyse est en cours.
  const hasProcessing = apps?.some((a) => a.status === "processing");
  useEffect(() => {
    if (!hasProcessing) return;
    const timer = setInterval(load, 3000);
    return () => clearInterval(timer);
  }, [hasProcessing, load]);

  const toggle = (id) => {
    const next = new Set(selected);
    next.has(id) ? next.delete(id) : next.add(id);
    setSelected(next);
  };

  const eligibleIds = (apps || []).filter((a) => ELIGIBLE.includes(a.status)).map((a) => a.id);
  const selectedEligible = [...selected].filter((id) => eligibleIds.includes(id));

  const launch = async (ids) => {
    try {
      const res = await api.post("/admin/applications/process", { application_ids: ids });
      setInfo({ ok: true, text: `${res.started.length} analyse(s) lancée(s).` });
      setSelected(new Set());
      load();
    } catch (err) {
      setInfo({ ok: false, text: err.message });
    }
  };

  const byStatus = stats?.applications_by_status || {};
  const total = Object.values(byStatus).reduce((s, n) => s + n, 0);
  const maxStatus = Math.max(1, ...Object.values(byStatus));

  // Répartition des scores des candidatures affichées (données réelles de la liste).
  const buckets = useMemo(() => {
    const b = [
      { label: "< 55", n: 0, color: "var(--low)" },
      { label: "55–74", n: 0, color: "var(--accent)" },
      { label: "≥ 75", n: 0, color: "var(--good)" },
    ];
    (apps || []).forEach((a) => {
      if (a.global_score == null) return;
      b[a.global_score >= 75 ? 2 : a.global_score >= 55 ? 1 : 0].n += 1;
    });
    return b;
  }, [apps]);
  const maxBucket = Math.max(1, ...buckets.map((x) => x.n));
  const scored = buckets.reduce((s, x) => s + x.n, 0);

  return (
    <>
      <div className="page-head">
        <div>
          <h1>Tableau de bord</h1>
          <p>Candidatures classées par score décroissant. La 1re analyse est automatique ; relancez-la ici après une modification du candidat.</p>
        </div>
        <div className="head-actions">
          <button className="btn" onClick={load}><Icon name="refresh" size={15} /> Actualiser</button>
          <Link className="btn btn-primary" to="/admin/offers/new"><Icon name="plus" size={16} /> Nouvelle offre</Link>
        </div>
      </div>

      {stats && (
        <>
          <div className="kpis">
            <div className="kpi"><div><span className="kpi-label">Candidatures</span><span className="kpi-value num">{total}</span></div><span className="kpi-icon"><Icon name="inbox" /></span></div>
            <div className="kpi" style={{ "--kpi": "var(--good)" }}><div><span className="kpi-label">Score moyen</span><span className="kpi-value num">{stats.average_score ?? "—"}{stats.average_score != null && <small>/100</small>}</span></div><span className="kpi-icon"><Icon name="trend" /></span></div>
            <div className="kpi" style={{ "--kpi": "var(--accent)" }}><div><span className="kpi-label">Offres publiées</span><span className="kpi-value num">{stats.offers_published ?? "—"}</span></div><span className="kpi-icon"><Icon name="briefcase" /></span></div>
            <div className="kpi" style={{ "--kpi": "#7a3df0" }}><div><span className="kpi-label">Candidats inscrits</span><span className="kpi-value num">{stats.candidates ?? "—"}</span></div><span className="kpi-icon"><Icon name="users" /></span></div>
          </div>

          <div className="dash-grid">
            <section className="panel">
              <h2><span className="title-icon"><Icon name="layout" size={16} /></span>Pipeline de traitement</h2>
              <div className="funnel">
                {Object.entries(byStatus).map(([s, n]) => (
                  <div key={s}>
                    <div className="funnel-row-head"><span>{STATUS_LABELS[s]}</span><span className="num">{n}</span></div>
                    <div className="funnel-track"><div className="funnel-fill" style={{ width: `${(n / maxStatus) * 100}%`, background: STATUS_COLOR[s] }} /></div>
                  </div>
                ))}
              </div>
            </section>
            <section className="panel">
              <h2><span className="title-icon"><Icon name="target" size={16} /></span>Répartition des scores</h2>
              {scored === 0 ? (
                <p className="muted">Aucune analyse terminée dans cette vue.</p>
              ) : (
                <div className="donut-wrap">
                  <Donut size={130} stroke={16} segments={buckets.map((b) => ({ label: b.label, value: b.n, color: b.color }))} center={{ value: scored, label: "analysées" }} />
                  <div className="legend">
                    {buckets.slice().reverse().map((b) => (
                      <div key={b.label}><i style={{ background: b.color }} />{b.label}<b>{b.n}</b></div>
                    ))}
                  </div>
                </div>
              )}
            </section>
          </div>
        </>
      )}

      {info && <Alert ok={info.ok}>{info.text}</Alert>}

      <div className="table-card responsive-table">
        <div className="toolbar">
          <select value={filters.offer_id} onChange={(e) => setFilters({ ...filters, offer_id: e.target.value })} aria-label="Offre">
            <option value="">Toutes les offres</option>
            {offers.map((o) => <option key={o.id} value={o.id}>{o.title}</option>)}
          </select>
          <select value={filters.status} onChange={(e) => setFilters({ ...filters, status: e.target.value })} aria-label="Statut">
            <option value="">Tous les statuts</option>
            {Object.entries(STATUS_LABELS).filter(([k]) => k !== "submitted").map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select>
          <button className="btn btn-primary" disabled={selectedEligible.length === 0} onClick={() => launch(selectedEligible)}>
            <Icon name="play" size={14} /> Lancer le traitement ({selectedEligible.length})
          </button>
        </div>

        {apps === null && <Loading />}
        {apps?.length === 0 && <Empty icon="inbox" title="Aucune candidature.">Les candidatures apparaîtront ici dès qu’un candidat postule.</Empty>}

        {apps?.length > 0 && (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th style={{ width: 40 }}>
                    <input type="checkbox" aria-label="Tout sélectionner"
                      checked={eligibleIds.length > 0 && selectedEligible.length === eligibleIds.length}
                      onChange={(e) => setSelected(e.target.checked ? new Set(eligibleIds) : new Set())} />
                  </th>
                  <th>Candidat</th><th>Offre</th><th>Statut</th><th>Score</th><th>Documents</th><th>Décision / entretien</th><th>Déposée le</th><th></th>
                </tr>
              </thead>
              <tbody>
                {apps.map((a) => (
                  <tr key={a.id} className={selected.has(a.id) ? "row-selected" : ""}>
                    <td>
                      {ELIGIBLE.includes(a.status) && (
                        <input type="checkbox" aria-label={`Sélectionner ${a.candidate.name}`}
                          checked={selected.has(a.id)} onChange={() => toggle(a.id)} />
                      )}
                    </td>
                    <td data-label="Candidat">
                      <div className="cell-person">
                        <span className="avatar" style={{ width: 34, height: 34 }}>{(a.candidate.name || "?").split(" ").map((p) => p[0]).slice(0, 2).join("").toUpperCase()}</span>
                        <div><strong>{a.candidate.name}</strong><div className="muted small">{a.candidate.email}</div></div>
                      </div>
                    </td>
                    <td data-label="Offre">{a.offer.title}</td>
                    <td data-label="Statut">
                      <StatusBadge status={a.status} />
                      {a.modified_at && a.status === "pending" && <div className="small tag-modified"><Icon name="edit" size={12} /> Dossier modifié : à relancer</div>}
                      {a.error_message && <div className="small error-text">{a.error_message}</div>}
                    </td>
                    <td data-label="Score">
                      {a.global_score != null ? <span className={`score-pill ${scoreClass(a.global_score)}`}>{a.global_score}</span> : <span className="muted">—</span>}
                    </td>
                    <td data-label="Documents">
                      {a.conformity_level ? <span className={`badge badge-conf-${a.conformity_level.replace(" ", "-")}`}>{a.conformity_level}</span> : <span className="muted">—</span>}
                    </td>
                    <td data-label="Décision"><DecisionBadge app={a} /></td>
                    <td data-label="Déposée le" className="muted">{fmtDay(a.created_at?.slice(0, 10), { day: "numeric", month: "short" })}</td>
                    <td className="actions">
                      {a.status === "done" && <DecisionActions app={a} onDone={(_, text) => { setInfo({ ok: true, text }); load(); }} onError={(text) => setInfo({ ok: false, text })} />}
                      {a.status === "pending" && <button className="btn btn-sm" onClick={() => launch([a.id])}>Lancer</button>}
                      {a.status === "error" && <button className="btn btn-sm" onClick={() => launch([a.id])}>Relancer</button>}
                      <Link className={`btn btn-sm ${a.status === "done" ? "btn-primary" : ""}`} to={`/admin/applications/${a.id}`}>{a.status === "done" ? "Rapport" : "Détail"}</Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </>
  );
}
