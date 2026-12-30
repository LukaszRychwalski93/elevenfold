# Endpointy API (wersja 0.1)

Rozdział pracy: **3.5** (projekt API). Pełna, interaktywna dokumentacja generuje się
automatycznie: uruchom backend i otwórz http://127.0.0.1:8000/docs.

Wszystkie odpowiedzi są w formacie JSON. Nazwy pól = nazwy kolumn w bazie (np. `market_value_eur`).

| Metoda | Adres | Co zwraca | Moduł interfejsu |
|---|---|---|---|
| GET | `/api/health` | czy serwer działa | – |
| GET | `/api/summary` | liczby rekordów i datę ostatniego importu | Gabinet |
| GET | `/api/competitions` | 5 lig | filtry |
| GET | `/api/seasons` | sezony ze statystykami (z oznaczeniem niepełnego 2024/25) | filtry |
| GET | `/api/roles` | 13 ról z grupą pozycji i rolą do porównań | filtry |
| GET | `/api/clubs?season_id=` | kluby (opcjonalnie w sezonie, z ligą) | filtry |
| GET | `/api/players` | wyszukiwarka: zawodnik w klubie w sezonie, z filtrami, sortowaniem i stronami | Baza zawodników |
| GET | `/api/players/{player_id}` | profil: dane, sezony, historia wycen | Profil zawodnika |
| GET | `/api/players/{player_id}/statistics?season_id=` | statystyki z 11 tabel FBref, pogrupowane | Profil zawodnika |

## Parametry wyszukiwarki `/api/players`

| Parametr | Przykład | Znaczenie |
|---|---|---|
| `search` | `odegaard` | fragment imienia i nazwiska (wielkość liter i znaki diakrytyczne bez znaczenia) |
| `season_id`, `competition_id`, `club_id` | `2023`, `GB1` | sezon, liga, klub |
| `role_code`, `comparison_role_code`, `position_group` | `CB`, `DEF` | rola szczegółowa, rola do porównań, grupa pozycji |
| `minimum_minutes` | `900` | próg minut (900 = próg modelu) |
| `minimum_market_value_eur`, `maximum_market_value_eur` | `30000000` | przedział ceny |
| `maximum_age` | `23` | wiek w sezonie |
| `only_with_market_value` | `true` | tylko wiersze z wyceną |
| `sort_by`, `sort_descending` | `market_value_eur`, `true` | sortowanie (dozwolone kolumny; także `rating` – ocena z modelu) |
| `limit`, `offset` | `50`, `0` | podział na strony (limit 1–200) |

Każdy wiersz wyniku ma pole `rating` – ocenę z modelu (rozdział 3.4.2), tę samą co w profilu i algorytmach;
`null`, gdy zawodnik zagrał w klubie mniej niż 900 minut albo źródło nie ma potrzebnych statystyk.
Ocena nie jest kolumną bazy (liczy ją `rating_service`), dlatego przy `sort_by=rating` serwis sortuje
wszystkie trafienia w Pythonie (wiersze bez oceny na końcu).

Przykład: `minimum_minutes=900&only_with_market_value=true` daje dokładnie zbiór do modelu
(10 445 wierszy). Sprawdza to test.

## Kody błędów

| Kod | Kiedy |
|---|---|
| 404 | nie ma zawodnika o podanym id |
| 422 | błędny parametr (np. nieznana kolumna sortowania, limit > 200, cena min > max) |
| 503 | baza nie została zbudowana (komunikat mówi, który skrypt uruchomić) |

## Ocena, skład, optymalizacja, scenariusze (dodane 9.12.2026)

