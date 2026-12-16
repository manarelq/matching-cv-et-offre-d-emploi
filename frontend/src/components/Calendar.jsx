import { useState } from "react";
import Icon from "./Icon.jsx";
import { toIso, todayIso } from "../utils.js";

const WEEK = ["Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim"];

/**
 * Calendrier mensuel (semaine commençant le lundi).
 * getDay(iso) -> { tone: "open" | "full" | "mine" | "closed", label?: string, disabled?: boolean }
 *   - open   : jour disponible (cochable)
 *   - full   : jour complet (grisé, non cochable)
 *   - mine   : jour déjà réservé par le candidat
 *   - closed : jour non proposé (grisé, non cochable)
 * selected : Set d'ISO sélectionnés. onPick(iso) n'est appelé que sur un jour non désactivé.
 */
export default function Calendar({ getDay, selected = new Set(), onPick, initialMonth }) {
  const start = initialMonth ? new Date(initialMonth + "T00:00:00") : new Date();
  const [cursor, setCursor] = useState(new Date(start.getFullYear(), start.getMonth(), 1));
  const y = cursor.getFullYear();
  const m = cursor.getMonth();
  const lead = (new Date(y, m, 1).getDay() + 6) % 7;
  const count = new Date(y, m + 1, 0).getDate();
  const today = todayIso();
  const cells = [...Array(lead).fill(null), ...Array.from({ length: count }, (_, i) => i + 1)];
  const move = (delta) => setCursor(new Date(y, m + delta, 1));
  const title = cursor.toLocaleDateString("fr-FR", { month: "long", year: "numeric" });

  return (
    <div className="cal">
      <div className="cal-head">
        <button type="button" className="btn btn-sm btn-ghost" onClick={() => move(-1)} aria-label="Mois précédent"><Icon name="arrowLeft" size={16} /></button>
        <strong className="cal-title">{title}</strong>
        <button type="button" className="btn btn-sm btn-ghost" onClick={() => move(1)} aria-label="Mois suivant"><Icon name="arrowRight" size={16} /></button>
      </div>
      <div className="cal-grid" role="grid">
        {WEEK.map((w) => <div key={w} className="cal-dow" role="columnheader">{w}</div>)}
        {cells.map((d, i) => {
          if (d === null) return <div key={`e${i}`} className="cal-cell empty" />;
          const iso = toIso(y, m, d);
          const info = getDay(iso) || { tone: "closed" };
          const tone = info.tone || "closed";
          const disabled = info.disabled ?? !(tone === "open" || tone === "mine");
          const isSel = selected.has(iso);
          return (
            <button
              key={iso} type="button" role="gridcell"
              className={`cal-cell tone-${tone} ${isSel ? "selected" : ""} ${iso === today ? "today" : ""}`}
              disabled={disabled} aria-pressed={isSel}
              aria-label={`${d} ${title}${info.label ? ` – ${info.label}` : ""}`}
              onClick={() => onPick?.(iso)}
            >
              <span className="cal-num">{d}</span>
              {info.label && <span className="cal-tag">{info.label}</span>}
            </button>
          );
        })}
      </div>
    </div>
  );
}
