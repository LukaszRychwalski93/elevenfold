// Gabinet – wygląd „Arena” w stylu menu gry piłkarskiej (27.12.2026, wybór autora):
// świecące tło, boisko z kółkami zawodników (obręcz złota / srebrna / brązowa według punktów na pozycji),
// duże kółko wybranego zawodnika z percentylami, statystyki drużyny, zadania sztabu, ławka i „ruch dnia”.
// Boisko 3D zostaje jako drugi widok (przełącznik „3D”).
// Wszystkie liczby liczy backend (/api/clubs/{id}/overview – squad_analysis_service.py); ekran tylko wyświetla.
import { Component, lazy, Suspense, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRightLeft, CircleAlert, CircleCheck, Sparkles, TrendingUp } from "lucide-react";
import ArenaToken, { tokenTier } from "../../components/ArenaToken.jsx";
import ArenaPitch from "../../components/ArenaPitch.jsx";
import Pitch from "../../components/Pitch.jsx";
import StatusState from "../../components/StatusState.jsx";
import { useClub } from "../../context/ClubContext.jsx";
import useApiData from "../../hooks/useApiData.js";
import { getPlayerRatings } from "../../services/ratingService.js";
import { getClubOverview } from "../../services/squadService.js";
import { formatMoney, formatNumber } from "../../utils/formatters.js";
import { ROLE_NAME } from "../../utils/roles.js";

// Boisko 3D ładujemy dopiero na tym ekranie (biblioteka three.js jest duża – reszta aplikacji jej nie pobiera)
const Pitch3D = lazy(() => import("../../components/Pitch3D.jsx"));

// Jeśli przeglądarka nie obsłuży 3D (WebGL), pokazujemy zwykłe boisko 2D
class Fallback2D extends Component {
  state = { failed: false };
  static getDerivedStateFromError() { return { failed: true }; }
  render() { return this.state.failed ? this.props.fallback : this.props.children; }
}

