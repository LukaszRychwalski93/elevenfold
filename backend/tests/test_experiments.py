"""Testy eksperymentów: metryki liczone ręcznie i mała seria zapisująca wyniki do plików."""
import json

import pandas as pd
import pytest

from app.algorithms.experiments import runner
from app.algorithms.experiments.metrics import mean_pairwise_jaccard, optimality_gap_percent, stability_summary
from app.core import experiment_plan

TINY_PLAN = {"clubs_per_competition": 1, "budget_variants": [(50_000_000, 3)], "market_sizes": [30, None],
             "stability_seeds": [0, 1], "main_seeds": [0, 1], "weight_seeds": [0], "model_variants": True}


def test_optimality_gap():
    assert optimality_gap_percent(90, 100) == 10.0
    assert optimality_gap_percent(100, 100) == 0.0
    assert optimality_gap_percent(None, 100) is None


def test_jaccard_stability():
    assert mean_pairwise_jaccard([{1, 2}, {1, 2}]) == 1.0
    assert mean_pairwise_jaccard([{1, 2}, {3, 4}]) == 0.0
    assert mean_pairwise_jaccard([{1, 2, 3}, {1, 2, 4}]) == 0.5        # 2 wspólnych / 4 różnych
    summary = stability_summary([10.0, 20.0], [{1}, {1}], optimum=25.0)
    assert summary["coefficient_of_variation_percent"] == pytest.approx(5 / 15 * 100, abs=1e-3)
    assert summary["range_percent_of_optimum"] == pytest.approx(40.0)
    assert summary["worst_gap_percent"] == pytest.approx(60.0) and summary["mean_gap_percent"] == pytest.approx(40.0)
    assert summary["objective_mean"] == 15.0 and summary["objective_std"] == 5.0 and summary["distinct_lineups"] == 1


@pytest.fixture(scope="module")
def tiny_experiment(built_database, tmp_path_factory):
    from app.database.connection import open_database_connection
    original = experiment_plan.PLANS.copy()
    experiment_plan.PLANS["tiny"] = TINY_PLAN
    connection = open_database_connection(built_database[0])
    try:
        directory = runner.run_experiments(connection, "tiny", tmp_path_factory.mktemp("experiment"), progress=lambda _: None)
        second = runner.run_experiments(connection, "tiny", tmp_path_factory.mktemp("experiment_again"), progress=lambda _: None)
    finally:
        connection.close()
        experiment_plan.PLANS.clear()
        experiment_plan.PLANS.update(original)
    return directory, second


def test_experiment_writes_all_files(tiny_experiment):
    directory, _ = tiny_experiment
    for name in ["runs.csv", "summary.csv", "stability.csv", "stability_summary.csv", "stability_overview.csv", "metadata.json"]:
        assert (directory / name).exists(), name
    metadata = json.loads((directory / "metadata.json").read_text(encoding="utf-8"))
    assert metadata["plan"]["market_sizes"] == [30, None]
    assert metadata["environment"]["python"] and "genetic_algorithm" in metadata["method_parameters"]


def test_experiment_results_are_consistent(tiny_experiment):
    runs = pd.read_csv(tiny_experiment[0] / "runs.csv")
    clubs = runs["club_id"].nunique()
    assert clubs == 5                                               # po 1 klubie z każdej ligi
    assert len(runs) == clubs * 2 * (5 + 3 * 2)                     # 2 rozmiary rynku × (5 metod + 3 losowe × 2 seedy)
    exact = runs[runs["method"] == "integer_programming"]
    assert (exact["gap_percent"] == 0).all() and exact["is_feasible"].all()
    feasible = runs[runs["is_feasible"]]
    assert (feasible["objective"] <= feasible["optimum"] + 1e-6).all()
    assert (feasible["total_cost_eur"] <= feasible["budget_eur"]).all()
    small = runs[runs["market_size_requested"] == "30"]
    assert (small["market_players"] == 30).all()


def test_stability_series(tiny_experiment):
    stability = pd.read_csv(tiny_experiment[0] / "stability.csv")
    assert set(stability["method"]) == set(experiment_plan.STABILITY_METHODS)
    assert len(stability) == 5 * len(experiment_plan.STABILITY_METHODS) * 2   # 5 klubów × 3 metody × 2 seedy


def test_experiment_is_repeatable(tiny_experiment):
    """Ten sam plan, dane i seedy -> te same wartości celu (czasy mogą się różnić)."""
    first, second = (pd.read_csv(directory / "runs.csv") for directory in tiny_experiment)
    assert first["objective"].tolist() == second["objective"].tolist()
    assert first["lineup_player_ids"].fillna("").tolist() == second["lineup_player_ids"].fillna("").tolist()


def test_stability_overview_measures_objective(tiny_experiment):
    """H3 mierzona wartością celu: CV i rozstęp ≥ 0, najgorsza luka ≥ średniej luki."""
    overview = pd.read_csv(tiny_experiment[0] / "stability_overview.csv")
    assert set(overview["method"]) == set(experiment_plan.STABILITY_METHODS)
    assert (overview["coefficient_of_variation_percent_mean"] >= 0).all()
    assert (overview["worst_gap_percent_max"] >= overview["mean_gap_percent_mean"] - 1e-9).all()


