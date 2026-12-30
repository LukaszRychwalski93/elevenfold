"""Programowanie całkowitoliczbowe i relaksacja liniowa (rozdział 4.3.1) – PuLP + solver HiGHS.

Model zapisany dokładnie jak w rozdziale 3.4.3:
    max  Σ_s Σ_p score[s][p] · x[p,s]
    1. Σ_p x[p,s] = 1                    dla każdej pozycji s
    2. Σ_s x[p,s] ≤ 1                    dla każdego zawodnika p
    3. Σ koszt(p) · x[p,s] ≤ budżet      (tylko zawodnicy z rynku)
    4. Σ x[p,s] ≤ limit transferów       (tylko zawodnicy z rynku)
    5. x[p,s] tylko dla dopuszczalnych par (inne zmienne nie istnieją)
Rozszerzenie (domyślnie wyłączone):
    sprzedaż: y[p] ∈ {0,1} dla własnych zawodników; Σ_s x[p,s] + y[p] ≤ 1 (sprzedany nie gra),
              Σ y[p] ≤ limit sprzedaży, a w ograniczeniu 3 budżet = budżet + Σ cena_sprzedaży(p) · y[p]
    6. wiek:  Σ x[p,s] ≤ limit dla zawodników w wieku ≥ granica
x[p,s] ∈ {0,1} – rozwiązanie optymalne (punkt odniesienia dla innych metod);
x[p,s] ∈ [0,1] – relaksacja liniowa: górne ograniczenie wartości celu (żaden skład nie da więcej).
"""
import time

import pulp

from app.algorithms.optimization.squad_problem import SquadProblem, SquadSolution, make_solution
from app.core.algorithm_parameters import INTEGER_PROGRAMMING


def _build_model(problem: SquadProblem, binary: bool):
    model = pulp.LpProblem("uzupelnienie_skladu", pulp.LpMaximize)
    pairs = [(slot_index, player_index) for slot_index, players in enumerate(problem.eligible)
             for player_index in players]
    category = pulp.LpBinary if binary else pulp.LpContinuous
    x = model.add_variable_dicts("x", pairs, lowBound=0, upBound=1, cat=category)

    model += pulp.lpSum([problem.score[s][p] * x[s, p] for s, p in pairs]), "suma_ocen"
    for slot_index, players in enumerate(problem.eligible):
        model += pulp.lpSum([x[slot_index, p] for p in players]) == 1, f"pozycja_{slot_index}"
    pairs_by_player: dict[int, list] = {}
    for s, p in pairs:
        pairs_by_player.setdefault(p, []).append(x[s, p])
    for player_index, variables in pairs_by_player.items():
        if len(variables) > 1:
            model += pulp.lpSum(variables) <= 1, f"zawodnik_{player_index}"
    market_pairs = [(s, p) for s, p in pairs if not problem.candidates[p].is_own_player]
    sale_income = 0
    if problem.max_sales:
        y = model.add_variable_dicts("y", problem.sale_order, lowBound=0, upBound=1, cat=category)
        for player_index in problem.sale_order:
            model += pulp.lpSum(pairs_by_player.get(player_index, []) + [y[player_index]]) <= 1, f"sprzedaz_{player_index}"
        model += pulp.lpSum([y[p] for p in problem.sale_order]) <= problem.max_sales, "limit_sprzedazy"
        sale_income = pulp.lpSum([problem.candidates[p].sale_value_eur * y[p] for p in problem.sale_order])
    model += (pulp.lpSum([problem.candidates[p].cost_eur * x[s, p] for s, p in market_pairs])
              <= problem.budget_eur + sale_income), "budzet"
    if problem.max_older_players is not None:
        model += (pulp.lpSum([x[s, p] for s, p in pairs if problem.is_older[p]])
                  <= problem.max_older_players), "limit_wieku"
    model += pulp.lpSum([x[s, p] for s, p in market_pairs]) <= problem.max_signings, "limit_transferow"
    return model, x, pairs


def _solve(model, time_limit_seconds) -> tuple[str, "pulp.LpSolveStats"]:
    """Uruchamia HiGHS i tłumaczy status solvera na status uruchomienia w aplikacji."""
    stats = model.solve(pulp.HiGHS(msg=False, timeLimit=time_limit_seconds))
    if stats.status == pulp.LpSolveStatus.Optimal:
        status = "completed"
    elif stats.status == pulp.LpSolveStatus.Infeasible:
        status = "no_feasible_solution"
    elif stats.status == pulp.LpSolveStatus.TimeLimit:
        status = "time_limit"   # najlepszy znaleziony skład, bez dowodu optymalności
    else:
        status = "failed"
    return status, stats


def solve_integer_programming(problem: SquadProblem, time_limit_seconds: float | None = None) -> SquadSolution:
    """Rozwiązanie optymalne (zmienne 0/1)."""
    time_limit_seconds = time_limit_seconds or INTEGER_PROGRAMMING["time_limit_seconds"]
    start = time.perf_counter()
    model, x, pairs = _build_model(problem, binary=True)
    status, stats = _solve(model, time_limit_seconds)
    assignment: list[int | None] = [None] * len(problem.slots)
    for s, p in pairs:
        value = x[s, p].value()
        if value is not None and value > 0.5:
            assignment[s] = p
    runtime = time.perf_counter() - start
    solution = make_solution(
        problem, "integer_programming", assignment, runtime,
        evaluated_variants=stats.nodes,   # węzły drzewa podziału i ograniczeń (None, gdy solver ich nie podał)
        status=status, parameters={"time_limit_seconds": time_limit_seconds, "solver": "HiGHS"},
        details={"decision_variables": len(pairs), "best_bound": stats.best_bound,
                 "solver_time_seconds": stats.time})
    # przy limicie czasu skład bywa niepełny – make_solution oznaczy go jako niedopuszczalny
    if status == "time_limit":
        solution.status = "time_limit"
    return solution


def solve_linear_relaxation(problem: SquadProblem) -> SquadSolution:
    """Relaksacja liniowa: zmienne ułamkowe, wynik = górne ograniczenie celu (to nie jest skład do wystawienia)."""
    start = time.perf_counter()
    model, x, pairs = _build_model(problem, binary=False)
    status, stats = _solve(model, INTEGER_PROGRAMMING["time_limit_seconds"])
    upper_bound = pulp.value(model.objective) if status == "completed" else None
    fractional = sum(1 for s, p in pairs if (x[s, p].value() or 0) not in (0, 1) and 1e-6 < (x[s, p].value() or 0) < 1 - 1e-6)
    runtime = time.perf_counter() - start
    solution = make_solution(problem, "linear_relaxation", [None] * len(problem.slots), runtime,
                             evaluated_variants=None, status=status, parameters={"solver": "HiGHS"},
                             details={"upper_bound": upper_bound, "fractional_variables": fractional,
                                      "decision_variables": len(pairs)})
    # relaksacja nie daje składu – wartością jest górne ograniczenie, a nie skład
    solution.objective = round(upper_bound, 4) if upper_bound is not None else float("nan")
    solution.is_feasible = False
    solution.status = status
    return solution
