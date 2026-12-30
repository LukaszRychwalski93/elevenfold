// Profil zawodnika (rozdział 4.5): kim jest, jak wyceniany, jak oceniany w każdym sezonie i dlaczego.
// Układ jak reszta aplikacji: pasek z najważniejszymi liczbami, pasek sezonów do kliknięcia,
// rozbicie oceny wybranego sezonu, historia wartości i statystyki. Wszystkie liczby z API.
import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, GitCompareArrows } from "lucide-react";
import MarketValueChart from "../../components/MarketValueChart.jsx";
import ArenaToken from "../../components/ArenaToken.jsx";
import { ratingColor } from "../../components/PlayerAvatar.jsx";
import { playerSummary } from "../../utils/playerSummary.js";
import RatingBreakdown from "../../components/RatingBreakdown.jsx";
import SeasonStatistics from "../../components/SeasonStatistics.jsx";
import StatusState from "../../components/StatusState.jsx";
import useApiData from "../../hooks/useApiData.js";
import { getPlayerProfile, getPlayerStatistics } from "../../services/playerService.js";
import { getPlayerRatings } from "../../services/ratingService.js";
import { formatDate, formatMoney, formatNumber } from "../../utils/formatters.js";
import { ROLE_NAME, roleShort } from "../../utils/roles.js";

