"""Korekty oceny zawodnika: siła ligi i forma z dwóch sezonów (decyzja 9.12.2026) – KONFIGURACJA.

Liczby policzone z danych skryptem scripts/analysis/realism_parameters.py
(wynik: data/analysis/realism_parameters.json). Obliczenia: app/algorithms/rating_adjustments.py.

1. SIŁA LIGI – percentyl liczymy w 5 ligach razem, więc 80. percentyl w słabszej lidze znaczył
   tyle samo co w silniejszej. Przesunięcie oceny (w punktach) oszacowane na 492 zmianach ligi
   (zawodnik w tej samej roli, min. 900 minut w obu sezonach; 5 864 par sezonów):
   ocena_{t+1} = a + b·ocena_t + p_{liga t} − p_{liga t+1}, średnia p z 5 lig = 0.
   Sprawdzenie niezależną metodą (mecze Ligi Mistrzów 2018–2024, 888 meczów lig z różnych krajów,
   różnica bramek): PL +0,45, LaLiga +0,03, Bundesliga −0,07, Serie A −0,16, Ligue 1 −0,25 bramki
   na mecz. Obie metody zgodnie: Premier League najsilniejsza, LaLiga druga; kolejność trzech
   pozostałych różni się, ale różnice są w granicach błędu (ok. ±0,7 pkt / ±0,22 bramki).
2. FORMA Z DWÓCH SEZONÓW – jeden sezon bywa przypadkiem. Ocena = średnia ważona oceny z bieżącego
   i poprzedniego sezonu (ta sama rola), waga poprzedniego 0,52 – z regresji: ocena w następnym
   sezonie ≈ 0,50·ocena_t + 0,26·ocena_{t−1} (3 450 zawodników z 3 kolejnymi sezonami); 0,26/0,50 = 0,52.
   Gdy zawodnik nie ma poprzedniego sezonu (albo grał w innej roli) – liczy się tylko bieżący.
"""

# przesunięcie oceny [pkt] według ligi (competition_id); zawodnik w Premier League dostaje +3,78
LEAGUE_RATING_OFFSET = {
    "GB1": 3.78,    # Premier League
    "ES1": 1.46,    # LaLiga
    "IT1": -0.05,   # Serie A
    "FR1": -2.32,   # Ligue 1
    "L1": -2.87,    # Bundesliga
}

PREVIOUS_SEASON_WEIGHT = 0.52
