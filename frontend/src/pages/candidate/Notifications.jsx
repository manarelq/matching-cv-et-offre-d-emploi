import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../../api.js";
import { useAuth } from "../../auth.jsx";
import Icon from "../../components/Icon.jsx";
import { Alert, Empty, Loading } from "../../components/Feedback.jsx";

export const KIND_ICON = {
  accepted: "checkCircle", rejected: "xCircle", interview_booked: "calendar",
  analysis_done: "target", application_updated: "edit", application_received: "inbox",
};

export const fmtWhen = (iso) =>
  new Date(iso.endsWith("Z") ? iso : iso + "Z").toLocaleString("fr-FR", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });

// Préférences : recevoir les notifications dans l'espace candidat, par email, ou les deux (au moins un).
function Preferences() {
  const { user, setUser } = useAuth();
  const [msg, setMsg] = useState(null);

  const toggle = async (key) => {
    const next = { notify_email: user.notify_email, notify_inapp: user.notify_inapp, [key]: !user[key] };
    if (!next.notify_email && !next.notify_inapp) {
      setMsg({ ok: false, text: "Gardez au moins un mode de notification." });
      return;
    }
    try {
      setUser(await api.put("/auth/me", next));
      setMsg({ ok: true, text: "Préférences enregistrées." });
    } catch (err) {
      setMsg({ ok: false, text: err.message });
    }
  };

  return (
    <section className="panel">
      <div className="panel-head"><h2><span className="title-icon"><Icon name="bell" size={16} /></span>Comment être prévenu ?</h2></div>
      {msg && <Alert ok={msg.ok}>{msg.text}</Alert>}
      <label className="check-row">
        <input type="checkbox" checked={user.notify_inapp} onChange={() => toggle("notify_inapp")} />
        <span><strong>Dans mon espace candidat</strong><span className="muted small"> · cloche et liste ci-dessous</span></span>
      </label>
      <label className="check-row">
        <input type="checkbox" checked={user.notify_email} onChange={() => toggle("notify_email")} />
        <span><strong>Par email</strong><span className="muted small"> · {user.email}</span></span>
      </label>
      <p className="muted small" style={{ margin: "0.5rem 0 0" }}>Concerne : candidature retenue ou non, choix de la date d’entretien, confirmation d’entretien, fin d’analyse.</p>
    </section>
  );
}

export default function Notifications() {
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  const load = useCallback(() => api.get("/notifications").then(setData).catch((e) => setError(e.message)), []);
  useEffect(() => { load(); }, [load]);

  const open = async (n) => {
    if (!n.read) await api.post(`/notifications/${n.id}/read`).catch(() => {});
    if (n.link) navigate(n.link); else load();
  };
  const readAll = async () => { await api.post("/notifications/read-all"); load(); };

  return (
    <>
      <div className="page-head">
        <div>
          <h1>Notifications</h1>
          <p>Retrouvez ici les nouvelles de vos candidatures et de vos entretiens.</p>
        </div>
        {data?.unread > 0 && <button className="btn" onClick={readAll}><Icon name="check" size={15} /> Tout marquer comme lu</button>}
      </div>
      {error && <Alert>{error}</Alert>}
      <Preferences />
      {!data && !error && <Loading />}
      {data?.items.length === 0 && <Empty icon="bell" title="Aucune notification pour l’instant.">Vous serez prévenu ici dès qu’il y a du nouveau.</Empty>}
      <div className="notif-list">
        {data?.items.map((n) => (
          <button key={n.id} className={`notif ${n.read ? "" : "unread"}`} onClick={() => open(n)}>
            <span className={`notif-icon kind-${n.kind}`}><Icon name={KIND_ICON[n.kind] || "info"} size={18} /></span>
            <span className="notif-body">
              <strong>{n.title}</strong>
              <span>{n.body}</span>
              <span className="muted small">{fmtWhen(n.created_at)}</span>
            </span>
            {n.link?.startsWith("/interview/") && <span className="btn btn-primary btn-sm">Choisir ma date</span>}
            {!n.read && <i className="unread-dot" aria-label="Non lue" />}
          </button>
        ))}
      </div>
    </>
  );
}