export default function PlayerProfilePage() {
  const { playerId } = useParams();
  const profile = useApiData(() => getPlayerProfile(playerId), [playerId]);
  const statistics = useApiData(() => getPlayerStatistics(playerId), [playerId]);
  const ratings = useApiData(() => getPlayerRatings(playerId), [playerId]);
  const [selectedSeasonId, setSelectedSeasonId] = useState(null);

  if (profile.loading) return <StatusState kind="loading" title="Wczytywanie profilu…" />;
  if (profile.error) {
    return (
      <StatusState kind="error" title={profile.error.status === 404 ? "Nie ma takiego zawodnika" : "Błąd wczytywania"}>
        {profile.error.message} <Link className="player-link" to="/players">Wróć do bazy zawodników</Link>
      </StatusState>
    );
  }

  const player = profile.data;
  const ratingByPlayerSeason = new Map((ratings.data || []).map((rating) => [rating.player_season_id, rating]));
  // na start: najnowszy sezon z oceną (2024/25 jest w danych niepełny i często bez oceny)
  const firstRated = player.seasons.find((season) => ratingByPlayerSeason.get(season.player_season_id)?.rating != null);
  const selectedSeasonRow = player.seasons.find((season) => season.player_season_id === selectedSeasonId)
    || firstRated || player.seasons[0];
  const selectedStatistics = (statistics.data || []).find((season) => season.player_season_id === selectedSeasonRow?.player_season_id);
  const selectedRating = selectedSeasonRow ? ratingByPlayerSeason.get(selectedSeasonRow.player_season_id) : null;
  const peakValue = Math.max(0, ...player.market_values.map((point) => point.market_value_eur));
  const totalMinutes = player.seasons.reduce((sum, season) => sum + season.minutes, 0);
  const role = player.comparison_role_code || player.role_code;
  // Werdykt skauta: kryteria posortowane po percentylu z API (bez nowych obliczeń) – utils/playerSummary.js
  const { verdict } = playerSummary(selectedRating?.explanation);

  return (
    <div className="command profile-page">
      <header className="command-bar profile-bar">
        <div className="command-club">
          <span className="profile-token">
            <ArenaToken player={selectedRating?.rating != null ? player : null} slotRole={role} score={selectedRating?.rating}
                        size="large" showName={false}
                        label={selectedRating?.rating != null ? `Ocena ${formatNumber(selectedRating.rating, 1)}` : "Brak oceny"} />
          </span>
          <div>
            <small>{ROLE_NAME[role] || player.role_name_polish || "zawodnik"} · {player.nationality_name || player.nationality_code || "–"}</small>
            <h1>{player.full_name}</h1>
            <span className="muted small">
              {player.date_of_birth ? `ur. ${formatDate(player.date_of_birth)}` : `rocznik ${player.birth_year}`}
              {selectedSeasonRow && ` · ${selectedSeasonRow.age ?? "–"} lat w ${selectedSeasonRow.season_label} · ${selectedSeasonRow.club_name}`}
            </span>
            {verdict && <p className="scout-verdict profile-verdict"><b>Werdykt skauta ({selectedSeasonRow?.season_label}):</b> {verdict}</p>}
          </div>
        </div>
        <div className="command-kpis">
          <dl>
            <div><dt>Ocena {selectedSeasonRow?.season_label}</dt>
              <dd style={{ color: selectedRating?.rating == null ? "var(--ink-faint)" : ratingColor(selectedRating.rating) }}>
                {selectedRating?.rating == null ? "–" : formatNumber(selectedRating.rating, 1)}</dd></div>
            <div><dt>Wartość teraz</dt><dd>{formatMoney(player.current_market_value_eur)}</dd></div>
            <div><dt>Najwyższa</dt><dd>{peakValue ? formatMoney(peakValue) : "–"}</dd></div>
            <div><dt>Sezony</dt><dd>{new Set(player.seasons.map((season) => season.season_id)).size}</dd></div>
            <div><dt>Minuty</dt><dd>{formatNumber(totalMinutes)}</dd></div>
          </dl>
        </div>
        <div className="command-actions">
          <Link className="button" to="/players"><ArrowLeft size={15} /> Baza</Link>
          {selectedRating?.rating != null && (
            <Link className="button button-primary" to={`/comparison?ids=${selectedSeasonRow.player_season_id}`}>
              <GitCompareArrows size={15} /> Porównaj</Link>
          )}
        </div>
      </header>

      {/* Kariera: jedno kółko = klub w sezonie (obręcz według oceny); kliknięcie zmienia sezon poniżej */}
      <section className="arena-panel profile-career" aria-label="Sezony zawodnika">
        <h3>Kariera – kliknij sezon</h3>
        <div className="profile-career-row">
          {[...player.seasons].reverse().map((season) => {
            const rating = ratingByPlayerSeason.get(season.player_season_id)?.rating;
            const active = season.player_season_id === selectedSeasonRow?.player_season_id;
            const tier = rating == null ? "empty" : rating >= 75 ? "gold" : rating >= 60 ? "silver" : "bronze";
            return (
              <button key={season.player_season_id} type="button" aria-pressed={active}
                      className={`profile-season arena-token tier-${tier} ${active ? "is-active" : ""}`}
                      onClick={() => setSelectedSeasonId(season.player_season_id)}
                      aria-label={`${season.season_label}, ${season.club_name}, ocena ${rating == null ? "brak" : formatNumber(rating, 1)}`}>
                <span className="arena-token-disc"><b>{rating == null ? "–" : Math.round(rating)}</b></span>
                <strong>{season.season_label}</strong>
                <small>{season.club_name}</small>
                <em>{formatNumber(season.minutes)} min · {formatMoney(season.market_value_eur)}</em>
              </button>
            );
          })}
        </div>
      </section>

      <div className="profile-main">
        <section className="pool-panel">
          <div className="stats-head">
            <div>
              <small className="pp-role">Skąd ta ocena · {selectedSeasonRow?.season_label}</small>
              <h3>{selectedSeasonRow?.club_name} · {selectedSeasonRow?.competition_name}</h3>
              <span className="muted small">
                porównanie z rolą: {ROLE_NAME[selectedRating?.comparison_role_code] || selectedRating?.comparison_role_code || "–"}
                {selectedSeasonRow && ` · ${formatNumber(selectedSeasonRow.minutes)} min · ${selectedSeasonRow.matches_played ?? "–"} meczów`}
              </span>
            </div>
            <div className="stats-total"><small>Ocena</small>
              <b style={{ color: selectedRating?.rating == null ? "var(--ink-faint)" : ratingColor(selectedRating.rating) }}>
                {selectedRating?.rating == null ? "–" : formatNumber(selectedRating.rating, 1)}</b></div>
          </div>
          {ratings.loading && <StatusState kind="loading" />}
          {selectedRating?.rating != null && (
            <>
              <RatingBreakdown explanation={selectedRating.explanation} label={`Ocena: ${player.full_name}`} />
              <p className="hint">Percentyl = jaki procent zawodników tej samej roli w sezonie (5 lig, min. 900 minut) ma wynik
                niższy lub równy. Wkład = percentyl × waga; suma wkładów i korekt = ocena.</p>
            </>
          )}
          {selectedSeasonRow && !ratings.loading && !selectedRating && (
            <p className="muted small">Brak oceny – w tym klubie i sezonie zawodnik zagrał mniej niż 900 minut.</p>
          )}
          {selectedRating && selectedRating.rating === null && (
            <p className="muted small">Brak oceny – źródło nie ma statystyk potrzebnych dla tej roli (np. bramkarze 2022/23).</p>
          )}
        </section>

        <section className="pool-panel">
          <div className="section-title"><h3>Wartość rynkowa</h3>
            <span className="muted small">{player.market_values.length} wycen Transfermarkt</span></div>
          <MarketValueChart points={player.market_values} />
          <div className="profile-facts">
            <div><small>Rola (Transfermarkt)</small><b>{roleShort(role)} · {player.role_code || "–"}</b></div>
            <div><small>Wartość w sezonie</small><b>{formatMoney(selectedSeasonRow?.market_value_eur)}</b></div>
          </div>
          <p className="hint">Wartość w sezonie = ostatnia wycena w tym sezonie – to ona jest kosztem w modelu optymalizacji.
            Rola to obecna pozycja z Transfermarkt, jedna dla wszystkich sezonów.</p>
        </section>
      </div>

      <section className="pool-panel">
        <div className="section-title">
          <h3>Statystyki – {selectedSeasonRow?.season_label}, {selectedSeasonRow?.club_name}</h3>
          <span className="muted small">łącznie i na 90 minut · źródło: FBref</span>
        </div>
        {statistics.loading && <StatusState kind="loading" />}
        {statistics.error && <StatusState kind="error" title="Nie udało się wczytać statystyk">{statistics.error.message}</StatusState>}
        {selectedStatistics && <SeasonStatistics season={selectedStatistics} />}
        {selectedStatistics?.season_id === 2020 && !selectedStatistics.statistics.playing_time && (
          <p className="callout">Sezon 2020/21: FBref prawie nie ma danych o czasie gry – to ograniczenie źródła.</p>
        )}
      </section>
    </div>
  );
}
