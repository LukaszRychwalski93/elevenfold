// Wyjaśnienie oceny (rozdział 3.4.2): każde kryterium roli – wartość na 90 minut, percentyl w roli i sezonie,
// waga i wkład w ocenę, a na końcu korekty (siła ligi, forma z poprzedniego sezonu). Dane z API – tu tylko wyświetlanie.
// Używane w profilu zawodnika i w Taktyce (statystyki klikniętego zawodnika).
import { ratingColor } from "./PlayerAvatar.jsx";
import { formatNumber } from "../utils/formatters.js";

export default function RatingBreakdown({ explanation, label = "Statystyki" }) {
  const criteria = explanation.filter((item) => !item.is_adjustment);
  const adjustments = explanation.filter((item) => item.is_adjustment);
  return (
    <div className="stats-table" role="table" aria-label={label}>
      <div className="stats-row stats-labels" role="row">
        <span>Statystyka (na 90 min)</span><span>Wartość</span><span>Percentyl w roli</span><span>Waga</span><span>Wkład</span>
      </div>
      {criteria.map((item) => (
        <div key={item.criterion} className="stats-row" role="row">
          <span>{item.label.replace(" / 90", "")}{item.higher_is_better ? "" : <small className="faint"> · mniej = lepiej</small>}</span>
          <b>{formatValue(item)}</b>
          <span className="stats-bar">
            <i style={{ width: `${item.percentile ?? 0}%`, background: ratingColor(item.percentile ?? 0) }} />
            <em>{item.percentile === null ? "brak" : formatNumber(item.percentile, 0)}</em>
          </span>
          <span className="muted">{formatNumber(item.weight * 100)}%</span>
          <b>{formatNumber(item.contribution, 1)}</b>
        </div>
      ))}
      {adjustments.map((item) => (
        <div key={item.criterion} className="stats-row stats-adjust" role="row">
          <span>{item.label} <small className="faint">({adjustmentDetail(item)})</small></span><span /><span /><span />
          <b style={{ color: item.contribution >= 0 ? "var(--teal)" : "var(--red)" }}>
            {item.contribution >= 0 ? "+" : ""}{formatNumber(item.contribution, 1)}</b>
        </div>
      ))}
    </div>
  );
}

function formatValue(item) {
  if (item.value === null) return "–";
  return item.label.includes("%") ? `${formatNumber(item.value * 100, 1)}%` : formatNumber(item.value, 2);
}

function adjustmentDetail(item) {
  if (item.criterion === "league_strength") return `${item.value >= 0 ? "+" : ""}${formatNumber(item.value, 2)} pkt za ligę`;
  return item.value === null ? "brak poprzedniego sezonu w tej roli" : `poprzedni sezon ${formatNumber(item.value, 1)}, waga 0,52`;
}
