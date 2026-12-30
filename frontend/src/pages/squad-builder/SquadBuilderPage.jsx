// Budowanie składu – TABLICA TAKTYCZNA (wygląd „centrum dowodzenia” jak Gabinet, 27.12.2026).
// Przeciągaj zawodników z kadry na boisko i między pozycjami. Podczas przeciągania (albo po kliknięciu
// zawodnika) pozycje świecą: zielono – nominalna pozycja (100%), niebiesko – druga strona (90%),
// złoto – pozycja sąsiednia (80%); wygaszone – nie może tam grać. Punkty liczą się na żywo
// tą samą zasadą co w algorytmach: ocena × przydatność na pozycji.
// Kliknięcie pozycji pokazuje szczegóły i wzmocnienia z rynku, które można „przymierzyć”.
import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { MousePointerClick } from "lucide-react";
import FormationPicker from "../../components/FormationPicker.jsx";
import Pitch from "../../components/Pitch.jsx";
import PlayerAvatar, { ratingColor } from "../../components/PlayerAvatar.jsx";
import ScoreRing from "../../components/ScoreRing.jsx";
import StatusState from "../../components/StatusState.jsx";
import Toast from "../../components/Toast.jsx";
import { useClub } from "../../context/ClubContext.jsx";
import useApiData from "../../hooks/useApiData.js";
import { getRatingModel } from "../../services/ratingService.js";
import { getClubSquad, getFormations, getSlotUpgrades } from "../../services/squadService.js";
import { formatMoney, formatNumber } from "../../utils/formatters.js";
import { fitLabel, makeSuitability, ROLE_LINE, ROLE_NAME, roleShort } from "../../utils/roles.js";

const LINE_FILTERS = [["", "Wszyscy"], ["bramka", "Bramka"], ["obrona", "Obrona"], ["pomoc", "Pomoc"], ["atak", "Atak"]];
const UPGRADE_BUDGETS = [20, 50, 100];

