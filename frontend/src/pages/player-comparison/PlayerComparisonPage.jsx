// Porównywarka – do 4 zawodników (zawodnik w klubie w sezonie): ocena i percentyle kryteriów obok siebie.
// Wybrani zawodnicy są w adresie strony (?ids=1,2,3), więc porównanie można zapisać jako link.
import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import PageHeader from "../../components/PageHeader.jsx";
import RatingPill from "../../components/RatingPill.jsx";
import StatusState from "../../components/StatusState.jsx";
import useApiData from "../../hooks/useApiData.js";
import { searchPlayers } from "../../services/playerService.js";
import { comparePlayerSeasons } from "../../services/ratingService.js";
import { formatMoney, formatNumber } from "../../utils/formatters.js";

const COLORS = ["var(--coral)", "var(--teal)", "var(--sky)", "var(--violet)"];
const MAX_PLAYERS = 4;

export default function PlayerComparisonPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const ids = (searchParams.get("ids") || "").split(",").filter(Boolean);
  const setIds = (next) => setSearchParams(next.length ? { ids: next.join(",") } : {});
  const compared = useApiData(() => (ids.length ? comparePlayerSeasons(ids) : Promise.resolve([])), [ids.join(",")]);

  // wyszukiwanie zawodników do dodania (tylko z min. 900 minutami – tylko oni mają ocenę)
  const [searchText, setSearchText] = useState("");
  const [query, setQuery] = useState("");
  useEffect(() => {
    const timer = setTimeout(() => setQuery(searchText.trim()), 350);
    return () => clearTimeout(timer);
  }, [searchText]);
  const found = useApiData(() => (query.length >= 2
    ? searchPlayers({ search: query, minimum_minutes: 900, sort_by: "season_id", limit: 12 }) : Promise.resolve(null)), [query]);

  const players = compared.data || [];
  const sameGroup = players.length > 1 && new Set(players.map((player) => player.criteria_group)).size === 1;

  return (
    <>
      <PageHeader tag="Porównywarka" title="Porównanie zawodników"
                  description="Dodaj do 4 zawodników (sezon w konkretnym klubie). Ocena i percentyle liczone są w obrębie roli i sezonu – najlepiej porównywać zawodników tej samej roli." />
      <section className="glass pad">
        <div className="field" style={{ maxWidth: 420 }}>
          <label htmlFor="compare-search">Dodaj zawodnika</label>
          <input id="compare-search" className="input" placeholder="np. Rice, Bellingham" value={searchText}
                 onChange={(event) => setSearchText(event.target.value)} />
        </div>
        {found.data?.items?.length > 0 && (
          <div className="chip-row">
            {found.data.items.map((item) => {
              const isAdded = ids.includes(String(item.player_season_id));
              return (
                <button key={item.player_season_id} type="button" className="chip" aria-pressed={isAdded}
                        disabled={!isAdded && ids.length >= MAX_PLAYERS}
                        onClick={() => setIds(isAdded ? ids.filter((id) => id !== String(item.player_season_id)) : [...ids, String(item.player_season_id)])}>
                  {isAdded ? "✓ " : "+ "}{item.full_name} · {item.club_name} {item.season_label}
                </button>
              );
            })}
          </div>
        )}
        {found.data?.items?.length === 0 && <p className="muted small">Brak zawodników z min. 900 minutami o tej nazwie.</p>}
      </section>

      {ids.length === 0 && <section className="glass pad"><StatusState title="Wybierz zawodników">Wpisz nazwisko i kliknij sezon, który chcesz porównać.</StatusState></section>}
      {compared.loading && ids.length > 0 && <StatusState kind="loading" />}
      {compared.error && <StatusState kind="error" title="Nie udało się porównać">{compared.error.message}</StatusState>}
      {players.length > 0 && (
        <section className="glass pad">
          <div className="scroll-x">
            <table className="table compare-table">
              <thead>
                <tr><th />{players.map((player, index) => (
                  <th key={player.player_season_id}>
                    <span className="swatch" style={{ background: COLORS[index] }} />
                    <Link className="player-link" to={`/players/${player.player_id}`}>{player.full_name}</Link>
                    <div className="faint small">{player.club_name} · {player.season_label}</div>
                    <button type="button" className="link-button faint small"
                            onClick={() => setIds(ids.filter((id) => id !== String(player.player_season_id)))}>usuń</button>
                  </th>))}</tr>
              </thead>
              <tbody>
                <tr><td><b>Ocena</b></td>{players.map((player) => <td key={player.player_season_id}><RatingPill rating={player.rating} /></td>)}</tr>
                <Fact label="Rola" players={players} value={(player) => player.role_code} />
                <Fact label="Wiek" players={players} value={(player) => player.age ?? "–"} />
                <Fact label="Minuty" players={players} value={(player) => formatNumber(player.minutes)} />
                <Fact label="Wartość w sezonie" players={players} value={(player) => formatMoney(player.market_value_eur)} />
                {sameGroup && players[0].explanation.filter((criterion) => !criterion.is_adjustment).map((criterion, criterionIndex) => {
                  const values = players.map((player) => player.explanation[criterionIndex]?.percentile ?? null);
                  const best = Math.max(...values.filter((value) => value !== null));
                  return (
                    <tr key={criterion.criterion}>
                      <td>{criterion.label} <span className="faint small">· waga {formatNumber(criterion.weight * 100)}%</span></td>
                      {players.map((player, index) => (
                        <td key={player.player_season_id} className={values[index] === best ? "compare-best" : undefined}>
                          {values[index] === null ? "–" : `${formatNumber(values[index])} pctl`}
                          <div className="mini-bar" style={{ width: 90, display: "block", marginTop: 4 }}>
                            <i style={{ width: `${values[index] ?? 0}%`, background: COLORS[index] }} /></div>
                        </td>
                      ))}
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          {!sameGroup && players.length > 1 && (
            <p className="callout">Zawodnicy mają różne role, więc oceniani są innymi kryteriami – porównujemy tylko ocenę ogólną.
              Szczegóły kryteriów: profil zawodnika.</p>
          )}
        </section>
      )}
    </>
  );
}

function Fact({ label, players, value }) {
  return <tr><td className="muted">{label}</td>{players.map((player) => <td key={player.player_season_id}>{value(player)}</td>)}</tr>;
}