def test_h3_rule_and_threshold_counts():
    from app.algorithms.experiments.metrics import h3_rule, stability_overview
    assert h3_rule(1.0) == "potwierdzona" and h3_rule(0.7) == "częściowo potwierdzona" and h3_rule(0.5) == "niepotwierdzona"
    rows = [{"method": "m", "coefficient_of_variation_percent": cv, "range_percent_of_optimum": 1, "mean_gap_percent": 1,
             "worst_gap_percent": 2, "objective_std": 1, "mean_pairwise_jaccard": 0.5, "worst_beats_rating_ranking": cv < 2}
            for cv in (0.5, 1.5, 2.5)]
    record = stability_overview(rows, 2.0, [1.0, 2.0, 3.0])[0]
    assert record["problems_meeting_threshold"] == 2 and record["h3_by_rule"] == "częściowo potwierdzona"
    assert (record["problems_cv_le_1"], record["problems_cv_le_2"], record["problems_cv_le_3"]) == (1, 2, 3)
    assert record["problems_worst_beats_rating_ranking"] == 2


# --- testy statystyczne i wrażliwość na wagi (rozdział 5.2.3, pytanie badawcze 3) ---------------------

def test_holm_correction_by_hand():
    from app.algorithms.experiments.statistics import holm_correction
    # posortowane p: 0.01·3 = 0.03, 0.02·2 = 0.04, 0.04·1 = 0.04 (monotonicznie)
    assert holm_correction([0.04, 0.01, 0.02]) == pytest.approx([0.04, 0.03, 0.04])
    assert holm_correction([0.6, 0.5]) == pytest.approx([1.0, 1.0])


def test_wilcoxon_identical_methods_gives_p_one():
    from app.algorithms.experiments.statistics import wilcoxon_p_value
    same = pd.Series([1.0, 2.0, 3.0])
    assert wilcoxon_p_value(same, same.copy()) == 1.0
    better = pd.Series([float(value) for value in range(10, 20)])
    assert wilcoxon_p_value(better, better - 1, "greater") < 0.01


def test_h1_tests_and_friedman_on_synthetic_matrix():
    from app.algorithms.experiments import statistics
    runs = pd.DataFrame([
        {"problem_id": problem, "method": method, "objective": value + problem}
        for problem in range(8)
        for method, value in [("integer_programming", 100), ("greedy", 98), ("genetic_algorithm", 97),
                              ("simulated_annealing", 99), ("random_selection", 60), ("rating_ranking", 90),
                              ("value_ratio", 80)]])
    matrix = statistics.objective_matrix(runs)
    friedman = statistics.friedman_test(matrix)
    assert friedman["p_value"] < 0.001 and friedman["mean_ranks"]["integer_programming"] == 1.0
    h1 = statistics.h1_tests(matrix, 0.05)
    assert len(h1) == 12 and h1["significant"].all() and (h1["better_share"] == 1.0).all()


def test_perturbed_weights_sum_to_one_and_stay_in_range():
    from app.algorithms.experiments.weight_sensitivity import perturbed_criteria
    from app.core.rating_criteria import RATING_CRITERIA
    perturbed = perturbed_criteria(seed=3, spread=0.2)
    assert perturbed == perturbed_criteria(seed=3, spread=0.2)                       # powtarzalne
    for group, criteria in perturbed.items():
        assert sum(criterion.weight for criterion in criteria) == pytest.approx(1.0)
        for new, old in zip(criteria, RATING_CRITERIA[group]):
            assert old.weight * 0.8 / 1.2 - 1e-9 <= new.weight <= old.weight * 1.2 / 0.8 + 1e-9
    assert RATING_CRITERIA["CB"][0].weight == 0.10                                    # konfiguracja nietknięta


def test_tiny_experiment_writes_statistics(tiny_experiment):
    directory = tiny_experiment[0]
    for name in ("statistics_friedman.json", "statistics_h1.csv", "statistics_runtime.csv", "weight_sensitivity_summary.csv"):
        assert (directory / name).exists()
    runs = pd.read_csv(directory / "runs.csv")
    # metody losowe – 2 powtórzenia na zadanie, deterministyczne – 1
    per_problem = runs.groupby(["problem_id", "method"]).size().unstack()
    assert (per_problem["genetic_algorithm"] == 2).all() and (per_problem["greedy"] == 1).all()
    weights = pd.read_csv(directory / "weight_sensitivity.csv")
    assert weights["is_feasible"].all() and (weights.loc[weights["method"] == "integer_programming", "gap_percent"] == 0).all()


def test_model_variants_series(tiny_experiment):
    variants = pd.read_csv(tiny_experiment[0] / "model_variants.csv")
    assert set(variants["variant"]) == set(experiment_plan.MODEL_VARIANTS)
    assert variants["is_feasible"].all()
    exact = variants[variants["method"] == "integer_programming"]
    assert (exact["gap_percent"] == 0).all()
    assert (exact.loc[exact["variant"] == "base", "optimal_lineup_jaccard_vs_base"] == 1).all()
    # sprzedaż nigdy nie zmniejsza optimum (to tylko dodatkowe pieniądze)
    optimum = exact.set_index(["variant", "club_id"])["optimum"]
    for club_id in exact["club_id"].unique():
        assert optimum[("sales_2", club_id)] >= optimum[("base", club_id)] - 1e-6
        assert optimum[("age_limit_3", club_id)] <= optimum[("base", club_id)] + 1e-6
        assert optimum[("pessimistic_prices", club_id)] <= optimum[("base", club_id)] + 1e-6
