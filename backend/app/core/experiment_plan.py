"""Plan eksperymentów (rozdział 5) – KONFIGURACJA: jakie zadania i ile powtórzeń.

Trzy serie, po jednej na hipotezę:
- H1 (jakość): wszystkie metody na tych samych zadaniach – czy algorytmy biją metody bazowe,
- H2 (czas a rozmiar): te same zadania przy rosnącej liczbie kandydatów z rynku,
- H3 (stabilność): metody losowe uruchamiane wiele razy z różnym seedem na tym samym zadaniu.
Seria H1 i H2 to jedna siatka zadań (klub × wariant budżetu × rozmiar rynku), więc każdy
wynik ma swoje optimum z programowania całkowitoliczbowego do porównania.

Wersja „quick” – do sprawdzenia, że wszystko działa (ok. 1 minuty); „full” – do pracy.
Zmiana planu = nowy eksperyment; plan zapisuje się razem z wynikami.
"""

SEASON_ID = 2023                      # ostatni pełny sezon
FORMATION_NAME = "4-3-3"
CLUBS_PER_COMPETITION = 2             # kluby losowane w każdej z 5 lig (stały seed)
CLUB_SELECTION_SEED = 2026

# warianty zadania: (budżet w EUR, maksymalna liczba transferów)
BUDGET_VARIANTS = [
    (20_000_000, 1),
    (50_000_000, 3),
    (100_000_000, 5),
]

# rozmiar rynku (liczba kandydatów spoza klubu); None = cały rynek sezonu (ok. 1 600)
MARKET_SIZES = [50, 200, 500, None]
MARKET_SAMPLE_SEED = 7

# metody w seriach H1/H2 (wszystkie); metody losowe uruchamiane wielokrotnie (seedy MAIN_SEEDS) –
# zgodnie z procedurą ze spisu treści: „każdy scenariusz powtarzany wielokrotnie dla metod
# stochastycznych”; do porównań i testów statystycznych bierzemy średnią z powtórzeń.
MAIN_SEED = 0
MAIN_SEEDS = list(range(5))

# Testy statystyczne (rozdział 5.2.3): poziom istotności i korekta Holma na wiele porównań
SIGNIFICANCE_LEVEL = 0.05

# Wrażliwość na wagi oceny (pytanie badawcze 3): każda waga mnożona przez losową liczbę
# z przedziału [1 − 20%, 1 + 20%], potem wagi roli skalowane do sumy 1; ocena liczona od nowa,
# a zadania (pełny rynek, wariant STABILITY_BUDGET_VARIANT) rozwiązywane wszystkimi metodami.
WEIGHT_PERTURBATION_SPREAD = 0.20
WEIGHT_PERTURBATION_SEEDS = list(range(10))

# seria H3 – stabilność metod losowych
STABILITY_METHODS = ["genetic_algorithm", "simulated_annealing", "random_selection"]
STABILITY_SEEDS = list(range(10))
STABILITY_BUDGET_VARIANT = (50_000_000, 3)

# Próg stabilności H3 (decyzja 9.12.2026): metoda jest stabilna na zadaniu, gdy współczynnik
# zmienności wartości celu (CV) w powtórzeniach ≤ 2%. Uzasadnienie: 2% średniego składu (ok. 645 pkt)
# to ok. 13 pkt – tyle, co zamiana jednego zawodnika na wyraźnie słabszego.
# Zasada: próg spełniony we wszystkich zadaniach – H3 potwierdzona; w większości – częściowo;
# w połowie lub mniej – niepotwierdzona. Próg ustalony po wstępnych wynikach, dlatego zawsze
# raportujemy też progi alternatywne (analiza wrażliwości).
H3_CV_THRESHOLD_PERCENT = 2.0
H3_SENSITIVITY_THRESHOLDS = [1.0, 2.0, 3.0, 5.0]

# Warianty modelu (rozszerzenia z 9.12.2026) – te same kluby, 50 mln €/3 transfery, cały rynek:
# czy algorytmy radzą sobie z bogatszym modelem i jak bardzo zmienia się rekomendacja.
MODEL_VARIANTS = {
    "base": {},                                                   # model bazowy (ocena z korektami)
    "no_rating_adjustments": {"adjustments": False},              # ocena z 1 sezonu, bez siły ligi
    "pessimistic_prices": {"price_scenario": "pessimistic"},
    "sales_2": {"max_sales": 2},
    "age_limit_3": {"max_older_players": 3},
    "all_extensions": {"price_scenario": "pessimistic", "max_sales": 2, "max_older_players": 3},
}

PLANS = {
    "full": {"clubs_per_competition": CLUBS_PER_COMPETITION, "budget_variants": BUDGET_VARIANTS,
             "market_sizes": MARKET_SIZES, "stability_seeds": STABILITY_SEEDS,
             "main_seeds": MAIN_SEEDS, "weight_seeds": WEIGHT_PERTURBATION_SEEDS, "model_variants": True},
    "quick": {"clubs_per_competition": 1, "budget_variants": BUDGET_VARIANTS[1:2],
              "market_sizes": [50, None], "stability_seeds": STABILITY_SEEDS[:3],
              "main_seeds": MAIN_SEEDS[:2], "weight_seeds": WEIGHT_PERTURBATION_SEEDS[:2], "model_variants": True},
}
