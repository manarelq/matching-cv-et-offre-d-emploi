import { useCallback, useEffect, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { api } from "../../api.js";
import { useAuth } from "../../auth.jsx";
import { StatusBadge } from "../../components/Badge.jsx";
import Chips from "../../components/Chips.jsx";
import Icon from "../../components/Icon.jsx";
import { Alert, Empty, Loading } from "../../components/Feedback.jsx";
import ScoreRing from "../../components/ScoreRing.jsx";
import { KIND_ICON } from "./Notifications.jsx";
import { fmtDate, fmtDay } from "../../utils.js";

const STEPS = ["Envoyée", "En attente", "Analyse", "Résultat"];
const STEP_INDEX = { submitted: 0, pending: 1, processing: 2, error: 2, done: 3 };

function Timeline({ status }) {
  const idx = STEP_INDEX[status] ?? 0;
  return (
    <div className="timeline" aria-label="Avancement de la candidature">
      {STEPS.map((label, i) => (
        <div key={label} className={`timeline-step ${i <= idx ? "done" : ""} ${status === "error" && i === idx ? "fail" : ""}`}>{label}</div>
      ))}
    </div>
  );
}

function Profile() {
  const { user, setUser } = useAuth();
  const [form, setForm] = useState({ first_name: user.first_name, last_name: user.last_name, phone: user.phone || "" });
  const [msg, setMsg] = useState(null);
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const save = async (e) => {
    e.preventDefault();
    try {
      setUser(await api.put("/auth/me", { ...form, phone: form.phone || null }));
      setMsg({ ok: true, text: "Profil mis à jour." });
    } catch (err) {
      setMsg({ ok: false, text: err.message });
    }
  };

  return (
    <form className="panel" onSubmit={save}>
      <div className="panel-head">
        <h2><span className="title-icon"><Icon name="user" size={16} /></span>Mon profil</h2>
      </div>
      {msg && <Alert ok={msg.ok}>{msg.text}</Alert>}
      <label>Prénom<input required value={form.first_name} onChange={set("first_name")} /></label>
      <label>Nom<input required value={form.last_name} onChange={set("last_name")} /></label>
      <label>Téléphone<input value={form.phone} onChange={set("phone")} /></label>
      <p className="muted small" style={{ display: "flex", gap: "0.4rem", alignItems: "center" }}><Icon name="mail" size={14} /> {user.email}</p>
      <button className="btn btn-primary">Enregistrer</button>
    </form>
  );
}

function Result({ applicationId }) {
  const [res, setRes] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => {
    api.get(`/applications/${applicationId}/result`).then(setRes).catch((e) => setError(e.message));
  }, [applicationId]);

  if (error) return <Alert>{error}</Alert>;
  if (!res) return <Loading text="Chargement du résultat…" />;
  if (res.global_score === null) return <p className="muted">Aucun résultat disponible pour l’instant.</p>;
  return (
    <div className="result">
      <ScoreRing value={res.global_score} size={112} stroke={9} />
      <div className="result-body">
        <div>
          <span className="result-label">Score de correspondance</span>
          <strong>{res.global_score} / 100</strong>
        </div>
        <div><span className="result-label">Compétences identifiées</span><Chips items={res.matched_skills} tone="ok" empty="aucune" /></div>
        <div><span className="result-label">Compétences non identifiées</span><Chips items={res.missing_skills} tone="warn" empty="aucune" /></div>
        {res.documents_conformity && <p className="small"><Icon name="shield" size={14} /> {res.documents_conformity}</p>}
        <p className="muted small">{res.note}</p>
      </div>
    </div>
  );
}

const MAX_MB = 5;
const DOCS = [
  { key: "cv", label: "CV", accept: ".pdf,.docx" },
  { key: "diploma", label: "Diplôme", accept: ".pdf,.docx,.png,.jpg,.jpeg" },
  { key: "cin", label: "CIN", accept: ".pdf,.docx,.png,.jpg,.jpeg" },
];

