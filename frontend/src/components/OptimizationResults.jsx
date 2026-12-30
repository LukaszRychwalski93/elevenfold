// Wyniki optymalizacji w czytelnej formie: werdykt jednym zdaniem, transfery jak tablica zmian w telewizji
// („schodzi → wchodzi → zysk”), skład na boisku z zyskiem przy nowych zawodnikach i „mapa algorytmów”
// (jakość wyniku ↔ czas działania) z podium metod (28.12.2026).
// Używane na ekranie Optymalizacja (świeży wynik) i Scenariusze (wynik zapisany w bazie). Liczby z API.
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowDown, ArrowRight, ArrowUp, Timer } from "lucide-react";
import { useClub } from "../context/ClubContext.jsx";
import ArenaPitch from "./ArenaPitch.jsx";
import ArenaToken from "./ArenaToken.jsx";
import MethodChart, { SHORT_NAME, formatTime } from "./MethodChart.jsx";
import { formatMoney, formatNumber } from "../utils/formatters.js";
import { ROLE_LINE, roleShort } from "../utils/roles.js";
import { FORMATION_SPOTS } from "../utils/formationLayout.js";

const LINE_ORDER = [["atak", "Atak"], ["pomoc", "Pomoc"], ["obrona", "Obrona"], ["bramka", "Bramka"]];

// Krótki opis metody zwykłym językiem (rozdział 4.3)
const METHOD_INFO = {
  integer_programming: { kind: "dokładna", text: "Solver matematyczny sprawdza wszystkie możliwości – zawsze najlepszy możliwy skład. Punkt odniesienia." },
  greedy: { kind: "optymalizacyjna", text: "Buduje skład krok po kroku, za każdym razem bierze najlepszy ruch w danej chwili. Szybki, ale nie cofa decyzji." },
  genetic_algorithm: { kind: "optymalizacyjna", text: "Jak ewolucja: populacja składów krzyżuje się i mutuje, przeżywają najlepsze." },
  simulated_annealing: { kind: "optymalizacyjna", text: "Losowo zmienia skład; na początku przyjmuje też gorsze ruchy, żeby nie utknąć w słabym rozwiązaniu." },
  random_selection: { kind: "bazowa", text: "Losowe transfery w budżecie – poziom „bez żadnej strategii”." },
  rating_ranking: { kind: "bazowa", text: "Kupuje najwyżej ocenianych zawodników, na ilu starczy budżetu." },
  value_ratio: { kind: "bazowa", text: "Kupuje zawodników z najlepszą relacją oceny do ceny." },
};

function verdict(result) {
  if (!result.is_feasible) return { tone: "bad", text: "łamie ograniczenia" };
  const share = 100 - (result.gap_percent ?? 0);
  if (result.gap_percent === 0) return { tone: "best", text: "optimum" };
  if (share >= 98) return { tone: "good", text: "bardzo blisko" };
  if (share >= 90) return { tone: "ok", text: "blisko" };
  return { tone: "bad", text: "daleko" };
}

function plural(count, one, few, many) {
  if (count === 1) return one;
  return count % 10 >= 2 && count % 10 <= 4 && (count % 100 < 10 || count % 100 >= 20) ? few : many;
}

