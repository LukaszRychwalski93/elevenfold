# algorithms – model oceny i algorytmy optymalizacyjne

Część badawcza (rozdziały 3.4, 4.3, 5). Działa **bez interfejsu** – z Pythona.

| Plik | Rozdział | Co robi |
|---|---|---|
| `player_rating.py` | 3.4.2 | ocena zawodnika 0–100: percentyle w roli i sezonie, suma ważona (kryteria w `core/rating_criteria.py`) |
| `optimization/squad_problem.py` | 3.4.3 | wspólne wejście (zadanie) i wyjście (wynik) oraz JEDYNA funkcja liczenia celu i ograniczeń |
| `optimization/integer_programming.py` | 4.3.1 | programowanie całkowitoliczbowe (optimum) i relaksacja liniowa (górne ograniczenie) – PuLP + HiGHS |
| `optimization/greedy.py` | 4.3.2 | algorytm zachłanny |
| `optimization/genetic_algorithm.py` | 4.3.3 | algorytm genetyczny |
| `optimization/simulated_annealing.py` | 4.3.4 | symulowane wyżarzanie |
| `optimization/baseline_methods.py` | 4.3.5 | metody bazowe: losowy wybór, ranking oceny, relacja ocena/cena |
| `optimization/construction.py`, `metaheuristic_tools.py` | – | narzędzia wspólne kilku metod |
| `optimization/methods.py` | – | `solve(nazwa_metody, zadanie)` – jedno wejście do wszystkich metod |

Parametry metod: `core/algorithm_parameters.py`; przydatność na pozycjach: `core/position_suitability.py`.
Zadanie z bazy (klub, sezon, formacja, budżet): `services/squad_problem_service.py`.
Zasady projektu (wymagania badawcze): wszystkie metody rozwiązują ten sam problem, stały seed, parametry zapisywane z wynikiem.
`experiments/` – rozdział 5: `runner.py` (serie H1/H2/H3, zapis do `data/experiments/`), `metrics.py` (luka do optimum, stabilność). Plan: `core/experiment_plan.py`.
