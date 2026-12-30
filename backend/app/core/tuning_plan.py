"""Plan strojenia parametrów algorytmu genetycznego i symulowanego wyżarzania (rozdział 5).

Zasady (żeby strojenie było uczciwe):
- strojenie na INNYCH danych niż eksperymenty: sezon 2022/23 (eksperymenty: 2023/24),
- obie metody dostają ten sam budżet obliczeń: ok. 30 000 sprawdzonych składów,
- kryterium wyboru: najmniejsza średnia luka do optimum (przy remisie – krótszy czas),
- wybrane parametry wpisujemy do core/algorithm_parameters.py; potem eksperymenty liczymy od nowa.
"""

SEASON_ID = 2022
FORMATION_NAME = "4-3-3"
CLUBS_PER_COMPETITION = 2
CLUB_SELECTION_SEED = 2026
BUDGET_VARIANTS = [(50_000_000, 3), (100_000_000, 5)]
SEEDS = [0, 1, 2]

EVALUATION_BUDGET = 30_000            # ile składów może sprawdzić każda metoda

# siatka algorytmu genetycznego (liczba pokoleń wynika z budżetu: budżet / populacja − 1)
GENETIC_GRID = {
    "population_size": [50, 100, 200],
    "mutation_probability": [0.02, 0.05, 0.1, 0.2],
    "tournament_size": [2, 3, 5],
}

# siatka symulowanego wyżarzania (współczynnik chłodzenia wynika z temperatury początkowej i końcowej)
ANNEALING_GRID = {
    "initial_temperature": [2.0, 5.0, 20.0, 50.0],
    "final_temperature": [0.01, 0.1, 1.0],
    "swap_probability": [0.0, 0.2],
}
