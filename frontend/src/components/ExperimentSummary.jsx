// Wyniki ostatniej serii eksperymentów (rozdział 5) – tylko wyświetlanie plików z data/experiments/.
import useApiData from "../hooks/useApiData.js";
import { getLatestExperiment } from "../services/optimizationService.js";
import { formatNumber } from "../utils/formatters.js";
import StatusState from "./StatusState.jsx";

const LABELS = { integer_programming: "Całkowitoliczbowe", greedy: "Zachłanny", genetic_algorithm: "Genetyczny",
  simulated_annealing: "Wyżarzanie", rating_ranking: "Ranking oceny", value_ratio: "Ocena/cena", random_selection: "Losowy" };

export default function ExperimentSummary() {
  const experiment = useApiData(getLatestExperiment, []);
  if (experiment.loading) return <StatusState kind="loading" />;
  if (experiment.error) return <StatusState title="Brak wyników eksperymentów">{experiment.error.message}</StatusState>;

  const summary = experiment.data.summary.filter((row) => row.method !== "linear_relaxation");
  const sizes = [...new Set(summary.map((row) => String(row.market_size_requested)))];
  const cell = (method, size, key) => summary.find((row) => row.method === method && String(row.market_size_requested) === size)?.[key];
  const environment = experiment.data.metadata.environment || {};

  return (
    <>
      <p className="muted small" style={{ marginBottom: 12 }}>
        Seria {experiment.data.name}: {experiment.data.metadata.plan?.clubs_per_competition * 5} klubów, sezon {experiment.data.metadata.season_id}/
        {String(experiment.data.metadata.season_id + 1).slice(-2)}, formacja {experiment.data.metadata.formation}.
        Komputer: {environment.processor}, {environment.memory_gb} GB RAM.
      </p>
      <div className="scroll-x">
        <table className="table">
          <thead>
            <tr><th>Metoda</th>{sizes.map((size) => <th key={size} className="num">luka / czas – rynek {size === "all" ? "cały" : size}</th>)}</tr>
          </thead>
          <tbody>
            {Object.keys(LABELS).map((method) => (
              <tr key={method}>
                <td><b>{LABELS[method]}</b></td>
                {sizes.map((size) => (
                  <td key={size} className="num">{formatNumber(cell(method, size, "mean_gap_percent"), 2)}% ·{" "}
                    <span className="muted">{formatNumber(cell(method, size, "mean_runtime_seconds"), 3)} s</span></td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {experiment.data.stability_overview?.length > 0 && (
        <>
          <div className="section-title" style={{ marginTop: 18 }}><h3>Stabilność (H3) – wartość celu w 10 powtórzeniach z różnym seedem</h3></div>
          <div className="scroll-x">
            <table className="table">
              <thead><tr><th>Metoda</th><th className="num">Wsp. zmienności (śr. / maks.)</th>
                <th className="num">Rozstęp wyników, % optimum</th><th className="num">Najgorsza luka do optimum</th>
                <th className="num">Kluby z CV ≤ {formatNumber(experiment.data.stability_overview[0].cv_threshold_percent, 0)}%</th>
                <th>H3 wg przyjętej zasady</th><th className="num">Podobieństwo składów*</th></tr></thead>
              <tbody>
                {experiment.data.stability_overview.map((row) => (
                  <tr key={row.method}>
                    <td><b>{LABELS[row.method]}</b></td>
                    <td className="num">{formatNumber(row.coefficient_of_variation_percent_mean, 2)}% / {formatNumber(row.coefficient_of_variation_percent_max, 2)}%</td>
                    <td className="num">{formatNumber(row.range_percent_of_optimum_mean, 2)}% / {formatNumber(row.range_percent_of_optimum_max, 2)}%</td>
                    <td className="num">{formatNumber(row.worst_gap_percent_mean, 2)}% / {formatNumber(row.worst_gap_percent_max, 2)}%</td>
                    <td className="num"><b>{row.problems_meeting_threshold} / {row.problems}</b></td>
                    <td>{row.method === "random_selection" ? <span className="muted small">punkt odniesienia</span> : row.h3_by_rule}</td>
                    <td className="num muted">{formatNumber(row.mean_pairwise_jaccard_mean, 2)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="hint" style={{ marginTop: 8 }}>Wartości: średnia / maksimum po klubach. Stabilność mierzymy wartością celu
            (mniej = stabilniej). Próg: CV ≤ 2% (ok. 13 pkt – jeden wyraźnie słabszy zawodnik); wszystkie kluby – potwierdzona,
            większość – częściowo. *Podobieństwo składów (0–1) tylko informacyjnie – nie wchodzi do H3.</p>
        </>
      )}
      <p className="hint">Parametry GA i SA nastrojone na sezonie 2022/23 (inne dane niż eksperymenty). Nowa seria: scripts/experiments/run_experiments.py.</p>
    </>
  );
}
