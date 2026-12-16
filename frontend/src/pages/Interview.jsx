import { useEffect, useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../api.js";
import Calendar from "../components/Calendar.jsx";
import Icon from "../components/Icon.jsx";
import { Alert, Empty, Loading } from "../components/Feedback.jsx";
import { fmtDay } from "../utils.js";

// Page ouverte depuis le lien de l'email d'acceptation : le candidat coche UNE date parmi les jours disponibles.
export default function Interview() {
  const { token } = useParams();
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [picked, setPicked] = useState(null);
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(false);

  const load = () =>
    api.get(`/interviews/${token}`).then((d) => { setData(d); setError(""); }).catch((e) => setError(e.message));
  useEffect(() => { load(); }, [token]); // eslint-disable-line react-hooks/exhaustive-deps

  const byDate = useMemo(() => Object.fromEntries((data?.days || []).map((d) => [d.date, d])), [data]);

  if (error && !data) {
    return <Empty icon="alert" title="Lien invalide ou expiré.">{error}<div style={{ marginTop: "0.6rem" }}><Link to="/" className="btn">Retour à l’accueil</Link></div></Empty>;
  }
  if (!data) return <Loading />;

  const getDay = (iso) => {
    const d = byDate[iso];
    if (!d) return { tone: "closed" };
    if (d.mine) return { tone: "mine", label: "Votre choix" };
    return d.available ? { tone: "open", label: "Disponible" } : { tone: "full", label: "Complet" };
  };

  const confirm = async () => {
    setBusy(true);
    try {
      await api.post(`/interviews/${token}/book`, { date: picked });
      setPicked(null);
      setDone(true);
      await load();
    } catch (err) {
      setError(err.message);
      setPicked(null);
      await load(); // le jour a pu se remplir entre-temps
    } finally {
      setBusy(false);
    }
  };

  const availableCount = data.days.filter((d) => d.available && !d.mine).length;
  const firstDay = data.booked_date || data.days.find((d) => d.available)?.date;

  return (
    <div className="interview">
      <div className="page-head">
        <div>
          <h1>Choisissez la date de votre entretien</h1>
          <p>Bonjour {data.candidate_name}, votre candidature au poste <strong>{data.offer_title}</strong> a été retenue.</p>
        </div>
      </div>

      {done && data.booked_date && <Alert ok>Entretien confirmé le {fmtDay(data.booked_date)}. Un email de confirmation vous a été envoyé.</Alert>}
      {error && <Alert>{error}</Alert>}

      {data.booked_date && !done && (
        <div className="message-box" style={{ marginBottom: "1rem" }}>
          <b>Votre entretien est prévu le {fmtDay(data.booked_date)}</b>
          <span>Vous pouvez choisir un autre jour disponible si besoin.</span>
        </div>
      )}

      {data.days.length === 0 ? (
        <Empty icon="calendar" title="Aucune date n’est proposée pour le moment.">Le recruteur n’a pas encore ouvert de jours d’entretien. Revenez bientôt sur ce lien.</Empty>
      ) : (
        <div className="panel interview-panel">
          <div className="cal-legend">
            <span><i className="dot open" />Disponible</span>
            <span><i className="dot full" />Complet</span>
            <span><i className="dot mine" />Votre choix</span>
          </div>
          <Calendar
            initialMonth={firstDay}
            getDay={getDay}
            selected={new Set(picked ? [picked] : [])}
            onPick={(iso) => setPicked(picked === iso ? null : iso)}
          />
          <div className="interview-foot">
            <p className="muted small">{availableCount > 0 ? `${availableCount} jour${availableCount > 1 ? "s" : ""} disponible${availableCount > 1 ? "s" : ""} : seuls ces jours peuvent être cochés.` : "Tous les jours proposés sont complets pour le moment."}</p>
            <button className="btn btn-primary" disabled={!picked || busy} onClick={confirm}>
              <Icon name="calendar" size={15} /> {picked ? `Confirmer le ${fmtDay(picked, { day: "numeric", month: "long" })}` : "Cochez un jour"}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
