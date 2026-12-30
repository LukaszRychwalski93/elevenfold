"""Uruchamianie eksperymentów (rozdział 5) i zapis wyników do plików.

Każda seria tworzy folder data/experiments/<data_godzina>_<plan>/ z plikami:
- runs.csv        – jedno uruchomienie metody = jeden wiersz (seria H1/H2),
- stability.csv   – wszystkie powtórzenia metod losowych (seria H3),
- stability_summary.csv – każde zadanie × metoda: miary H3 z wartości celu (CV, rozstęp, najgorsza
                          luka) + informacyjnie liczba różnych składów i podobieństwo Jaccarda,
- stability_overview.csv – tabela zbiorcza H3: średnia i maksimum miar po zadaniach (do rozdziału 5),
- summary.csv     – średnie wyniki metod według rozmiaru rynku (do tabel w rozdziale 5),
- statistics_*.csv/json – testy statystyczne (Friedman, Wilcoxon z korektą Holma, tempo wzrostu czasu),
- weight_sensitivity.csv, weight_sensitivity_summary.csv – wrażliwość na wagi oceny (pytanie 3),
- model_variants.csv, model_variants_summary.csv – warianty modelu (ceny pesymistyczne, sprzedaż,
  limit wieku, ocena bez korekt): luka metod i podobieństwo optymalnego składu do wariantu bazowego,
- metadata.json   – plan, parametry metod, wersja danych i kodu, komputer (do rozdziału 5.1).
Wynik zależy tylko od planu, danych i seedów – ponowne uruchomienie daje te same wartości celu
(czasy działania naturalnie trochę się różnią).
"""
import json
import platform
import random
import sqlite3
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

from app.algorithms.experiments import statistics
from app.algorithms.experiments.metrics import (jaccard_similarity, optimality_gap_percent, stability_overview,
                                                stability_summary)
from app.algorithms.experiments.weight_sensitivity import perturbed_criteria
from app.algorithms.optimization.methods import METHODS, STOCHASTIC_METHODS, solve
from app.core import algorithm_parameters, config, experiment_plan
from app.core.market_prices import FEE_TO_VALUATION
from app.core.position_suitability import SUITABILITY_TABLE
from app.core.rating_adjustments import LEAGUE_RATING_OFFSET, PREVIOUS_SEASON_WEIGHT
from app.services.squad_problem_service import build_squad_problem, load_rated_players

EXPERIMENTS_DIRECTORY = config.DATA_DIRECTORY / "experiments"


def select_clubs(connection: sqlite3.Connection, season_id: int, clubs_per_competition: int) -> list[sqlite3.Row]:
    """Kluby do eksperymentów: w każdej lidze losowo `clubs_per_competition` (stały seed)."""
    rows = connection.execute("""
        SELECT clubs.club_id, clubs.short_name AS club_name, club_seasons.competition_id
        FROM club_seasons JOIN clubs USING (club_id)
        WHERE club_seasons.season_id = ? ORDER BY club_seasons.competition_id, clubs.club_id""", (season_id,)).fetchall()
    generator = random.Random(experiment_plan.CLUB_SELECTION_SEED)
    selected = []
    for competition_id in sorted({row["competition_id"] for row in rows}):
        clubs = [row for row in rows if row["competition_id"] == competition_id]
        selected.extend(generator.sample(clubs, min(clubs_per_competition, len(clubs))))
    return selected


def _run_row(problem, problem_info: dict, solution, optimum: float | None, upper_bound: float | None, series: str) -> dict:
    lineup_ids = sorted(problem.candidates[index].player_id for index in solution.assignment if index is not None)
    return {
        "series": series, **problem_info, "method": solution.method, "seed": solution.parameters.get("seed"),
        "status": solution.status, "is_feasible": solution.is_feasible, "objective": solution.objective,
        "optimum": optimum, "gap_percent": optimality_gap_percent(solution.objective, optimum) if solution.is_feasible else None,
        "upper_bound": upper_bound, "runtime_seconds": solution.runtime_seconds,
        "evaluated_variants": solution.evaluated_variants, "total_cost_eur": solution.total_cost_eur,
        "signings": solution.signings, "lineup_player_ids": " ".join(map(str, lineup_ids)),
    }