// `boardTarget` – {club_id, club_name, season_id, formation_name}: otwiera wybrany skład na tablicy taktycznej
// `currentLineup` – obecna najlepsza XI (z API optymalizacji), żeby pokazać, kogo zastępuje transfer
export default function OptimizationResults({ results, formationName, currentObjective, currentLineup, boardTarget }) {
  const { updateClub, setBoardPreset } = useClub();
  const navigate = useNavigate();
  const playable = results.filter((result) => result.method !== "linear_relaxation");
  const [selectedMethod, setSelectedMethod] = useState(playable[0]?.method);
  const selected = playable.find((result) => result.method === selectedMethod) || playable[0];
  const relaxation = results.find((result) => result.method === "linear_relaxation");
  if (!selected) return null;
  const transfers = selected.lineup.filter((slot) => slot.player?.is_signing);
  const previous = (slotNumber) => currentLineup?.find((slot) => slot.slot_number === slotNumber)?.player || null;
  const gain = currentObjective == null ? null : selected.objective - currentObjective;
  const best = Math.max(...playable.map((result) => result.objective));
  // % najlepszego wyniku dla każdej metody (do wykresu i podium) – tylko przeliczenie wyniku z API na procent
  const points = playable.map((result) => ({ ...result, share: result.objective && best ? (result.objective / best) * 100 : 0 }));
  const podium = [...points].sort((first, second) => (second.share - first.share) || (first.runtime_seconds - second.runtime_seconds));
  const kindOf = (method) => METHOD_INFO[method]?.kind || "";
  const badges = Object.fromEntries(transfers.map((slot) => {
    const out = previous(slot.slot_number);
    return [slot.slot_number, out ? `+${formatNumber(slot.player.score - out.score, 1)}` : "NOWY"];
  }));

  function openOnBoard() {
    updateClub({ club_id: boardTarget.club_id, club_name: boardTarget.club_name, season_id: boardTarget.season_id,
      formation_name: boardTarget.formation_name });
    setBoardPreset({ ...boardTarget, lineup: selected.lineup });
    navigate("/squad");
  }

  return (
    <>
      {/* werdykt jednym zdaniem */}
      <section className="arena-panel opt-verdict">
        <div>
          <small>Rekomendacja · {selected.label}</small>
          <h2>
            {transfers.length === 0 ? "Bez transferów – obecni zawodnicy to najlepszy wybór"
              : `Kup ${transfers.length} ${plural(transfers.length, "zawodnika", "zawodników", "zawodników")} za ${formatMoney(selected.total_cost_eur)}`}
          </h2>
          <p>{gain === null ? `Suma punktów składu: ${formatNumber(selected.objective, 1)}.`
            : <>Drużyna: <b>{formatNumber(currentObjective, 1)}</b> → <b>{formatNumber(selected.objective, 1)}</b> pkt
              {" "}(średnio {formatNumber(currentObjective / 11, 1)} → {formatNumber(selected.objective / 11, 1)} na pozycję).</>}</p>
        </div>
        {gain !== null && <div className="opt-gain"><b>+{formatNumber(gain, 1)}</b><span>pkt dla składu</span></div>}
      </section>

      <div className="opt-result">
        <section className="arena-panel opt-pitch">
          <div className="arena-row-head"><h2>Najlepsza XI po transferach</h2><span>złota plakietka = transfer i ile punktów daje na pozycji</span></div>
          <ArenaPitch formationName={formationName} lineup={selected.lineup} badges={badges} />
          {boardTarget && <button type="button" className="arena-btn" onClick={openOnBoard}>Otwórz na tablicy taktycznej <ArrowRight size={14} /></button>}
        </section>

        <section className="arena-panel opt-transfers">
          <div className="arena-row-head"><h2>Zmiany w składzie · {transfers.length}</h2><span>schodzi → wchodzi → zysk na pozycji</span></div>
          {transfers.length === 0 && <p className="arena-muted">Ta metoda nikogo nie kupiła – najwięcej punktów dają obecni zawodnicy.</p>}
          {transfers.map((slot) => {
            const out = previous(slot.slot_number);
            const slotGain = out ? slot.player.score - out.score : null;
            return (
              <article key={slot.slot_number} className="opt-swap">
                <small className="opt-swap-position">{slot.slot_label}</small>
                <div className="opt-swap-out">
                  {out ? <>
                    <ArenaToken player={out} slotRole={slot.slot_role} score={out.score} fit={out.suitability ?? 1} showName={false} />
                    <span><i><ArrowDown size={12} /> schodzi</i><b>{out.full_name}</b><em>{formatNumber(out.score, 1)} pkt</em></span>
                  </> : <span><i>wolne miejsce</i></span>}
                </div>
                <ArrowRight className="opt-swap-arrow" size={20} aria-hidden="true" />
                <div className="opt-swap-in">
                  <ArenaToken player={slot.player} slotRole={slot.slot_role} score={slot.player.score} fit={slot.player.suitability} showName={false} />
                  <span><i><ArrowUp size={12} /> wchodzi</i>
                    <Link to={`/players/${slot.player.player_id}`}>{slot.player.full_name}</Link>
                    <em>{slot.player.club_name} · {slot.player.age ?? "?"} lat</em></span>
                </div>
                <div className="opt-swap-cost">
                  <b>{formatMoney(slot.player.cost_eur)}</b>
                  {slot.player.price_range_eur && <small title="Przedział z prawdziwych transferów (1.–3. kwartyl kwota/wycena)">
                    realnie {formatMoney(slot.player.price_range_eur.low)}–{formatMoney(slot.player.price_range_eur.high)}</small>}
                </div>
                {slotGain !== null && <strong className={`opt-swap-gain ${slotGain >= 0 ? "is-up" : "is-down"}`}>
                  {slotGain >= 0 ? "+" : ""}{formatNumber(slotGain, 1)}<small>pkt</small></strong>}
              </article>
            );
          })}
          {selected.sales?.length > 0 && (
            <>
              <div className="arena-row-head opt-sales-head"><h2>Sprzedaże · {selected.sales.length}</h2><span>pieniądze powiększają budżet</span></div>
              {selected.sales.map((sale) => (
                <div key={sale.player_id} className="opt-sale">
                  <Link to={`/players/${sale.player_id}`}>{sale.player}</Link>
                  <span>{sale.role} · {sale.age ?? "?"} lat</span>
                  <b>+{formatMoney(sale.sale_value_eur)}</b>
                </div>
              ))}
            </>
          )}
          <div className="arena-row-head opt-xi-head"><h2>Najlepsza XI · linia po linii</h2><span>złota obwódka = transfer</span></div>
          <div className="opt-xi">
            {LINE_ORDER.map(([line, lineLabel]) => {
              // kolejność od lewej do prawej, jak na boisku
              const spots = FORMATION_SPOTS[formationName] || FORMATION_SPOTS["4-3-3"];
              const slots = selected.lineup.filter((slot) => ROLE_LINE[slot.slot_role] === line && slot.player)
                .sort((first, second) => (spots[first.slot_number - 1]?.[1] ?? 0) - (spots[second.slot_number - 1]?.[1] ?? 0));
              if (slots.length === 0) return null;
              return (
                <div key={line} className="opt-xi-line">
                  <small>{lineLabel}</small>
                  <div>
                    {slots.map((slot) => (
                      <Link key={slot.slot_number} to={`/players/${slot.player.player_id}`}
                            className={`opt-xi-player ${slot.player.is_signing ? "is-signing" : ""}`}>
                        <b>{formatNumber(slot.player.score, 0)}</b>
                        <span>{slot.player.full_name.split(" ").slice(-1)[0]}</span>
                        <em>{roleShort(slot.slot_role)}</em>
                      </Link>
                    ))}
                  </div>
                </div>
              );
            })}
          </div>
          <p className="opt-note">To podpowiedź oparta na danych i założeniach modelu (ocena z percentyli w roli, cena = wycena
            Transfermarkt), a nie pewna prawda sportowa.</p>
        </section>
      </div>

      {/* porównanie algorytmów: mapa jakość ↔ czas i podium – to jest sedno pracy (rozdział 5) */}
      <section className="arena-panel opt-methods">
        <div className="arena-row-head">
          <h2>Jak poradziły sobie algorytmy</h2>
          <span>to samo zadanie dla każdej metody · kliknij punkt albo wiersz, by zobaczyć jej skład</span>
        </div>
        <div className="opt-methods-grid">
          <div className="opt-chart">
            <MethodChart points={points} selectedMethod={selected.method} onSelect={setSelectedMethod} kindOf={kindOf} />
            <div className="opt-chart-legend">
              <span><i style={{ background: "var(--coral)" }} />dokładna</span>
              <span><i style={{ background: "var(--tier-gold)" }} />optymalizacyjna</span>
              <span><i style={{ background: "var(--ink-soft)" }} />bazowa</span>
              <span><i className="opt-chart-zone-key" />strefa 98–100%</span>
              <span className="opt-chart-hint">najlepiej: wysoko i po lewej (dobry wynik, szybko)</span>
            </div>
          </div>
          <ol className="opt-podium" aria-label="Ranking metod">
            {podium.map((result, index) => {
              const mark = verdict(result);
              return (
                <li key={result.method}>
                  <button type="button" className={`opt-podium-row ${result.method === selected.method ? "is-active" : ""}`}
                          onClick={() => setSelectedMethod(result.method)} aria-pressed={result.method === selected.method}>
                    <span className={`opt-podium-place place-${index + 1}`}>{index + 1}</span>
                    <span className="opt-podium-name"><b>{SHORT_NAME[result.method] || result.label}</b>
                      <small><i style={{ background: result.is_feasible ? (kindOf(result.method) === "dokładna" ? "var(--coral)"
                        : kindOf(result.method) === "bazowa" ? "var(--ink-soft)" : "var(--tier-gold)") : "var(--red)" }} />
                        {kindOf(result.method)} · <span className={`is-${mark.tone}`}>{mark.text}</span></small></span>
                    <span className="opt-podium-score"><b>{formatNumber(result.share, 1)}%</b>
                      <small><Timer size={11} /> {formatTime(result.runtime_seconds)}</small></span>
                  </button>
                </li>
              );
            })}
          </ol>
        </div>
        <p className="opt-method-about"><b>{selected.label}:</b> {METHOD_INFO[selected.method]?.text}</p>
        {relaxation && <p className="opt-note">Relaksacja liniowa to „sufit”: żaden skład nie przekroczy {formatNumber(relaxation.objective, 1)} pkt.
          Metoda całkowitoliczbowa daje najlepszy prawdziwy skład – pozostałe porównujemy do niej.</p>}
        <details className="opt-details">
          <summary>Szczegółowa tabela (do pracy)</summary>
          <div className="scroll-x">
            <table className="table">
              <thead><tr><th>Metoda</th><th className="num">Suma punktów</th><th className="num">Luka do optimum</th><th className="num">Koszt</th>
                <th className="num">Transfery</th><th className="num">Czas</th><th className="num">Sprawdzone warianty</th><th>Ograniczenia</th></tr></thead>
              <tbody>
                {playable.map((result) => (
                  <tr key={result.method}>
                    <td><b>{result.label}</b></td>
                    <td className="num">{formatNumber(result.objective, 1)}</td>
                    <td className="num">{result.gap_percent === null ? "–" : `${formatNumber(result.gap_percent, 2)}%`}</td>
                    <td className="num">{formatMoney(result.total_cost_eur)}</td>
                    <td className="num">{result.signings}</td>
                    <td className="num">{formatTime(result.runtime_seconds)}</td>
                    <td className="num">{result.evaluated_variants === null ? "solver" : formatNumber(result.evaluated_variants)}</td>
                    <td>{result.is_feasible ? "spełnione" : "niespełnione"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </details>
      </section>
    </>
  );
}

