# Architektura aplikacji Elevenfold

Rozdziały pracy: **3.1** (wymagania), **3.2** (architektura).

## Warstwy i przepływ danych

```
oczyszczone dane (CSV) ──import──▶ SQLite ──▶ backend FastAPI ──REST API (JSON)──▶ frontend React
                                     ▲              │
                                     │              └── algorithms/ (model oceny, optymalizacja)
                                     └──────────────── działają też bez interfejsu (eksperymenty)
```

| Część | Technologia | Odpowiada za | Czego NIE robi |
|---|---|---|---|
| `data/` + `scripts/` | Python, pandas | budowa bazy z oczyszczonych danych | nie czyści danych od nowa (to robi `cleaning_data`) |
| baza | SQLite | przechowywanie danych, relacje, integralność | – |
| `backend/` | Python, FastAPI | dostęp do bazy, logika, model oceny, algorytmy, API | nie generuje wyglądu |
| `frontend/` | React (Vite, JavaScript) | interfejs użytkownika | nie łączy się z bazą, nie zawiera SQL |

## Warstwy backendu (kierunek zależności: od góry w dół)

```
api/routes      – przyjmuje żądanie HTTP, zwraca odpowiedź
    ▼
services        – logika biznesowa (filtrowanie, budżet, ocena)
    ▼
repositories    – zapytania SQL (jedyne miejsce z SQL)
    ▼
database        – połączenie z SQLite (klucze obce włączone)
```
Obok: `schemas` (format danych API), `models` (rekordy z bazy), `algorithms` (obliczenia),
`core` (konfiguracja), `utils` (narzędzia). Ta sama nazwa zmiennej w bazie, modelu, schemacie
API i we frontendzie – np. `market_value_eur` wszędzie oznacza to samo.

## Moduły aplikacji (frontend → dane)

| Moduł | Ekran (`frontend/src/pages/`) | Główne tabele / widoki |
|---|---|---|
| Gabinet | `dashboard/` | podsumowania z wielu tabel, `scenarios` |
| Baza zawodników | `player-database/` | `view_player_season_overview`, `players` |
| Profil zawodnika | `player-profile/` | `players`, `player_seasons`, `stats_*`, `player_valuations` |
| Porównywarka | `player-comparison/` | `stats_*`, `roles` (porównanie w obrębie roli) |
| Budowanie składu | `squad-builder/` | `scenarios`, `scenario_players`, `formations` |
| Taktyka | `tactics/` | `formations`, `formation_slots`, `roles` |
| Optymalizacja | `optimization/` | `optimization_runs`, `optimization_run_players` |
| Scenariusze | `scenarios/` | `scenarios`, `scenario_players` |

## Decyzje techniczne

| Decyzja | Uzasadnienie |
|---|---|
| SQLite (decyzja 9.12.2026) | jeden plik, bez serwera; wystarcza dla ok. 20 tys. wierszy statystyk; SQL pisany przenośnie |
| identyfikatory z Transfermarkt | stabilne, jednoznaczne, łączą statystyki z wycenami |
| statystyki w 11 tabelach 1:1 | czytelność, brak pustych kolumn bramkarskich, zgodność z plikami źródłowymi FBref |
| wartości liczone nieprzechowywane | brak powielania danych; jedna definicja (np. cena sezonu w widoku) |
| schemat jako jedyna definicja kolumn | import i słownik zmiennych czytają kolumny ze schematu – brak rozbieżności |
| algorytmy bez interfejsu | wymaganie badawcze – eksperymenty z Pythona |