def environment_info(connection: sqlite3.Connection) -> dict:
    """Komputer, wersje i dane – do opisu środowiska eksperymentów (rozdział 5.1)."""
    def command(arguments):
        try:
            return subprocess.run(arguments, capture_output=True, text=True, timeout=5).stdout.strip() or None
        except (OSError, subprocess.SubprocessError):
            return None
    from importlib.metadata import version
    memory = command(["sysctl", "-n", "hw.memsize"])
    last_import = connection.execute("SELECT imported_at FROM import_runs ORDER BY import_run_id DESC LIMIT 1").fetchone()
    return {
        "processor": command(["sysctl", "-n", "machdep.cpu.brand_string"]) or platform.processor(),
        "cpu_count": command(["sysctl", "-n", "hw.ncpu"]),
        "memory_gb": round(int(memory) / 1024 ** 3, 1) if memory and memory.isdigit() else None,
        "system": platform.platform(),
        "python": sys.version.split()[0],
        "pandas": version("pandas"), "pulp": version("pulp"), "highspy": version("highspy"),
        "git_commit": command(["git", "-C", str(config.PROJECT_ROOT), "rev-parse", "--short", "HEAD"]),
        "database_imported_at": last_import["imported_at"] if last_import else None,
    }


def run_experiments(connection: sqlite3.Connection, plan_name: str = "full", output_directory: Path | None = None,
                    progress=print) -> Path:
    """Uruchamia serie H1/H2 i H3 według planu i zapisuje wyniki. Zwraca folder z wynikami."""
    plan = experiment_plan.PLANS[plan_name]
    season_id = experiment_plan.SEASON_ID
    stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    output_directory = Path(output_directory or EXPERIMENTS_DIRECTORY / f"{stamp}_{plan_name}")
    output_directory.mkdir(parents=True, exist_ok=True)

    rated = load_rated_players(connection, season_id)
    clubs = select_clubs(connection, season_id, plan["clubs_per_competition"])
    runs, stability_runs, stability_rows = [], [], []

    # --- serie H1 i H2: wszystkie metody, rosnący rozmiar rynku -------------------------
    problems = [(club, budget, signings, market_size) for club in clubs
                for budget, signings in plan["budget_variants"] for market_size in plan["market_sizes"]]
    for number, (club, budget, signings, market_size) in enumerate(problems, start=1):
        problem = build_squad_problem(connection, club["club_id"], season_id, experiment_plan.FORMATION_NAME,
                                      budget, signings, market_sample_size=market_size,
                                      sample_seed=experiment_plan.MARKET_SAMPLE_SEED, rated_players=rated)
        info = {
            "problem_id": number, "club_id": club["club_id"], "club_name": club["club_name"],
            "competition_id": club["competition_id"], "season_id": season_id,
            "formation": experiment_plan.FORMATION_NAME, "budget_eur": budget, "max_signings": signings,
            "market_size_requested": market_size if market_size is not None else "all",
            "own_players": sum(candidate.is_own_player for candidate in problem.candidates),
            "market_players": sum(not candidate.is_own_player for candidate in problem.candidates),
            "decision_variables": problem.size,
        }
        exact = solve("integer_programming", problem)
        optimum = exact.objective if exact.status == "completed" else None
        relaxation = solve("linear_relaxation", problem)
        upper_bound = relaxation.objective
        for method in METHODS:
            if method in STOCHASTIC_METHODS:          # metody losowe – kilka powtórzeń z różnym seedem
                for seed in plan.get("main_seeds", [experiment_plan.MAIN_SEED]):
                    runs.append(_run_row(problem, info, solve(method, problem, seed=seed), optimum, upper_bound, "H1_H2"))
                continue
            solution = exact if method == "integer_programming" else relaxation if method == "linear_relaxation" else (
                solve(method, problem))
            runs.append(_run_row(problem, info, solution, optimum, upper_bound, "H1_H2"))
        progress(f"[{number}/{len(problems)}] {problem.description} – optimum {optimum}")

        # --- seria H3: powtórzenia metod losowych na pełnym rynku -----------------------
        if market_size is None and (budget, signings) == _stability_variant(plan):
            ranking_objective = next(row["objective"] for row in runs
                                     if row["problem_id"] == number and row["method"] == "rating_ranking")
            for method in experiment_plan.STABILITY_METHODS:
                objectives, lineups = [], []
                for seed in plan["stability_seeds"]:
                    solution = solve(method, problem, seed=seed)
                    row = _run_row(problem, info, solution, optimum, upper_bound, "H3")
                    stability_runs.append(row)
                    objectives.append(solution.objective)
                    lineups.append(set(row["lineup_player_ids"].split()))
                stability_rows.append({**{key: info[key] for key in ("problem_id", "club_name", "competition_id",
                                                                     "budget_eur", "max_signings")},
                                       "method": method, "optimum": optimum,
                                       **stability_summary(objectives, lineups, optimum),
                                       "meets_cv_threshold": None,
                                       # informacyjnie: czy nawet najgorsze uruchomienie bije prosty ranking oceny
                                       "worst_beats_rating_ranking": min(objectives) > ranking_objective + 1e-9})
                stability_rows[-1]["meets_cv_threshold"] = (
                    stability_rows[-1]["coefficient_of_variation_percent"] <= experiment_plan.H3_CV_THRESHOLD_PERCENT)

    weight_rows = run_weight_sensitivity(connection, plan, clubs, rated, runs, progress)
    variant_rows = run_model_variants(connection, plan, clubs, rated, progress) if plan.get("model_variants") else []
    _save_results(output_directory, plan_name, plan, connection, runs, stability_runs, stability_rows, weight_rows,
                  variant_rows)
    progress(f"Wyniki zapisane w: {output_directory}")
    return output_directory


