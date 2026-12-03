import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../auth.jsx";
import AuthLayout from "../components/AuthLayout.jsx";
import { Alert, Spinner } from "../components/Feedback.jsx";

export default function Register() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [form, setForm] = useState({ first_name: "", last_name: "", email: "", phone: "", password: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await register({ ...form, phone: form.phone || null });
      navigate(location.state?.from || "/candidate", { replace: true });
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <AuthLayout>
      <form onSubmit={submit}>
        <h1>Créer un compte candidat</h1>
        <p className="muted">Quelques informations suffisent pour déposer votre première candidature.</p>
        {error && <Alert>{error}</Alert>}
        <div className="row">
          <label>Prénom<input required autoComplete="given-name" value={form.first_name} onChange={set("first_name")} /></label>
          <label>Nom<input required autoComplete="family-name" value={form.last_name} onChange={set("last_name")} /></label>
        </div>
        <label>Email<input type="email" required autoComplete="email" value={form.email} onChange={set("email")} /></label>
        <label>Téléphone <span className="muted">(facultatif)</span><input autoComplete="tel" value={form.phone} onChange={set("phone")} /></label>
        <label>Mot de passe <span className="muted">(8 caractères minimum)</span>
          <input type="password" required minLength={8} autoComplete="new-password" value={form.password} onChange={set("password")} />
        </label>
        <button className="btn btn-primary btn-lg btn-block" disabled={busy}>{busy ? <><Spinner /> Création…</> : "Créer mon compte"}</button>
        <p className="auth-foot">Déjà inscrit ? <Link to="/login" state={location.state}>Se connecter</Link></p>
        <p className="auth-foot" style={{ marginTop: "0.5rem" }}><Link to="/">← Retour aux offres</Link></p>
      </form>
    </AuthLayout>
  );
}
