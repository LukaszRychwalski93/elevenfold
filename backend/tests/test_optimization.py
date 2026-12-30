"""Testy metod optymalizacyjnych (rozdział 4.6).

Najważniejszy test: na małych zadaniach sprawdzamy WSZYSTKIE możliwe składy (przegląd zupełny),
więc znamy prawdziwe optimum. Programowanie całkowitoliczbowe musi je znaleźć, relaksacja nie może
być niższa, a pozostałe metody nie mogą go przekroczyć ani złamać ograniczeń.
"""
import itertools
import random

import pytest

from app.algorithms.optimization.methods import METHODS, solve
from app.algorithms.optimization.squad_problem import Candidate, Slot, SquadProblem, evaluate_assignment
from app.core.position_suitability import position_suitability
from app.services.squad_problem_service import build_squad_problem, load_rated_players

ROLES = ["GK", "CB", "LB", "RB", "DM", "CM", "AM", "LW", "RW", "ST"]
HEURISTICS = [method for method in METHODS if method not in ("integer_programming", "linear_relaxation")]


def random_problem(seed: int, slots: int = 4, players: int = 12) -> SquadProblem:
    """Małe losowe zadanie – na tyle małe, żeby sprawdzić wszystkie składy."""
    generator = random.Random(seed)
    slot_roles = ["GK"] + generator.sample(ROLES[1:], slots - 1)
    slot_list = [Slot(number + 1, role, role) for number, role in enumerate(slot_roles)]
    candidates = []
    for index in range(players):
        is_own = index < players // 3 or index < slots   # część to zawodnicy klubu
        role = slot_roles[index] if index < slots else generator.choice(ROLES)
        candidates.append(Candidate(index, f"zawodnik {index}", role, round(generator.uniform(20, 95), 2),
                                    0 if is_own else generator.randrange(1, 60) * 1_000_000, is_own))
    return SquadProblem(slot_list, candidates, generator.randrange(10, 80) * 1_000_000, generator.randint(1, 3))


def brute_force_optimum(problem: SquadProblem) -> float:
    best = float("-inf")
    for assignment in itertools.product(*problem.eligible):
        evaluation = evaluate_assignment(problem, list(assignment))
        if evaluation.is_feasible:
            best = max(best, evaluation.objective)
    return best


# --- przydatność pozycji ---------------------------------------------------------------

def test_position_suitability_rules():
    assert position_suitability("CB", "CB") == 1.0
    assert position_suitability("LB", "RB") == position_suitability("RB", "LB") == 0.9
    assert position_suitability("DM", "CM") == position_suitability("CM", "DM") == 0.8
    assert position_suitability("ST", "GK") == 0.0 and position_suitability("GK", "CB") == 0.0
    assert position_suitability("CB", "ST") == 0.0


# --- ocena składu ----------------------------------------------------------------------

def test_evaluation_detects_every_violation():
    problem = random_problem(1)
    own = [index for index, candidate in enumerate(problem.candidates) if candidate.is_own_player]
    assert evaluate_assignment(problem, [own[0]] * len(problem.slots)).violations["duplicate_players"] > 0
    assert evaluate_assignment(problem, [None] * len(problem.slots)).violations["empty_slots"] == len(problem.slots)
    expensive = SquadProblem(problem.slots, problem.candidates, budget_eur=0, max_signings=0)
    market = next(index for index, candidate in enumerate(problem.candidates) if not candidate.is_own_player)
    slot = next(s for s, players in enumerate(expensive.eligible) if market in players)
    assignment = [None] * len(problem.slots)
    assignment[slot] = market
    violations = evaluate_assignment(expensive, assignment).violations
    assert "budget_exceeded" in violations and "too_many_signings" in violations


# --- porównanie z przeglądem zupełnym --------------------------------------------------