def run_weight_sensitivity(connection, plan: dict, clubs, rated, runs: list[dict], progress) -> list[dict]:
    """Pytanie badawcze 3: te same zadania (pełny rynek) przy zaburzonych wagach oceny – wszystkie metody."""
    season_id = experiment_plan.SEASON_ID
    budget, signings = _stability_variant(plan)
    base_lineups = {row["club_id"]: set(row["lineup_player_ids"].split()) for row in runs
                    if row["method"] == "integer_programming" and row["market_size_requested"] == "all"
                    and (row["budget_eur"], row["max_signings"]) == (budget, signings)}
    rows = []
    for weight_seed in plan.get("weight_seeds", []):
        criteria = perturbed_criteria(weight_seed, experiment_plan.WEIGHT_PERTURBATION_SPREAD)
        perturbed = load_rated_players(connection, season_id, criteria)
        merged = rated[["player_id", "club_id", "rating"]].merge(perturbed[["player_id", "club_id", "rating"]],
                                                                  on=["player_id", "club_id"], suffixes=("", "_new"))
        rating_correlation = round(float(merged["rating"].corr(merged["rating_new"], method="spearman")), 4)
        for club in clubs:
            problem = build_squad_problem(connection, club["club_id"], season_id, experiment_plan.FORMATION_NAME,
                                          budget, signings, rated_players=perturbed)
            exact = solve("integer_programming", problem)
            optimum = exact.objective if exact.status == "completed" else None
            exact_lineup = {str(problem.candidates[index].player_id) for index in exact.assignment if index is not None}
            for method in METHODS:
                if method == "linear_relaxation":
                    continue
                solution = exact if method == "integer_programming" else (
                    solve(method, problem, seed=experiment_plan.MAIN_SEED) if method in STOCHASTIC_METHODS else solve(method, problem))
                rows.append({"weight_seed": weight_seed, "club_id": club["club_id"], "club_name": club["club_name"],
                             "method": method, "objective": solution.objective, "optimum": optimum,
                             "gap_percent": optimality_gap_percent(solution.objective, optimum) if solution.is_feasible else None,
                             "is_feasible": solution.is_feasible, "rating_spearman_vs_base": rating_correlation,
                             # czy przy innych wagach optymalny skład jest podobny do składu przy wagach bazowych
                             "optimal_lineup_jaccard_vs_base": round(jaccard_similarity(exact_lineup, base_lineups[club["club_id"]]), 4)
                             if club["club_id"] in base_lineups else None})
        progress(f"Wagi – zaburzenie {weight_seed}: korelacja ocen {rating_correlation}")
    return rows


def run_model_variants(connection, plan: dict, clubs, rated, progress) -> list[dict]:
    """Warianty modelu (experiment_plan.MODEL_VARIANTS) – wszystkie metody, metody losowe z kilkoma seedami."""
    season_id = experiment_plan.SEASON_ID
    budget, signings = _stability_variant(plan)
    unadjusted = None
    rows, base_lineups = [], {}
    for variant, options in experiment_plan.MODEL_VARIANTS.items():
        options = dict(options)
        players = rated
        if options.pop("adjustments", True) is False:
            unadjusted = unadjusted if unadjusted is not None else load_rated_players(connection, season_id, adjustments=False)
            players = unadjusted
        for club in clubs:
            problem = build_squad_problem(connection, club["club_id"], season_id, experiment_plan.FORMATION_NAME,
                                          budget, signings, rated_players=players, **options)
            exact = solve("integer_programming", problem)
            optimum = exact.objective if exact.is_feasible else None
            lineup = {problem.candidates[index].player_id for index in exact.assignment if index is not None}
            base_lineups.setdefault(club["club_id"], lineup)
            for method in METHODS:
                if method == "linear_relaxation":
                    continue
                seeds = plan.get("main_seeds", [experiment_plan.MAIN_SEED]) if method in STOCHASTIC_METHODS else [None]
                for seed in seeds:
                    solution = exact if method == "integer_programming" else (
                        solve(method, problem, seed=seed) if seed is not None else solve(method, problem))
                    rows.append({"variant": variant, "club_id": club["club_id"], "club_name": club["club_name"],
                                 "method": method, "seed": seed, "objective": solution.objective, "optimum": optimum,
                                 "gap_percent": optimality_gap_percent(solution.objective, optimum) if solution.is_feasible else None,
                                 "is_feasible": solution.is_feasible, "runtime_seconds": solution.runtime_seconds,
                                 "total_cost_eur": solution.total_cost_eur, "sale_revenue_eur": solution.sale_revenue_eur,
                                 "sales": len(solution.sold), "signings": solution.signings,
                                 # jak bardzo optymalny skład różni się od wariantu bazowego (1 = ten sam)
                                 "optimal_lineup_jaccard_vs_base": round(jaccard_similarity(lineup, base_lineups[club["club_id"]]), 4)})
        progress(f"Wariant modelu {variant}: gotowe")
    return rows


