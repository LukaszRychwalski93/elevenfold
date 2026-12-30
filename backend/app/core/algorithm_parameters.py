"""Parametry algorytmów optymalizacyjnych (rozdział 4.3) – w jednym miejscu, nie w kodzie metod.

Każde uruchomienie zapisuje użyte parametry, więc wynik zawsze da się powtórzyć.
Parametry GA i SA wybrane strojeniem 9.12.2026 (scripts/experiments/tune_metaheuristics.py,
plan w core/tuning_plan.py): sezon 2022/23 – inne dane niż eksperymenty (2023/24), 10 klubów,
2 warianty budżetu, 3 seedy, ta sama liczba sprawdzanych składów dla obu metod (ok. 30 000).
Kryterium: najmniejsza średnia luka do optimum. Wynik: GA 4,63% → 2,84%, SA → 2,50%.
"""

DEFAULT_RANDOM_SEED = 42

INTEGER_PROGRAMMING = {
    "time_limit_seconds": 120,      # limit czasu solvera HiGHS (wynik „time_limit”, gdy przekroczony)
}

GENETIC_ALGORITHM = {
    "population_size": 200,         # liczba składów w populacji (strojenie: 50/100/200)
    "generations": 149,             # liczba pokoleń: 200 × (149 + 1) = 30 000 sprawdzonych składów
    "crossover_probability": 0.9,   # szansa krzyżowania pary rodziców
    "mutation_probability": 0.05,   # szansa zmiany zawodnika na każdej pozycji (strojenie: 0,02–0,2; ponowne strojenie 9.12 po korektach oceny)
    "tournament_size": 5,           # selekcja turniejowa: najlepszy z 5 losowych (strojenie: 2/3/5)
    "elite_size": 2,                # tylu najlepszych przechodzi bez zmian do następnego pokolenia
}

SIMULATED_ANNEALING = {
    "initial_temperature": 20.0,    # na początku łatwo akceptujemy gorsze składy (w punktach oceny)
    "cooling_rate": 0.99974667,     # temperatura × współczynnik po każdym kroku: 20 → 0,01 po 30 000 krokach (ponowne strojenie)
    "iterations": 30000,            # liczba kroków (sprawdzonych sąsiednich składów)
    "swap_probability": 0.2,        # szansa ruchu „zamień dwie pozycje” zamiast „wymień zawodnika”
}

RANDOM_SELECTION = {
    "attempts": 1000,               # ile losowych składów próbujemy, aż trafimy dopuszczalny
}

# Kara za naruszenie ograniczeń w metaheurystykach (punkty oceny za jednostkę naruszenia).
# Większa niż najwyższa możliwa wartość celu (11 × 100), więc skład niedopuszczalny
# nigdy nie jest lepszy od dopuszczalnego.
CONSTRAINT_PENALTY = 10_000.0
