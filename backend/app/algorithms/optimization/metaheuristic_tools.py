"""Narzędzia wspólne dla algorytmu genetycznego i symulowanego wyżarzania.

Rozwiązanie = lista 11 indeksów zawodników (po jednym na pozycję). Metaheurystyki mogą
chwilowo naruszać ograniczenia (np. budżet) – wtedy wartość celu jest pomniejszana o karę,
więc składy niedopuszczalne przegrywają z dopuszczalnymi. Na końcu zwracamy najlepszy
skład DOPUSZCZALNY, jaki udało się znaleźć.
"""
import random

from app.algorithms.optimization.squad_problem import SquadProblem, evaluate_assignment
from app.core.algorithm_parameters import CONSTRAINT_PENALTY


def fitness(problem: SquadProblem, assignment: list[int]) -> tuple[float, bool]:
    """(wartość celu z karą, czy skład dopuszczalny)."""
    evaluation = evaluate_assignment(problem, assignment)
    return evaluation.penalized_objective(CONSTRAINT_PENALTY), evaluation.is_feasible


def random_assignment(problem: SquadProblem, generator: random.Random) -> list[int]:
    """Losowy skład: na każdą pozycję losowy dopuszczalny zawodnik, bez powtórzeń, jeśli się da.

    Losujemy częściej spośród własnych zawodników (koszt 0) – inaczej prawie każdy losowy skład
    łamałby budżet i limit transferów, a algorytm startowałby od samych „kar”.
    """
    assignment: list[int] = []
    used: set[int] = set()
    for players in problem.eligible:
        own = [p for p in players if problem.candidates[p].is_own_player and p not in used]
        pool = own if own and generator.random() < 0.7 else [p for p in players if p not in used] or players
        choice = generator.choice(pool)
        assignment.append(choice)
        used.add(choice)
    return assignment
