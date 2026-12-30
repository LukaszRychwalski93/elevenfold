// Scenariusze – zapisane uruchomienia optymalizacji: lista, szczegóły z wynikami metod, usuwanie.
import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import OptimizationResults from "../../components/OptimizationResults.jsx";
import PageHeader from "../../components/PageHeader.jsx";
import StatusState from "../../components/StatusState.jsx";
import useApiData from "../../hooks/useApiData.js";
import { deleteScenario, getScenario, getScenarios } from "../../services/optimizationService.js";
import { formatDate, formatMoney, formatNumber } from "../../utils/formatters.js";

export default function ScenariosPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const selectedId = searchParams.get("scenario_id");
  const [version, setVersion] = useState(0);   // zwiększamy po usunięciu, żeby odświeżyć listę
  const scenarios = useApiData(getScenarios, [version]);
  const scenario = useApiData(() => (selectedId ? getScenario(selectedId) : Promise.resolve(null)), [selectedId, version]);
  const [deleteError, setDeleteError] = useState(null);

  async function handleDelete(scenarioId) {
    if (!window.confirm("Usunąć scenariusz razem z wynikami wszystkich metod? Tego nie da się cofnąć.")) return;
    try {
      await deleteScenario(scenarioId);
      setDeleteError(null);
      setSearchParams({});
      setVersion((value) => value + 1);
    } catch (error) {
      setDeleteError(error);
    }
  }

  return (
    <>
      <PageHeader tag="Scenariusze" title="Zapisane warianty transferowe"
                  description="Każde uruchomienie optymalizacji to scenariusz: klub, sezon, formacja, budżet i wyniki wszystkich metod. Porównuj warianty, np. ten sam klub z różnym budżetem." />
      {deleteError && <StatusState kind="error" title="Nie udało się usunąć">{deleteError.message}</StatusState>}
      <section className="glass pad">
        {scenarios.loading && <StatusState kind="loading" />}
        {scenarios.error && <StatusState kind="error" title="Błąd wczytywania">{scenarios.error.message}</StatusState>}
        {scenarios.data?.length === 0 && <StatusState title="Brak scenariuszy">Uruchom optymalizację – wynik zapisze się tutaj.</StatusState>}
        {scenarios.data?.length > 0 && (
          <div className="scroll-x">
            <table className="table table-click">
              <thead><tr><th>Scenariusz</th><th>Utworzono</th><th className="num">Budżet</th><th className="num">Transfery (max)</th>
                <th className="num">Najlepszy wynik</th><th className="num">Metody</th><th /></tr></thead>
              <tbody>
                {scenarios.data.map((item) => (
                  <tr key={item.scenario_id} className={String(item.scenario_id) === selectedId ? "selected-row" : undefined}
                      onClick={() => setSearchParams({ scenario_id: item.scenario_id })}>
                    <td><b>{item.scenario_name}</b></td>
                    <td className="muted small">{formatDate(item.created_at)}</td>
                    <td className="num">{formatMoney(item.budget_eur)}</td>
                    <td className="num">{item.transfer_targets} ({item.max_signings})</td>
                    <td className="num">{formatNumber(item.best_objective, 1)}</td>
                    <td className="num">{item.runs}</td>
                    <td><button type="button" className="button button-small" onClick={(event) => { event.stopPropagation(); handleDelete(item.scenario_id); }}>Usuń</button></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
      {scenario.loading && selectedId && <StatusState kind="loading" />}
      {scenario.error && <StatusState kind="error" title="Nie udało się wczytać scenariusza">{scenario.error.message}</StatusState>}
      {scenario.data && (
        <>
          <section className="glass pad"><div className="section-title"><h3>{scenario.data.scenario_name}</h3></div>
            <p className="muted small">{scenario.data.description}</p></section>
          <OptimizationResults key={scenario.data.scenario_id} results={scenario.data.results} formationName={scenario.data.formation_name}
                               boardTarget={{ club_id: scenario.data.club_id, club_name: scenario.data.club_name,
                                 season_id: scenario.data.season_id, formation_name: scenario.data.formation_name }} />
        </>
      )}
    </>
  );
}
