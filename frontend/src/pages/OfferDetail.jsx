import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../api.js";
import { useAuth } from "../auth.jsx";
import Chips from "../components/Chips.jsx";
import Icon from "../components/Icon.jsx";
import Monogram from "../components/Monogram.jsx";
import { Alert, Loading } from "../components/Feedback.jsx";

export default function OfferDetail() {
  const { id } = useParams();
  const { user } = useAuth();
  const [offer, setOffer] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api.get(`/offers/${id}`).then(setOffer).catch((e) => setError(e.message));
  }, [id]);

  if (error) return <Alert>{error}</Alert>;
  if (!offer) return <Loading />;

  const state = { from: `/candidate/apply/${offer.id}` };

  return (
    <>
      <Link to="/" className="back"><Icon name="arrowLeft" size={16} /> Toutes les offres</Link>

      <div className="detail-hero">
        <Monogram text={offer.title} />
        <div>
          <h1>{offer.title}</h1>
          <div className="job-meta" style={{ fontSize: "0.95rem" }}>
            <span><Icon name="pin" size={15} />{offer.location || "Lieu non précisé"}</span>
            <span><Icon name="clock" size={15} />{offer.experience_years} an(s) minimum</span>
          </div>
        </div>
      </div>

      <div className="detail-layout">
        <article className="panel" style={{ marginBottom: 0 }}>
          <h2>Description du poste</h2>
          <p className="prewrap" style={{ marginTop: "0.8rem" }}>{offer.description}</p>

          <div className="requirement-block">
            <h3>Compétences obligatoires</h3>
            <Chips items={offer.required_skills} tone="accent" />
          </div>
          <div className="requirement-block">
            <h3>Compétences souhaitées</h3>
            <Chips items={offer.desired_skills} />
          </div>
          {offer.other_requirements && (
            <div className="requirement-block">
              <h3>Autres exigences</h3>
              <p className="prewrap" style={{ margin: 0 }}>{offer.other_requirements}</p>
            </div>
          )}
        </article>

        <aside className="aside-sticky">
          <div className="card">
            <h2 style={{ marginBottom: "1rem" }}>Ce poste en bref</h2>
            <div className="fact-list">
              <div><span className="fact-icon"><Icon name="graduation" /></span><span><small className="fact-label">Diplôme demandé</small><b className="fact-value">{offer.degree_required || "Non précisé"}</b></span></div>
              <div><span className="fact-icon"><Icon name="briefcase" /></span><span><small className="fact-label">Expérience</small><b className="fact-value">{offer.experience_years} an(s) minimum</b></span></div>
              <div><span className="fact-icon"><Icon name="language" /></span><span><small className="fact-label">Langues</small><Chips items={offer.languages} /></span></div>
            </div>
            <div style={{ marginTop: "1.25rem" }}>
              {user?.role === "admin" ? null : user ? (
                <Link className="btn btn-primary btn-lg btn-block" to={`/candidate/apply/${offer.id}`}>Postuler <Icon name="arrowRight" size={16} /></Link>
              ) : (
                <>
                  <Link className="btn btn-primary btn-lg btn-block" to="/login" state={state}>Se connecter pour postuler</Link>
                  <p className="muted small" style={{ textAlign: "center", margin: "0.8rem 0 0" }}>
                    ou <Link to="/register" state={state}>créer un compte</Link> en 1 minute
                  </p>
                </>
              )}
            </div>
          </div>
        </aside>
      </div>
    </>
  );
}
