# Projekt bazy danych Elevenfold (SQLite)

Rozdziały pracy: **3.3** (projekt bazy) i **4.2** (implementacja, operacje SQL).

- Definicja bazy: `backend/app/database/schema.sql` – **jedyne** miejsce, gdzie opisana jest struktura.
- Diagram relacji: [`erd.md`](erd.md) (generowany ze schematu).
- Każda kolumna (typ, klucz, opis, jednostka): [`../data_dictionary/data_dictionary.md`](../data_dictionary/data_dictionary.md).
- Import danych: [`data_import.md`](data_import.md).

## 1. Założenia projektowe

1. **Baza powstaje wyłącznie z oczyszczonych danych** (notatniki 01–08 w `cleaning_data`).
   Import niczego nie czyści od nowa i nie wymyśla wartości.
2. **Jednostka obserwacji:** zawodnik w jednym klubie w jednym sezonie (`player_seasons`),
   tak jak w FBref. Zawodnik po zmianie klubu w trakcie sezonu ma dwa wiersze (decyzja 7.12.2026).
3. **Bez powielania danych:** przechowujemy wartości źródłowe (liczniki statystyk, wszystkie
   wyceny). Wartości liczone – procenty, statystyki na 90 minut, cena sezonu – liczymy
   zapytaniem (widoki) albo w aplikacji.
4. **Jednoznaczne identyfikatory:** zawodnik i klub – identyfikatory Transfermarkt
   (`player_id`, `club_id`); sezon – rok początku (`season_id = 2018` to 2018/19);
   liga – kod Transfermarkt (`GB1`); kraj – kod FBref (`ENG`).
5. **Integralność:** klucze obce z włączoną kontrolą (`PRAGMA foreign_keys = ON` w każdym
   połączeniu), ograniczenia `CHECK` dla wartości słownikowych, `UNIQUE` tam, gdzie para
   wartości musi być jedna (np. zawodnik + klub w sezonie).
6. **Przenośność:** prosty SQL (bez funkcji specyficznych dla SQLite poza `PRAGMA`), żeby
   ewentualne przeniesienie do PostgreSQL było łatwe.

## 2. Tabele

### A. Słowniki
| Tabela | Wiersze | Opis |
|---|---|---|
| `countries` | 131 | kraje (kody FBref); obywatelstwo zawodników i kraj ligi |
| `competitions` | 5 | ligi próby: Premier League, LaLiga, Serie A, Bundesliga, Ligue 1 |
| `seasons` | 9 | sezony 2017/18–2025/26: 7 ze statystykami (2018–2024) + 2 tylko z wycenami; flaga niepełnego sezonu 2024/25 |
| `roles` | 13 | role na boisku (z pozycji szczegółowej Transfermarkt), grupa pozycji i rola do porównań |

### B. Kluby
| Tabela | Wiersze | Opis |
|---|---|---|
| `clubs` | 144 | kluby, które grały w 5 ligach; trzy zapisy nazwy (pełna i krótka Transfermarkt, FBref) |
| `club_seasons` | 682 | klub w sezonie i lidze – klub może awansować lub spaść, więc liga zależy od sezonu |

### C. Zawodnicy i wyceny
| Tabela | Wiersze | Opis |
|---|---|---|
| `players` | 6 307 | zawodnicy połączeni FBref ↔ Transfermarkt; rola, obywatelstwo, sposób połączenia |
| `player_valuations` | 104 967 | pełna historia wycen tych zawodników (sezony 2017–2025) |

### D. Zawodnik w klubie w sezonie i statystyki
| Tabela | Wiersze | Opis |
|---|---|---|
| `player_seasons` | 19 125 | zawodnik w klubie w sezonie: wiek, pozycja FBref, mecze, minuty |
| `stats_standard` | 19 125 | gole, asysty, xG, xAG, akcje progresywne |
| `stats_shooting` | 19 125 | strzały |
| `stats_passing` | 19 125 | podania (celność, odległość, kluczowe) |
| `stats_pass_types` | 19 125 | rodzaje podań (stałe fragmenty, dośrodkowania…) |
| `stats_shot_creation` | 19 125 | akcje prowadzące do strzału / gola (SCA / GCA) |
| `stats_defense` | 19 125 | odbiory, bloki, przechwyty, wybicia |
| `stats_possession` | 19 125 | kontakty, dryblingi, prowadzenie piłki |
| `stats_miscellaneous` | 19 125 | faule, kartki, pojedynki główkowe, odzyskane piłki |
| `stats_playing_time` | 16 391 | wejścia z ławki, wynik drużyny z zawodnikiem na boisku (sezon 2020/21 prawie pusty w źródle) |
| `stats_goalkeeping` | 1 299 | statystyki bramkarskie – tylko bramkarze |
| `stats_goalkeeping_advanced` | 1 299 | PSxG, gra nogami bramkarza – tylko bramkarze |

