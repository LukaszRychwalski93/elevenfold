// Optymalizacja – algorytmy dobierają wzmocnienia dla „Mojego klubu” w budżecie i limicie transferów.
// Wygląd „Arena” (27.12.2026): trzy kroki „jak to działa”, proste ustawienia (reszta zwinięta), wynik jako plan
// transferów i porównanie algorytmów na paskach; wyniki badań (rozdział 5) zwinięte na dole.
// Ustawienia: budżet (suwak) i liczba transferów; wybór metod i seed – w „Ustawieniach zaawansowanych”.
// Każde uruchomienie zapisuje się jako scenariusz (moduł Scenariusze).
// „Realizm rynku”: ceny pesymistyczne, sprzedaż własnych zawodników, limit wieku; „Porównaj formacje” –
// która formacja daje najwięcej punktów przy tych samych ustawieniach.
import { useState } from "react";
import { Link } from "react-router-dom";
import ExperimentSummary from "../../components/ExperimentSummary.jsx";
import OptimizationResults from "../../components/OptimizationResults.jsx";
import StatusState from "../../components/StatusState.jsx";
import { useClub } from "../../context/ClubContext.jsx";
import useApiData from "../../hooks/useApiData.js";
import { compareFormations, getOptimizationMethods, runOptimization } from "../../services/optimizationService.js";
import { formatMoney, formatNumber } from "../../utils/formatters.js";

const MAX_BUDGET = 200;