export default function DashboardPage() {
  const { club, setPickerOpen } = useClub();
  const overview = useApiData(() => getClubOverview(club.club_id, club.season_id, club.formation_name),
    [club.club_id, club.season_id, club.formation_name]);
  const [pickedSlot, setPickedSlot] = useState(null);
  const [view, setView] = useState("2d");   // "2d" – boisko z kółkami, "3d" – boisko 3D
  // zawodnik pokazany na dużej karcie: kliknięty, a na start najsłabszy punkt XI
  const shownNumber = pickedSlot ?? overview.data?.weakest?.slot.slot_number ?? overview.data?.lineup[0]?.slot_number;
  const shownPlayer = overview.data?.lineup.find((slot) => slot.slot_number === shownNumber)?.player;
  const ratings = useApiData(() => (shownPlayer ? getPlayerRatings(shownPlayer.player_id) : Promise.resolve(null)), [shownPlayer?.player_id]);
  const data = overview.data;
  const seasonLabel = `${club.season_id}/${String(club.season_id + 1).slice(-2)}`;

  if (overview.loading && !data) return <StatusState kind="loading" title="Liczenie składu…" />;
  if (overview.error) return <StatusState kind="error" title="Nie udało się wczytać klubu">{overview.error.message}</StatusState>;
  if (!data) return null;

  // Wybór zawodnika: domyślnie najsłabszy punkt XI (wtedy karta od razu pokazuje propozycję transferu)
  const selectedNumber = pickedSlot ?? data.weakest?.slot.slot_number ?? data.lineup[0]?.slot_number;
  const selected = data.lineup.find((slot) => slot.slot_number === selectedNumber);
  const depthByRole = Object.fromEntries(data.depth.map((role) => [role.role_code, role]));

  // Odznaki na boisku: 3 najlepszych w XI (★) i pozycje bez zmiennika z oceną (⚠)
  const leaderIds = new Set(data.lineup.filter((slot) => slot.player)
    .sort((first, second) => second.player.rating - first.player.rating).slice(0, 3).map((slot) => slot.player.player_id));
  const badges = Object.fromEntries(data.lineup.map((slot) => [slot.slot_number, {
    leader: Boolean(slot.player && leaderIds.has(slot.player.player_id)),
    noBackup: depthByRole[slot.slot_role]?.status === "no_backup",
  }]));

  // Ławka: zawodnicy kadry spoza XI (z oceną), potem grający poniżej 900 minut
  const lineupIds = new Set(data.lineup.filter((slot) => slot.player).map((slot) => slot.player.player_id));
  const bench = [
    ...data.players.filter((player) => !lineupIds.has(player.player_id)),
    ...data.players_below_minimum_minutes.map((player) => ({ ...player, rating: null })),
  ];

  const pitch2D = <Pitch formationName={club.formation_name} lineup={data.lineup} />;
  const power = data.objective / 11;
  const weakest = data.weakest;
  const afterTransfer = weakest?.upgrade ? weakest.slot.player.score + weakest.gain : null;
  const player = selected?.player;
  const ratingRow = (ratings.data || []).find((row) => row.season_id === club.season_id && row.club_id === club.club_id)
    || (ratings.data || []).find((row) => row.season_id === club.season_id);
  const criteria = (ratingRow?.explanation || []).filter((item) => !item.is_adjustment && item.percentile !== null);
  const backups = (selected && depthByRole[selected.slot_role]?.rated_backups) || [];
  const lineOrder = ["ATT", "MID", "DEF", "GK"];
  const lineShort = { ATT: "ATK", MID: "POM", DEF: "OBR", GK: "BR" };
  const toneIcon = { good: CircleCheck, alert: CircleAlert, warning: CircleAlert };

  return (
    <div className="arena">
      <header className="arena-top">
        <div className="arena-club">
          <span className="arena-crest">{(data.club_name || club.club_name).split(" ").map((word) => word[0]).join("").slice(0, 3)}</span>
          <div>
            <small>Gabinet · sezon {seasonLabel}</small>
            <h1>{data.club_name || club.club_name}</h1>
            <span>Formacja {club.formation_name} · wyjściowa XI według modelu</span>
          </div>
        </div>
        <div className="arena-chips">
          <span><small>Wartość kadry</small><b>{formatMoney(data.summary.squad_value_eur)}</b></span>
          <span><small>Średni wiek</small><b>{data.summary.average_age ? formatNumber(data.summary.average_age, 1) : "–"}</b></span>
          <span><small>Z oceną</small><b>{data.summary.rated_players}</b></span>
          <button type="button" className="arena-btn" onClick={() => setPickerOpen(true)}>Zmień klub</button>
          <Link className="arena-btn is-primary" to="/optimization"><Sparkles size={15} /> Zaplanuj transfery</Link>
        </div>
      </header>

      <div className="arena-main">
        {/* lewa kolumna: ocena drużyny i statystyki linii jak w grze */}
        <aside className="arena-panel arena-team">
          <div className="arena-team-rating">
            <span className="arena-hex"><b>{Math.round(power)}</b><small>OCENA</small></span>
            <div><small>Siła wyjściowej XI</small><b>{formatNumber(power, 1)}</b><span>średnio punktów na pozycję</span></div>
          </div>
          <div className="arena-lines">
            {lineOrder.map((code) => {
              const line = data.lines.find((item) => item.line === code);
              if (!line) return null;
              return (
                <div key={code} className={`arena-line tier-${tokenTier(line.average_score)}`}>
                  <span>{lineShort[code]}</span>
                  <i><b style={{ width: `${line.average_score}%` }} /></i>
                  <em>{Math.round(line.average_score)}</em>
                </div>
              );
            })}
          </div>
          <div className="arena-tasks">
            <h2>Zadania sztabu</h2>
            {data.commentary.map((item) => {
              const Icon = toneIcon[item.tone] || CircleCheck;
              return <p key={item.text} className={`is-${item.tone}`}><Icon size={15} aria-hidden="true" />{item.text}</p>;
            })}
          </div>
        </aside>

        {/* środek: boisko z kółkami */}
        <section className="arena-stage">
          <div className="arena-stage-bar">
            <span className="arena-legend"><i className="tier-gold" />75+ <i className="tier-silver" />60–74 <i className="tier-bronze" />poniżej 60</span>
            <span className="arena-switch" role="group" aria-label="Widok boiska">
              <button type="button" aria-pressed={view === "2d"} onClick={() => setView("2d")}>Boisko</button>
              <button type="button" aria-pressed={view === "3d"} onClick={() => setView("3d")}>3D</button>
            </span>
          </div>
          {view === "2d" ? (
            <ArenaPitch formationName={club.formation_name} lineup={data.lineup} selectedSlot={selectedNumber} onSelect={setPickedSlot} />
          ) : (
            <div className="arena-3d">
              <Fallback2D fallback={pitch2D}>
                <Suspense fallback={pitch2D}>
                  <Pitch3D formationName={club.formation_name} lineup={data.lineup} badges={badges}
                           selectedSlot={selectedNumber} onSelect={(slot) => setPickedSlot(slot.slot_number)} />
                </Suspense>
              </Fallback2D>
            </div>
          )}
        </section>

        {/* prawa kolumna: duże kółko wybranego zawodnika */}
        <aside className="arena-panel arena-focus" aria-live="polite">
          {selected && (
            <>
              <ArenaToken key={selected.slot_number} player={player} slotRole={selected.slot_role} score={player?.score}
                         fit={player?.suitability ?? 1} size="large" criteria={criteria} showName={false} />
              {player ? (
                <>
                  <div className="arena-focus-head">
                    <small>{selected.slot_label}</small>
                    <h2>{player.full_name}</h2>
                    <span>{player.age ?? "?"} lat · {formatMoney(player.valuation_eur)}{ratingRow ? ` · ${formatNumber(ratingRow.minutes)} min` : ""}</span>
                  </div>
                  <div className="arena-focus-stats">
                    <span><small>Ocena</small><b>{formatNumber(player.rating, 1)}</b></span>
                    <span><small>Na pozycji</small><b>{formatNumber(player.score, 1)}</b></span>
                    <span className={player.suitability < 1 ? "is-warn" : ""}><small>Dopasowanie</small><b>{Math.round(player.suitability * 100)}%</b></span>
                  </div>
                  <p className={`arena-depth ${backups.length ? "is-ok" : "is-alert"}`}>
                    {backups.length ? <CircleCheck size={15} /> : <CircleAlert size={15} />}
                    {backups.length ? `Zmiennik: ${backups.join(", ")}` : "Brak zmiennika z oceną na tej pozycji"}
                  </p>
                  <div className="arena-actions">
                    <Link className="arena-btn is-primary" to={`/players/${player.player_id}`}>Profil zawodnika</Link>
                    <Link className="arena-btn" to="/tactics"><ArrowRightLeft size={15} /> Zamień</Link>
                  </div>
                </>
              ) : (
                <div className="arena-focus-head"><small>{selected.slot_label}</small><h2>Wolne miejsce</h2>
                  <Link className="arena-btn is-primary" to="/optimization">Szukaj transferu</Link></div>
              )}
            </>
          )}
        </aside>
      </div>

      <div className="arena-bottom">
        <section className="arena-panel arena-bench">
          <div className="arena-row-head"><h2>Ławka</h2><span>{bench.length} zawodników · kolor według oceny</span></div>
          <div className="arena-bench-row">
            {bench.map((benchPlayer) => (
              <Link key={benchPlayer.player_id} to={`/players/${benchPlayer.player_id}`} className="arena-bench-item"
                    title={benchPlayer.rating == null ? `${benchPlayer.full_name} – poniżej 900 minut, bez oceny` : `${benchPlayer.full_name}, ${ROLE_NAME[benchPlayer.comparison_role_code || benchPlayer.role_code] || ""}`}>
                <ArenaToken player={benchPlayer.rating == null ? null : benchPlayer} slotRole={benchPlayer.comparison_role_code || benchPlayer.role_code}
                           score={benchPlayer.rating} />
                {benchPlayer.rating == null && <small>{benchPlayer.full_name.split(" ").slice(-1)[0]}</small>}
              </Link>
            ))}
          </div>
        </section>

        <section className="arena-panel arena-deal">
          <div className="arena-row-head"><h2><TrendingUp size={16} /> Ruch, który da najwięcej</h2></div>
          {weakest?.upgrade ? (
            <div className="arena-deal-body">
              <ArenaToken player={weakest.slot.player} slotRole={weakest.slot.slot_role} score={weakest.slot.player.score} />
              <div className="arena-deal-gain"><b>+{formatNumber(weakest.gain, 1)}</b><span>pkt dla składu</span>
                <small>{formatNumber(weakest.slot.player.score, 1)} → {formatNumber(afterTransfer, 1)}</small></div>
              <Link to={`/players/${weakest.upgrade.player_id}`} className="arena-deal-target"
                    title={`${weakest.upgrade.full_name}, ${weakest.upgrade.club_name}`}>
                <ArenaToken player={weakest.upgrade} slotRole={weakest.slot.slot_role} score={weakest.upgrade.score} />
              </Link>
              <div className="arena-deal-text">
                <b>{weakest.upgrade.full_name}</b>
                <span>{weakest.upgrade.club_name} · {formatMoney(weakest.upgrade.cost_eur)}</span>
                <Link className="arena-btn is-primary" to="/optimization">Zaplanuj transfer</Link>
              </div>
            </div>
          ) : (
            <p className="arena-muted">{weakest ? `Brak lepszego kandydata do ${formatMoney(weakest.budget_eur)}.` : "Brak danych o najsłabszym punkcie."}</p>
          )}
        </section>
      </div>
    </div>
  );
}
