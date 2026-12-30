"""Uruchamianie optymalizacji z aplikacji i scenariusze transferowe.

Jedno kliknięcie „Uruchom” = jeden scenariusz (klub, sezon, formacja, budżet, limit transferów)
+ uruchomienie wybranych metod. Wszystko zapisujemy w bazie (scenarios, optimization_runs,
optimization_run_players, scenario_players), żeby wynik można było obejrzeć później i porównać.
Obliczenia wykonują te same funkcje co eksperymenty – aplikacja nie ma własnej „wersji” algorytmów.
"""
import json
import sqlite3
from datetime import datetime

from app.algorithms.experiments.metrics import optimality_gap_percent
from app.algorithms.optimization.methods import METHODS, STOCHASTIC_METHODS, solve
from app.algorithms.optimization.squad_problem import evaluate_assignment
from app.services import rating_service
from app.services.squad_problem_service import build_squad_problem
from app.services.squad_service import best_own_lineup, lineup_rows

METHOD_LABELS = {
    "integer_programming": "Programowanie całkowitoliczbowe (optimum)",
    "linear_relaxation": "Relaksacja liniowa (górne ograniczenie)",
    "greedy": "Algorytm zachłanny",
    "genetic_algorithm": "Algorytm genetyczny",
    "simulated_annealing": "Symulowane wyżarzanie",
    "random_selection": "Wybór losowy (bazowa)",
    "rating_ranking": "Ranking oceny (bazowa)",
    "value_ratio": "Relacja ocena/cena (bazowa)",
}


class ScenarioNotFoundError(LookupError):
    """Nie ma scenariusza o podanym identyfikatorze."""


def available_methods() -> list[dict]:
    return [{"method": method, "label": METHOD_LABELS[method], "is_stochastic": method in STOCHASTIC_METHODS}
            for method in METHODS]


def _formation_slot_ids(connection, formation_name: str) -> tuple[int, dict[int, int]]:
    rows = connection.execute("""SELECT formations.formation_id, formation_slots.slot_number, formation_slots.formation_slot_id
                                 FROM formation_slots JOIN formations USING (formation_id)
                                 WHERE formations.formation_name = ?""", (formation_name,)).fetchall()
    if not rows:
        raise ValueError(f"Nie ma formacji {formation_name}")
    return rows[0]["formation_id"], {row["slot_number"]: row["formation_slot_id"] for row in rows}