// Modification du dossier : message et/ou documents (laisser vide = garder le document actuel).
function EditApplication({ app, onSaved, onCancel }) {
  const [message, setMessage] = useState(app.message || "");
  const [files, setFiles] = useState({});
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const pick = (key) => (e) => {
    const f = e.target.files[0];
    if (f && f.size > MAX_MB * 1024 * 1024) { setError(`« ${f.name} » dépasse ${MAX_MB} Mo.`); e.target.value = ""; return; }
    setError("");
    setFiles({ ...files, [key]: f });
  };

  const submit = async (e) => {
    e.preventDefault();
    const form = new FormData();
    form.append("message", message.trim());
    DOCS.forEach((d) => files[d.key] && form.append(d.key, files[d.key]));
    setBusy(true);
    try {
      await api.update(`/applications/${app.id}`, form);
      onSaved("Dossier modifié. Le recruteur relancera l’analyse de votre nouveau dossier.");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <form className="edit-app" onSubmit={submit}>
      <strong>Modifier ma candidature</strong>
      <p className="muted small" style={{ margin: "0.2rem 0 0.7rem" }}>Votre score actuel sera retiré : après modification, le recruteur relance l’analyse.</p>
      {error && <Alert>{error}</Alert>}
      <div className="edit-docs">
        {DOCS.map((d) => (
          <label key={d.key}>{d.label} <span className="muted small">{files[d.key] ? files[d.key].name : "(inchangé)"}</span>
            <input type="file" accept={d.accept} onChange={pick(d.key)} />
          </label>
        ))}
      </div>
      <label>Message au recruteur<textarea rows={3} value={message} onChange={(e) => setMessage(e.target.value)} /></label>
      <div className="edit-actions">
        <button className="btn btn-primary btn-sm" disabled={busy}>{busy ? "Enregistrement…" : "Enregistrer les modifications"}</button>
        <button type="button" className="btn btn-sm" onClick={onCancel}>Annuler</button>
      </div>
    </form>
  );
}

function NotifPreview({ items, unread }) {
  if (!items.length) return null;
  return (
    <section className="panel notif-preview">
      <div className="panel-head">
        <h2><span className="title-icon"><Icon name="bell" size={16} /></span>Nouveautés{unread > 0 && <span className="nav-badge" style={{ marginLeft: 8 }}>{unread}</span>}</h2>
        <Link to="/candidate/notifications" className="btn btn-sm">Toutes les notifications</Link>
      </div>
      {items.map((n) => (
        <Link key={n.id} to={n.link || "/candidate/notifications"} className="notif-line">
          <Icon name={KIND_ICON[n.kind] || "info"} size={16} /> <strong>{n.title}</strong><span className="muted small"> · {n.body}</span>
        </Link>
      ))}
    </section>
  );
}

export default function CandidateDashboard() {
  const { user } = useAuth();
  const [apps, setApps] = useState(null);
  const [open, setOpen] = useState(null);
  const [error, setError] = useState("");
  const [editing, setEditing] = useState(null);
  const [notes, setNotes] = useState({ items: [], unread: 0 });
  const [flash, setFlash] = useState(useLocation().state?.flash);

  const load = useCallback(() => {
    api.get("/applications/me").then(setApps).catch((e) => setError(e.message));
    api.get("/notifications?limit=5").then(setNotes).catch(() => {});
  }, []);
  useEffect(() => { load(); }, [load]);

  // L'analyse démarre automatiquement au dépôt : on rafraîchit tant qu'elle est en cours.
  const processing = apps?.some((a) => a.status === "processing");
  useEffect(() => {
    if (!processing) return undefined;
    const t = setInterval(load, 3000);
    return () => clearInterval(t);
  }, [processing, load]);

  // Complétude du profil, calculée à partir des champs du compte.
  const fields = [user.first_name, user.last_name, user.email, user.phone];
  const completion = Math.round((fields.filter(Boolean).length / fields.length) * 100);

  return (
    <>
      <section className="welcome">
        <div>
          <h1>Bonjour {user.first_name} 👋</h1>
          <p>{apps?.length ? `Vous avez ${apps.length} candidature${apps.length > 1 ? "s" : ""} en cours de suivi.` : "Prêt à déposer votre première candidature ?"}</p>
        </div>
        <div className="progress-card">
          <div className="row-between"><span>Profil complété</span><span className="num">{completion} %</span></div>
          <div className="progress-track"><div className="progress-fill" style={{ width: `${completion}%` }} /></div>
          {completion < 100 && <p className="small" style={{ margin: "0.6rem 0 0", color: "rgba(233,237,251,.75)" }}>Ajoutez votre téléphone pour être joignable plus vite.</p>}
        </div>
      </section>

      {flash && <Alert ok>{flash}</Alert>}
      <NotifPreview items={notes.items.filter((n) => !n.read).slice(0, 3)} unread={notes.unread} />

      <div className="layout-2">
        <section className="panel" style={{ marginBottom: 0 }}>
          <div className="panel-head">
            <h2><span className="title-icon"><Icon name="briefcase" size={16} /></span>Mes candidatures</h2>
            <Link to="/" className="btn btn-sm">Parcourir les offres</Link>
          </div>
          {error && <Alert>{error}</Alert>}
          {apps === null && !error && <Loading />}
          {apps?.length === 0 && (
            <Empty icon="briefcase" title="Vous n’avez pas encore postulé.">
              <Link to="/" className="btn btn-primary" style={{ marginTop: "0.6rem" }}>Parcourir les offres</Link>
            </Empty>
          )}
          <div className="app-list">
            {apps?.map((a) => (
              <div key={a.id} className={`app-item ${open === a.id ? "open" : ""}`}>
                <div className="app-item-head">
                  <div className="grow">
                    <strong>{a.offer_title}</strong>
                    <div className="muted small">Déposée le {fmtDate(a.created_at)}{a.modified_at && ` · modifiée le ${fmtDate(a.modified_at)}`}</div>
                  </div>
                  <StatusBadge status={a.status} />
                  {a.can_edit && editing !== a.id && <button className="btn btn-sm" onClick={() => setEditing(a.id)}><Icon name="edit" size={14} /> Modifier</button>}
                  {a.status === "done" && (
                    <button className="btn btn-sm" onClick={() => setOpen(open === a.id ? null : a.id)} aria-expanded={open === a.id}>
                      {open === a.id ? "Masquer le résultat" : "Voir mon résultat"}
                    </button>
                  )}
                </div>
                <Timeline status={a.status} />
                {editing === a.id && <EditApplication app={a} onCancel={() => setEditing(null)} onSaved={(text) => { setEditing(null); setFlash(text); load(); }} />}
                {a.status === "pending" && a.modified_at && <p className="muted small" style={{ margin: "0.6rem 0 0" }}>Dossier modifié : en attente de relance de l’analyse par le recruteur.</p>}
                {a.decision === "accepted" && (
                  <div className="interview-banner">
                    <div>
                      <strong><Icon name="checkCircle" size={16} /> Candidature retenue !</strong>
                      <div className="small">{a.interview_date ? `Entretien prévu le ${fmtDay(a.interview_date)}.` : "Choisissez la date de votre entretien dans le calendrier."}</div>
                    </div>
                    <Link className="btn btn-primary btn-sm" to={`/interview/${a.interview_token}`}><Icon name="calendar" size={14} /> {a.interview_date ? "Modifier la date" : "Choisir ma date"}</Link>
                  </div>
                )}
                {a.decision === "rejected" && <p className="muted small" style={{ margin: "0.6rem 0 0" }}>Votre candidature n’a pas été retenue pour ce poste.</p>}
                {a.error_message && <Alert>{a.error_message}</Alert>}
                {open === a.id && <Result applicationId={a.id} />}
              </div>
            ))}
          </div>
        </section>

        <aside><Profile /></aside>
      </div>
    </>
  );
}