export default function OptimizationPage() {
  const { club, setPickerOpen, updateClub } = useClub();
  const methods = useApiData(getOptimizationMethods, []);
  const [budgetMillions, setBudgetMillions] = useState(50);
  const [maxSignings, setMaxSignings] = useState(3);
  const [seed, setSeed] = useState(0);
  const [selectedMethods, setSelectedMethods] = useState(null);
  const [run, setRun] = useState({ loading: false, error: null, data: null });
  const [pessimistic, setPessimistic] = useState(false);
  const [maxSales, setMaxSales] = useState(0);
  const [ageLimit, setAgeLimit] = useState(null);       // null = bez limitu; liczba = max zawodników 30+
  const [formations, setFormations] = useState({ loading: false, error: null, data: null });

  const chosen = selectedMethods ?? (methods.data || []).map((method) => method.method);
  const toggle = (method) => setSelectedMethods(chosen.includes(method) ? chosen.filter((item) => item !== method) : [...chosen, method]);
  const seasonLabel = `${club.season_id}/${String(club.season_id + 1).slice(-2)}`;

  const realism = { price_scenario: pessimistic ? "pessimistic" : "valuation", max_sales: maxSales,
                    max_older_players: ageLimit, older_age: 30 };

  async function handleCompareFormations() {
    setFormations({ loading: true, error: null, data: null });
    try {
      const data = await compareFormations({ club_id: club.club_id, season_id: club.season_id,
        budget_eur: Math.round(budgetMillions * 1_000_000), max_signings: maxSignings, ...realism });
      setFormations({ loading: false, error: null, data });
    } catch (error) {
      setFormations({ loading: false, error, data: null });
    }
  }

  async function handleRun() {
    setRun({ loading: true, error: null, data: null });
    try {
      const data = await runOptimization({
        club_id: club.club_id, season_id: club.season_id, formation_name: club.formation_name,
        budget_eur: Math.round(budgetMillions * 1_000_000), max_signings: maxSignings, methods: chosen, seed, ...realism,
      });
      setRun({ loading: false, error: null, data });
    } catch (error) {
      setRun({ loading: false, error, data: null });
    }
  }

  return (
    <div className="arena opt-arena">
      <header className="arena-top">
        <div className="arena-club">
          <span className="arena-crest">{club.club_name.split(" ").map((word) => word[0]).join("").slice(0, 3)}</span>
          <div>
            <small>Optymalizacja · plan transferów</small>
            <h1>Najlepsze wzmocnienia w budżecie</h1>
            <span>{club.club_name} · {seasonLabel} · formacja {club.formation_name}</span>
          </div>
        </div>
        <div className="arena-chips">
          <button type="button" className="arena-btn" onClick={() => setPickerOpen(true)}>Zmień klub</button>
        </div>
      </header>

      {/* co robi ten ekran – trzy kroki zwykłym językiem */}
      <ol className="opt-steps">
        <li><b>1</b><span><strong>Ustawiasz zadanie</strong>budżet i ile zawodników możesz kupić</span></li>
        <li><b>2</b><span><strong>Algorytmy szukają</strong>najlepszej jedenastki z Twoich zawodników i kandydatów z rynku</span></li>
        <li><b>3</b><span><strong>Dostajesz plan</strong>kogo kupić, kogo zastąpi i ile punktów zyska drużyna</span></li>
      </ol>

      <section className="arena-panel opt-settings">
        <div className="opt-settings-main">
          <div>
            <span className="opt-label">Budżet transferowy</span>
            <div className="opt-budget"><b>{budgetMillions}</b><span>mln €</span></div>
            <input type="range" className="range-premium" min="0" max={MAX_BUDGET} step="5" value={budgetMillions}
                   aria-label="Budżet w milionach euro" style={{ "--fill": `${(budgetMillions / MAX_BUDGET) * 100}%` }}
                   onChange={(event) => setBudgetMillions(Number(event.target.value))} />
          </div>
          <div>
            <span className="opt-label">Maks. transferów</span>
            <div className="stepper">
              <button type="button" aria-label="Mniej" onClick={() => setMaxSignings(Math.max(0, maxSignings - 1))}>−</button>
              <b>{maxSignings}</b>
              <button type="button" aria-label="Więcej" onClick={() => setMaxSignings(Math.min(11, maxSignings + 1))}>+</button>
            </div>
          </div>
          <div className="opt-run">
            <button className="arena-btn is-primary" type="button" disabled={run.loading} onClick={handleRun}>
              {run.loading ? "Algorytmy liczą…" : "Znajdź najlepsze transfery"}
            </button>
            <button className="arena-btn" type="button" disabled={formations.loading} onClick={handleCompareFormations}>
              {formations.loading ? "Liczę formacje…" : "Która formacja najlepsza?"}
            </button>
          </div>
        </div>

        <details className="opt-more">
          <summary>Więcej ustawień – realizm rynku, metody, seed</summary>
          <div className="realism-grid">
            <div>
              <div className="small muted">Ceny transferów</div>
              <div className="chip-row">
                <button type="button" className="chip" aria-pressed={!pessimistic} onClick={() => setPessimistic(false)}>wycena</button>
                <button type="button" className="chip" aria-pressed={pessimistic} onClick={() => setPessimistic(true)}>pesymistyczne</button>
              </div>
              <p className="hint">Pesymistyczne = jak co czwarty kupujący z prawdziwych transferów (do 1,5× wyceny).</p>
            </div>
            <div>
              <div className="small muted">Sprzedaż własnych zawodników</div>
              <div className="stepper" style={{ marginTop: 6 }}>
                <button type="button" aria-label="Mniej sprzedaży" onClick={() => setMaxSales(Math.max(0, maxSales - 1))}>−</button>
                <b>{maxSales}</b>
                <button type="button" aria-label="Więcej sprzedaży" onClick={() => setMaxSales(Math.min(5, maxSales + 1))}>+</button>
              </div>
              <p className="hint">Najwyżej tylu zawodników spoza składu można sprzedać (typowa cena) – pieniądze idą na transfery.</p>
            </div>
            <div>
              <div className="small muted">Limit wieku (zawodnicy 30+ w XI)</div>
              <div className="chip-row">
                {[null, 1, 2, 3, 4].map((value) => (
                  <button key={String(value)} type="button" className="chip" aria-pressed={ageLimit === value}
                          onClick={() => setAgeLimit(value)}>{value === null ? "bez limitu" : `max ${value}`}</button>
                ))}
              </div>
              <p className="hint">Skład nie może mieć więcej zawodników w wieku 30 lat i starszych.</p>
            </div>
          </div>
          <div className="method-checks">
            {(methods.data || []).map((method) => (
              <label key={method.method}>
                <input type="checkbox" checked={chosen.includes(method.method)} disabled={method.method === "integer_programming"}
                       onChange={() => toggle(method.method)} />
                {method.label}
              </label>
            ))}
          </div>
          <label className="small">Ziarno losowania (seed) metod losowych:{" "}
            <input className="input" type="number" min="0" value={seed} style={{ width: 90, display: "inline-block" }}
                   onChange={(event) => setSeed(Math.max(0, Number(event.target.value) || 0))} /></label>
          <p className="hint">Metoda całkowitoliczbowa liczy się zawsze – daje optimum, do którego porównujemy pozostałe.</p>
        </details>
      </section>

      {formations.error && <StatusState kind="error" title="Nie udało się porównać formacji">{formations.error.message}</StatusState>}
      {formations.data && (
        <section className="arena-panel opt-formations">
          <div className="arena-row-head"><h2>Która formacja pasuje do kadry?</h2>
            <span>najlepszy skład z transferami przy tych samych ustawieniach</span></div>
          {(() => {
            const top = Math.max(...formations.data.map((row) => row.optimum || 0));
            return formations.data.map((row, index) => (
              <div key={row.formation_name} className={`opt-formation ${index === 0 ? "is-best" : ""}`}>
                <b>{row.formation_name}</b>
                <span className="opt-method-bar"><i><b className={index === 0 ? "is-best" : "is-ok"} style={{ width: `${top ? ((row.optimum || 0) / top) * 100 : 0}%` }} /></i>
                  <em>{row.optimum === null ? "–" : `${formatNumber(row.optimum, 1)} pkt`}</em></span>
                <span className="opt-formation-meta">{row.gain === null ? "" : `+${formatNumber(row.gain, 1)} · `}{row.signings} transf. · {formatMoney(row.total_cost_eur)}</span>
                {row.formation_name !== club.formation_name
                  ? <button type="button" className="arena-btn" onClick={() => updateClub({ formation_name: row.formation_name })}>Ustaw</button>
                  : <span className="opt-current">obecna</span>}
              </div>
            ));
          })()}
          <p className="opt-note">Różnice kilku punktów są w granicach dokładności oceny.</p>
        </section>
      )}

      {run.loading && <StatusState kind="loading" title="Algorytmy liczą… (do kilku sekund)" />}
      {run.error && <StatusState kind="error" title="Nie udało się uruchomić optymalizacji">{run.error.message}</StatusState>}
      {run.data && (
        <>
          <p className="opt-saved">Wynik zapisany jako scenariusz: <Link to={`/scenarios?scenario_id=${run.data.scenario_id}`}>{run.data.scenario_name} →</Link>
            <span> · przeszukano {formatNumber(run.data.market_players)} kandydatów z rynku</span></p>
          <OptimizationResults key={run.data.scenario_id} results={run.data.results} formationName={run.data.formation_name}
                               currentObjective={run.data.current_objective} currentLineup={run.data.current_lineup}
                               boardTarget={{ club_id: run.data.club_id, club_name: run.data.club_name,
                                 season_id: run.data.season_id, formation_name: run.data.formation_name }} />
        </>
      )}
      {!run.data && !run.loading && (
        <p className="opt-empty">Ustaw budżet i kliknij <b>„Znajdź najlepsze transfery”</b> – wynik pojawi się tutaj.</p>
      )}

      {/* wyniki badań – nie dotyczą wybranego klubu; zwinięte, żeby nie mylić */}
      <details className="arena-panel opt-research">
        <summary><b>Wyniki badań do pracy (rozdział 5)</b><span>średnio dla wielu klubów – nie dotyczy tylko Twojego klubu</span></summary>
        <ExperimentSummary />
      </details>
    </div>
  );
}
