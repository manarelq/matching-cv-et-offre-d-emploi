import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, openDocument } from "../../api.js";
import { StatusBadge } from "../../components/Badge.jsx";
import { DecisionActions, DecisionBadge } from "../../components/Decision.jsx";
import Chips from "../../components/Chips.jsx";
import Icon from "../../components/Icon.jsx";
import { Alert, Empty, Loading } from "../../components/Feedback.jsx";
import Radar from "../../components/Radar.jsx";
import ScoreBar from "../../components/ScoreBar.jsx";
import ScoreRing from "../../components/ScoreRing.jsx";
import { DOC_LABELS, fmtDate, scoreClass } from "../../utils.js";

const SEVERITY_CLASS = { élevée: "chip-warn", moyenne: "chip-mid", faible: "chip-neutral" };

// Comparaison compétences demandées / trouvées : jauge + deux colonnes.
function SkillGroup({ title, matched = [], missing = [] }) {
  const total = matched.length + missing.length;
  const pct = total ? (matched.length / total) * 100 : 0;
  return (
    <div className="skill-group">
      <h3>{title}<span className="num">{matched.length} / {total}</span></h3>
      <div className="skill-meter" role="img" aria-label={`${matched.length} sur ${total} trouvées`}><i style={{ width: `${pct}%` }} /></div>
      <div className="skill-cols">
        <div><small><Icon name="checkCircle" size={14} style={{ color: "var(--good)" }} /> Trouvées</small><Chips items={matched} tone="ok" empty="aucune" /></div>
        <div><small><Icon name="xCircle" size={14} style={{ color: "var(--low)" }} /> Manquantes</small><Chips items={missing} tone="warn" empty="aucune" /></div>
      </div>
    </div>
  );
}

function DocCard({ icon, title, state, stateLabel, children }) {
  return (
    <div className={`doc-card ${state}`}>
      <div className="doc-card-head">
        <span className="title-icon"><Icon name={icon} size={16} /></span>
        <span className="state"><Icon name={state === "ok" ? "checkCircle" : state === "warn" ? "xCircle" : "alert"} size={15} />{stateLabel}</span>
      </div>
      <h3>{title}</h3>
      <dl>{children}</dl>
    </div>
  );
}

