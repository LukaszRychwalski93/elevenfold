// Taktyka – ustawienie jak w grach piłkarskich, w stylu „Arena” (27.12.2026): mniejsze boisko z kółkami
// zawodników w środku, formacja po lewej, kliknięty zawodnik po prawej, rezerwowi jako rząd kółek.
// Możesz postawić KAŻDEGO zawodnika na KAŻDEJ pozycji; kółko od razu pokazuje punkty na tej pozycji
// według modelu z rozdziału 3.4: swoja pozycja 100%, druga strona 90%, sąsiednia 80%, inna – 0 (nie gra tam).
// Niżej – tabela przydatności i statystyki klikniętego zawodnika: skąd jego ocena (to samo rozbicie co w profilu).
import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { AlertTriangle, ArrowRight, Bot, CheckCircle2, CircleX, MousePointerClick } from "lucide-react";
import FormationPicker from "../../components/FormationPicker.jsx";
import StatusState from "../../components/StatusState.jsx";
import ArenaPitch from "../../components/ArenaPitch.jsx";
import ArenaToken from "../../components/ArenaToken.jsx";
import { useClub } from "../../context/ClubContext.jsx";
import useApiData from "../../hooks/useApiData.js";
import { getPlayerRatings, getRatingModel } from "../../services/ratingService.js";
import { getClubSquad, getFormations } from "../../services/squadService.js";
import { formatNumber } from "../../utils/formatters.js";
import { positionAdvice } from "../../utils/positionAdvice.js";
import { fitLabel, makeSuitability, ROLE_NAME, roleShort } from "../../utils/roles.js";

const ROLE_ORDER = ["GK", "CB", "LB", "RB", "DM", "CM", "AM", "LW", "RW", "ST"];

