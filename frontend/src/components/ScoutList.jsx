// Lista wyników wyszukiwarki jako ranking (wariant B, decyzja autora 28.12.2026):
// inicjały, nazwisko z rolą i klubem, pasek oceny w kolorze poziomu (złoto / srebro / brąz) i cena.
// Kliknięcie wiersza wybiera zawodnika do szybkiego podglądu obok; Enter na wierszu otwiera pełny profil.
// Ocena przychodzi z API (model oceny, rozdział 3.4.2) – tu tylko ją wyświetlamy.
import { useNavigate } from "react-router-dom";
import { ratingColor } from "./PlayerAvatar.jsx";
import { formatMoney, formatNumber } from "../utils/formatters.js";
import { roleShort } from "../utils/roles.js";

const initials = (fullName) => fullName.split(" ").filter(Boolean).slice(0, 2).map((part) => part[0]).join("").toUpperCase();

export default function ScoutList({ items, selectedId, onSelect, firstRank = 1 }) {
  const navigate = useNavigate();
  return (
    <ol className="scout-rank" aria-label="Wyniki wyszukiwania">
      {items.map((item, index) => {
        const color = item.rating == null ? "var(--ink-faint)" : ratingColor(item.rating);
        const selected = item.player_season_id === selectedId;
        return (
          <li key={item.player_season_id}>
            <button type="button" className={`scout-rank-row ${selected ? "is-selected" : ""}`} aria-pressed={selected}
                    onClick={() => onSelect(item)} onDoubleClick={() => navigate(`/players/${item.player_id}`)}>
              <span className="scout-rank-number">{firstRank + index}</span>
              <span className="scout-rank-initials" style={{ "--tier": color }}>{initials(item.full_name)}</span>
              <span className="scout-rank-name">
                <b>{item.full_name}</b>
                <small>
                  {roleShort(item.comparison_role_code || item.role_code) || "–"} · {item.age ?? "–"} lat · {item.club_name} · {item.season_label}
                  {item.clubs_in_season > 1 && <em title="W tym sezonie w więcej niż jednym klubie">{item.is_main_club_in_season ? " · główny klub" : " · 2. klub"}</em>}
                </small>
              </span>
              <span className="scout-rank-score" title={item.rating == null ? "Brak oceny: poniżej 900 minut albo brak statystyk" : "Ocena z modelu (0–100)"}>
                <span className="scout-rank-bar"><b style={{ width: `${item.rating ?? 0}%`, background: color }} /></span>
                <strong style={{ color }}>{item.rating == null ? "–" : formatNumber(item.rating, 1)}</strong>
              </span>
              <span className="scout-rank-price">
                <b>{formatMoney(item.market_value_eur)}</b>
                <small>{formatNumber(item.minutes)} min</small>
              </span>
            </button>
          </li>
        );
      })}
    </ol>
  );
}