export default function SquadBuilderPage() {
  const { club, updateClub, boardPreset, setBoardPreset } = useClub();
  const navigate = useNavigate();
  const squad = useApiData(() => getClubSquad(club.club_id, club.season_id, club.formation_name),
    [club.club_id, club.season_id, club.formation_name]);
  const model = useApiData(getRatingModel, []);
  const formations = useApiData(getFormations, []);
  const suitability = useMemo(() => makeSuitability(model.data), [model.data]);

  const [assignment, setAssignment] = useState({});       // {numer pozycji: zawodnik}
  const [signings, setSignings] = useState([]);           // „przymierzeni” zawodnicy z rynku
  const [selectedSlot, setSelectedSlot] = useState(null);
  // wybrany zawodnik do wstawienia stuknięciem (działa też na ekranie dotykowym): {player, fromSlot}
  const [selectedPlayer, setSelectedPlayer] = useState(null);
  const [draggedPlayer, setDraggedPlayer] = useState(null);
  const [lineFilter, setLineFilter] = useState("");
  const [upgradeBudget, setUpgradeBudget] = useState(50);
  const [toast, setToast] = useState(null);
  const closeToast = useCallback(() => setToast(null), []);

  // zawodnicy klubu z oceną (bez duplikatów) + przymierzeni z rynku
  const pool = useMemo(() => {
    const own = new Map();
    for (const player of squad.data?.players || []) {
      if (player.rating === null) continue;
      const current = own.get(player.player_id);
      if (!current || player.rating > current.rating) {
        own.set(player.player_id, { ...player, is_signing: false, cost_eur: 0, club_name: squad.data.club_name });
      }
    }
    return [...own.values(), ...signings];
  }, [squad.data, signings]);

  // stan początkowy: skład z Optymalizacji („Otwórz na tablicy”) albo najlepsza XI z własnych zawodników
  const resetToBest = useCallback(() => {
    if (!squad.data) return;
    const next = {};
    squad.data.lineup.forEach((slot) => { if (slot.player) next[slot.slot_number] = { ...slot.player }; });
    setAssignment(next);
    setSignings([]);
  }, [squad.data]);

  useEffect(() => {
    if (!squad.data) return;
    const preset = boardPreset;
    if (preset && preset.club_id === club.club_id && preset.season_id === club.season_id && preset.formation_name === club.formation_name) {
      const next = {};
      const presetSignings = [];
      preset.lineup.forEach((slot) => {
        if (!slot.player) return;
        next[slot.slot_number] = { ...slot.player };
        if (slot.player.is_signing) presetSignings.push({ ...slot.player });
      });
      setAssignment(next);
      setSignings(presetSignings);
      setBoardPreset(null);
      setToast("Skład z optymalizacji jest na tablicy – możesz go dalej zmieniać.");
    } else {
      resetToBest();
    }
    setSelectedSlot(null);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [squad.data]);

  const slots = squad.data?.lineup || [];
  const slotRole = (slotNumber) => slots.find((slot) => slot.slot_number === slotNumber)?.slot_role;
  const lineup = slots.map((slot) => {
    const player = assignment[slot.slot_number];
    if (!player) return { ...slot, player: null };
    const fit = suitability(player.role_code, slot.slot_role);
    return { ...slot, player: { ...player, suitability: fit, score: player.rating * fit } };
  });
  const onPitch = new Set(Object.values(assignment).map((player) => player.player_id));
  const total = lineup.reduce((sum, slot) => sum + (slot.player?.score || 0), 0);
  const boardSignings = lineup.filter((slot) => slot.player?.is_signing);
  const spent = boardSignings.reduce((sum, slot) => sum + slot.player.cost_eur, 0);
  const activePlayer = draggedPlayer || selectedPlayer?.player;
  const highlight = activePlayer ? Object.fromEntries(slots.map((slot) => [slot.slot_number, suitability(activePlayer.role_code, slot.slot_role)])) : null;

  // --- operacje na tablicy -------------------------------------------------------
  function placePlayer(player, slotNumber, fromSlot = null) {
    const targetRole = slotRole(slotNumber);
    if (suitability(player.role_code, targetRole) === 0) {
      setToast(`${player.full_name} (${ROLE_NAME[player.role_code]}) nie może grać jako ${ROLE_NAME[targetRole]}.`);
      return;
    }
    setAssignment((previous) => {
      const next = { ...previous };
      const occupant = next[slotNumber];
      // zawodnik mógł już stać gdzie indziej na boisku – zdejmujemy go stamtąd
      Object.keys(next).forEach((key) => { if (next[key].player_id === player.player_id) delete next[key]; });
      next[slotNumber] = player;
      // zamiana miejsc: dotychczasowy zawodnik idzie na zwolnioną pozycję, jeśli może tam grać
      if (occupant && occupant.player_id !== player.player_id && fromSlot !== null
          && suitability(occupant.role_code, slotRole(fromSlot)) > 0) {
        next[fromSlot] = occupant;
      }
      return next;
    });
    setSelectedPlayer(null);
    setSelectedSlot(slotNumber);
  }

  function handleDrop(slotNumber, payload) {
    setDraggedPlayer(null);
    if (payload.startsWith("slot:")) {
      const fromSlot = Number(payload.slice(5));
      if (fromSlot !== slotNumber && assignment[fromSlot]) placePlayer(assignment[fromSlot], slotNumber, fromSlot);
    } else if (payload.startsWith("player:")) {
      const player = pool.find((item) => String(item.player_id) === payload.slice(7));
      if (player) placePlayer(player, slotNumber);
    }
  }

  function removeFromPitch(slotNumber) {
    setAssignment((previous) => { const next = { ...previous }; delete next[slotNumber]; return next; });
  }

  function handleSlotClick(slot) {
    if (selectedPlayer) {
      if (selectedPlayer.fromSlot === slot.slot_number) setSelectedPlayer(null);
      else placePlayer(selectedPlayer.player, slot.slot_number, selectedPlayer.fromSlot);
    } else {
      setSelectedSlot(slot.slot_number === selectedSlot ? null : slot.slot_number);
    }
  }

  function tryOn(candidate) {
    const player = { ...candidate, is_signing: true };
    setSignings((previous) => (previous.some((item) => item.player_id === player.player_id) ? previous : [...previous, player]));
    placePlayer(player, selectedSlot);
    setToast(`Przymierzasz: ${player.full_name} za ${formatMoney(player.cost_eur)}.`);
  }

  const optimizeLink = "/optimization";
  const lines = ["obrona", "pomoc", "atak"].map((line) => {
    const values = lineup.filter((slot) => ROLE_LINE[slot.slot_role] === line && slot.player).map((slot) => slot.player.score);
    return [line, values.length ? values.reduce((a, b) => a + b, 0) / values.length : 0];
  });
  const bench = pool.filter((player) => !onPitch.has(player.player_id) && (!lineFilter || ROLE_LINE[player.role_code] === lineFilter))
    .sort((first, second) => second.rating - first.rating);
  const selected = lineup.find((slot) => slot.slot_number === selectedSlot);

  const filled = lineup.filter((slot) => slot.player).length;
  const delta = total - squad.data?.objective;

  return (
    <>
      {(squad.loading || model.loading) && <StatusState kind="loading" title="Wczytywanie kadry i ocen…" />}
      {squad.error && <StatusState kind="error" title="Nie udało się wczytać składu">{squad.error.message}</StatusState>}
      {squad.data && model.data && (
        <div className="command">
          {/* Górny pasek: siła XI na żywo, różnica do najlepszej XI, transfery na tablicy */}
          <header className="command-bar">
            <div className="command-club">
              <span className="club-crest">{(squad.data.club_name || club.club_name).split(" ").map((word) => word[0]).join("").slice(0, 3)}</span>
              <div>
                <small>Budowanie składu</small>
                <h1>{squad.data.club_name || club.club_name}</h1>
                <span className="muted small">Tablica taktyczna · {club.formation_name}</span>
              </div>
            </div>
            <div className="command-kpis">
              <div className="command-ring"><ScoreRing value={total / 11} label="śr. XI" size={78} stroke={7} /></div>
              <dl>
                <div><dt>Suma punktów</dt><dd>{formatNumber(total, 1)}</dd></div>
                <div><dt>vs najlepsza XI</dt>
                  <dd style={{ color: Math.abs(delta) < 0.05 ? undefined : delta > 0 ? "var(--teal)" : "var(--red)" }}>
                    {Math.abs(delta) < 0.05 ? "=" : `${delta > 0 ? "+" : ""}${formatNumber(delta, 1)}`}</dd></div>
                <div><dt>Transfery</dt><dd>{boardSignings.length}{boardSignings.length > 0 && <small className="kpi-sub"> · {formatMoney(spent)}</small>}</dd></div>
                <div><dt>Wolne pozycje</dt><dd style={{ color: filled < 11 ? "var(--red)" : "var(--teal)" }}>{11 - filled}</dd></div>
              </dl>
            </div>
            <div className="command-actions">
              <button type="button" className="button button-primary" onClick={() => navigate(optimizeLink)}>Optymalizuj transfery →</button>
            </div>
          </header>

          <div className="command-main builder-main">
            {/* Lewy panel: wybór formacji (wszystkie z bazy) i siła linii */}
            <aside className="command-side">
              <h2 className="command-heading">Formacja</h2>
              <FormationPicker formations={formations.data} value={club.formation_name}
                               onChange={(name) => updateClub({ formation_name: name })} />
              <h2 className="command-heading" style={{ marginTop: 8 }}>Siła linii</h2>
              <div className="line-panel">
                {lines.slice().reverse().map(([line, value]) => (
                  <div key={line} className="line-meter">
                    <div className="line-head"><span>{line}</span><b style={{ color: ratingColor(value) }}>{formatNumber(value, 1)}</b></div>
                    <div className="line-segments" aria-hidden="true">
                      {Array.from({ length: 10 }, (_, index) => (
                        <i key={index} style={index < Math.round(value / 10) ? { background: ratingColor(value), boxShadow: `0 0 8px ${ratingColor(value)}` } : undefined} />
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            </aside>

            {/* Środek: boisko z przeciąganiem */}
            <section className="builder-pitch">
              <div className="builder-toolbar">
                <div className="builder-legend">
                <span><i style={{ background: "var(--teal)" }} />nominalna 100%</span>
                <span><i style={{ background: "var(--sky)" }} />druga strona 90%</span>
                <span><i style={{ background: "var(--sand)" }} />sąsiednia 80%</span>
                <span><i className="ring-sand" />transfer</span>
                <span><b>!</b> poza pozycją</span>
                </div>
                <div className="pool-filters">
                  <button type="button" className="formation-chip" onClick={resetToBest}>Najlepsza XI</button>
                  <button type="button" className="formation-chip" onClick={() => setAssignment({})}>Wyczyść boisko</button>
                </div>
              </div>
              <Pitch formationName={club.formation_name} lineup={lineup} interactive selectedSlot={selectedSlot} highlight={highlight}
                     onSlotClick={handleSlotClick} onSlotDrop={handleDrop}
                     onTokenDragStart={(slot) => setDraggedPlayer(assignment[slot.slot_number])} onDragEnd={() => setDraggedPlayer(null)} />
            </section>

            {/* Prawy panel: wybrana pozycja i transfery do przymierzenia */}
            <aside className="command-side command-player">
              {!selected && (
                <div className="player-panel empty"><MousePointerClick size={28} />
                  <p>Kliknij pozycję na boisku – zobaczysz, skąd są punkty zawodnika i kogo z rynku można przymierzyć.</p></div>
              )}
              {selected && <SlotPanel key={selected.slot_number} slot={selected} club={club} budget={upgradeBudget} setBudget={setUpgradeBudget}
                                      onRemove={() => removeFromPitch(selected.slot_number)} onTryOn={tryOn} onPitch={onPitch}
                                      onMove={() => { setSelectedPlayer({ player: assignment[selected.slot_number], fromSlot: selected.slot_number });
                                        setToast("Stuknij pozycję, na którą ma przejść zawodnik (zajęta = zamiana miejsc)."); }} />}
            </aside>
          </div>

          {/* Kadra: karty zawodników do przeciągania; upuszczenie zawodnika z boiska tutaj = zejście z boiska */}
          <section className="pool-panel" onDragOver={(event) => event.preventDefault()}
                   onDrop={(event) => { const payload = event.dataTransfer.getData("text/plain"); setDraggedPlayer(null);
                     if (payload.startsWith("slot:")) removeFromPitch(Number(payload.slice(5))); }}>
            <div className="pool-head">
              <h2 className="command-heading">Kadra <span>{bench.length}</span></h2>
              <span className="muted small">{selected ? `Dopasowanie do: ${selected.slot_label}` : "Przeciągnij na boisko albo stuknij zawodnika, a potem pozycję"}</span>
              <div className="pool-filters">
                {LINE_FILTERS.map(([value, label]) => (
                  <button key={value} type="button" className={`formation-chip ${lineFilter === value ? "is-active" : ""}`} onClick={() => setLineFilter(value)}>{label}</button>
                ))}
              </div>
            </div>
            <div className="pool-grid">
              {bench.map((player) => {
                const fit = selected ? fitLabel(suitability(player.role_code, selected.slot_role)) : null;
                return (
                  <div key={player.player_id}
                       className={`pool-card ${selectedPlayer?.player.player_id === player.player_id ? "is-selected" : ""} ${player.is_signing ? "is-signing" : ""}`}
                       draggable onDragStart={(event) => { event.dataTransfer.setData("text/plain", `player:${player.player_id}`); setDraggedPlayer(player); }}
                       onDragEnd={() => setDraggedPlayer(null)}
                       onClick={() => setSelectedPlayer(selectedPlayer?.player.player_id === player.player_id ? null : { player, fromSlot: null })}
                       title="Przeciągnij na boisko albo stuknij, a potem stuknij pozycję">
                    <PlayerAvatar fullName={player.full_name} rating={player.rating} />
                    <span className="pool-text">
                      <b>{player.full_name}</b>
                      <small><span className="pool-role">{roleShort(player.role_code)}</span>
                        {player.is_signing ? `transfer · ${formatMoney(player.cost_eur)}` : `${player.age ?? "?"} lat · ${formatNumber(player.minutes)} min`}</small>
                    </span>
                    {fit && <span className={`fit-badge ${fit.tone}`} title={fit.description}>{fit.text}</span>}
                    <em style={{ color: ratingColor(player.rating) }}>{Math.round(player.rating)}</em>
                  </div>
                );
              })}
              {bench.length === 0 && <p className="muted small">Wszyscy zawodnicy z tej linii są na boisku.</p>}
            </div>
            <p className="hint">Zawodnik z boiska przeciągnięty tutaj schodzi z boiska. Pokazujemy zawodników z min. 900 minutami w sezonie (tylko oni mają ocenę).</p>
          </section>
        </div>
      )}
      <Toast message={toast} onClose={closeToast} />
    </>
  );
}

function SlotPanel({ slot, club, budget, setBudget, onRemove, onTryOn, onPitch, onMove }) {
  const upgrades = useApiData(() => getSlotUpgrades(club.club_id, club.season_id, club.formation_name, slot.slot_number, budget * 1_000_000),
    [club.club_id, club.season_id, club.formation_name, slot.slot_number, budget]);
  const player = slot.player;
  const fit = player ? fitLabel(player.suitability) : null;
  return (
    <div className="player-panel">
      <div className="pp-head">
        {player ? <PlayerAvatar fullName={player.full_name} rating={player.rating} size="xl" /> : <span className="avatar avatar-xl"><span>+</span></span>}
        <div>
          <small className="pp-role">{slot.slot_label}</small>
          <h3>{player ? player.full_name : "Pozycja wolna"}</h3>
          {player && <span className="muted small">{ROLE_NAME[player.role_code]} · {player.age ?? "?"} lat{player.is_signing ? ` · ${player.club_name}` : ""}</span>}
        </div>
      </div>
      {player && (
        <>
          <div className="pp-stats">
            <div className="pp-stat"><small>Ocena</small><b style={{ color: ratingColor(player.rating) }}>{formatNumber(player.rating, 0)}</b></div>
            <div className="pp-stat"><small>Pkt na pozycji</small><b style={{ color: ratingColor(player.score) }}>{formatNumber(player.score, 1)}</b></div>
            <div className="pp-stat"><small>Dopasowanie</small><b style={{ color: player.suitability < 1 ? "var(--sand)" : "var(--teal)" }}>{fit.text}</b></div>
          </div>
          <p className={player.suitability < 1 ? "pp-warn small" : "pp-ok small"}>
            {player.suitability < 1 ? `Gra poza nominalną pozycją (${fit.description}) – liczymy ${fit.text} oceny.` : "Nominalna pozycja – pełna ocena."}</p>
          <div className="pp-buttons">
            <Link className="button button-small" to={`/players/${player.player_id}`}>Profil</Link>
            <button type="button" className="button button-small" onClick={onMove}>Przestaw</button>
            <button type="button" className="button button-small" onClick={onRemove}>Zdejmij</button>
          </div>
        </>
      )}
      <div className="pp-section">
        <div className="pp-section-head"><h4>Przymierz z rynku</h4>
          <div className="pool-filters">{UPGRADE_BUDGETS.map((value) => (
            <button key={value} type="button" className={`formation-chip ${budget === value ? "is-active" : ""}`} onClick={() => setBudget(value)}>≤ {value} mln</button>))}</div>
        </div>
        {upgrades.loading && <p className="muted small">Szukanie kandydatów…</p>}
        <div className="market-list">
          {upgrades.data?.candidates.map((candidate) => {
            const gain = candidate.score - (player?.score || 0);
            return (
              <div key={candidate.player_id} className="market-card">
                <PlayerAvatar fullName={candidate.full_name} rating={candidate.rating} size="small" />
                <span className="market-text">
                  <Link className="player-link" to={`/players/${candidate.player_id}`}>{candidate.full_name}</Link>
                  <small>{candidate.club_name} · {formatMoney(candidate.cost_eur)}{candidate.suitability < 1 ? ` · ×${candidate.suitability}` : ""}</small>
                </span>
                <span className="market-gain" style={{ color: gain > 0 ? "var(--teal)" : "var(--sand)" }}>{gain > 0 ? "+" : ""}{formatNumber(gain, 1)}</span>
                <button type="button" className="button button-small" disabled={onPitch.has(candidate.player_id)} onClick={() => onTryOn(candidate)}>Przymierz</button>
              </div>
            );
          })}
        </div>
        {upgrades.data?.candidates.length === 0 && <p className="muted small">Brak kandydatów w tym budżecie.</p>}
        <p className="hint">Szybki podgląd jednej pozycji. Najlepszy zestaw transferów w budżecie liczy moduł Optymalizacja.</p>
      </div>
    </div>
  );
}