def summarize_model_variants(rows: pd.DataFrame) -> pd.DataFrame:
    if rows.empty:
        return rows
    return (rows.groupby(["variant", "method"], sort=False)
            .agg(runs=("objective", "size"), feasible_share=("is_feasible", "mean"),
                 mean_gap_percent=("gap_percent", "mean"), max_gap_percent=("gap_percent", "max"),
                 mean_optimum=("optimum", "mean"), mean_runtime_seconds=("runtime_seconds", "mean"),
                 mean_sale_revenue_eur=("sale_revenue_eur", "mean"),
                 mean_optimal_lineup_jaccard_vs_base=("optimal_lineup_jaccard_vs_base", "mean"))
            .round(4).reset_index())


def summarize_weight_sensitivity(rows: pd.DataFrame) -> pd.DataFrame:
    """Średnia luka metod przy zaburzonych wagach + czy kolejność metod się zmienia."""
    if rows.empty:
        return rows
    summary = (rows.groupby("method", sort=False)
               .agg(problems=("gap_percent", "size"), mean_gap_percent=("gap_percent", "mean"),
                    max_gap_percent=("gap_percent", "max"), feasible_share=("is_feasible", "mean"))
               .round(4).reset_index())
    # ranga metody w każdym zaburzeniu (1 = najmniejsza średnia luka) – stabilność kolejności metod
    ranks = (rows.groupby(["weight_seed", "method"])["gap_percent"].mean().unstack()
             .rank(axis=1, method="average"))
    summary["mean_rank"] = summary["method"].map(ranks.mean().round(3))
    summary["rank_min"] = summary["method"].map(ranks.min())
    summary["rank_max"] = summary["method"].map(ranks.max())
    summary["mean_rating_spearman"] = round(rows.drop_duplicates("weight_seed")["rating_spearman_vs_base"].mean(), 4)
    summary["mean_optimal_lineup_jaccard"] = round(rows.drop_duplicates(["weight_seed", "club_id"])
                                                   ["optimal_lineup_jaccard_vs_base"].mean(), 4)
    return summary


def save_statistics(directory: Path, runs_table: pd.DataFrame) -> None:
    """Testy statystyczne (rozdział 5.2.3) – na wynikach serii H1/H2."""
    alpha = experiment_plan.SIGNIFICANCE_LEVEL
    matrix = statistics.objective_matrix(runs_table)
    if len(matrix) < 2:
        return
    friedman = statistics.friedman_test(matrix)
    (directory / "statistics_friedman.json").write_text(json.dumps(friedman, ensure_ascii=False, indent=2), encoding="utf-8")
    statistics.h1_tests(matrix, alpha).to_csv(directory / "statistics_h1.csv", index=False)
    statistics.all_pairs_tests(matrix, alpha).to_csv(directory / "statistics_pairs.csv", index=False)
    scaling = statistics.runtime_scaling(runs_table)
    scaling.to_csv(directory / "statistics_runtime.csv", index=False)
    slope_tests = [statistics.slope_difference_test(scaling, "integer_programming", method)
                   for method in ("greedy", "genetic_algorithm", "simulated_annealing") if method in set(scaling["method"])]
    slope_table = pd.DataFrame(slope_tests)
    if not slope_table.empty:
        slope_table["p_value_holm"] = statistics.holm_correction(slope_table["p_value"].tolist())
        slope_table["significant"] = slope_table["p_value_holm"] < alpha
    slope_table.to_csv(directory / "statistics_runtime_slopes.csv", index=False)


