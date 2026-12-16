import { useCallback, useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../../api.js";
import Calendar from "../../components/Calendar.jsx";
import Icon from "../../components/Icon.jsx";
import { Alert, Loading } from "../../components/Feedback.jsx";
import { fmtDay, fmtDayShort, todayIso } from "../../utils.js";

// Le recruteur coche les jours où il est disponible (et combien d'entretiens par jour).
// Un jour qui atteint sa capacité devient « complet » et n'est plus proposé aux candidats.
export default function Interviews() {
  const [days, setDays] = useState(null);
  const [selected, setSelected] = useState(new Set());
  const [capacity, setCapacity] = useState(3);
  const [note, setNote] = useState("");
  const [info, setInfo] = useState(null);
  const today = todayIso();

  const load = useCallback(() => api.get("/admin/interviews").then(setDays).catch((e) => setInfo({ ok: false, text: e.message })), []);
  useEffect(() => { load(); }, [load]);

  const byDate = useMemo(() => Object.fromEntries((days || []).map((d) => [d.date, d])), [days]);

  const getDay = (iso) => {
    if (iso <= today) return { tone: "closed" };
    const d = byDate[iso];
    if (!d) return { tone: "none", disabled: false };
    return { tone: d.full ? "full" : "open", label: `${d.booked}/${d.capacity}`, disabled: false };
  };

  const toggle = (iso) => {
    const next = new Set(selected);
    next.has(iso) ? next.delete(iso) : next.add(iso);
    setSelected(next);
  };

  const run = async (fn, okText) => {
    try {
      await fn();
      setInfo({ ok: true, text: okText });
      setSelected(new Set());
      load();
    } catch (err) {
      setInfo({ ok: false, text: err.message });
    }
  };

  const open = () => run(
    () => api.put("/admin/interviews/days", { dates: [...selected], capacity: Number(capacity), note: note.trim() || null }),
    `${selected.size} jour(s) ouvert(s) aux entretiens (${capacity} max par jour).`,
  );
  const close = () => run(
    async () => { for (const d of [...selected].filter((x) => byDate[x])) await api.del(`/admin/interviews/days/${d}`); },
    "Jour(s) fermé(s).",
  );

  const openSelected = [...selected].some((d) => byDate[d]);

  return (
    <>
      <div className="page-head">
        <div>
          <h1>Calendrier d’entretiens</h1>
          <p>Cochez vos jours disponibles. Les candidats acceptés reçoivent ce calendrier : les jours complets ne leur sont plus proposés.</p>
        </div>
      </div>
      {info && <Alert ok={info.ok}>{info.text}</Alert>}

      <div className="layout-2">
        <section className="panel" style={{ marginBottom: 0 }}>
          <div className="cal-legend">
            <span><i className="dot open" />Ouvert</span>
            <span><i className="dot full" />Complet</span>
            <span><i className="dot sel" />Sélectionné</span>
            <span className="muted small">Le nombre affiché = réservations / capacité</span>
          </div>
          <Calendar getDay={getDay} selected={selected} onPick={toggle} />
          <div className="cal-form">
            <label>Entretiens max par jour
              <input type="number" min="1" max="50" value={capacity} onChange={(e) => setCapacity(e.target.value)} />
            </label>
            <label>Précision (optionnel)
              <input value={note} maxLength={200} placeholder="ex. 10h–16h, en visio" onChange={(e) => setNote(e.target.value)} />
            </label>
            <div className="cal-actions">
              <button className="btn btn-primary" disabled={selected.size === 0 || !(capacity >= 1)} onClick={open}>
                <Icon name="check" size={15} /> Ouvrir / mettre à jour ({selected.size})
              </button>
              <button className="btn" disabled={!openSelected} onClick={close}>Fermer les jours ouverts</button>
            </div>
          </div>
        </section>

        <aside className="panel" style={{ marginBottom: 0 }}>
          <div className="panel-head"><h2><span className="title-icon"><Icon name="calendar" size={16} /></span>Entretiens planifiés</h2></div>
          {days === null && <Loading />}
          {days?.length === 0 && <p className="muted">Aucun jour ouvert. Cochez des dates dans le calendrier, puis « Ouvrir ».</p>}
          <div className="day-list">
            {days?.map((d) => (
              <div key={d.date} className={`day-item ${d.full ? "is-full" : ""}`}>
                <div className="row-between">
                  <strong>{fmtDay(d.date, { weekday: "long", day: "numeric", month: "long" })}</strong>
                  <span className={`badge ${d.full ? "badge-error" : "badge-done"}`}>{d.full ? "Complet" : `${d.booked}/${d.capacity}`}</span>
                </div>
                {d.note && <div className="muted small">{d.note}</div>}
                {d.candidates.length === 0 ? <div className="muted small">Aucun candidat inscrit</div> : (
                  <ul>{d.candidates.map((c) => <li key={c.application_id}><Link to={`/admin/applications/${c.application_id}`}>{c.name}</Link> <span className="muted small">· {c.offer_title}</span></li>)}</ul>
                )}
              </div>
            ))}
          </div>
        </aside>
      </div>
    </>
  );
}
