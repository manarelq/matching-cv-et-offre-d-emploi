import Icon from "./Icon.jsx";

export function Alert({ ok = false, children }) {
  return (
    <p className={`alert ${ok ? "alert-ok" : "alert-error"}`} role={ok ? "status" : "alert"}>
      <Icon name={ok ? "checkCircle" : "alert"} size={18} />
      <span>{children}</span>
    </p>
  );
}

export function Loading({ text = "Chargement…" }) {
  return <div className="loading" role="status"><span className="spinner" />{text}</div>;
}

export function Empty({ icon = "inbox", title, children }) {
  return (
    <div className="empty">
      <span className="empty-art"><Icon name={icon} size={26} /></span>
      <strong>{title}</strong>
      {children && <div>{children}</div>}
    </div>
  );
}

export function Spinner() { return <span className="spinner" aria-hidden="true" />; }