**Dlaczego 11 tabel statystyk, a nie jedna?** Statystyk jest 140; jedna tabela byłaby
nieczytelna i miałaby tysiące pustych pól (np. statystyki bramkarskie u zawodników z pola).
Podział odpowiada plikom źródłowym FBref, więc łatwo sprawdzić pochodzenie każdej wartości.
Tabele statystyk łączą się z `player_seasons` relacją **jeden do jednego** (ten sam klucz).

### E. Dane aplikacji (wypełniane przez użytkownika i algorytmy)
| Tabela | Opis | Moduł aplikacji |
|---|---|---|
| `formations` | formacje: 4 używane w eksperymentach (4-3-3, 4-4-2, 4-2-3-1, 3-5-2) + 10 dodatkowych dla tablicy taktycznej (27.12.2026: 3-4-3, 4-1-4-1, 4-4-1-1, 4-1-2-1-2, 4-2-2-2, 4-3-2-1, 3-4-1-2, 3-4-2-1, 5-3-2, 5-4-1) | Taktyka |
| `formation_slots` | 11 miejsc w formacji z wymaganą rolą – **wymagania pozycyjne** | Taktyka, Optymalizacja |
| `scenarios` | scenariusz transferowy: klub, sezon danych, formacja, **budżet**, limit transferów | Budowanie składu, Scenariusze |
| `scenario_players` | zawodnicy w scenariuszu (obecni lub cele transferowe) i ich koszt | Budowanie składu, Scenariusze |
| `optimization_runs` | uruchomienie algorytmu: metoda, parametry, seed, czas, funkcja celu, wersja danych | Optymalizacja, rozdział 5 |
| `optimization_run_players` | zawodnicy wybrani przez algorytm | Optymalizacja |
| `watchlist_players` | lista obserwowanych zawodników (wiersz zawodnik–klub–sezon) dla wybranego klubu, z notatką skauta – dodana 26.12.2026 | Baza zawodników (Obserwowani) |
| `import_runs` | rejestr budowy bazy (kiedy, skąd, ile rekordów) – wersja danych dla eksperymentów | – |

Tabele E są puste do czasu budowy modułów. Ich szczegóły (np. funkcja celu, ograniczenia)
doprecyzuje model matematyczny z rozdziału 3.4 – parametry metod zapisujemy jako JSON,
żeby nie zmieniać schematu przy każdym nowym parametrze.

## 3. Relacje

| Relacja | Typ | Znaczenie |
|---|---|---|
| `competitions` → `countries` | wiele do jednego | liga należy do kraju |
| `club_seasons` → `clubs`, `seasons`, `competitions` | wiele do jednego | klub w danym sezonie gra w jednej lidze |
| `players` → `countries` (2×), `roles` | wiele do jednego | narodowość sportowa (FBref), obywatelstwo (Transfermarkt), rola |
| `roles` → `roles` | wiele do jednego (z samą sobą) | rzadka rola wskazuje rolę do porównań (LM → LW) |
| `player_valuations` → `players`, `seasons` | wiele do jednego | zawodnik ma wiele wycen; wycena należy do sezonu |
| `player_seasons` → `players`, `club_seasons` | wiele do jednego | zawodnik ma wiele sezonów; klub w sezonie ma wielu zawodników |
| `stats_*` → `player_seasons` | jeden do jednego | statystyki danego zawodnika w klubie w sezonie |
| `formation_slots` → `formations`, `roles` | wiele do jednego | formacja ma 11 miejsc z rolami |
| `scenarios` ↔ `players` (przez `scenario_players`) | **wiele do wielu** | scenariusz ma wielu zawodników; zawodnik może być w wielu scenariuszach |
| `optimization_runs` ↔ `players` (przez `optimization_run_players`) | **wiele do wielu** | wynik algorytmu = zbiór zawodników |
| `optimization_runs` → `scenarios`, `import_runs` | wiele do jednego | uruchomienie dotyczy scenariusza i wersji danych |
| `watchlist_players` → `clubs`, `player_seasons` | wiele do jednego | klub obserwuje wielu zawodników; ten sam zawodnik raz na liście klubu (UNIQUE) |

