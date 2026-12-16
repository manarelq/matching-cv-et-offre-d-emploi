import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api } from "../../api.js";
import Chips from "../../components/Chips.jsx";
import Icon from "../../components/Icon.jsx";
import Monogram from "../../components/Monogram.jsx";
import { Alert, Loading, Spinner } from "../../components/Feedback.jsx";

const MAX_MB = 5;
const FIELDS = [
  { key: "cv", label: "CV", accept: ".pdf,.docx", hint: "PDF ou DOCX", icon: "file" },
  { key: "diploma", label: "Diplôme", accept: ".pdf,.docx,.png,.jpg,.jpeg", hint: "PDF, DOCX ou image", icon: "graduation" },
  { key: "cin", label: "CIN", accept: ".pdf,.docx,.png,.jpg,.jpeg", hint: "PDF, DOCX ou image", icon: "user" },
];

export default function Apply() {
  const { offerId } = useParams();
  const navigate = useNavigate();
  const [offer, setOffer] = useState(null);
  const [files, setFiles] = useState({});
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api.get(`/offers/${offerId}`).then(setOffer).catch((e) => setError(e.message));
  }, [offerId]);

  const pick = (key) => (e) => {
    const file = e.target.files[0];
    if (file && file.size > MAX_MB * 1024 * 1024) {
      setError(`Le fichier « ${file.name} » dépasse ${MAX_MB} Mo.`);
      e.target.value = "";
      return;
    }
    setError("");
    setFiles({ ...files, [key]: file });
  };

  const submit = async (e) => {
    e.preventDefault();
    const missing = FIELDS.filter((f) => !files[f.key]);
    if (missing.length) {
      setError(`Document(s) manquant(s) : ${missing.map((f) => f.label).join(", ")}.`);
      return;
    }
    const form = new FormData();
    form.append("offer_id", offerId);
    if (message.trim()) form.append("message", message.trim());
    FIELDS.forEach((f) => form.append(f.key, files[f.key]));
    setBusy(true);
    setError("");
    try {
      await api.upload("/applications", form);
      navigate("/candidate", { state: { flash: "Candidature enregistrée : l’analyse automatique de votre dossier a démarré." } });
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  if (!offer) return error ? <Alert>{error}</Alert> : <Loading />;

  const done = FIELDS.filter((f) => files[f.key]).length;

  return (
    <>
      <Link to={`/offers/${offer.id}`} className="back"><Icon name="arrowLeft" size={16} /> Retour à l’offre</Link>
      <div className="page-head">
        <div>
          <h1>Postuler : {offer.title}</h1>
          <p>Ajoutez vos trois documents. Cela prend moins de deux minutes.</p>
        </div>
      </div>

      <div className="apply-layout">
        <form className="panel" onSubmit={submit} style={{ marginBottom: 0 }}>
          {error && <Alert>{error}</Alert>}

          {FIELDS.map((f) => {
            const file = files[f.key];
            return (
              <label key={f.key} className={`dropzone ${file ? "filled" : ""}`}>
                <span className="dropzone-icon"><Icon name={file ? "check" : f.icon} size={20} /></span>
                <span style={{ minWidth: 0 }}>
                  <strong>{f.label}</strong>
                  <span className="muted">{file ? file.name : `${f.hint} · ${MAX_MB} Mo max · cliquez pour choisir`}</span>
                </span>
                <input type="file" accept={f.accept} onChange={pick(f.key)} required aria-label={f.label} />
              </label>
            );
          })}

          <label style={{ marginTop: "1.25rem" }}>Message au recruteur <span className="muted">(facultatif)</span>
            <textarea rows={4} value={message} onChange={(e) => setMessage(e.target.value)} placeholder="Présentez-vous en quelques mots…" />
          </label>

          <div className="privacy">
            <Icon name="lock" size={18} />
            <span>Vos documents ne sont accessibles qu’à vous et au recruteur. L’analyse automatique démarre dès l’envoi. Si vous modifiez ensuite votre dossier, le recruteur relancera l’analyse.</span>
          </div>
          <button className="btn btn-primary btn-lg" disabled={busy}>
            {busy ? <><Spinner /> Envoi…</> : <>Confirmer ma candidature <Icon name="arrowRight" size={16} /></>}
          </button>
        </form>

        <aside className="aside-sticky">
          <div className="card">
            <div style={{ display: "flex", gap: "0.8rem", alignItems: "center", marginBottom: "1rem" }}>
              <Monogram text={offer.title} />
              <div><strong>{offer.title}</strong><div className="muted small">{offer.location || "Lieu non précisé"}</div></div>
            </div>
            <span className="fact-label">Compétences attendues</span>
            <Chips items={offer.required_skills} tone="accent" />
          </div>
          <div className="card">
            <div className="panel-head" style={{ marginBottom: "0.6rem" }}>
              <strong>Votre dossier</strong>
              <span className="muted small num">{done} / {FIELDS.length}</span>
            </div>
            <div className="funnel-track"><div className="funnel-fill" style={{ width: `${(done / FIELDS.length) * 100}%` }} /></div>
          </div>
        </aside>
      </div>
    </>
  );
}
