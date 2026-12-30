// Szybki podgląd zawodnika obok listy wyszukiwarki („tablica skauta”, 28.12.2026):
// duże kółko z oceną, najważniejsze fakty, werdykt skauta i 5 najlepszych kryteriów w kółkach.
// Dane: wiersz z wyszukiwarki + oceny z /players/{id}/ratings (rozdział 3.4.2) – nic nie liczymy od nowa.
import { Link } from "react-router-dom";
import { ArrowRight, GitCompareArrows } from "lucide-react";
import ArenaToken from "./ArenaToken.jsx";
import { ratingColor } from "./PlayerAvatar.jsx";
import useApiData from "../hooks/useApiData.js";
import { getPlayerRatings } from "../services/ratingService.js";
import { formatMoney, formatNumber } from "../utils/formatters.js";
import { playerSummary, shortLabel } from "../utils/playerSummary.js";
import { ROLE_NAME } from "../utils/roles.js";

export default function PlayerPeek({ item }) {
  const ratings = useApiData(() => getPlayerRatings(item.player_id), [item.player_id]);
  const rating = (ratings.data || []).find((row) => row.player_season_id === item.player_season_id);
  const summary = playerSummary(rating?.explanation);
  const role = item.comparison_role_code || item.role_code;

  return (
    <aside className="arena-panel scout-peek" aria-label={`Szybki podgląd: ${item.full_name}`}>
      <div className="scout-peek-top">
        <ArenaToken player={item.rating != null ? item : null} slotRole={role} score={item.rating} size="large" showName={false}
                    label={item.rating != null ? `Ocena ${formatNumber(item.rating, 1)}` : "Brak oceny"} />
        <div>
          <small className="scout-peek-tag">{ROLE_NAME[role] || "zawodnik"} · szybki podgląd</small>
          <h2>{item.full_name}</h2>
          <div className="scout-peek-chips">
            <span>{item.age ?? "–"} lat</span><span>{item.club_name} · {item.competition_name}</span>
            <span>{item.season_label}</span><span>{formatNumber(item.minutes)} min</span><span>{formatMoney(item.market_value_eur)}</span>
          </div>
        </div>
      </div>

      {item.rating == null && <p className="muted small">Brak oceny – w tym klubie i sezonie mniej niż 900 minut albo brak statystyk w źródle.</p>}
      {item.rating != null && ratings.loading && <p className="muted small">Wczytywanie oceny…</p>}
      {summary.verdict && (
        <p className="scout-verdict"><b>Werdykt skauta:</b> {summary.verdict}</p>
      )}
      {summary.criteria.length > 0 && (
        <div className="scout-peek-rings" aria-label="Najlepsze kryteria – percentyl w roli">
          {summary.criteria.slice(0, 5).map((criterion) => (
            <span key={criterion.criterion} className="scout-ring-item" title={`${shortLabel(criterion)}: percentyl ${Math.round(criterion.percentile)}`}>
              <i className="scout-ring" style={{ "--value": criterion.percentile, "--color": ratingColor(criterion.percentile) }}>
                {Math.round(criterion.percentile)}</i>
              <small>{shortLabel(criterion).replace(/\s*\(.*\)/, "")}</small>
            </span>
          ))}
        </div>
      )}

      <div className="scout-peek-actions">
        <Link className="button button-primary" to={`/players/${item.player_id}`}>Pełny profil <ArrowRight size={15} /></Link>
        {item.rating != null && (
          <Link className="button" to={`/comparison?ids=${item.player_season_id}`}><GitCompareArrows size={15} /> Porównaj</Link>
        )}
      </div>
      <p className="hint">Liczby w kółkach = percentyl w roli i sezonie: jaki procent zawodników tej roli (5 lig, min. 900 minut) miał gorszy wynik.</p>
    </aside>
  );
}