export default function Report() {
  const { id } = useParams();
  const [application, setApplication] = useState(null);
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    (async () => {
      try {
        const app = await api.get(`/admin/applications/${id}`);
        setApplication(app);
        if (app.status === "done") setData(await api.get(`/admin/applications/${id}/report`));
      } catch (err) {
        setError(err.message);
      }
    })();
  }, [id]);

  if (error && !application) return <Alert>{error}</Alert>;
  if (!application) return <Loading />;

  const initials = (application.candidate.name || "?").split(" ").map((p) => p[0]).slice(0, 2).join("").toUpperCase();

  const header = (
    <>
      <Link to="/admin/applications" className="back"><Icon name="arrowLeft" size={16} /> Candidatures</Link>
      {error && <Alert>{error}</Alert>}
      <div className="candidate-head">
        <span className="avatar avatar-lg">{initials}</span>
        <div className="grow">
          <h1>{application.candidate.name}</h1>
          <div className="meta-line">
            <span><Icon name="mail" size={14} />{application.candidate.email}</span>
            <span><Icon name="briefcase" size={14} />{application.offer.title}</span>
            <span><Icon name="calendar" size={14} />Déposée le {fmtDate(application.created_at)}</span>
          </div>
        </div>
        <StatusBadge status={application.status} />
      </div>
      {application.error_message && <Alert>{application.error_message}</Alert>}
      <div className="doc-buttons" style={{ marginBottom: "1.1rem" }}>
        {application.documents.map((d) => (
          <button key={d.id} className="btn btn-sm" onClick={() => openDocument(application.id, d).catch((e) => setError(e.message))}>
            <Icon name="file" size={14} /> Ouvrir {DOC_LABELS[d.type] || d.type}
          </button>
        ))}
      </div>
      {application.message && (
        <div className="message-box" style={{ marginBottom: "1.1rem" }}><b>Message du candidat</b><span className="prewrap">{application.message}</span></div>
      )}
    </>
  );

  if (!data) {
    return (
      <>
        {header}
        <div className="panel"><Empty icon="cpu" title="Aucun rapport pour le moment.">L’analyse n’a pas encore été réalisée. Lancez-la depuis la liste des candidatures.</Empty></div>
      </>
    );
  }

  const { report, analysis, profile, verification, requirements } = data;
  const m = report.matching;
  const tone = scoreClass(analysis.global_score);
  const criteria = Object.entries(analysis.breakdown);
  const conf = verification.conformity_level;
  const confClass = `badge badge-conf-${conf.replace(" ", "-")}`;
  const diplomaOk = Boolean(verification.diploma.title);
  const cinOk = verification.cin.valid_format !== false && Boolean(verification.cin.holder_name || verification.cin.cin_number_masked);
  const cvOk = Boolean(profile.candidate_name);

  return (
    <>
      {header}

      <section className={`card report-hero ${tone}`}>
        <ScoreRing value={analysis.global_score} size={150} stroke={13} label="sur 100" />
        <div>
          <div className="reco-title">{report.recommendation}</div>
          <p style={{ margin: 0 }}>{report.summary}</p>
        </div>
        <div style={{ display: "grid", gap: "0.4rem", justifyItems: "start" }}>
          <span className="muted small">Conformité des documents</span>
          <span className={confClass}>{conf}</span>
        </div>
      </section>

      <section className="panel">
        <h2><span className="title-icon"><Icon name="target" size={16} /></span>Détail du score</h2>
        <div className="score-layout">
          <div className="criteria">
            {criteria.map(([k, c]) => (
              <div key={k} className="criterion">
                <div className="criterion-name">{c.label}<span>poids {Math.round(c.weight * 100)} % · {c.contribution} pts</span></div>
                <div className="criterion-score">{c.sub_score}</div>
                <div className="funnel-track"><div className={`scorebar-fill ${scoreClass(c.sub_score)}`} style={{ width: `${Math.max(0, Math.min(100, c.sub_score))}%`, height: "100%" }} /></div>
                {c.details && <p>{c.details}</p>}
              </div>
            ))}
          </div>
          <Radar axes={criteria.map(([, c]) => ({ label: c.label, value: Number(c.sub_score) || 0 }))} />
        </div>
      </section>

      <div className="two-col" style={{ marginBottom: "1.1rem" }}>
        <section className="panel">
          <h2><span className="title-icon"><Icon name="sparkles" size={16} /></span>Points forts et manques</h2>
          <h3 style={{ marginBottom: "0.5rem" }}>Points forts</h3>
          {report.strengths.length ? (
            <ul className="sw-list sw-good">{report.strengths.map((s) => <li key={s}><Icon name="checkCircle" size={16} /><span>{s}</span></li>)}</ul>
          ) : <p className="muted">Aucun.</p>}
          <h3 style={{ margin: "1.1rem 0 0.5rem" }}>Manques</h3>
          {report.gaps.length ? (
            <ul className="sw-list sw-bad">{report.gaps.map((s) => <li key={s}><Icon name="xCircle" size={16} /><span>{s}</span></li>)}</ul>
          ) : <p className="muted">Aucun.</p>}
        </section>

        <section className="panel">
          <h2><span className="title-icon"><Icon name="award" size={16} /></span>Compétences</h2>
          <div className="skills-compare">
            <SkillGroup title="Obligatoires" matched={m.matched_required_skills} missing={m.missing_required_skills} />
            <SkillGroup title="Souhaitées" matched={m.matched_desired_skills} missing={m.missing_desired_skills} />
            {(m.matched_languages?.length > 0 || m.missing_languages?.length > 0) && (
              <SkillGroup title="Langues" matched={m.matched_languages} missing={m.missing_languages} />
            )}
          </div>
          <div className="exp-box">
            <Icon name="briefcase" size={20} />
            <div>
              <strong className="num">{m.experience.actual} an(s)</strong>
              <span className="muted small"> constaté(s) pour {m.experience.required} demandé(s)</span>
            </div>
          </div>
        </section>
      </div>

      <section className="panel">
        <h2><span className="title-icon"><Icon name="shield" size={16} /></span>Vérification des documents</h2>
        <div className="conformity">
          <span className={confClass}>{conf}</span>
          {verification.conformity_score != null && (
            <div className="grow">
              <div className="funnel-row-head"><span className="small muted">Indice de cohérence</span><span className="num">{verification.conformity_score} / 100</span></div>
              <ScoreBar value={verification.conformity_score} block label="Conformité" />
            </div>
          )}
        </div>

        <div className="doc-grid">
          <DocCard icon="file" title="CV" state={cvOk ? "ok" : "mid"} stateLabel={cvOk ? "Lu" : "Incomplet"}>
            <dt>Nom extrait</dt><dd>{profile.candidate_name || "—"}</dd>
          </DocCard>
          <DocCard icon="graduation" title="Diplôme" state={diplomaOk ? "ok" : "mid"} stateLabel={diplomaOk ? "Lu" : "Illisible"}>
            <dt>Intitulé</dt><dd>{verification.diploma.title || "—"}</dd>
            <dt>Établissement · année</dt><dd>{verification.diploma.institution || "—"} · {verification.diploma.year || "—"}</dd>
            <dt>Titulaire</dt><dd>{verification.diploma.holder_name || "—"}</dd>
          </DocCard>
          <DocCard icon="user" title="CIN" state={cinOk ? "ok" : "warn"} stateLabel={cinOk ? "Format valide" : "À vérifier"}>
            <dt>Titulaire</dt><dd>{verification.cin.holder_name || "—"}</dd>
            <dt>N° CIN (masqué)</dt><dd className="num">{verification.cin.cin_number_masked || "—"}</dd>
          </DocCard>
        </div>

        <h3 style={{ marginBottom: "0.65rem" }}>Anomalies détectées</h3>
        {verification.inconsistencies.length === 0 ? (
          <div className="all-clear"><Icon name="checkCircle" size={20} />Aucune incohérence détectée entre le CV, le diplôme et la CIN.</div>
        ) : (
          <div className="anomalies">
            {verification.inconsistencies.map((i) => (
              <div key={i.type} className={`anomaly sev-${i.severity}`}>
                <Icon name="alert" size={18} />
                <div><span className={`chip ${SEVERITY_CLASS[i.severity]}`}>{i.severity}</span><p style={{ margin: "0.35rem 0 0" }}>{i.message}</p></div>
              </div>
            ))}
          </div>
        )}
      </section>

      <section className="panel">
        <h2><span className="title-icon"><Icon name="user" size={16} /></span>Profil extrait du CV</h2>
        <dl className="profile-grid" style={{ margin: 0 }}>
          <div><dt>Nom</dt><dd>{profile.candidate_name || "—"}</dd></div>
          <div><dt>Expérience</dt><dd>{profile.experience_years} an(s)</dd></div>
          <div className="full"><dt>Formation</dt><dd>{profile.education.join(" ; ") || "—"}</dd></div>
          <div className="full"><dt>Compétences</dt><dd><Chips items={profile.skills} /></dd></div>
          <div><dt>Langues</dt><dd><Chips items={profile.languages} /></dd></div>
          <div><dt>Certifications</dt><dd><Chips items={profile.certifications} /></dd></div>
        </dl>
      </section>

      <section className="panel">
        <h2><span className="title-icon"><Icon name="fileCheck" size={16} /></span>Conclusion</h2>
        <p className="conclusion">{report.conclusion}</p>
      </section>

      <details className="panel">
        <summary><span className="title-icon"><Icon name="cpu" size={16} /></span>Traçabilité de l’exécution (agents)</summary>
        <div className="table-wrap responsive-table">
          <table>
            <thead><tr><th>Agent</th><th>Source</th><th>Durée</th><th>Remarque</th></tr></thead>
            <tbody>
              {analysis.trace.map((t, i) => (
                <tr key={i}><td data-label="Agent"><strong>{t.agent}</strong></td><td data-label="Source">{t.source}</td><td data-label="Durée" className="num">{t.duration_ms} ms</td><td data-label="Remarque" className="small">{t.warning || "—"}</td></tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="muted small" style={{ marginTop: "0.8rem" }}>Exigences structurées utilisées : {requirements ? requirements.required_skills.join(", ") || "—" : "—"} (obligatoires)</p>
      </details>
    </>
  );
}
