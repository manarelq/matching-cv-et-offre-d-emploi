import Brand from "./Brand.jsx";
import Icon from "./Icon.jsx";

const POINTS = [
  { icon: "upload", title: "Un dépôt en trois documents", text: "CV, diplôme et CIN : votre dossier est complet en quelques minutes." },
  { icon: "target", title: "Un score de correspondance clair", text: "Voyez quelles compétences ressortent et lesquelles manquent." },
  { icon: "shield", title: "Un recruteur décide toujours", text: "L’IA éclaire le dossier, la décision finale reste humaine." },
];

// Écran scindé : panneau de marque (desktop) + formulaire.
export default function AuthLayout({ children }) {
  return (
    <div className="auth">
      <section className="auth-side">
        <Brand dark />
        <div>
          <h2>Le bon poste commence par un bon dossier.</h2>
          <ul className="auth-points">
            {POINTS.map((p) => (
              <li key={p.title}>
                <span className="fact-icon"><Icon name={p.icon} /></span>
                <div><strong>{p.title}</strong>{p.text}</div>
              </li>
            ))}
          </ul>
        </div>
        <span className="small" style={{ color: "rgba(233,237,251,.55)" }}>Agentic Recruitment · analyse assistée par IA</span>
      </section>
      <section className="auth-main">
        <div className="auth-card">
          <div className="auth-mobile-brand"><Brand /></div>
          {children}
        </div>
      </section>
    </div>
  );
}
