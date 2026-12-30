# Import danych do bazy

Rozdział pracy: **4.2** (oraz 4.1 – skąd pochodzą dane).

## Przepływ danych

```
surowe pliki (Transfermarkt, FBref)          ~/Desktop/Praca_Magisterska/dane_magisterka/transfermarket, f_brew  (tylko odczyt)
        │  czyszczenie: notatniki 01–08          ~/Desktop/Praca_Magisterska/dane_magisterka/cleaning_data
        ▼
oczyszczone CSV                              cleaning_data/output/
        │  scripts/import_data/copy_cleaned_data.py   (kopiuje, nic nie zmienia)
        ▼
data/processed/*.csv
        │  scripts/import_data/import_cleaned_data.py (buduje bazę od zera)
        ▼
data/database/elevenfold.sqlite  →  backend FastAPI  →  API  →  frontend React
```

## Jak uruchomić (z folderu głównego projektu)

```bash
backend/.venv/bin/python scripts/import_data/copy_cleaned_data.py
```

```bash
backend/.venv/bin/python scripts/import_data/import_cleaned_data.py
```

Czas: kilka sekund. Każde uruchomienie **usuwa starą bazę i buduje ją od nowa** – wynik
jest zawsze taki sam dla tych samych plików wejściowych.

## Co robi import (kod: `backend/app/database/database_builder.py`)

| Krok | Źródło | Tabela | Reguła |
|---|---|---|---|
| 1 | `schema.sql` | wszystkie | utworzenie tabel, kluczy, indeksów, widoków; wpisanie ról i formacji |
| 2 | `player_season_dataset.csv` (kod + nazwa kraju) | `countries` | 5 kodów bez nazwy w FBref uzupełnionych jak w notatniku 05 (np. KVX = Kosovo) |
| 3 | stała w kodzie | `competitions` | 5 lig: nazwa FBref → kod Transfermarkt |
| 4 | sezony z wycen i statystyk | `seasons` | daty 1 lipca – 30 czerwca; 2024/25 oznaczony jako niepełny |
| 5 | `club_map.csv` + `clubs_clean.csv` | `clubs` | nazwa FBref → nazwa z wycen → `club_id`; 4 kluby o innym zapisie nazwy przypisane ręcznie (Bologna, Roma, Lazio, Heidenheim) |
| 6 | `player_season_dataset.csv` | `club_seasons` | unikalne (klub, sezon, liga) |
| 7 | `player_season_dataset.csv` + `players_clean.csv` + `citizenship_codes.csv` | `players` | tylko zawodnicy połączeni z Transfermarkt; rola z pozycji szczegółowej; nazwa do wyszukiwania (oba zapisy, jeśli FBref pisze inaczej) |
| 8 | `player_valuations_clean.csv` | `player_valuations` | wszystkie wyceny zawodników z tabeli `players` |
| 9 | `player_season_dataset.csv` | `player_seasons` | wiersze z `player_id` (połączone) |
| 10 | `player_season_dataset.csv` | `stats_*` (11 tabel) | kolumny odczytane ze schematu; wiersz tylko, gdy zawodnik ma choć jedną wartość w danej tabeli |
| 11 | – | `import_runs` | zapis: kiedy, z jakiego folderu, ile rekordów w tabelach |
| 12 | – | – | kontrola `PRAGMA foreign_key_check` – przy błędzie import się przerywa |

## Liczby po imporcie (9.12.2026)

| Tabela | Rekordów |
|---|---|
| countries | 131 |
| competitions | 5 |
| seasons | 9 |
| roles | 13 |
| clubs | 144 |
| club_seasons | 682 |
| players | 6 307 |
| player_valuations | 104 967 |
| player_seasons | 19 125 |
| stats_standard, stats_shooting, stats_passing, stats_pass_types, stats_shot_creation, stats_defense, stats_possession, stats_miscellaneous | po 19 125 |
| stats_playing_time | 16 391 |
| stats_goalkeeping, stats_goalkeeping_advanced | po 1 299 |
| formations / formation_slots | 4 / 44 |
| scenarios, scenario_players, optimization_runs, optimization_run_players | 0 (wypełni aplikacja) |
| import_runs | 1 |

Czego nie importujemy: 145 wierszy FBref bez połączenia z Transfermarkt (0,06% minut –
opis w `cleaning_data/notes.md`), wyceny zawodników spoza 5 lig.

## Kontrola poprawności

Testy w `backend/tests/` budują bazę od zera i porównują ją z plikami: liczby rekordów,
sumy minut i statystyk, ceny w sezonie, integralność kluczy, zgodność ze zbiorem do modelu
(10 445 wierszy). Uruchomienie: w folderze `backend` → `.venv/bin/python -m pytest`.
