"""Jedno miejsce wywołania wszystkich metod: solve(nazwa, problem, ...) – używane w eksperymentach i API."""
from app.algorithms.optimization.baseline_methods import solve_random_selection, solve_rating_ranking, solve_value_ratio
from app.algorithms.optimization.genetic_algorithm import solve_genetic_algorithm
from app.algorithms.optimization.greedy import solve_greedy
from app.algorithms.optimization.integer_programming import solve_integer_programming, solve_linear_relaxation
from app.algorithms.optimization.simulated_annealing import solve_simulated_annealing
from app.algorithms.optimization.squad_problem import SquadProblem, SquadSolution

METHODS = {
    # algorytmy optymalizacyjne (4.3.1–4.3.4)
    "integer_programming": solve_integer_programming,
    "linear_relaxation": solve_linear_relaxation,
    "greedy": solve_greedy,
    "genetic_algorithm": solve_genetic_algorithm,
    "simulated_annealing": solve_simulated_annealing,
    # metody bazowe (4.3.5)
    "random_selection": solve_random_selection,
    "rating_ranking": solve_rating_ranking,
    "value_ratio": solve_value_ratio,
}
STOCHASTIC_METHODS = {"genetic_algorithm", "simulated_annealing", "random_selection"}


def solve(method: str, problem: SquadProblem, seed: int | None = None, **parameters) -> SquadSolution:
    if method not in METHODS:
        raise ValueError(f"Nieznana metoda: {method}. Dostępne: {sorted(METHODS)}")
    if method in STOCHASTIC_METHODS and seed is not None:
        parameters["seed"] = seed
    return METHODS[method](problem, **parameters)
