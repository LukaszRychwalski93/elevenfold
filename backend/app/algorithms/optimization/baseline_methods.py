"""Metody bazowe (rozdział 4.3.5) – proste sposoby wyboru, z którymi porównujemy algorytmy (hipoteza H1).

1. Wybór losowy – losowy skład spełniający ograniczenia.
2. Ranking oceny – najpierw najwyżej oceniani (wynik na pozycji), bez patrzenia na cenę.
3. Relacja ocena/cena – najpierw ci, którzy dają najwięcej punktów za każde wydane euro
   (zawodnicy własni kosztują 0 €, więc są na początku listy).
Wszystkie korzystają z tych samych ograniczeń i tej samej funkcji oceny składu.
"""
import random
import time

from app.algorithms.optimization.construction import Lineup, all_pairs
from app.algorithms.optimization.squad_problem import SquadProblem, SquadSolution, make_solution
from app.core.algorithm_parameters import DEFAULT_RANDOM_SEED, RANDOM_SELECTION


def solve_rating_ranking(problem: SquadProblem) -> SquadSolution:
    start = time.perf_counter()
    lineup = Lineup(problem)
    pairs = sorted(all_pairs(problem), key=lambda pair: -problem.score[pair[0]][pair[1]])
    lineup.fill_in_order(pairs)
    return make_solution(problem, "rating_ranking", lineup.assignment, time.perf_counter() - start, lineup.checked)


def solve_value_ratio(problem: SquadProblem) -> SquadSolution:
    start = time.perf_counter()
    lineup = Lineup(problem)

    def points_per_million(pair):
        slot_index, player_index = pair
        candidate = problem.candidates[player_index]
        cost_millions = 0 if candidate.is_own_player else candidate.cost_eur / 1_000_000
        score = problem.score[slot_index][player_index]
        # własny zawodnik (0 €) – na początek, między sobą według oceny
        return (0, -score) if cost_millions == 0 else (1, -score / cost_millions)

    lineup.fill_in_order(sorted(all_pairs(problem), key=points_per_million))
    return make_solution(problem, "value_ratio", lineup.assignment, time.perf_counter() - start, lineup.checked)


def solve_random_selection(problem: SquadProblem, seed: int = DEFAULT_RANDOM_SEED,
                           attempts: int | None = None) -> SquadSolution:
    """Losuje kolejność par i obsadza pozycje; powtarza, aż skład będzie kompletny (max `attempts` prób)."""
    attempts = attempts or RANDOM_SELECTION["attempts"]
    generator = random.Random(seed)
    start = time.perf_counter()
    pairs = all_pairs(problem)
    checked = 0
    lineup = Lineup(problem)
    for _ in range(attempts):
        lineup = Lineup(problem)
        generator.shuffle(pairs)
        lineup.fill_in_order(pairs)
        checked += lineup.checked
        if None not in lineup.assignment:
            break
    return make_solution(problem, "random_selection", lineup.assignment, time.perf_counter() - start, checked,
                         parameters={"seed": seed, "attempts": attempts})