def run_optimization(connection: sqlite3.Connection, club_id: int, season_id: int, formation_name: str,
                     budget_eur: int, max_signings: int, methods: list[str], seed: int = 0,
                     scenario_name: str | None = None, price_scenario: str = "valuation", max_sales: int = 0,
                     max_older_players: int | None = None, older_age: int = 30) -> dict:
    unknown = [method for method in methods if method not in METHODS]
    if unknown or not methods:
        raise ValueError(f"Nieznane metody: {unknown}" if unknown else "Wybierz co najmniej jedną metodę.")
    rated = rating_service.rated_season(connection, season_id)
    problem = build_squad_problem(connection, club_id, season_id, formation_name, budget_eur, max_signings,
                                  rated_players=rated[rated["rating"].notna()], price_scenario=price_scenario,
                                  max_sales=max_sales, max_older_players=max_older_players, older_age=older_age)
    current_assignment = best_own_lineup(problem)
    current_objective = evaluate_assignment(problem, current_assignment).objective
    formation_id, slot_ids = _formation_slot_ids(connection, formation_name)
    club_name = next(candidate.club_name for candidate in problem.candidates if candidate.is_own_player)
    import_run = connection.execute("SELECT MAX(import_run_id) FROM import_runs").fetchone()[0]

    # metoda dokładna zawsze liczona – daje optimum, do którego porównujemy pozostałe
    ordered = ["integer_programming"] + [method for method in methods if method != "integer_programming"]
    solutions = {method: solve(method, problem, seed=seed) if method in STOCHASTIC_METHODS else solve(method, problem)
                 for method in ordered}
    optimum = solutions["integer_programming"].objective if solutions["integer_programming"].is_feasible else None

    scenario_name = scenario_name or f"{club_name} {season_id}/{str(season_id + 1)[-2:]} – {formation_name}, " \
                                     f"{budget_eur / 1_000_000:g} mln €, {max_signings} transf."
    cursor = connection.execute("""
        INSERT INTO scenarios (scenario_name, description, club_id, season_id, formation_id, budget_eur, max_signings, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (scenario_name, problem.description, club_id, season_id, formation_id, budget_eur, max_signings,
         datetime.now().isoformat(sep=" ", timespec="seconds")))
    scenario_id = cursor.lastrowid

    results = []
    for method in ordered:
        solution = solutions[method]
        lineup = lineup_rows(problem, solution.assignment) if method != "linear_relaxation" else []
        gap = optimality_gap_percent(solution.objective, optimum) if solution.is_feasible else None
        details = {"lineup": lineup, "gap_percent": gap, "optimum": optimum,
                   "sales": solution.sales(problem), "sale_revenue_eur": solution.sale_revenue_eur,
                   **{key: value for key, value in solution.details.items() if not key.startswith("best_objective")}}
        status = solution.status if solution.status in ("completed", "time_limit", "failed", "no_feasible_solution") else "failed"
        run_cursor = connection.execute("""
            INSERT INTO optimization_runs (scenario_id, method, parameters_json, random_seed, import_run_id, duration_seconds,
                objective_value, total_cost_eur, signings_count, evaluated_variants, is_feasible, details_json, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (scenario_id, method, json.dumps(solution.parameters, ensure_ascii=False),
             solution.parameters.get("seed"), import_run, solution.runtime_seconds, solution.objective,
             solution.total_cost_eur, solution.signings, solution.evaluated_variants, int(solution.is_feasible),
             json.dumps(details, ensure_ascii=False), status))
        for row in lineup:
            if row["player"]:
                connection.execute("""INSERT INTO optimization_run_players (optimization_run_id, player_id, formation_slot_id)
                                      VALUES (?, ?, ?)""", (run_cursor.lastrowid, row["player"]["player_id"], slot_ids[row["slot_number"]]))
        results.append(_result_record(run_cursor.lastrowid, method, solution, lineup, gap, details))

    # skład scenariusza = optimum (albo najlepszy dopuszczalny wynik innej metody)
    best = max((result for result in results if result["is_feasible"]), key=lambda result: result["objective"], default=None)
    if best:
        for row in best["lineup"]:
            player = row["player"]
            if player:
                connection.execute("""INSERT INTO scenario_players (scenario_id, player_id, formation_slot_id, player_status, cost_eur)
                                      VALUES (?, ?, ?, ?, ?)""",
                                   (scenario_id, player["player_id"], slot_ids[row["slot_number"]],
                                    "transfer_target" if player["is_signing"] else "current_squad", player["cost_eur"]))
    connection.commit()
    return {
        "scenario_id": scenario_id, "scenario_name": scenario_name, "description": problem.description,
        "club_id": club_id, "club_name": club_name, "season_id": season_id, "formation_name": formation_name,
        "budget_eur": budget_eur, "max_signings": max_signings, "seed": seed,
        "options": {"price_scenario": price_scenario, "max_sales": max_sales,
                    "max_older_players": max_older_players, "older_age": older_age},
        "own_players": sum(candidate.is_own_player for candidate in problem.candidates),
        "market_players": sum(not candidate.is_own_player for candidate in problem.candidates),
        "decision_variables": problem.size,
        "current_lineup": lineup_rows(problem, current_assignment), "current_objective": current_objective,
        "optimum": optimum, "results": results,
    }


def _result_record(run_id, method, solution, lineup, gap, details) -> dict:
    return {
        "optimization_run_id": run_id, "method": method, "label": METHOD_LABELS[method], "status": solution.status,
        "is_feasible": solution.is_feasible, "objective": solution.objective, "gap_percent": gap,
        "total_cost_eur": solution.total_cost_eur, "signings": solution.signings,
        "runtime_seconds": solution.runtime_seconds, "evaluated_variants": solution.evaluated_variants,
        "violations": solution.violations, "upper_bound": details.get("upper_bound"), "lineup": lineup,
        "sales": details.get("sales", []), "sale_revenue_eur": details.get("sale_revenue_eur", 0),
    }


FORMATIONS = ["4-3-3", "4-2-3-1", "4-4-2", "3-5-2"]


def compare_formations(connection: sqlite3.Connection, club_id: int, season_id: int, budget_eur: int,
                       max_signings: int, **options) -> list[dict]:
    """Która formacja najlepiej pasuje do kadry: dla każdej formacji najlepsza XI z własnych zawodników
    i optimum z transferami (programowanie całkowitoliczbowe). Posortowane od najlepszego optimum."""
    rated = rating_service.rated_season(connection, season_id)
    rated = rated[rated["rating"].notna()]
    rows = []
    for formation_name in FORMATIONS:
        try:
            problem = build_squad_problem(connection, club_id, season_id, formation_name, budget_eur, max_signings,
                                          rated_players=rated, **options)
        except ValueError:
            continue
        current = evaluate_assignment(problem, best_own_lineup(problem))
        exact = solve("integer_programming", problem)
        rows.append({
            "formation_name": formation_name,
            "current_objective": current.objective if not current.violations.get("empty_slots") else None,
            "empty_slots_now": int(current.violations.get("empty_slots", 0)),
            "optimum": exact.objective if exact.is_feasible else None,
            "gain": round(exact.objective - current.objective, 2) if exact.is_feasible else None,
            "total_cost_eur": exact.total_cost_eur, "signings": exact.signings,
            "sale_revenue_eur": exact.sale_revenue_eur,
            "lineup": lineup_rows(problem, exact.assignment) if exact.is_feasible else [],
        })
    return sorted(rows, key=lambda row: -(row["optimum"] or 0))


def list_scenarios(connection: sqlite3.Connection) -> list[dict]:
    rows = connection.execute("""
        SELECT scenarios.*, clubs.short_name AS club_name, formations.formation_name,
               (SELECT COUNT(*) FROM optimization_runs WHERE optimization_runs.scenario_id = scenarios.scenario_id) AS runs,
               (SELECT MAX(objective_value) FROM optimization_runs
                WHERE optimization_runs.scenario_id = scenarios.scenario_id AND is_feasible = 1) AS best_objective,
               (SELECT COUNT(*) FROM scenario_players WHERE scenario_players.scenario_id = scenarios.scenario_id
                AND player_status = 'transfer_target') AS transfer_targets
        FROM scenarios LEFT JOIN clubs USING (club_id) LEFT JOIN formations USING (formation_id)
        ORDER BY scenarios.scenario_id DESC""").fetchall()
    return [dict(row) for row in rows]


def get_scenario(connection: sqlite3.Connection, scenario_id: int) -> dict:
    scenario = next((row for row in list_scenarios(connection) if row["scenario_id"] == scenario_id), None)
    if scenario is None:
        raise ScenarioNotFoundError(scenario_id)
    runs = connection.execute("SELECT * FROM optimization_runs WHERE scenario_id = ? ORDER BY optimization_run_id",
                              (scenario_id,)).fetchall()
    results = []
    for run in runs:
        details = json.loads(run["details_json"] or "{}")
        results.append({
            "optimization_run_id": run["optimization_run_id"], "method": run["method"], "label": METHOD_LABELS[run["method"]],
            "status": run["status"], "is_feasible": bool(run["is_feasible"]), "objective": run["objective_value"],
            "gap_percent": details.get("gap_percent"), "total_cost_eur": run["total_cost_eur"],
            "signings": run["signings_count"], "runtime_seconds": run["duration_seconds"],
            "evaluated_variants": run["evaluated_variants"], "upper_bound": details.get("upper_bound"),
            "lineup": details.get("lineup", []), "started_at": run["started_at"], "random_seed": run["random_seed"],
            "sales": details.get("sales", []), "sale_revenue_eur": details.get("sale_revenue_eur", 0),
        })
    return {**scenario, "results": results}


def delete_scenario(connection: sqlite3.Connection, scenario_id: int) -> None:
    deleted = connection.execute("DELETE FROM scenarios WHERE scenario_id = ?", (scenario_id,)).rowcount
    connection.commit()
    if not deleted:
        raise ScenarioNotFoundError(scenario_id)