export default function TacticsPage() {
  const { club, updateClub } = useClub();
  const formations = useApiData(getFormations, []);
  const model = useApiData(getRatingModel, []);
  const squad = useApiData(() => getClubSquad(club.club_id, club.season_id, club.formation_name),
    [club.club_id, club.season_id, club.formation_name]);
  const suitability = useMemo(() => makeSuitability(model.data), [model.data]);
  const value = suitability;   // tabela przydatności niżej
  const [assignment, setAssignment] = useState({});     // {numer pozycji: zawodnik}
  const [selectedSlot, setSelectedSlot] = useState(null);
  const [pickedBench, setPickedBench] = useState(null); // zawodnik z rezerwy wybrany kliknięciem (pokazujemy jego statystyki)

  // zawodnicy klubu z oceną; rola do porównań (np. LM → LW) – według niej liczy się przydatność
  const players = useMemo(() => {
    const unique = new Map();
    for (const player of squad.data?.players || []) {
      if (player.rating === null) continue;
      if (!unique.has(player.player_id) || player.rating > unique.get(player.player_id).rating) unique.set(player.player_id, player);
    }
    return unique;
  }, [squad.data]);

  // start: najlepsza XI z własnych zawodników (z backendu)
  const resetToBest = () => {
    const next = {};
    (squad.data?.lineup || []).forEach((slot) => { if (slot.player && players.has(slot.player.player_id)) next[slot.slot_number] = players.get(slot.player.player_id); });
    setAssignment(next);
    setSelectedSlot(null);
  };
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(resetToBest, [squad.data, players]);

  if (formations.loading || model.loading || (squad.loading && !squad.data)) return <StatusState kind="loading" />;
  const error = formations.error || model.error || squad.error;
  if (error) return <StatusState kind="error" title="Nie udało się wczytać danych">{error.message}</StatusState>;

  const slots = squad.data.lineup;
  const lineup = slots.map((slot) => {
    const player = assignment[slot.slot_number];
    if (!player) return { ...slot, player: null };
    const fit = suitability(player.comparison_role_code, slot.slot_role);
    return { ...slot, player: { ...player, suitability: fit, score: player.rating * fit } };
  });
  const total = lineup.reduce((sum, slot) => sum + (slot.player?.score || 0), 0);
  const onPitch = new Set(Object.values(assignment).map((player) => player.player_id));
  const bench = [...players.values()].filter((player) => !onPitch.has(player.player_id)).sort((a, b) => b.rating - a.rating);
  const weaker = lineup.filter((slot) => slot.player && slot.player.suitability > 0 && slot.player.suitability < 1);
  const wrong = lineup.filter((slot) => slot.player && slot.player.suitability === 0);
  const selected = lineup.find((slot) => slot.slot_number === selectedSlot);

  // --- ruchy na boisku (każdy zawodnik może stanąć wszędzie – model pokaże, ile to kosztuje) ---
  function swapSlots(fromSlot, toSlot) {
    if (fromSlot === toSlot) return;
    setAssignment((previous) => {
      const next = { ...previous };
      const moving = next[fromSlot];
      if (next[toSlot]) next[fromSlot] = next[toSlot]; else delete next[fromSlot];
      if (moving) next[toSlot] = moving;
      return next;
    });
    setSelectedSlot(toSlot);
  }
  function putFromBench(player, slotNumber) {
    setAssignment((previous) => {
      const next = { ...previous };
      // jeśli zawodnik już stoi na boisku (np. wybrany z mapy pozycji) – zwalniamy jego stare miejsce
      for (const key of Object.keys(next)) if (next[key].player_id === player.player_id) delete next[key];
      next[slotNumber] = player;
      return next;
    });
    setPickedBench(null);
    setSelectedSlot(slotNumber);
  }
  function handleDrop(slotNumber, payload) {
    if (payload.startsWith("slot:")) swapSlots(Number(payload.slice(5)), slotNumber);
    else if (payload.startsWith("player:")) {
      const player = players.get(Number(payload.slice(7)));
      if (player) putFromBench(player, slotNumber);
    }
  }
  // kliknięcie = wybór zawodnika (statystyki po prawej, mapa pozycji na dole); zamiana – przeciąganiem
  // albo przyciskiem asystenta / kliknięciem pozycji na małym boisku
  function handleSelect(slotNumber) {
    setPickedBench(null);
    setSelectedSlot(selectedSlot === slotNumber ? null : slotNumber);
  }
  function pickBench(player) {
    setSelectedSlot(null);
    setPickedBench(pickedBench?.player_id === player.player_id ? null : player);
  }
  // przestawienie wybranego zawodnika na pozycję (z boiska – zamiana, z ławki – zmiana)
  function moveFocusTo(slotNumber) {
    if (selected?.player) swapSlots(selected.slot_number, slotNumber);
    else if (pickedBench) putFromBench(pickedBench, slotNumber);
  }

  // wybrany zawodnik: kliknięty na boisku albo na ławce
  const focusPlayer = selected?.player || pickedBench || null;
  // mapa pozycji na dole: wybrany, a na start najlepszy zawodnik XI
  const mapPlayer = focusPlayer || lineup.filter((slot) => slot.player).sort((a, b) => b.player.rating - a.player.rating)[0]?.player || null;
  const mapSlot = focusPlayer ? (selected?.player ? selected.slot_number : null)
    : lineup.find((slot) => slot.player?.player_id === mapPlayer?.player_id)?.slot_number ?? null;
  const advice = mapPlayer ? positionAdvice(mapPlayer, lineup, suitability, mapSlot, club.formation_name) : null;
  // małe boisko: ten sam zawodnik postawiony na każdej pozycji (ile by tam dał)
  const mapLineup = mapPlayer ? lineup.map((slot) => {
    const fit = suitability(mapPlayer.comparison_role_code, slot.slot_role);
    return { ...slot, player: { ...mapPlayer, suitability: fit, score: mapPlayer.rating * fit } };
  }) : [];
  const canMove = Boolean(focusPlayer);

  const average = total / 11;
  const versusBest = total - squad.data.objective;

  return (
    <div className="arena tactics-arena">
      <header className="arena-top">
        <div className="arena-club">
          <span className="arena-crest">{(squad.data.club_name || club.club_name).split(" ").map((word) => word[0]).join("").slice(0, 3)}</span>
          <div>
            <small>Taktyka · ustawienie</small>
            <h1>{squad.data.club_name || club.club_name}</h1>
            <span>Formacja {club.formation_name} · przeciągaj zawodników albo klikaj</span>
          </div>
        </div>
        <div className="arena-chips">
          <span><small>Średnio na pozycji</small><b>{formatNumber(average, 1)}</b></span>
          <span><small>Suma punktów</small><b>{formatNumber(total, 1)}</b></span>
          <span className={versusBest < -0.05 ? "is-bad" : "is-good"}><small>vs najlepsza XI</small>
            <b>{Math.abs(versusBest) < 0.05 ? "=" : formatNumber(versusBest, 1)}</b></span>
          <span className={weaker.length ? "is-warn" : "is-good"}><small>Słabiej na pozycji</small><b>{weaker.length}</b></span>
          <span className={wrong.length ? "is-bad" : "is-good"}><small>Nie gra tam</small><b>{wrong.length}</b></span>
          <button type="button" className="arena-btn is-primary" onClick={resetToBest}>Najlepsza XI</button>
        </div>
      </header>

      <div className="arena-main">
        {/* lewa kolumna: formacja i zasady kółek */}
        <aside className="arena-panel arena-team">
          <h2>Formacja</h2>
          <FormationPicker formations={formations.data} value={club.formation_name} onChange={(name) => updateClub({ formation_name: name })} />
          <div className="tactics-arena-legend">
            <h2>Kółko zawodnika</h2>
            <p><i className="tier-gold" /> 75+ pkt na pozycji</p>
            <p><i className="tier-silver" /> 60–74 pkt</p>
            <p><i className="tier-bronze" /> poniżej 60 pkt</p>
            <p><i className="tier-wrong" /> pozycja obca – 0 pkt</p>
            <p><em>90%</em> druga strona · <em>80%</em> pozycja sąsiednia</p>
          </div>
        </aside>

        {/* środek: boisko z kółkami, przeciąganie */}
        <section className="arena-stage">
          <p className="arena-hint"><MousePointerClick size={15} /> Kliknij zawodnika = statystyki · przeciągnij na innego = zamiana</p>
          <ArenaPitch formationName={club.formation_name} lineup={lineup} selectedSlot={selectedSlot}
                      onSelect={handleSelect} onDropOnSlot={handleDrop} />
        </section>

        {/* prawa kolumna: kliknięty zawodnik (boisko albo ławka) z jego statystykami; bez wyboru – ocena ustawienia */}
        <aside className="arena-panel arena-focus tactics-focus" aria-live="polite">
          {!focusPlayer && (
            <>
              <h2>Ocena ustawienia</h2>
              {wrong.length === 0 && weaker.length === 0 && <p className="arena-depth is-ok"><CheckCircle2 size={15} /> Wszyscy grają na swoich pozycjach.</p>}
              {wrong.map((slot) => (
                <p key={slot.slot_number} className="tactics-alert alert-red"><CircleX size={15} />
                  <span><b>{slot.player.full_name}</b> nie gra jako {slot.slot_label} – 0 pkt zamiast {formatNumber(slot.player.rating, 1)}.</span></p>
              ))}
              {weaker.map((slot) => (
                <p key={slot.slot_number} className="tactics-alert alert-sand"><AlertTriangle size={15} />
                  <span><b>{slot.player.full_name}</b> jako {slot.slot_label}: {Math.round(slot.player.suitability * 100)}% – traci {formatNumber(slot.player.rating - slot.player.score, 1)} pkt.</span></p>
              ))}
              <p className="arena-muted small">Kliknij zawodnika na boisku albo na ławce – zobaczysz jego statystyki, a na dole, gdzie zagra najlepiej.</p>
            </>
          )}
          {focusPlayer && (
            <FocusPlayer key={focusPlayer.player_id} player={focusPlayer} slot={selected?.player ? selected : null}
                         seasonId={club.season_id} clubId={club.club_id} onClose={() => { setSelectedSlot(null); setPickedBench(null); }} />
          )}
          {selected && !selected.player && (
            <div className="arena-focus-head"><small>{selected.slot_label}</small><h2>Pozycja wolna</h2>
              <span>Przeciągnij tu zawodnika z ławki.</span></div>
          )}
        </aside>
      </div>

      {/* rezerwowi jako kółka: kliknij = statystyki, przeciągnij na boisko = zmiana */}
      <section className="arena-panel arena-bench">
        <div className="arena-row-head">
          <h2>Rezerwowi · {bench.length}</h2>
          <span>{selected ? `Kółka pokazują punkty na pozycji: ${selected.slot_label}` : "Kliknij – statystyki · przeciągnij na boisko – zmiana"}</span>
        </div>
        <div className="arena-bench-row">
          {bench.map((player) => {
            const fit = selected ? suitability(player.comparison_role_code, selected.slot_role) : 1;
            return (
              <div key={player.player_id} className="arena-bench-item" draggable
                   onDragStart={(event) => event.dataTransfer.setData("text/plain", `player:${player.player_id}`)}
                   title={`${player.full_name} · ${ROLE_NAME[player.comparison_role_code]} · ${player.age ?? "?"} lat · ${formatNumber(player.minutes)} min`}>
                <ArenaToken player={player} slotRole={player.comparison_role_code} score={selected ? player.rating * fit : player.rating} fit={fit}
                            active={pickedBench?.player_id === player.player_id} onClick={() => pickBench(player)} />
              </div>
            );
          })}
        </div>
      </section>

      {/* gdzie zagra wybrany zawodnik: mała mapa pozycji, ranking ról i asystent */}
      {advice && (
        <section className="arena-panel tactics-where">
          <div className="arena-row-head">
            <h2>Gdzie zagra: {mapPlayer.full_name}</h2>
            <span>{focusPlayer ? "punkty = ocena × przydatność na pozycji" : "na start najlepszy zawodnik XI – kliknij innego"}</span>
          </div>
          <div className="tactics-where-body">
            <div className="tactics-where-map">
              <ArenaPitch compact formationName={club.formation_name} lineup={mapLineup} selectedSlot={mapSlot}
                          onSelect={canMove ? moveFocusTo : undefined}
                          slotLabel={(slot) => `${slot.slot_label}: ${formatNumber(slot.player.score, 1)} pkt (${Math.round(slot.player.suitability * 100)}%)`} />
              <small>{canMove ? "Kliknij pozycję, żeby go tam ustawić" : "Obręcz = ile dałby na tej pozycji"}</small>
            </div>

            <ol className="tactics-roles">
              {advice.roles.map((item) => (
                <li key={item.role} className={item.fit === 1 ? "is-best" : item.fit > 0 ? "is-alt" : "is-none"}>
                  <span className="tactics-roles-tag">{roleShort(item.role)}</span>
                  <span className="tactics-roles-name">{ROLE_NAME[item.role]}</span>
                  <i><b style={{ width: `${item.fit * 100}%` }} /></i>
                  <em>{item.fit > 0 ? `${formatNumber(item.points, 1)} pkt` : "nie gra"}</em>
                </li>
              ))}
            </ol>

            <div className="tactics-assistant">
              <h3><Bot size={17} /> Asystent</h3>
              {advice.lines.map((line) => (
                <p key={line.text} className={`is-${line.tone}`}>
                  {line.text}
                  {line.move && canMove && (
                    <button type="button" className="arena-btn is-primary" onClick={() => moveFocusTo(line.move.slot.slot_number)}>
                      Ustaw jako {line.move.slot.slot_label} <ArrowRight size={14} /></button>
                  )}
                </p>
              ))}
            </div>
          </div>

          {/* pełna tabela przydatności (rysunek do 3.4.5) – zwinięta, żeby nie przytłaczać cyframi */}
          <details className="tactics-full-grid">
            <summary>Pełna tabela przydatności wszystkich ról (do pracy, rozdział 3.4)</summary>
            <div className="suit-grid" role="table" aria-label="Przydatność zawodnika na pozycji (%)">
              <div className="suit-row suit-columns" role="row">
                <span />
                {ROLE_ORDER.map((role) => <span key={role} title={ROLE_NAME[role]}>{roleShort(role)}</span>)}
              </div>
              {ROLE_ORDER.map((playerRole) => (
                <div key={playerRole} role="row" className={`suit-row ${mapPlayer.comparison_role_code === playerRole ? "is-current" : ""}`}>
                  <span className="suit-role"><b>{roleShort(playerRole)}</b>{ROLE_NAME[playerRole]}</span>
                  {ROLE_ORDER.map((slotRole) => {
                    const cell = value(playerRole, slotRole);
                    const tone = cell === 1 ? "s-100" : cell >= 0.9 ? "s-90" : cell > 0 ? "s-80" : "s-0";
                    return <span key={slotRole} className={`suit-cell ${tone}`}
                                 title={`${ROLE_NAME[playerRole]} jako ${ROLE_NAME[slotRole]}: ${Math.round(cell * 100)}%`}>
                      {cell > 0 ? Math.round(cell * 100) : ""}</span>;
                  })}
                </div>
              ))}
            </div>
          </details>
        </section>
      )}
    </div>
  );
}

