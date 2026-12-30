// Baza zawodników – wyszukiwarka z filtrami, sortowaniem i podziałem na strony (rozdział 4.5).
// Wygląd „tablica skauta” (28.12.2026): pasek wyszukiwania z filtrami-pigułkami, ranking zawodników z paskiem oceny
// i szybki podgląd wybranego zawodnika obok (bez przechodzenia na inną stronę).
// Filtry są zapisane w adresie strony (np. /players?season_id=2023), więc można wrócić
// do tych samych wyników przyciskiem „wstecz” albo wysłać komuś link.
import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Search, X } from "lucide-react";
import PlayerPeek from "../../components/PlayerPeek.jsx";
import ScoutList from "../../components/ScoutList.jsx";
import StatusState from "../../components/StatusState.jsx";
import useApiData from "../../hooks/useApiData.js";
import { getCompetitions, getRoles, getSeasons } from "../../services/dictionaryService.js";
import { searchPlayers } from "../../services/playerService.js";
import { formatNumber } from "../../utils/formatters.js";
import { roleShort } from "../../utils/roles.js";

const PAGE_SIZE = 25;
const MILLION = 1_000_000;

export default function PlayerDatabasePage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const filters = Object.fromEntries(searchParams);
  const sortBy = filters.sort_by || "market_value_eur";
  const sortDescending = filters.sort_descending !== "false";
  const page = Number(filters.page || 0);

  // Tekst wyszukiwania wysyłamy dopiero, gdy użytkownik przestanie pisać (0,4 s)
  const [searchText, setSearchText] = useState(filters.search || "");
  const [selectedId, setSelectedId] = useState(null);   // zawodnik w szybkim podglądzie (domyślnie pierwszy na liście)
  useEffect(() => {
    const timer = setTimeout(() => {
      if (searchText !== (filters.search || "")) updateFilters({ search: searchText });
    }, 400);
    return () => clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [searchText]);

  const seasons = useApiData(getSeasons, []);
  const competitions = useApiData(getCompetitions, []);
  const roles = useApiData(getRoles, []);

  const query = searchParams.toString();
  const results = useApiData(() => searchPlayers({
    search: filters.search,
    season_id: filters.season_id,
    competition_id: filters.competition_id,
    role_code: filters.role_code,
    position_group: filters.position_group,
    minimum_minutes: filters.minimum_minutes,
    maximum_age: filters.maximum_age,
    maximum_market_value_eur: filters.maximum_value_mln ? Number(filters.maximum_value_mln) * MILLION : undefined,
    only_with_market_value: filters.only_with_market_value,
    sort_by: sortBy,
    sort_descending: sortDescending,
    limit: PAGE_SIZE,
    offset: page * PAGE_SIZE,
  }), [query]);

  // Zmiana filtra zawsze wraca na pierwszą stronę wyników
  function updateFilters(changes, keepPage = false) {
    const next = { ...filters, ...changes };
    if (!keepPage) delete next.page;
    for (const name of Object.keys(next)) if (next[name] === "" || next[name] === undefined) delete next[name];
    setSearchParams(next);
  }

  function handleSort(column) {
    const descending = column === sortBy ? !sortDescending : column !== "full_name";
    updateFilters({ sort_by: column, sort_descending: String(descending) });
  }

  const total = results.data?.total ?? 0;
  const pageCount = Math.max(1, Math.ceil(total / PAGE_SIZE));
  const seasonLabel = (seasons.data || []).find((season) => String(season.season_id) === filters.season_id)?.season_label;
  const leagueName = (competitions.data || []).find((item) => item.competition_id === filters.competition_id)?.competition_name;
  const activeFilters = FILTER_KEYS.filter((key) => filters[key]).length;
  const groupRoles = (roles.data || []).filter((role) => !filters.position_group || role.position_group === filters.position_group);

  const items = results.data?.items || [];
  const selectedItem = items.find((item) => item.player_season_id === selectedId) || items[0];

  // Szybkie skróty – gotowe zestawy istniejących filtrów i sortowania (bez nowych obliczeń)
  const SHORTCUTS = [
    { label: "Najwyżej oceniani", changes: { sort_by: "rating", sort_descending: "true" } },
    { label: "Młode talenty ≤ 21", changes: { maximum_age: "21", minimum_minutes: "900", sort_by: "rating", sort_descending: "true" } },
    { label: "Do 20 mln €", changes: { maximum_value_mln: "20", only_with_market_value: "true", sort_by: "rating", sort_descending: "true" } },
    { label: "Najdrożsi", changes: { sort_by: "market_value_eur", sort_descending: "true" } },
  ];

  return (
    <div className="command scout-board-page">
      <header className="command-bar">
        <div className="command-club">
          <span className="club-crest"><Search size={22} /></span>
          <div>
            <small>Skauting · baza zawodników</small>
            <h1>Znajdź zawodnika</h1>
            <span className="muted small">Jeden wiersz = zawodnik w klubie w sezonie · 5 lig · 2018/19–2024/25</span>
          </div>
        </div>
        <div className="command-kpis">
          <dl>
            <div><dt>Wyniki</dt><dd>{results.data ? formatNumber(total) : "…"}</dd></div>
            <div><dt>Sezon</dt><dd>{seasonLabel || "wszystkie"}</dd></div>
            <div><dt>Liga</dt><dd className="kpi-text">{leagueName || "5 lig"}</dd></div>
          </dl>
        </div>
      </header>

      {/* Pasek wyszukiwania: pole tekstowe i filtry jako pigułki (lista rozwijana) */}
      <section className="arena-panel scout-bar" aria-label="Wyszukiwanie i filtry">
        <label className="scout-query">
          <Search size={18} aria-hidden="true" />
          <input id="search" placeholder="Imię lub nazwisko, np. Odegaard" value={searchText}
                 onChange={(event) => setSearchText(event.target.value)} aria-label="Imię lub nazwisko" />
        </label>
        <div className="scout-pills">
          <SelectPill label="Sezon" name="season_id" value={filters.season_id} onChange={updateFilters}
                      options={(seasons.data || []).map((season) => [String(season.season_id), season.season_label])} />
          <SelectPill label="Liga" name="competition_id" value={filters.competition_id} onChange={updateFilters}
                      options={(competitions.data || []).map((item) => [item.competition_id, item.competition_name])} />
          <SelectPill label="Formacja" name="position_group" value={filters.position_group}
                      onChange={(changes) => updateFilters({ ...changes, role_code: "" })}
                      options={[["GK", "Bramkarze"], ["DEF", "Obrońcy"], ["MID", "Pomocnicy"], ["ATT", "Napastnicy"]]} />
          <SelectPill label="Rola" name="role_code" value={filters.role_code} onChange={updateFilters}
                      options={groupRoles.map((role) => [role.role_code, `${roleShort(role.role_code)} · ${role.role_name_polish}`])} />
          <SelectPill label="Minuty od" name="minimum_minutes" value={filters.minimum_minutes} onChange={updateFilters}
                      options={[["450", "450"], ["900", "900 (model)"], ["1800", "1 800"], ["2700", "2 700"]]} />
          <SelectPill label="Wiek do" name="maximum_age" value={filters.maximum_age} onChange={updateFilters}
                      options={[["21", "21"], ["23", "23"], ["25", "25"], ["28", "28"], ["30", "30"]]} />
          <label className={`scout-pill ${filters.maximum_value_mln ? "is-active" : ""}`}>
            <span>Wartość do</span>
            <input id="maximum_value_mln" type="number" min="0" step="1" placeholder="bez limitu"
                   value={filters.maximum_value_mln || ""} aria-label="Wartość do (mln €)"
                   onChange={(event) => updateFilters({ maximum_value_mln: event.target.value })} />
            <em>mln €</em>
          </label>
          <label className={`scout-pill scout-pill-check ${filters.only_with_market_value === "true" ? "is-active" : ""}`}>
            <input type="checkbox" checked={filters.only_with_market_value === "true"}
                   onChange={(event) => updateFilters({ only_with_market_value: event.target.checked ? "true" : "" })} />
            <span>Tylko z wyceną</span>
          </label>
          {activeFilters > 0 && (
            <button type="button" className="scout-clear" onClick={() => { setSearchText(""); setSearchParams({}); }}>
              <X size={14} /> Wyczyść ({activeFilters})</button>
          )}
        </div>
      </section>

      <div className="scout-shortcuts" role="group" aria-label="Szybkie skróty">
        {SHORTCUTS.map((shortcut) => (
          <button key={shortcut.label} type="button" onClick={() => updateFilters(shortcut.changes)}>{shortcut.label}</button>
        ))}
      </div>

      <div className="scout-board">
        <section className="arena-panel scout-board-list" aria-live="polite">
          <div className="scout-board-head">
            <span><b>{results.data ? formatNumber(total) : "…"} zawodników</b> · kliknij, aby zobaczyć podgląd, dwuklik – pełny profil</span>
            <label className="scout-sort">
              <span>Sortuj</span>
              <select value={sortBy} onChange={(event) => updateFilters({ sort_by: event.target.value,
                        sort_descending: String(event.target.value !== "full_name") })} aria-label="Sortuj według">
                {SORT_OPTIONS.map(([key, label]) => <option key={key} value={key}>{label}</option>)}
              </select>
              <button type="button" className="scout-sort-direction" onClick={() => handleSort(sortBy)}
                      aria-label={sortDescending ? "Malejąco – zmień na rosnąco" : "Rosnąco – zmień na malejąco"}>
                {sortDescending ? "↓" : "↑"}</button>
            </label>
          </div>
          {results.loading && !results.data && <StatusState kind="loading" />}
          {results.error && (
            <StatusState kind="error" title="Nie udało się pobrać zawodników">{results.error.message}</StatusState>
          )}
          {results.data && total === 0 && (
            <StatusState title="Brak zawodników">Żaden zawodnik nie spełnia filtrów – spróbuj je poluzować.</StatusState>
          )}
          {results.data && total > 0 && (
            <div style={{ opacity: results.loading ? 0.5 : 1, transition: "opacity .2s" }}>
              <ScoutList items={items} selectedId={selectedItem?.player_season_id} firstRank={page * PAGE_SIZE + 1}
                         onSelect={(item) => setSelectedId(item.player_season_id)} />
              <div className="scout-footer">
                <span className="muted small">{formatNumber(page * PAGE_SIZE + 1)}–{formatNumber(Math.min(total, (page + 1) * PAGE_SIZE))} z {formatNumber(total)} · strona {page + 1} z {formatNumber(pageCount)}</span>
                <div className="chip-row">
                  <button type="button" className="button button-small" disabled={page === 0}
                          onClick={() => updateFilters({ page: String(page - 1) }, true)}>← Poprzednia</button>
                  <button type="button" className="button button-small" disabled={page + 1 >= pageCount}
                          onClick={() => updateFilters({ page: String(page + 1) }, true)}>Następna →</button>
                </div>
              </div>
            </div>
          )}
        </section>
        {selectedItem && <PlayerPeek key={selectedItem.player_season_id} item={selectedItem} />}
      </div>
    </div>
  );
}

const SORT_OPTIONS = [["rating", "Ocena"], ["market_value_eur", "Wartość"], ["age", "Wiek"], ["minutes", "Minuty"],
  ["season_id", "Sezon"], ["full_name", "Nazwisko"]];

const FILTER_KEYS = ["search", "season_id", "competition_id", "position_group", "role_code", "minimum_minutes",
  "maximum_age", "maximum_value_mln", "only_with_market_value"];

// Filtr jako pigułka z listą rozwijaną; „wszystkie” = brak filtra
function SelectPill({ label, name, value, options, onChange }) {
  return (
    <label className={`scout-pill ${value ? "is-active" : ""}`}>
      <span>{label}</span>
      <select value={value || ""} onChange={(event) => onChange({ [name]: event.target.value })} aria-label={label}>
        <option value="">wszystkie</option>
        {options.map(([optionValue, optionLabel]) => <option key={optionValue} value={optionValue}>{optionLabel}</option>)}
      </select>
    </label>
  );
}