Usuwanie: statystyki i elementy scenariuszy/uruchomień usuwają się razem z rekordem
nadrzędnym (`ON DELETE CASCADE`); zawodnika, klubu czy sezonu z danymi nie da się usunąć
(klucz obcy zablokuje operację).

## 4. Widoki

| Widok | Co zwraca |
|---|---|
| `view_player_season_market_values` | cena zawodnika w sezonie = **ostatnia wycena w sezonie** (decyzja 7.12.2026) |
| `view_player_season_overview` | zawodnik w klubie w sezonie z opisem: zawodnik, rola, klub, liga, sezon, minuty, cena, liczba klubów w sezonie i klub główny |

**Zbiór do modelu** (notatnik 08) to zapytanie:
```sql
SELECT * FROM view_player_season_overview
WHERE minutes >= 900 AND market_value_eur IS NOT NULL;   -- 10 445 wierszy, 3 712 zawodników
```
Test `test_view_reproduces_model_dataset` sprawdza, że wynik jest identyczny z plikiem z czyszczenia.

## 5. Indeksy

Klucze główne i kolumny `UNIQUE` mają indeksy automatycznie. Dodatkowe indeksy (11) dotyczą
pól używanych w wyszukiwaniu i łączeniu: nazwa do wyszukiwania i rola zawodnika, sezon i liga
klubu, minuty (próg 900), wyceny zawodnika w sezonie, rola w formacji, zawodnicy
w scenariuszach i wynikach algorytmów.

## 6. Przykładowe zapytania

```sql
-- Lewi obrońcy z Serie A 2023/24 z co najmniej 900 minutami, od najtańszego
SELECT full_name, club_name, minutes, market_value_eur
FROM view_player_season_overview
WHERE comparison_role_code = 'LB' AND competition_id = 'IT1' AND season_id = 2023
  AND minutes >= 900 AND market_value_eur IS NOT NULL
ORDER BY market_value_eur;

-- Historia wyceny zawodnika
SELECT valuation_date, market_value_eur, club_name_at_valuation
FROM player_valuations WHERE player_id = 342229 ORDER BY valuation_date;

-- Gole na 90 minut (statystyka liczona, nieprzechowywana)
SELECT player_seasons.player_id, stats_standard.goals * 90.0 / player_seasons.minutes AS goals_per_90
FROM player_seasons JOIN stats_standard USING (player_season_id);
```

## 7. Znane ograniczenia danych

- Bramkarze 2022/23: plik bramkarzy FBref ma tylko 111 wierszy (inne sezony ok. 200) –
  59 ze 126 bramkarzy z min. 900 minutami nie ma statystyk bramkarskich.

- Sezon 2024/25 niepełny (`seasons.is_complete_in_data = 0`).
- Tabela czasu gry FBref ma dla sezonu 2020/21 tylko 82 wiersze (65 w bazie).
- 45 zawodników bez kodu obywatelstwa: 43 nie ma obywatelstwa w Transfermarkt, a 2 mają
  kraj, którego nie ma w FBref (oryginalny zapis w `citizenship_name`). Narodowość sportowa
  z FBref (`nationality_code`) brakuje tylko u 6 zawodników.
- 2 zawodników bez daty urodzenia i roli w Transfermarkt (rok urodzenia z FBref jest zawsze).
- `role_code` to obecna pozycja zawodnika (jedna na całą karierę), nie pozycja z danego sezonu.
- Wartość rynkowa to szacunek Transfermarkt, a nie kwota transferu. Tabeli transferów
  nie ma – plik `transfers.csv` nie był czyszczony (możliwe rozszerzenie).
- Dane nie wyrównują siły lig i drużyn – temat do modelu oceny (rozdział 3.4).
