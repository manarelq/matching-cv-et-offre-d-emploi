import { useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../auth.jsx";
import Brand from "./Brand.jsx";
import { api } from "../api.js";
import Icon from "./Icon.jsx";
import { Avatar } from "./Monogram.jsx";

const NAV = {
  admin: [
    { to: "/admin/applications", icon: "inbox", label: "Candidatures" },
    { to: "/admin/offers", icon: "briefcase", label: "Gestion des offres" },
    { to: "/admin/interviews", icon: "calendar", label: "Entretiens" },
  ],
  candidate: [
    { to: "/candidate", icon: "layout", label: "Mon espace", end: true },
    { to: "/candidate/notifications", icon: "bell", label: "Notifications", badge: true },
    { to: "/", icon: "search", label: "Parcourir les offres", end: true },
  ],
};

// Coquille « application » : barre latérale sombre (espaces candidat et administrateur).
function AppShell({ area }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const [open, setOpen] = useState(false);
  useEffect(() => setOpen(false), [pathname]);

  // Nombre de notifications non lues (espace candidat) : rafraîchi à chaque page et toutes les 20 s.
  const [unread, setUnread] = useState(0);
  useEffect(() => {
    if (area !== "candidate") return undefined;
    const load = () => api.get("/notifications/unread-count").then((d) => setUnread(d.unread)).catch(() => {});
    load();
    const t = setInterval(load, 20000);
    return () => clearInterval(t);
  }, [area, pathname]);

  const leave = () => { logout(); navigate("/"); };

  return (
    <div className={`shell ${open ? "nav-open" : ""}`}>
      <div className="scrim" onClick={() => setOpen(false)} />
      <aside className="sidebar" aria-label="Navigation principale">
        <Brand dark to={area === "admin" ? "/admin/applications" : "/candidate"} />
        <div className="sidebar-section">{area === "admin" ? "Espace recruteur" : "Espace candidat"}</div>
        <nav>
          {NAV[area].map((n) => (
            <NavLink key={n.to} to={n.to} end={n.end} className="nav-item">
              <Icon name={n.icon} /> {n.label}{n.badge && unread > 0 && <span className="nav-badge" aria-label={`${unread} non lue(s)`}>{unread}</span>}
            </NavLink>
          ))}
          {area === "admin" && (
            <NavLink to="/" end className="nav-item"><Icon name="globe" /> Voir le site public</NavLink>
          )}
        </nav>
        <div className="sidebar-foot">
          <div className="user-chip">
            <Avatar first={user.first_name} last={user.last_name} />
            <div>
              <strong>{user.first_name} {user.last_name}</strong>
              <span>{area === "admin" ? "Recruteur" : "Candidat"}</span>
            </div>
          </div>
          <button className="btn btn-ghost" onClick={leave}><Icon name="logout" /> Déconnexion</button>
        </div>
      </aside>
      <div className="shell-main">
        <div className="mobilebar">
          <Brand dark to="/" />
          <button className="btn btn-ghost" style={{ color: "#fff" }} onClick={() => setOpen(true)} aria-label="Ouvrir le menu"><Icon name="menu" size={22} /></button>
        </div>
        <main className="shell-content"><Outlet /></main>
      </div>
    </div>
  );
}

function PublicShell() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const [open, setOpen] = useState(false);
  useEffect(() => setOpen(false), [pathname]);

  return (
    <>
      <header className="public-header">
        <div className="container public-header-inner">
          <Brand />
          <button className="btn btn-ghost nav-toggle" onClick={() => setOpen(!open)} aria-label="Menu" aria-expanded={open}>
            <Icon name={open ? "close" : "menu"} size={22} />
          </button>
          <nav className={`public-nav ${open ? "open" : ""}`}>
            <NavLink to="/" end>Offres</NavLink>
            {user?.role === "candidate" && <NavLink to="/candidate">Mon espace</NavLink>}
            {user?.role === "admin" && (
              <>
                <NavLink to="/admin/offers">Gestion des offres</NavLink>
                <NavLink to="/admin/applications">Candidatures</NavLink>
                <NavLink to="/admin/interviews">Entretiens</NavLink>
              </>
            )}
            {user ? (
              <>
                <span className="muted small" style={{ padding: "0 0.6rem" }}>{user.first_name} {user.last_name}</span>
                <button className="btn btn-sm" onClick={() => { logout(); navigate("/"); }}>Déconnexion</button>
              </>
            ) : (
              <>
                <NavLink to="/login">Connexion</NavLink>
                <Link to="/register" className="btn btn-primary btn-sm">Créer un compte</Link>
              </>
            )}
          </nav>
        </div>
      </header>
      <main className="container public-main"><Outlet /></main>
      <footer className="footer">
        <div className="container footer-inner">
          <Brand />
          <span>Le score est une aide à la décision : la décision finale reste humaine.</span>
        </div>
      </footer>
    </>
  );
}

export default function Layout() {
  const { user } = useAuth();
  const { pathname } = useLocation();
  if (pathname === "/login" || pathname === "/register") return <Outlet />;
  if (user?.role === "admin" && pathname.startsWith("/admin")) return <AppShell area="admin" />;
  if (user?.role === "candidate" && pathname.startsWith("/candidate")) return <AppShell area="candidate" />;
  return <PublicShell />;
}
