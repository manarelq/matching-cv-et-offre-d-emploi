import { useEffect, useMemo, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api.js";
import Chips from "../components/Chips.jsx";
import Icon from "../components/Icon.jsx";
import Monogram from "../components/Monogram.jsx";
import { Alert, Empty } from "../components/Feedback.jsx";

const PAGE_SIZE = 24; // nombre d'offres affichées avant « Afficher plus »

function JobSkeletons() {
  return (
    <div className="grid" aria-busy="true">
      {Array.from({ length: 6 }, (_, i) => <div key={i} className="skeleton" style={{ height: 210 }} />)}
    </div>
  );
}

export default function Home() {
  const [offers, setOffers] = useState(null);
  const [q, setQ] = useState("");
  const [location, setLocation] = useState("");
  const [error, setError] = useState("");
  const [visible, setVisible] = useState(PAGE_SIZE);
  const [suggestions, setSuggestions] = useState([]);
  const [open, setOpen] = useState(false);
  const [skill, setSkill] = useState(null); // filtre rapide côté client
  const boxRef = useRef(null);
  const navigate = useNavigate();

  // Récupère les suggestions auprès du backend (clic dans la barre, puis à chaque frappe).
  const fetchSuggestions = (text = q, city = location) => {
    const params = new URLSearchParams({ limit: "6" });
    if (text.trim()) params.set("q", text.trim());
    if (city.trim()) params.set("location", city.trim());
    api.get(`/offers/suggestions?${params}`).then(setSuggestions).catch(() => setSuggestions([]));
  };

  // Anti-rebond : évite un appel à chaque touche tapée.
  useEffect(() => {
    if (!open) return undefined;
    const t = setTimeout(() => fetchSuggestions(), 250);
    return () => clearTimeout(t);
  }, [q, location, open]); // eslint-disable-line react-hooks/exhaustive-deps

  // Ferme la liste quand on clique en dehors de la barre.
  useEffect(() => {
    const onClick = (e) => { if (!boxRef.current?.contains(e.target)) setOpen(false); };
    document.addEventListener("mousedown", onClick);
    return () => document.removeEventListener("mousedown", onClick);
  }, []);

  const search = (e) => {
    e?.preventDefault();
    setOpen(false);
    const params = new URLSearchParams();
    if (q.trim()) params.set("q", q.trim());
    if (location.trim()) params.set("location", location.trim());
    api
      .get(`/offers?${params}`)
      .then((data) => { setOffers(data); setVisible(PAGE_SIZE); setSkill(null); setError(""); })
      .catch((err) => setError(err.message));
  };

  useEffect(search, []); // eslint-disable-line react-hooks/exhaustive-deps

  // Compétences les plus demandées dans les offres affichées.
  const topSkills = useMemo(() => {
    const count = {};
    (offers || []).forEach((o) => o.required_skills.forEach((s) => { count[s] = (count[s] || 0) + 1; }));
    return Object.entries(count).sort((a, b) => b[1] - a[1]).slice(0, 10).map(([s]) => s);
  }, [offers]);

  const list = useMemo(
    () => (skill ? (offers || []).filter((o) => o.required_skills.includes(skill)) : offers || []),
    [offers, skill]
  );
  const cities = useMemo(() => new Set((offers || []).map((o) => o.location).filter(Boolean)).size, [offers]);

  return (
    <>
      <section className="hero">
        <h1>Trouvez le poste qui vous correspond <em>vraiment</em>.</h1>
        <p className="hero-sub">Déposez votre candidature en ligne : votre dossier est analysé avec l’aide de l’IA, puis étudié par un recruteur.</p>
        <form className="searchbar" onSubmit={search} ref={boxRef} role="search">
          <div className="field-inline suggest-wrap">
            <Icon name="search" />
            <input
              placeholder="Métier, compétence…"
              value={q}
              onChange={(e) => { setQ(e.target.value); setOpen(true); }}
              onFocus={() => setOpen(true)}
              onKeyDown={(e) => e.key === "Escape" && setOpen(false)}
              aria-label="Recherche"
              autoComplete="off"
            />
            {open && suggestions.length > 0 && (
              <ul className="suggest-list" role="listbox">
                {suggestions.map((o) => (
                  <li key={o.id} role="option" onMouseDown={() => navigate(`/offers/${o.id}`)}>
                    <strong>{o.title}</strong>
                    <span>{o.location || "Lieu non précisé"}</span>
                  </li>
                ))}
              </ul>
            )}
          </div>
          <div className="field-inline">
            <Icon name="pin" />
            <input placeholder="Ville" value={location} onChange={(e) => setLocation(e.target.value)} aria-label="Ville" />
          </div>
          <button className="btn btn-primary btn-lg">Rechercher</button>
        </form>
        {offers && (
          <div className="hero-metrics">
            <div><strong className="num">{offers.length}</strong><span>offre{offers.length > 1 ? "s" : ""} ouverte{offers.length > 1 ? "s" : ""}</span></div>
            {cities > 0 && <div><strong className="num">{cities}</strong><span>ville{cities > 1 ? "s" : ""}</span></div>}
            <div><strong>3 documents</strong><span>suffisent pour postuler</span></div>
          </div>
        )}
      </section>

      <div className="section-head">
        <div>
          <h2 style={{ fontSize: "1.4rem" }}>Offres à pourvoir</h2>
          {offers && <p className="muted small" style={{ margin: "0.25rem 0 0" }}>{skill ? `${list.length} offre(s) avec ${skill}` : `${offers.length} offre(s) correspondent à votre recherche`}</p>}
        </div>
      </div>

      {topSkills.length > 0 && (
        <div className="skill-filter" role="group" aria-label="Filtrer par compétence">
          <button type="button" className="pill" aria-pressed={skill === null} onClick={() => { setSkill(null); setVisible(PAGE_SIZE); }}>Toutes</button>
          {topSkills.map((s) => (
            <button key={s} type="button" className="pill" aria-pressed={skill === s} onClick={() => { setSkill(skill === s ? null : s); setVisible(PAGE_SIZE); }}>{s}</button>
          ))}
        </div>
      )}

      {error && <Alert>{error}</Alert>}
      {offers === null && !error && <JobSkeletons />}
      {offers && list.length === 0 && (
        <Empty icon="search" title="Aucune offre ne correspond à votre recherche.">Essayez un autre mot-clé ou retirez le filtre de ville.</Empty>
      )}

      <div className="grid">
        {list.slice(0, visible).map((o) => (
          <article key={o.id} className="card job-card">
            <div className="job-card-top">
              <Monogram text={o.title} />
              <div style={{ minWidth: 0 }}>
                <h2><Link to={`/offers/${o.id}`}>{o.title}</Link></h2>
                <div className="job-meta">
                  <span><Icon name="pin" size={14} />{o.location || "Lieu non précisé"}</span>
                  <span><Icon name="clock" size={14} />{o.experience_years} an(s) d’expérience</span>
                </div>
              </div>
            </div>
            <p className="job-desc">{o.description}</p>
            <Chips items={o.required_skills} tone="accent" max={4} />
            <div className="job-foot">
              <span>Voir l’offre</span><Icon name="arrowRight" size={16} />
            </div>
          </article>
        ))}
      </div>

      {list.length > 0 && (
        <div className="load-more">
          <span>{Math.min(visible, list.length)} offre(s) affichée(s) sur {list.length}</span>
          {visible < list.length && (
            <button type="button" className="btn" onClick={() => setVisible((v) => v + PAGE_SIZE)}>Afficher plus</button>
          )}
        </div>
      )}
    </>
  );
}