@pytest.mark.parametrize("seed", range(8))
def test_methods_against_brute_force(seed):
    problem = random_problem(seed)
    optimum = brute_force_optimum(problem)
    assert optimum > float("-inf"), "zadanie testowe powinno mieć rozwiązanie"

    exact = solve("integer_programming", problem)
    assert exact.is_feasible and exact.objective == pytest.approx(optimum)

    relaxation = solve("linear_relaxation", problem)
    assert relaxation.objective >= optimum - 1e-6           # górne ograniczenie

    for method in HEURISTICS:
        solution = solve(method, problem)
        assert solution.objective <= optimum + 1e-6, method  # nikt nie przebije optimum
        if solution.is_feasible:
            assert solution.total_cost_eur <= problem.budget_eur and solution.signings <= problem.max_signings


@pytest.mark.parametrize("seed", range(8))
def test_constructive_methods_always_find_a_feasible_lineup(seed):
    problem = random_problem(seed)
    for method in ["greedy", "rating_ranking", "value_ratio", "random_selection"]:
        assert solve(method, problem).is_feasible, method


def test_infeasible_problem_is_reported():
    """Pozycja, na którą klub nie ma zawodnika, a budżet = 0 -> brak rozwiązania (bez wymyślania składu)."""
    slots = [Slot(1, "GK", "bramkarz"), Slot(2, "ST", "napastnik")]
    candidates = [Candidate(1, "bramkarz", "GK", 60, 0, True), Candidate(2, "napastnik", "ST", 80, 5_000_000, False)]
    problem = SquadProblem(slots, candidates, budget_eur=0, max_signings=1)
    assert solve("integer_programming", problem).status == "no_feasible_solution"
    for method in HEURISTICS:
        assert not solve(method, problem).is_feasible, method


def test_stochastic_methods_are_repeatable_with_the_same_seed():
    problem = random_problem(3, slots=5, players=30)
    for method in ["genetic_algorithm", "simulated_annealing", "random_selection"]:
        first, second = solve(method, problem, seed=7), solve(method, problem, seed=7)
        assert first.assignment == second.assignment and first.objective == second.objective, method


def test_unknown_method_is_rejected():
    with pytest.raises(ValueError):
        solve("magic", random_problem(0))


# --- prawdziwe dane --------------------------------------------------------------------

@pytest.fixture(scope="module")
def arsenal_problem(built_database):
    from app.database.connection import open_database_connection
    connection = open_database_connection(built_database[0])
    club_id = connection.execute("SELECT club_id FROM clubs WHERE short_name = 'Arsenal FC'").fetchone()[0]
    rated = load_rated_players(connection, 2023)
    problem = build_squad_problem(connection, club_id, 2023, "4-3-3", 50_000_000, 3, rated_players=rated)
    connection.close()
    return problem


def test_real_problem_is_built_correctly(arsenal_problem):
    assert len(arsenal_problem.slots) == 11
    own = [candidate for candidate in arsenal_problem.candidates if candidate.is_own_player]
    market = [candidate for candidate in arsenal_problem.candidates if not candidate.is_own_player]
    assert own and all(candidate.cost_eur == 0 and candidate.club_name == "Arsenal FC" for candidate in own)
    assert len(market) > 1000 and all(candidate.cost_eur > 0 for candidate in market)
    assert len({candidate.player_id for candidate in arsenal_problem.candidates}) == len(arsenal_problem.candidates)


def test_all_methods_on_real_data(arsenal_problem):
    exact = solve("integer_programming", arsenal_problem)
    assert exact.status == "completed" and exact.is_feasible
    assert exact.total_cost_eur <= 50_000_000 and exact.signings <= 3
    assert solve("linear_relaxation", arsenal_problem).objective >= exact.objective - 1e-6
    for method in HEURISTICS:
        solution = solve(method, arsenal_problem)
        assert solution.is_feasible, method
        assert solution.objective <= exact.objective + 1e-6, method


# --- rozszerzenie modelu: sprzedaż własnych zawodników i limit wieku (9.12.2026) ----------------

