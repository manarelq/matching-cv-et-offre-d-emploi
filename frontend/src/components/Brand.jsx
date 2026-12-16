import { Link } from "react-router-dom";
import Icon from "./Icon.jsx";

export default function Brand({ to = "/", dark = false, onClick }) {
  return (
    <Link to={to} className={`brand ${dark ? "brand-on-dark" : ""}`} onClick={onClick}>
      <span className="brand-mark"><Icon name="sparkles" size={17} /></span>
      Agentic Recruitment
    </Link>
  );
}