def _stability_variant(plan: dict) -> tuple[int, int]:
    """Wariant budżetu do serii H3 – z planu „full”, a jeśli go nie ma w planie, pierwszy dostępny."""
    variant = experiment_plan.STABILITY_BUDGET_VARIANT
    return variant if variant in plan["budget_variants"] else plan["budget_variants"][0]


def summarize_runs(runs: pd.DataFrame) -> pd.DataFrame:
    """Średnie wyniki metod według rozmiaru rynku – tabela do rozdziału 5."""
    runs = runs.assign(is_optimal=runs["gap_percent"].fillna(1).abs() < 1e-6)
    return (runs.groupby(["market_size_requested", "method"], sort=False)
            .agg(problems=("problem_id", "nunique"), feasible_share=("is_feasible", "mean"),
                 optimal_share=("is_optimal", "mean"), mean_gap_percent=("gap_percent", "mean"),
                 max_gap_percent=("gap_percent", "max"), mean_runtime_seconds=("runtime_seconds", "mean"),
                 max_runtime_seconds=("runtime_seconds", "max"), mean_objective=("objective", "mean"),
                 mean_decision_variables=("decision_variables", "mean"))
            .round(4).reset_index())


def _save_results(directory: Path, plan_name: str, plan: dict, connection, runs, stability_runs, stability_rows,
                  weight_rows=(), variant_rows=()):
    runs_table = pd.DataFrame(runs)
    runs_table.to_csv(directory / "runs.csv", index=False)
    save_statistics(directory, runs_table)
    weight_table = pd.DataFrame(list(weight_rows))
    weight_table.to_csv(directory / "weight_sensitivity.csv", index=False)
    summarize_weight_sensitivity(weight_table).to_csv(directory / "weight_sensitivity_summary.csv", index=False)
    variant_table = pd.DataFrame(list(variant_rows))
    variant_table.to_csv(directory / "model_variants.csv", index=False)
    summarize_model_variants(variant_table).to_csv(directory / "model_variants_summary.csv", index=False)
    summarize_runs(runs_table).to_csv(directory / "summary.csv", index=False)
    pd.DataFrame(stability_runs).to_csv(directory / "stability.csv", index=False)
    pd.DataFrame(stability_rows).to_csv(directory / "stability_summary.csv", index=False)
    pd.DataFrame(stability_overview(stability_rows, experiment_plan.H3_CV_THRESHOLD_PERCENT,
                                    experiment_plan.H3_SENSITIVITY_THRESHOLDS)).to_csv(directory / "stability_overview.csv", index=False)
    metadata = {
        "plan_name": plan_name, "plan": plan, "season_id": experiment_plan.SEASON_ID,
        "formation": experiment_plan.FORMATION_NAME, "main_seed": experiment_plan.MAIN_SEED,
        "significance_level": experiment_plan.SIGNIFICANCE_LEVEL,
        "statistical_tests": "Friedman; Wilcoxon (pary) z korektą Holma; nachylenie log(czas)~log(zmienne)",
        "weight_perturbation_spread": experiment_plan.WEIGHT_PERTURBATION_SPREAD,
        "model_variants": experiment_plan.MODEL_VARIANTS,
        "rating_adjustments": {"league_rating_offset": LEAGUE_RATING_OFFSET, "previous_season_weight": PREVIOUS_SEASON_WEIGHT},
        "fee_to_valuation": FEE_TO_VALUATION,
        "market_sample_seed": experiment_plan.MARKET_SAMPLE_SEED,
        "club_selection_seed": experiment_plan.CLUB_SELECTION_SEED,
        "stability_methods": experiment_plan.STABILITY_METHODS,
        "stability_measure": "wartość celu: CV, rozstęp względem optimum, najgorsza luka (decyzja 9.12.2026)",
        "h3_cv_threshold_percent": experiment_plan.H3_CV_THRESHOLD_PERCENT,
        "h3_sensitivity_thresholds": experiment_plan.H3_SENSITIVITY_THRESHOLDS,
        "method_parameters": {
            "integer_programming": algorithm_parameters.INTEGER_PROGRAMMING,
            "genetic_algorithm": algorithm_parameters.GENETIC_ALGORITHM,
            "simulated_annealing": algorithm_parameters.SIMULATED_ANNEALING,
            "random_selection": algorithm_parameters.RANDOM_SELECTION,
            "constraint_penalty": algorithm_parameters.CONSTRAINT_PENALTY,
        },
        "position_suitability": {f"{first}->{second}": value for (first, second), value in sorted(SUITABILITY_TABLE.items())},
        "environment": environment_info(connection),
        "finished_at": datetime.now().isoformat(timespec="seconds"),
    }
    (directory / "metadata.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
