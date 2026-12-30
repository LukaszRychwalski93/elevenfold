// Wybrane statystyki zawodnika w jednym klubie i sezonie: wartość i wartość na 90 minut.
// Pełny zestaw (144 liczniki) jest w API; tu pokazujemy najważniejsze grupy.
import { formatNumber, perNinety } from "../utils/formatters.js";

const GROUPS = [
  { title: "Atak", table: "standard", stats: [["goals", "Gole"], ["assists", "Asysty"], ["xg", "xG"], ["xag", "xAG"]] },
  { title: "Strzały", table: "shooting", stats: [["shots", "Strzały"], ["shots_on_target", "Celne strzały"]] },
  { title: "Podania", table: "passing", stats: [["passes_completed", "Celne podania"], ["key_passes", "Kluczowe podania"],
    ["passes_into_final_third", "Podania w ostatnią tercję"], ["passes_into_penalty_area", "Podania w pole karne"]] },
  { title: "Progresja", table: "standard", stats: [["progressive_passes", "Podania progresywne"],
    ["progressive_carries", "Prowadzenia progresywne"], ["progressive_passes_received", "Odbiory podań progresywnych"]] },
  { title: "Obrona", table: "defense", stats: [["tackles_won", "Wygrane odbiory"], ["interceptions", "Przechwyty"],
    ["blocks", "Bloki"], ["clearances", "Wybicia"]] },
  { title: "Gra z piłką", table: "possession", stats: [["touches", "Kontakty z piłką"],
    ["take_ons_successful", "Udane dryblingi"], ["dispossessed", "Straty piłki"]] },
  { title: "Bramkarz", table: "goalkeeping", stats: [["saves", "Obronione strzały"], ["goals_against", "Stracone gole"],
    ["clean_sheets", "Czyste konta"]], perMatch: true },
];

const DECIMAL_STATS = new Set(["xg", "xag"]);

export default function SeasonStatistics({ season }) {
  const groups = GROUPS.filter((group) => season.statistics[group.table]);
  return (
    <div className="stat-groups">
      {groups.map((group) => (
        <div key={group.title} className="stat-group">
          <h3>{group.title}</h3>
          {group.stats.map(([key, label]) => {
            const value = season.statistics[group.table][key];
            const per90 = group.perMatch ? null : perNinety(value, season.minutes);
            return (
              <div key={key} className="row">
                <span className="muted">{label}</span>
                <span>
                  {formatNumber(value, DECIMAL_STATS.has(key) ? 1 : 0)}
                  {per90 !== null && <small>{formatNumber(per90, 2)} / 90</small>}
                </span>
              </div>
            );
          })}
        </div>
      ))}
    </div>
  );
}
