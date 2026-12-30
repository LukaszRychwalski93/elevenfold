"""Algorytm zachłanny (rozdział 4.3.2).

Pomysł: zacznij od najlepszego składu z własnych zawodników, potem w każdym kroku wykonaj
ruch, który NAJBARDZIEJ podnosi sumę ocen, i nigdy go nie cofaj („zachłanność”).

1. Obsadź pozycje własnymi zawodnikami – zawsze najlepsza wolna para (pozycja, zawodnik).
2. Puste pozycje (brak własnego zawodnika) obsadź z rynku – najlepszy, na którego stać
   (z rezerwą budżetu na pozostałe puste pozycje).
3. Dopóki są budżet i limit transferów: spośród wszystkich możliwych zakupów (zawodnik z rynku
   na pozycję, zastępując obecnego) wybierz ten o największym zysku punktów; zakończ, gdy
   żaden zakup nie poprawia składu.
Szybki, ale nie gwarantuje optimum – np. wyda budżet na jedną gwiazdę, choć dwóch tańszych
zawodników dałoby więcej punktów.
"""
import time

from app.algorithms.optimization.construction import Lineup
from app.algorithms.optimization.squad_problem import SquadProblem, SquadSolution, evaluate_assignment, make_solution


def solve_greedy(problem: SquadProblem) -> SquadSolution:
    start = time.perf_counter()
    lineup = Lineup(problem)
    own = [(s, p) for s, players in enumerate(problem.eligible) for p in players
           if problem.candidates[p].is_own_player]
    market = [(s, p) for s, players in enumerate(problem.eligible) for p in players
              if not problem.candidates[p].is_own_player]
    by_score = lambda pair: -problem.score[pair[0]][pair[1]]

    # krok 1 i 2: własni, potem brakujące pozycje z rynku
    lineup.fill_in_order(sorted(own, key=by_score))
    lineup.fill_in_order(sorted(market, key=by_score))

    # krok 3: najlepsze ulepszenia (zakup zastępujący obecnego zawodnika)
    while lineup.signings < problem.max_signings:
        best_move, best_gain = None, 0.0
        for slot_index, player_index in market:
            lineup.checked += 1
            if player_index in lineup.used:
                continue
            current = lineup.assignment[slot_index]
            current_score = problem.score[slot_index][current] if current is not None else 0.0
            gain = problem.score[slot_index][player_index] - current_score
            if gain <= best_gain:
                continue
            # czy zakup mieści się w ograniczeniach (budżet ze sprzedażą, transfery, wiek) – wspólna funkcja oceny
            trial = list(lineup.assignment)
            trial[slot_index] = player_index
            violations = evaluate_assignment(problem, trial).violations
            violations.pop("empty_slots", None)
            if not violations:
                best_move, best_gain = (slot_index, player_index), gain
        if best_move is None:
            break
        slot_index, player_index = best_move
        lineup.remove(slot_index)
        lineup.place(slot_index, player_index)

    return make_solution(problem, "greedy", lineup.assignment, time.perf_counter() - start, lineup.checked)