def extended_problem(seed: int, max_sales: int, max_older: int | None) -> SquadProblem:
    """Małe zadanie z cenami sprzedaży i wiekiem – solver (zmienne y) sprawdzamy przeglądem zupełnym,
    który liczy sprzedaż inaczej: evaluate_assignment wybiera najdroższych zawodników spoza składu."""
    base = random_problem(seed, slots=4, players=12)
    generator = random.Random(seed + 1000)
    candidates = [Candidate(c.player_id, c.full_name, c.role_code, c.rating, c.cost_eur, c.is_own_player,
                            age=generator.randint(19, 35),
                            sale_value_eur=generator.randrange(1, 40) * 1_000_000 if c.is_own_player else 0)
                  for c in base.candidates]
    return SquadProblem(base.slots, candidates, base.budget_eur // 3, base.max_signings,
                        max_sales=max_sales, max_older_players=max_older)


@pytest.mark.parametrize("seed", range(25))
@pytest.mark.parametrize("max_sales,max_older", [(1, None), (2, None), (0, 1), (2, 2)])
def test_extended_model_against_brute_force(seed, max_sales, max_older):
    problem = extended_problem(seed, max_sales, max_older)
    optimum = brute_force_optimum(problem)
    exact = solve("integer_programming", problem)
    if optimum == float("-inf"):
        assert not exact.is_feasible
        return
    assert exact.is_feasible and exact.objective == pytest.approx(optimum, abs=1e-6)
    assert solve("linear_relaxation", problem).objective >= optimum - 1e-6
    for method in HEURISTICS:
        solution = solve(method, problem, seed=1) if method in ("genetic_algorithm", "simulated_annealing",
                                                                "random_selection") else solve(method, problem)
        if solution.is_feasible:
            assert solution.objective <= optimum + 1e-6
            evaluation = evaluate_assignment(problem, solution.assignment)
            assert evaluation.total_cost_eur <= problem.budget_eur + evaluation.sale_revenue_eur
            if max_older is not None:
                assert sum(problem.is_older[p] for p in solution.assignment) <= max_older


def test_sales_extend_budget_and_are_reported():
    slots = [Slot(1, "ST", "ST")]
    candidates = [Candidate(0, "własny napastnik", "ST", 50.0, 0, True, age=24, sale_value_eur=0),
                  Candidate(1, "rezerwowy do sprzedaży", "GK", 40.0, 0, True, age=29, sale_value_eur=30_000_000),
                  Candidate(2, "gwiazda z rynku", "ST", 90.0, 40_000_000, False, age=26)]
    without_sales = SquadProblem(slots, candidates, 20_000_000, 1)
    with_sales = SquadProblem(slots, candidates, 20_000_000, 1, max_sales=1)
    assert solve("integer_programming", without_sales).objective == 50.0       # nie stać na gwiazdę
    solution = solve("integer_programming", with_sales)
    assert solution.objective == 90.0 and solution.sold == [1] and solution.sale_revenue_eur == 30_000_000
    assert solve("greedy", with_sales).objective == 90.0


def test_age_limit_blocks_older_players():
    slots = [Slot(1, "CB", "CB"), Slot(2, "ST", "ST")]
    candidates = [Candidate(0, "stary obrońca", "CB", 90.0, 0, True, age=33),
                  Candidate(1, "młody obrońca", "CB", 60.0, 0, True, age=22),
                  Candidate(2, "stary napastnik", "ST", 80.0, 0, True, age=31),
                  Candidate(3, "młody napastnik", "ST", 70.0, 0, True, age=21)]
    problem = SquadProblem(slots, candidates, 0, 0, max_older_players=1)
    # najlepsze bez limitu: 90 + 80; z limitem jeden starszy: 90 + 70
    for method in ("integer_programming", "greedy", "rating_ranking"):
        assert solve(method, problem).objective == 160.0
