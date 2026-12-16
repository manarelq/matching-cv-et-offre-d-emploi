import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api } from "../../api.js";
import Icon from "../../components/Icon.jsx";
import { Alert, Spinner } from "../../components/Feedback.jsx";
import { splitList } from "../../utils.js";

const EMPTY = {
  title: "", description: "", degree_required: "", experience_years: 0,
  required_skills: "", desired_skills: "", languages: "", other_requirements: "", location: "",
};

export default function OfferForm() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [form, setForm] = useState(EMPTY);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  useEffect(() => {
    if (!id) return;
    api.get(`/admin/offers/${id}`).then((o) =>
      setForm({
        ...EMPTY, ...o,
        degree_required: o.degree_required || "", other_requirements: o.other_requirements || "",
        location: o.location || "",
        required_skills: o.required_skills.join(", "), desired_skills: o.desired_skills.join(", "),
        languages: o.languages.join(", "),
      })
    ).catch((e) => setError(e.message));
  }, [id]);

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    const payload = {
      title: form.title, description: form.description,
      degree_required: form.degree_required || null,
      experience_years: Number(form.experience_years) || 0,
      required_skills: splitList(form.required_skills),
      desired_skills: splitList(form.desired_skills),
      languages: splitList(form.languages),
      other_requirements: form.other_requirements || null,
      location: form.location || null,
    };
    try {
      if (id) await api.put(`/admin/offers/${id}`, payload);
      else await api.post("/admin/offers", payload);
      navigate("/admin/offers");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <form className="form-narrow" onSubmit={submit}>
      <Link to="/admin/offers" className="back"><Icon name="arrowLeft" size={16} /> Retour aux offres</Link>
      <div className="page-head">
        <div>
          <h1>{id ? "Modifier l’offre" : "Nouvelle offre"}</h1>
          <p>Une nouvelle offre est enregistrée en brouillon ; publiez-la depuis la liste pour la rendre visible.</p>
        </div>
      </div>
      {error && <Alert>{error}</Alert>}

      <section className="panel">
        <h2><span className="title-icon"><Icon name="briefcase" size={16} /></span>Le poste</h2>
        <label>Titre<input required minLength={3} value={form.title} onChange={set("title")} /></label>
        <label>Description<textarea rows={5} value={form.description} onChange={set("description")} /></label>
        <div className="row">
          <label>Lieu<input value={form.location} onChange={set("location")} /></label>
          <label>Expérience minimale (années)<input type="number" min="0" step="0.5" value={form.experience_years} onChange={set("experience_years")} /></label>
        </div>
      </section>

      <section className="panel">
        <h2><span className="title-icon"><Icon name="target" size={16} /></span>Profil recherché</h2>
        <p className="muted small">Ces critères alimentent l’analyse de correspondance de l’IA.</p>
        <label>Diplôme demandé<input value={form.degree_required} onChange={set("degree_required")} placeholder="Licence ou Master en informatique" /></label>
        <label>Compétences obligatoires <span className="muted">(séparées par des virgules)</span>
          <input value={form.required_skills} onChange={set("required_skills")} placeholder="Python, SQL, Power BI" />
        </label>
        <label>Compétences souhaitées<input value={form.desired_skills} onChange={set("desired_skills")} placeholder="Docker, Git" /></label>
        <label>Langues<input value={form.languages} onChange={set("languages")} placeholder="Français, Anglais" /></label>
        <label>Autres exigences<textarea rows={3} value={form.other_requirements} onChange={set("other_requirements")} /></label>
      </section>

      <div className="form-actions">
        <button className="btn btn-primary btn-lg" disabled={busy}>{busy ? <><Spinner /> Enregistrement…</> : "Enregistrer"}</button>
        <Link to="/admin/offers" className="btn btn-lg">Annuler</Link>
      </div>
    </form>
  );
}
