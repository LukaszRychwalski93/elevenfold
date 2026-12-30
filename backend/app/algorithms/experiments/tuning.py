"""Strojenie parametrów GA i SA (rozdział 5) – przegląd siatki parametrów na zbiorze do strojenia.

Wynik: folder data/experiments/<data_godzina>_tuning/ z plikami
- tuning_runs.csv    – każde uruchomienie (metoda, parametry, zadanie, seed, luka, czas),
- tuning_summary.csv – średnia luka i czas dla każdego zestawu parametrów (posortowane),
- tuning_best.json   – najlepszy zestaw dla każdej metody + plan strojenia.
"""
import itertools
import json
from datetime import datetime
from pathlib import Path

import pandas as pd

from app.algorithms.experiments.metrics import optimality_gap_percent
from app.algorithms.experiments.runner import EXPERIMENTS_DIRECTORY, select_clubs
from app.algorithms.optimization.methods import solve
from app.core import tuning_plan
from app.services.squad_problem_service import build_squad_problem, load_rated_players


def genetic_configurations() -> list[dict]:
    configurations = []
    for values in itertools.product(*tuning_plan.GENETIC_GRID.values()):
        parameters = dict(zip(tuning_plan.GENETIC_GRID, values))
        parameters["generations"] = tuning_plan.EVALUATION_BUDGET // parameters["population_size"] - 1
        configurations.append(parameters)
    return configurations


def annealing_configurations() -> list[dict]:
    configurations = []
    iterations = tuning_plan.EVALUATION_BUDGET
    for values in itertools.product(*tuning_plan.ANNEALING_GRID.values()):
        grid = dict(zip(tuning_plan.ANNEALING_GRID, values))
        # T_końcowa = T_początkowa × współczynnik^kroki  →  współczynnik = (T_końcowa / T_początkowa)^(1/kroki)
        cooling_rate = (grid["final_temperature"] / grid["initial_temperature"]) ** (1 / iterations)
        configurations.append({"initial_temperature": grid["initial_temperature"], "cooling_rate": round(cooling_rate, 8),
                               "iterations": iterations, "swap_probability": grid["swap_probability"],
                               "final_temperature": grid["final_temperature"]})
    return configurations


def run_tuning(connection, output_directory: Path | None = None, progress=print) -> Path:
    stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    output_directory = Path(output_directory or EXPERIMENTS_DIRECTORY / f"{stamp}_tuning")
    output_directory.mkdir(parents=True, exist_ok=True)
    rated = load_rated_players(connection, tuning_plan.SEASON_ID)
    clubs = select_clubs(connection, tuning_plan.SEASON_ID, tuning_plan.CLUBS_PER_COMPETITION)
    configurations = [("genetic_algorithm", parameters) for parameters in genetic_configurations()] + \
                     [("simulated_annealing", parameters) for parameters in annealing_configurations()]
    rows = []
    problems = [(club, budget, signings) for club in clubs for budget, signings in tuning_plan.BUDGET_VARIANTS]
    for number, (club, budget, signings) in enumerate(problems, start=1):
        problem = build_squad_problem(connection, club["club_id"], tuning_plan.SEASON_ID, tuning_plan.FORMATION_NAME,
                                      budget, signings, rated_players=rated)
        optimum = solve("integer_programming", problem).objective
        for configuration_id, (method, parameters) in enumerate(configurations):
            method_parameters = {key: value for key, value in parameters.items() if key != "final_temperature"}
            for seed in tuning_plan.SEEDS:
                solution = solve(method, problem, seed=seed, **method_parameters)
                rows.append({"configuration_id": configuration_id, "method": method, **parameters,
                             "problem_id": number, "club_name": club["club_name"], "budget_eur": budget,
                             "max_signings": signings, "seed": seed, "is_feasible": solution.is_feasible,
                             "objective": solution.objective, "optimum": optimum,
                             "gap_percent": optimality_gap_percent(solution.objective, optimum) if solution.is_feasible else None,
                             "runtime_seconds": solution.runtime_seconds, "evaluated_variants": solution.evaluated_variants})
        progress(f"[{number}/{len(problems)}] {problem.description}")

    runs = pd.DataFrame(rows)
    runs.to_csv(output_directory / "tuning_runs.csv", index=False)
    summary = summarize_tuning(runs)
    summary.to_csv(output_directory / "tuning_summary.csv", index=False)
    best = {method: _clean(group.iloc[0].to_dict()) for method, group in summary.groupby("method", sort=False)}
    plan = {key: getattr(tuning_plan, key) for key in ("SEASON_ID", "FORMATION_NAME", "CLUBS_PER_COMPETITION",
            "CLUB_SELECTION_SEED", "BUDGET_VARIANTS", "SEEDS", "EVALUATION_BUDGET", "GENETIC_GRID", "ANNEALING_GRID")}
    (output_directory / "tuning_best.json").write_text(
        json.dumps({"best": best, "plan": plan, "clubs": [club["club_name"] for club in clubs]}, ensure_ascii=False, indent=2),
        encoding="utf-8")
    progress(f"Wyniki strojenia: {output_directory}")
    return output_directory


def summarize_tuning(runs: pd.DataFrame) -> pd.DataFrame:
    """Średnia luka i czas dla każdego zestawu parametrów; najlepsze na górze (w obrębie metody)."""
    parameter_columns = [column for column in runs.columns if column in (
        *tuning_plan.GENETIC_GRID, "generations", *tuning_plan.ANNEALING_GRID, "cooling_rate", "iterations")]
    summary = (runs.groupby(["method", "configuration_id"], sort=False)
               .agg(**{column: (column, "first") for column in parameter_columns},
                    runs=("gap_percent", "size"), feasible_share=("is_feasible", "mean"),
                    mean_gap_percent=("gap_percent", "mean"), max_gap_percent=("gap_percent", "max"),
                    optimal_share=("gap_percent", lambda gaps: (gaps.abs() < 1e-6).mean()),
                    mean_runtime_seconds=("runtime_seconds", "mean"))
               .reset_index())
    return summary.sort_values(["method", "mean_gap_percent", "mean_runtime_seconds"]).round(4).reset_index(drop=True)


def _clean(record: dict) -> dict:
    return {key: (None if pd.isna(value) else value.item() if hasattr(value, "item") else value)
            for key, value in record.items()}