| Metoda | Ścieżka | Opis |
|---|---|---|
| GET | `/api/rating-model` | Kryteria i wagi oceny dla każdej grupy ról, przydatność pozycji, próg minut |
| GET | `/api/players/{player_id}/ratings` | Oceny zawodnika we wszystkich sezonach (z wyjaśnieniem: kryterium, waga, percentyl, wkład) |
| GET | `/api/ratings?season_id&comparison_role_code&competition_id&limit` | Ranking ocen w sezonie |
| GET | `/api/comparison?player_season_ids=1,2,3` | Porównanie 1–4 wierszy zawodnik–klub–sezon (422 przy złych id) |
| GET | `/api/formations` | 4 formacje z 11 pozycjami i wymaganą rolą |
| GET | `/api/clubs/{club_id}/squad?season_id&formation_name` | Kadra z oceną + najlepsza XI z własnych zawodników (metoda dokładna) |
| GET | `/api/clubs/{club_id}/upgrades?season_id&formation_name&slot_number&budget_eur&limit` | Najlepsi kandydaci z rynku na jedną pozycję (cena ≤ budżet), kolejność wg punktów na pozycji – do „przymierzania” na tablicy |
| GET | `/api/clubs/{club_id}/overview?season_id&formation_name&budget_eur` | Gabinet: skład + `summary` (średni wiek, wartość kadry, liczba z oceną), `lines` (siła bramki/obrony/pomocy/ataku – średnie punkty na pozycji, puste miejsce = 0), `depth` (dla każdej roli: zawodnicy XI, zmiennicy z oceną i bez oceny, status missing/no_backup/ok), `commentary` (zdania o ustawieniu), `weakest` (najsłabszy zawodnik XI + kandydat z rynku w budżecie) – dodane 27.12.2026 |
| GET | `/api/clubs/{club_id}/news?season_id&formation_name&budget_eur` | News – wiadomości klubu z danych: najsłabszy punkt XI (+ kandydat z rynku w budżecie), pozycje bez zawodnika / bez zmiennika, gra poza pozycją, największy spadek i zwyżka formy (≥ 5 pkt), zawodnicy 30+ w XI, zawodnicy bez oceny. Każda wiadomość: `kind, tone (alert/warning/good/info), title, text, details[], players[], link` (dodane 27.12.2026) |
| GET | `/api/optimization/methods` | 8 metod z etykietami i informacją, czy są losowe |
| POST | `/api/optimization/run` | Body: `club_id, season_id, formation_name, budget_eur, max_signings, methods[], seed, scenario_name?`. Metoda całkowitoliczbowa liczona zawsze (optimum = punkt odniesienia luki). Wynik zapisywany jako scenariusz (tabele `scenarios`, `optimization_runs`, `optimization_run_players`, `scenario_players`). 422 przy złych danych |
| POST | `/api/optimization/formations` | Porównanie 4 formacji dla klubu: obecna XI, optimum z transferami, zysk, wydatki (posortowane). Body: `club_id, season_id, budget_eur, max_signings` + opcje realizmu |
| GET | `/api/scenarios` | Lista scenariuszy |
| GET | `/api/scenarios/{id}` | Scenariusz z wynikami wszystkich metod (skład w `details_json`) |
| DELETE | `/api/scenarios/{id}` | Usunięcie scenariusza (204) |
| GET | `/api/experiments/latest` | Ostatnia seria eksperymentów z `data/experiments/` (404 gdy brak) |

**Opcje realizmu (9.12.2026)** w `/api/optimization/run` i `/api/optimization/formations`:
`price_scenario` (`valuation` | `pessimistic`), `max_sales` (0–5), `max_older_players` (0–11 albo null),
`older_age` (domyślnie 30). Wynik metody ma też `sales[]` i `sale_revenue_eur`; zawodnik kupowany –
`valuation_eur` i `price_range_eur {low, typical, high}`. Ocena zawodnika ma `rating_single_season`,
`league_offset`, `rating_previous_season`, a wyjaśnienie – dwa wiersze korekt (`is_adjustment`).

Uwaga: przebudowa bazy (`import_cleaned_data.py`) usuwa zapisane scenariusze.