// Panel wybranego zawodnika: duże kółko, liczby na tej pozycji i jego statystyki z oceny
// (kryteria roli: percentyl w roli i sezonie, wartość na 90 minut; korekty). Wszystko z API /players/{id}/ratings.
function FocusPlayer({ player, slot, seasonId, clubId, onClose }) {
  const ratings = useApiData(() => getPlayerRatings(player.player_id), [player.player_id]);
  const rows = ratings.data || [];
  const season = rows.find((row) => row.season_id === seasonId && row.club_id === clubId) || rows.find((row) => row.season_id === seasonId);
  const criteria = (season?.explanation || []).filter((item) => !item.is_adjustment);
  const adjustments = (season?.explanation || []).filter((item) => item.is_adjustment && item.contribution);
  const fit = slot ? player.suitability : 1;
  const fitInfo = fitLabel(fit);
  const fitTone = fit === 1 ? "" : fit ? "is-warn" : "is-bad";
  return (
    <>
      <ArenaToken player={player} slotRole={slot ? slot.slot_role : player.comparison_role_code}
                  score={slot ? player.score : player.rating} fit={fit} size="large" showName={false} />
      <div className="arena-focus-head">
        <small>{slot ? slot.slot_label : "Rezerwowy"}</small>
        <h2>{player.full_name}</h2>
        <span>{ROLE_NAME[player.comparison_role_code]} · {player.age ?? "?"} lat{season ? ` · ${formatNumber(season.minutes)} min` : ""}</span>
      </div>
      <div className="arena-focus-stats">
        <span><small>Ocena</small><b>{formatNumber(player.rating, 1)}</b></span>
        {slot ? (
          <>
            <span className={fitTone}><small>Dopasowanie</small><b>{fitInfo.text}</b></span>
            <span className={fitTone}><small>Pkt tutaj</small><b>{formatNumber(player.score, 1)}</b></span>
          </>
        ) : (
          <>
            <span><small>Wiek</small><b>{player.age ?? "–"}</b></span>
            <span><small>Minuty</small><b>{formatNumber(player.minutes)}</b></span>
          </>
        )}
      </div>
      {slot && fit > 0 && fit < 1 && <p className="tactics-alert alert-sand"><AlertTriangle size={15} /><span>{fitInfo.description}: traci {formatNumber(player.rating - player.score, 1)} pkt.</span></p>}
      {slot && fit === 0 && <p className="tactics-alert alert-red"><CircleX size={15} /><span>Nie gra na tej pozycji – w modelu daje tu 0 pkt.</span></p>}

      <div className="focus-stats">
        <small>Statystyki · percentyl w roli</small>
        {ratings.loading && <p className="arena-muted small">Wczytywanie…</p>}
        {criteria.map((item) => (
          <div key={item.criterion} className="focus-stat" title={`Wartość: ${formatStat(item)} · waga ${formatNumber(item.weight * 100)}% · wkład ${formatNumber(item.contribution, 1)} pkt`}>
            <span>{item.label.replace(" / 90", "")}</span>
            <i><b className={tierOf(item.percentile)} style={{ width: `${item.percentile ?? 0}%` }} /></i>
            <em>{item.percentile === null ? "–" : Math.round(item.percentile)}</em>
          </div>
        ))}
        {adjustments.map((item) => (
          <p key={item.criterion} className="focus-adjust">{item.label}: <b className={item.contribution >= 0 ? "is-ok" : "is-bad"}>
            {item.contribution >= 0 ? "+" : ""}{formatNumber(item.contribution, 1)}</b></p>
        ))}
        {!ratings.loading && !season && <p className="arena-muted small">Brak oceny w tym sezonie (poniżej 900 minut).</p>}
      </div>
      <div className="arena-actions">
        <Link className="arena-btn is-primary" to={`/players/${player.player_id}`}>Profil</Link>
        <button type="button" className="arena-btn" onClick={onClose}>Całe ustawienie</button>
      </div>
    </>
  );
}

const tierOf = (value) => (value == null ? "" : value >= 75 ? "is-gold" : value >= 50 ? "is-silver" : "is-bronze");
function formatStat(item) {
  if (item.value === null) return "–";
  return item.label.includes("%") ? `${formatNumber(item.value * 100, 1)}%` : formatNumber(item.value, 2);
}
