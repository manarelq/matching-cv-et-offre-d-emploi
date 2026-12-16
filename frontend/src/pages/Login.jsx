import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../auth.jsx";
import AuthLayout from "../components/AuthLayout.jsx";
import { Alert, Spinner } from "../components/Feedback.jsx";

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [form, setForm] = useState({ email: "", password: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const user = await login(form.email, form.password);
      navigate(location.state?.from || (user.role === "admin" ? "/admin/applications" : "/candidate"), { replace: true });
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <AuthLayout>
      <form onSubmit={submit}>
        <h1>Connexion</h1>
        <p className="muted">Retrouvez vos candidatures ou votre espace recruteur.</p>
        {error && <Alert>{error}</Alert>}
        <label>Email
          <input type="email" required autoComplete="email" placeholder="vous@exemple.com" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
        </label>
        <label>Mot de passe
          <input type="password" required autoComplete="current-password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
        </label>
        <button className="btn btn-primary btn-lg btn-block" disabled={busy}>{busy ? <><Spinner /> Connexion…</> : "Se connecter"}</button>
        <p className="auth-foot">Pas encore de compte ? <Link to="/register" state={location.state}>Créer un compte candidat</Link></p>
        <p className="auth-foot" style={{ marginTop: "0.5rem" }}><Link to="/">← Retour aux offres</Link></p>
      </form>
    </AuthLayout>
  );
}
