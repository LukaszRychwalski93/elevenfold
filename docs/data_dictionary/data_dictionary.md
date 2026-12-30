# Słownik zmiennych bazy Elevenfold

Plik generowany automatycznie przez `scripts/database/generate_data_dictionary.py`
ze schematu `backend/app/database/schema.sql` – **nie edytować ręcznie**
(zmiany opisów wprowadza się w komentarzach schematu).

Oznaczenia: **PK** – klucz główny, **FK** – klucz obcy (→ tabela.kolumna), **wymagane** – kolumna nie może być pusta.

## `countries`

Elevenfold – schemat bazy danych SQLite (wersja docelowa) To JEDYNA definicja struktury bazy. Opis każdej kolumny jest w komentarzu obok niej (format: "-- opis [jednostka]") – z tych komentarzy generowany jest słownik zmiennych (scripts/database/generate_data_dictionary.py), więc dokumentacja zawsze zgadza się z bazą. Części schematu: A. Słowniki: kraje, ligi, sezony, role na boisku B. Kluby i ich sezony w ligach C. Zawodnicy i historia wycen D. Zawodnik w klubie w sezonie + statystyki (11 tabel tematycznych jak w FBref) E. Dane aplikacji: formacje, scenariusze transferowe, uruchomienia optymalizacji F. Widoki (gotowe zestawienia do zapytań) Konwencje: nazwy po angielsku; daty jako tekst ISO "RRRR-MM-DD"; wartości tak/nie jako INTEGER 0/1; sezon = rok jego początku (2018 = sezon 2018/19); pieniądze w euro (EUR). SQL piszemy prosto, żeby ewentualne przeniesienie do PostgreSQL było łatwe. A. SŁOWNIKI Kraje (kody 3-literowe jak w FBref). Używane dla obywatelstwa zawodników i krajów lig.

| Kolumna | Typ | Klucz | Wymagane | Opis | Jednostka |
|---|---|---|---|---|---|
| `country_code` | TEXT | PK | tak | kod kraju FBref, np. ENG, POL |  |
| `country_name` | TEXT |  | tak | nazwa kraju po angielsku |  |

## `competitions`

Ligi w próbie badawczej (5 lig).

| Kolumna | Typ | Klucz | Wymagane | Opis | Jednostka |
|---|---|---|---|---|---|
| `competition_id` | TEXT | PK | tak | kod ligi Transfermarkt, np. GB1 |  |
| `competition_name` | TEXT |  | tak | nazwa ligi, np. Premier League |  |
| `country_code` | TEXT | FK → countries.country_code | tak | kraj ligi |  |

## `seasons`

Sezony. Obejmują sezony ze statystykami (2018–2024) i sezony, z których są tylko wyceny.

| Kolumna | Typ | Klucz | Wymagane | Opis | Jednostka |
|---|---|---|---|---|---|
| `season_id` | INTEGER | PK | tak | rok początku sezonu, np. 2018 = 2018/19 |  |
| `season_label` | TEXT |  | tak | zapis sezonu, np. 2018/19 |  |
| `start_date` | TEXT |  | tak | pierwszy dzień sezonu (1 lipca) | data |
| `end_date` | TEXT |  | tak | ostatni dzień sezonu (30 czerwca) | data |
| `has_player_statistics` | INTEGER |  | tak | 1 = są statystyki FBref z tego sezonu |  |
| `is_complete_in_data` | INTEGER |  | tak | 1 = statystyki z pełnego sezonu; 0 = sezon niepełny lub bez statystyk |  |

## `roles`

Role na boisku (pozycja szczegółowa z Transfermarkt) i grupy pozycji.

| Kolumna | Typ | Klucz | Wymagane | Opis | Jednostka |
|---|---|---|---|---|---|
| `role_code` | TEXT | PK | tak | kod roli, np. CB |  |
| `role_name` | TEXT |  | tak | nazwa w Transfermarkt (sub_position), np. Centre-Back |  |
| `role_name_polish` | TEXT |  | tak | nazwa po polsku do interfejsu |  |
| `position_group` | TEXT |  | tak | grupa pozycji: bramkarz, obrona, pomoc, atak |  |
| `comparison_role_code` | TEXT | FK → roles.role_code | tak | rola do porównań (rzadkie role dołączone do najbliższych) |  |

## `clubs`

B. KLUBY Kluby, które grały w 5 ligach w sezonach 2018–2024.

| Kolumna | Typ | Klucz | Wymagane | Opis | Jednostka |
|---|---|---|---|---|---|
| `club_id` | INTEGER | PK | tak | identyfikator klubu z Transfermarkt |  |
| `club_name` | TEXT |  | tak | pełna nazwa z Transfermarkt, np. Associazione Sportiva Roma |  |
| `short_name` | TEXT |  | tak | nazwa z historii wycen Transfermarkt, np. AS Roma |  |
| `fbref_name` | TEXT |  | tak | nazwa w FBref, np. Roma |  |

## `club_seasons`

Klub w danym sezonie i lidze (klub może spaść lub awansować – liga zależy od sezonu).

| Kolumna | Typ | Klucz | Wymagane | Opis | Jednostka |
|---|---|---|---|---|---|
| `club_season_id` | INTEGER | PK | tak | identyfikator (nadawany przy imporcie) |  |
| `club_id` | INTEGER | FK → clubs.club_id | tak | klub |  |
| `season_id` | INTEGER | FK → seasons.season_id | tak | sezon |  |
| `competition_id` | TEXT | FK → competitions.competition_id | tak | liga, w której klub grał w tym sezonie |  |

## `players`

C. ZAWODNICY I WYCENY Zawodnicy z 5 lig połączeni między FBref a Transfermarkt.

| Kolumna | Typ | Klucz | Wymagane | Opis | Jednostka |
|---|---|---|---|---|---|
| `player_id` | INTEGER | PK | tak | identyfikator zawodnika z Transfermarkt |  |
| `full_name` | TEXT |  | tak | imię i nazwisko w Transfermarkt |  |
| `first_name` | TEXT |  |  | imię (puste u zawodników znanych z jednego członu, np. Pedri) |  |
| `last_name` | TEXT |  | tak | nazwisko lub pseudonim |  |
| `fbref_name` | TEXT |  | tak | zapis w FBref (może się różnić od Transfermarkt) |  |
| `search_name` | TEXT |  | tak | nazwa do wyszukiwania: małe litery, bez znaków diakrytycznych |  |
| `date_of_birth` | TEXT |  |  | data urodzenia z Transfermarkt (pusta u 2 zawodników) | data |
| `birth_year` | INTEGER |  | tak | rok urodzenia z FBref | rok |
| `nationality_code` | TEXT | FK → countries.country_code |  | reprezentacja / narodowość sportowa z FBref |  |
| `citizenship_country_code` | TEXT | FK → countries.country_code |  | obywatelstwo z Transfermarkt jako kod kraju |  |
| `citizenship_name` | TEXT |  |  | obywatelstwo z Transfermarkt w oryginalnym zapisie |  |
| `transfermarkt_position` | TEXT |  |  | pozycja ogólna z Transfermarkt |  |
| `role_code` | TEXT | FK → roles.role_code |  | rola na boisku (obecna pozycja szczegółowa z Transfermarkt) |  |
| `match_method` | TEXT |  | tak | sposób połączenia FBref z Transfermarkt (notatnik 06) |  |

## `player_valuations`

Pełna historia wycen rynkowych z Transfermarkt.

| Kolumna | Typ | Klucz | Wymagane | Opis | Jednostka |
|---|---|---|---|---|---|
| `valuation_id` | INTEGER | PK | tak | identyfikator (nadawany przy imporcie) |  |
| `player_id` | INTEGER | FK → players.player_id | tak | zawodnik |  |
| `valuation_date` | TEXT |  | tak | dzień wyceny | data |
| `season_id` | INTEGER | FK → seasons.season_id | tak | sezon, do którego należy wycena (lipiec–czerwiec) |  |
| `market_value_eur` | INTEGER |  | tak | wartość rynkowa | EUR |
| `club_name_at_valuation` | TEXT |  |  | klub w dniu wyceny wg Transfermarkt (także spoza 5 lig; „Without Club” = bez klubu) |  |

## `player_seasons`

D. ZAWODNIK W KLUBIE W SEZONIE + STATYSTYKI Jeden wiersz player_seasons = zawodnik w jednym klubie w jednym sezonie (jak w FBref). Zawodnik, który zmienił klub w trakcie sezonu, ma dwa wiersze (decyzja 7.12.2026). Statystyki są w 11 tabelach tematycznych (jak pliki FBref), połączonych relacją 1:1. Przechowujemy tylko wartości ze źródła (liczniki). Wartości liczone z nich – procenty i statystyki na 90 minut – wylicza aplikacja (nie przechowujemy kopii danych). Kilka kolumn źródłowych da się wyliczyć z innych (np. goals_assists = goals + assists); zostawiamy je w wersji z FBref, bo źródło podaje je zaokrąglone.

| Kolumna | Typ | Klucz | Wymagane | Opis | Jednostka |
|---|---|---|---|---|---|
| `player_season_id` | INTEGER | PK | tak | identyfikator (nadawany przy imporcie) |  |
| `player_id` | INTEGER | FK → players.player_id | tak | zawodnik |  |
| `club_season_id` | INTEGER | FK → club_seasons.club_season_id | tak | klub, sezon i liga |  |
| `age` | INTEGER |  | tak | wiek zawodnika w sezonie wg FBref | lata |
| `fbref_position` | TEXT |  | tak | pozycje z FBref w tym sezonie, np. MF,FW (pierwsza = główna) |  |
| `matches_played` | INTEGER |  | tak | rozegrane mecze | mecze |
| `starts` | INTEGER |  | tak | mecze w pierwszym składzie | mecze |
| `minutes` | INTEGER |  | tak | rozegrane minuty | min |
| `nineties_played` | REAL |  | tak | minuty / 90, liczba „pełnych meczów” | 90 min |

## `stats_standard`

Statystyki podstawowe (FBref: standard_stats)

| Kolumna | Typ | Klucz | Wymagane | Opis | Jednostka |
|---|---|---|---|---|---|
| `player_season_id` | INTEGER | PK, FK → player_seasons.player_season_id | tak | zawodnik w klubie w sezonie |  |
| `goals` | INTEGER |  |  | gole (bez samobójczych) | gole |
| `assists` | INTEGER |  |  | asysty | asysty |
| `goals_assists` | INTEGER |  |  | gole + asysty | liczba |
| `non_penalty_goals` | INTEGER |  |  | gole bez rzutów karnych | gole |
| `penalty_kicks` | INTEGER |  |  | gole z rzutów karnych | gole |
| `penalty_kicks_attempted` | INTEGER |  |  | wykonane rzuty karne | strzały |
| `yellow_cards` | INTEGER |  |  | żółte kartki | kartki |
| `red_cards` | INTEGER |  |  | czerwone kartki | kartki |
| `xg` | REAL |  |  | gole oczekiwane (xG) – suma szans na gola ze strzałów zawodnika | gole |
| `non_penalty_xg` | REAL |  |  | xG bez rzutów karnych | gole |
| `xag` | REAL |  |  | oczekiwane gole po podaniach zawodnika (xAG) | gole |
| `non_pen_xg_plus_xag` | REAL |  |  | xG bez karnych + xAG | gole |
| `progressive_carries` | INTEGER |  |  | progresywne prowadzenia piłki (wyraźnie w stronę bramki rywala) | akcje |
| `progressive_passes` | INTEGER |  |  | progresywne podania (wyraźnie w stronę bramki rywala) | podania |
| `progressive_passes_received` | INTEGER |  |  | otrzymane progresywne podania | podania |

## `stats_shooting`

Strzały (FBref: shooting)

| Kolumna | Typ | Klucz | Wymagane | Opis | Jednostka |
|---|---|---|---|---|---|
| `player_season_id` | INTEGER | PK, FK → player_seasons.player_season_id | tak | zawodnik w klubie w sezonie |  |
| `shots` | INTEGER |  |  | strzały (bez rzutów karnych) | strzały |
| `shots_on_target` | INTEGER |  |  | strzały celne | strzały |
| `free_kick_shots` | INTEGER |  |  | strzały z rzutów wolnych | strzały |
| `goals_minus_xg` | REAL |  |  | gole minus xG – skuteczność ponad oczekiwania | gole |
| `non_penalty_goals_minus_xg` | REAL |  |  | gole bez karnych minus xG bez karnych | gole |

## `stats_passing`

Podania (FBref: passing)

| Kolumna | Typ | Klucz | Wymagane | Opis | Jednostka |
|---|---|---|---|---|---|
| `player_season_id` | INTEGER | PK, FK → player_seasons.player_season_id | tak | zawodnik w klubie w sezonie |  |
| `passes_completed` | INTEGER |  |  | podania celne | podania |
| `passes_attempted` | INTEGER |  |  | podania wykonane | podania |
| `total_pass_distance` | INTEGER |  |  | łączna odległość celnych podań | jardy |
| `progressive_pass_distance` | INTEGER |  |  | odległość celnych podań w stronę bramki rywala | jardy |
| `short_passes_completed` | INTEGER |  |  | celne podania krótkie (5–15 jardów) | podania |
| `short_passes_attempted` | INTEGER |  |  | wykonane podania krótkie | podania |
| `medium_passes_completed` | INTEGER |  |  | celne podania średnie (15–30 jardów) | podania |
| `medium_passes_attempted` | INTEGER |  |  | wykonane podania średnie | podania |
| `long_passes_completed` | INTEGER |  |  | celne podania długie (ponad 30 jardów) | podania |
| `long_passes_attempted` | INTEGER |  |  | wykonane podania długie | podania |
| `xa` | REAL |  |  | oczekiwane asysty (xA) – szansa, że podanie stanie się asystą | asysty |
| `assists_minus_xag` | REAL |  |  | asysty minus xAG | asysty |
| `key_passes` | INTEGER |  |  | podania kluczowe (bezpośrednio przed strzałem) | podania |
| `passes_into_final_third` | INTEGER |  |  | celne podania w ostatnią tercję boiska | podania |
| `passes_into_penalty_area` | INTEGER |  |  | celne podania w pole karne | podania |
| `crosses_into_penalty_area` | INTEGER |  |  | celne dośrodkowania w pole karne | podania |

## `stats_pass_types`

Rodzaje podań (FBref: passing_type)

| Kolumna | Typ | Klucz | Wymagane | Opis | Jednostka |
|---|---|---|---|---|---|
| `player_season_id` | INTEGER | PK, FK → player_seasons.player_season_id | tak | zawodnik w klubie w sezonie |  |
| `live_ball_passes` | INTEGER |  |  | podania w grze | podania |
| `dead_ball_passes` | INTEGER |  |  | podania ze stałych fragmentów | podania |
| `free_kick_passes` | INTEGER |  |  | podania z rzutów wolnych | podania |
| `through_balls` | INTEGER |  |  | podania prostopadłe | podania |
| `switches` | INTEGER |  |  | zmiany strony gry (ponad 40 jardów szerokości boiska) | podania |
| `crosses` | INTEGER |  |  | dośrodkowania | podania |
| `throw_ins` | INTEGER |  |  | wrzuty z autu | podania |
| `corner_kicks` | INTEGER |  |  | rzuty rożne | podania |
| `inswinging_corners` | INTEGER |  |  | rzuty rożne dokręcane do bramki | podania |
| `outswinging_corners` | INTEGER |  |  | rzuty rożne odkręcane od bramki | podania |
| `straight_corners` | INTEGER |  |  | rzuty rożne proste | podania |
| `passes_offside` | INTEGER |  |  | podania zakończone spalonym | podania |
| `own_passes_blocked` | INTEGER |  |  | podania zawodnika zablokowane przez rywala | podania |

## `stats_shot_creation`

Akcje prowadzące do strzału i gola (FBref: gca)

| Kolumna | Typ | Klucz | Wymagane | Opis | Jednostka |
|---|---|---|---|---|---|
| `player_season_id` | INTEGER | PK, FK → player_seasons.player_season_id | tak | zawodnik w klubie w sezonie |  |
| `shot_creating_actions` | INTEGER |  |  | akcje prowadzące do strzału (SCA; 2 akcje przed strzałem) | akcje |
| `pass_live_sca` | INTEGER |  |  | SCA: podanie w grze | akcje |
| `pass_dead_sca` | INTEGER |  |  | SCA: podanie ze stałego fragmentu | akcje |
| `take_on_sca` | INTEGER |  |  | SCA: udany drybling | akcje |
| `shot_sca` | INTEGER |  |  | SCA: strzał, po którym był kolejny strzał | akcje |
| `foul_drawn_sca` | INTEGER |  |  | SCA: wywalczony faul | akcje |
| `defensive_action_sca` | INTEGER |  |  | SCA: akcja obronna | akcje |
| `goal_creating_actions` | INTEGER |  |  | akcje prowadzące do gola (GCA) | akcje |
| `pass_live_gca` | INTEGER |  |  | GCA: podanie w grze | akcje |
| `pass_dead_gca` | INTEGER |  |  | GCA: podanie ze stałego fragmentu | akcje |
| `take_on_gca` | INTEGER |  |  | GCA: udany drybling | akcje |
| `shot_gca` | INTEGER |  |  | GCA: strzał, po którym padł gol z dobitki | akcje |
| `foul_drawn_gca` | INTEGER |  |  | GCA: wywalczony faul | akcje |
| `defensive_action_gca` | INTEGER |  |  | GCA: akcja obronna | akcje |

## `stats_defense`

Obrona (FBref: defense)

| Kolumna | Typ | Klucz | Wymagane | Opis | Jednostka |
|---|---|---|---|---|---|
| `player_season_id` | INTEGER | PK, FK → player_seasons.player_season_id | tak | zawodnik w klubie w sezonie |  |
| `tackles` | INTEGER |  |  | odbiory (wślizgi i atakowanie rywala) | akcje |
| `tackles_won` | INTEGER |  |  | odbiory, po których drużyna przejęła piłkę | akcje |
| `def_third_tackles` | INTEGER |  |  | odbiory we własnej tercji | akcje |
| `mid_third_tackles` | INTEGER |  |  | odbiory w środkowej tercji | akcje |
| `att_third_tackles` | INTEGER |  |  | odbiory w tercji rywala | akcje |
| `dribblers_tackled` | INTEGER |  |  | zatrzymani dryblujący rywale | akcje |
| `dribblers_challenged` | INTEGER |  |  | próby zatrzymania dryblującego rywala | akcje |
| `challenges_lost` | INTEGER |  |  | przegrane próby zatrzymania dryblującego | akcje |
| `blocks` | INTEGER |  |  | bloki (strzały i podania) | akcje |
| `shots_blocked` | INTEGER |  |  | zablokowane strzały rywali | akcje |
| `opponent_passes_blocked` | INTEGER |  |  | zablokowane podania rywali | akcje |
| `interceptions` | INTEGER |  |  | przechwyty | akcje |
| `tackles_interceptions` | INTEGER |  |  | odbiory + przechwyty | akcje |
| `clearances` | INTEGER |  |  | wybicia | akcje |
| `errors` | INTEGER |  |  | błędy prowadzące do strzału rywala | akcje |

## `stats_possession`

Posiadanie piłki (FBref: possession)

| Kolumna | Typ | Klucz | Wymagane | Opis | Jednostka |
|---|---|---|---|---|---|
| `player_season_id` | INTEGER | PK, FK → player_seasons.player_season_id | tak | zawodnik w klubie w sezonie |  |
| `touches` | INTEGER |  |  | kontakty z piłką | kontakty |
| `def_pen_area_touches` | INTEGER |  |  | kontakty we własnym polu karnym | kontakty |
| `def_third_touches` | INTEGER |  |  | kontakty we własnej tercji | kontakty |
| `mid_third_touches` | INTEGER |  |  | kontakty w środkowej tercji | kontakty |
| `att_third_touches` | INTEGER |  |  | kontakty w tercji rywala | kontakty |
| `att_pen_area_touches` | INTEGER |  |  | kontakty w polu karnym rywala | kontakty |
| `live_ball_touches` | INTEGER |  |  | kontakty w grze (bez stałych fragmentów) | kontakty |
| `take_ons_attempted` | INTEGER |  |  | próby dryblingu | akcje |
| `take_ons_successful` | INTEGER |  |  | udane dryblingi | akcje |
| `take_ons_tackled` | INTEGER |  |  | dryblingi zatrzymane przez rywala | akcje |
| `carries` | INTEGER |  |  | prowadzenia piłki | akcje |
| `total_distance_carried` | INTEGER |  |  | łączny dystans prowadzenia piłki | jardy |
| `progressive_carries_distance` | INTEGER |  |  | dystans prowadzenia w stronę bramki rywala | jardy |
| `carries_into_final_third` | INTEGER |  |  | prowadzenia do ostatniej tercji | akcje |
| `carries_into_penalty_area` | INTEGER |  |  | prowadzenia w pole karne | akcje |
| `miscontrols` | INTEGER |  |  | nieudane przyjęcia piłki | akcje |
| `dispossessed` | INTEGER |  |  | straty piłki po ataku rywala | akcje |
| `passes_received` | INTEGER |  |  | otrzymane celne podania | podania |

## `stats_miscellaneous`

Pozostałe (FBref: misc)

| Kolumna | Typ | Klucz | Wymagane | Opis | Jednostka |
|---|---|---|---|---|---|
| `player_season_id` | INTEGER | PK, FK → player_seasons.player_season_id | tak | zawodnik w klubie w sezonie |  |
| `second_yellow_cards` | INTEGER |  |  | drugie żółte kartki | kartki |
| `fouls` | INTEGER |  |  | popełnione faule | faule |
| `fouls_drawn` | INTEGER |  |  | wywalczone faule | faule |
| `offsides` | INTEGER |  |  | spalone | liczba |
| `penalties_won` | INTEGER |  |  | wywalczone rzuty karne | liczba |
| `penalties_conceded` | INTEGER |  |  | spowodowane rzuty karne | liczba |
| `own_goals` | INTEGER |  |  | gole samobójcze | gole |
| `ball_recoveries` | INTEGER |  |  | odzyskane wolne piłki | akcje |
| `aerials_won` | INTEGER |  |  | wygrane pojedynki główkowe | pojedynki |
| `aerials_lost` | INTEGER |  |  | przegrane pojedynki główkowe | pojedynki |

## `stats_playing_time`

Czas gry i wynik drużyny z zawodnikiem na boisku (FBref: playing_time). Sezon 2020/21 prawie pusty: w pliku FBref tylko 82 wiersze (zamiast ok. 2 700) – ograniczenie źródła.

| Kolumna | Typ | Klucz | Wymagane | Opis | Jednostka |
|---|---|---|---|---|---|
| `player_season_id` | INTEGER | PK, FK → player_seasons.player_season_id | tak | zawodnik w klubie w sezonie |  |
| `complete_matches_played` | INTEGER |  |  | mecze rozegrane w całości | mecze |
| `subs` | INTEGER |  |  | wejścia z ławki | mecze |
| `unused_sub` | INTEGER |  |  | mecze na ławce bez wejścia | mecze |
| `team_goals_while_on_pitch` | INTEGER |  |  | gole drużyny, gdy zawodnik był na boisku | gole |
| `team_goals_conceded_while_on_pitch` | INTEGER |  |  | gole stracone, gdy zawodnik był na boisku | gole |
| `goals_minus_conceded_while_on_pitch` | INTEGER |  |  | bilans bramek z zawodnikiem na boisku | gole |
| `team_xg_while_on_pitch` | REAL |  |  | xG drużyny z zawodnikiem na boisku | gole |
| `team_xg_conceded_while_on_pitch` | REAL |  |  | xG rywali z zawodnikiem na boisku | gole |
| `team_xg_minus_xga_while_on_pitch` | REAL |  |  | bilans xG z zawodnikiem na boisku | gole |

## `stats_goalkeeping`

Bramkarze (FBref: keeper). Wiersze tylko dla bramkarzy.

| Kolumna | Typ | Klucz | Wymagane | Opis | Jednostka |
|---|---|---|---|---|---|
| `player_season_id` | INTEGER | PK, FK → player_seasons.player_season_id | tak | zawodnik w klubie w sezonie |  |
| `goals_against` | INTEGER |  |  | stracone gole | gole |
| `shots_on_target_against` | INTEGER |  |  | celne strzały rywali | strzały |
| `saves` | INTEGER |  |  | obronione strzały | strzały |
| `wins` | INTEGER |  |  | zwycięstwa w meczach bramkarza | mecze |
| `draws` | INTEGER |  |  | remisy w meczach bramkarza | mecze |
| `losses` | INTEGER |  |  | porażki w meczach bramkarza | mecze |
| `clean_sheets` | INTEGER |  |  | mecze bez straconego gola | mecze |
| `penalties_faced` | INTEGER |  |  | rzuty karne przeciwko bramkarzowi | liczba |
| `penalties_allowed` | INTEGER |  |  | rzuty karne zamienione na gola | liczba |
| `penalties_saved` | INTEGER |  |  | obronione rzuty karne | liczba |
| `penalties_missed` | INTEGER |  |  | rzuty karne niecelne | liczba |

## `stats_goalkeeping_advanced`

Bramkarze – statystyki zaawansowane (FBref: keeper_adv). Wiersze tylko dla bramkarzy.

| Kolumna | Typ | Klucz | Wymagane | Opis | Jednostka |
|---|---|---|---|---|---|
| `player_season_id` | INTEGER | PK, FK → player_seasons.player_season_id | tak | zawodnik w klubie w sezonie |  |
| `free_kick_goals_allowed` | INTEGER |  |  | stracone gole z rzutów wolnych | gole |
| `corner_goals_allowed` | INTEGER |  |  | stracone gole po rzutach rożnych | gole |
| `own_goals_against` | INTEGER |  |  | gole samobójcze drużyny przeciwko bramkarzowi | gole |
| `post_shot_xg` | REAL |  |  | PSxG – oczekiwane gole z celnych strzałów rywali (po strzale) | gole |
| `post_shot_xg_on_target` | REAL |  |  | PSxG na jeden celny strzał rywala | gole na strzał |
| `post_shot_xg_minus_ga` | REAL |  |  | PSxG minus stracone gole – obronione „ponad oczekiwania” | gole |
| `passes_completed_plus_40_yards` | INTEGER |  |  | celne podania dłuższe niż 40 jardów | podania |
| `passes_attempted_plus_40_yards` | INTEGER |  |  | podania dłuższe niż 40 jardów | podania |
| `total_passes_attempted` | INTEGER |  |  | podania bramkarza (bez wykopów od bramki) | podania |
| `throws_attempted` | INTEGER |  |  | wyrzuty piłki ręką | podania |
| `goal_kicks_attempted` | INTEGER |  |  | wykopy od bramki | podania |
| `crosses_faced` | INTEGER |  |  | dośrodkowania rywali w pole karne | liczba |
| `crosses_stopped` | INTEGER |  |  | dośrodkowania przechwycone przez bramkarza | liczba |
| `defensive_actions_outside_penalty_area` | INTEGER |  |  | interwencje poza polem karnym | akcje |

## `formations`

E. DANE APLIKACJI (tworzone przez użytkownika i algorytmy) Struktura ogólna – szczegóły (funkcja celu, ograniczenia) doprecyzuje model z rozdziału 3.4. Parametry metod zapisujemy jako tekst JSON, żeby nie zmieniać schematu przy każdym nowym parametrze algorytmu. Formacje (moduł Taktyka) – słownik, można dopisywać kolejne.

| Kolumna | Typ | Klucz | Wymagane | Opis | Jednostka |
|---|---|---|---|---|---|
| `formation_id` | INTEGER | PK | tak | identyfikator formacji |  |
| `formation_name` | TEXT |  | tak | nazwa, np. 4-3-3 |  |
| `description` | TEXT |  |  | krótki opis |  |

## `formation_slots`

Pozycje w formacji = wymagania pozycyjne (11 miejsc na formację).

| Kolumna | Typ | Klucz | Wymagane | Opis | Jednostka |
|---|---|---|---|---|---|
| `formation_slot_id` | INTEGER | PK | tak | identyfikator miejsca w formacji |  |
| `formation_id` | INTEGER | FK → formations.formation_id | tak | formacja |  |
| `slot_number` | INTEGER |  | tak | numer miejsca (1 = bramkarz) |  |
| `role_code` | TEXT | FK → roles.role_code | tak | wymagana rola na tym miejscu |  |
| `slot_label` | TEXT |  | tak | opis miejsca po polsku, np. lewy obrońca |  |

## `scenarios`

Scenariusze transferowe (moduły Budowanie składu i Scenariusze).

| Kolumna | Typ | Klucz | Wymagane | Opis | Jednostka |
|---|---|---|---|---|---|
| `scenario_id` | INTEGER | PK | tak | identyfikator scenariusza |  |
| `scenario_name` | TEXT |  | tak | nazwa nadana przez użytkownika |  |
| `description` | TEXT |  |  | opis / notatki |  |
| `club_id` | INTEGER | FK → clubs.club_id |  | klub, dla którego budujemy skład (puste = skład od zera) |  |
| `season_id` | INTEGER | FK → seasons.season_id | tak | sezon danych, na których oparto scenariusz |  |
| `formation_id` | INTEGER | FK → formations.formation_id |  | wybrana formacja |  |
| `budget_eur` | INTEGER |  |  | budżet transferowy | EUR |
| `max_signings` | INTEGER |  |  | maksymalna liczba transferów | zawodnicy |
| `created_at` | TEXT |  | tak | data utworzenia | data i czas |

## `scenario_players`

Zawodnicy w scenariuszu (relacja wiele do wielu: scenariusz ↔ zawodnik).

| Kolumna | Typ | Klucz | Wymagane | Opis | Jednostka |
|---|---|---|---|---|---|
| `scenario_id` | INTEGER | PK, FK → scenarios.scenario_id | tak | scenariusz |  |
| `player_id` | INTEGER | PK, FK → players.player_id | tak | zawodnik |  |
| `formation_slot_id` | INTEGER | FK → formation_slots.formation_slot_id |  | przypisane miejsce w formacji (puste = rezerwa) |  |
| `player_status` | TEXT |  | tak | obecny zawodnik klubu czy cel transferowy |  |
| `cost_eur` | INTEGER |  |  | koszt przyjęty w scenariuszu (wartość z chwili decyzji) | EUR |

## `watchlist_players`

Lista obserwowanych zawodników (praca skauta) – dla wybranego klubu (dodane 26.12.2026). Zapisujemy wiersz zawodnik–klub–sezon, bo ocena i cena zależą od sezonu.

| Kolumna | Typ | Klucz | Wymagane | Opis | Jednostka |
|---|---|---|---|---|---|
| `watchlist_player_id` | INTEGER | PK | tak | identyfikator wpisu |  |
| `club_id` | INTEGER | FK → clubs.club_id | tak | klub, dla którego skaut obserwuje zawodnika |  |
| `player_season_id` | INTEGER | FK → player_seasons.player_season_id | tak | obserwowany zawodnik w klubie w sezonie |  |
| `note` | TEXT |  |  | notatka skauta (opcjonalna) |  |
| `added_at` | TEXT |  | tak | kiedy dodano | data i czas |

## `import_runs`

Rejestr importów danych – pozwala powiązać wyniki algorytmów z wersją danych.

| Kolumna | Typ | Klucz | Wymagane | Opis | Jednostka |
|---|---|---|---|---|---|
| `import_run_id` | INTEGER | PK | tak | identyfikator importu |  |
| `imported_at` | TEXT |  | tak | kiedy zbudowano bazę | data i czas |
| `source_directory` | TEXT |  | tak | folder z oczyszczonymi danymi |  |
| `table_row_counts_json` | TEXT |  | tak | liczba rekordów w każdej tabeli (JSON) |  |

## `optimization_runs`

Uruchomienia algorytmów optymalizacyjnych (moduł Optymalizacja, rozdział 5).

| Kolumna | Typ | Klucz | Wymagane | Opis | Jednostka |
|---|---|---|---|---|---|
| `optimization_run_id` | INTEGER | PK | tak | identyfikator uruchomienia |  |
| `scenario_id` | INTEGER | FK → scenarios.scenario_id | tak | scenariusz (dane wejściowe problemu) |  |
| `method` | TEXT |  | tak | metoda: 4 optymalizacyjne + relaksacja + 3 bazowe (rozdz. 4.3) |  |
| `parameters_json` | TEXT |  |  | parametry metody (JSON) |  |
| `random_seed` | INTEGER |  |  | ziarno losowania (dla metod losowych) |  |
| `import_run_id` | INTEGER | FK → import_runs.import_run_id |  | wersja danych użyta w obliczeniach |  |
| `started_at` | TEXT |  | tak | początek obliczeń | data i czas |
| `duration_seconds` | REAL |  |  | czas obliczeń | s |
| `objective_value` | REAL |  |  | wartość funkcji celu |  |
| `total_cost_eur` | INTEGER |  |  | łączny koszt wybranego składu | EUR |
| `signings_count` | INTEGER |  |  | liczba transferów w wybranym składzie | zawodnicy |
| `evaluated_variants` | INTEGER |  |  | liczba sprawdzonych wariantów (puste dla solvera) |  |
| `is_feasible` | INTEGER |  | tak | 1 = skład spełnia wszystkie ograniczenia |  |
| `details_json` | TEXT |  |  | szczegóły wyniku: skład z ocenami, górne ograniczenie, historia (JSON) |  |
| `status` | TEXT |  | tak | wynik: zakończone, limit czasu, błąd, brak dopuszczalnego składu |  |

## `optimization_run_players`

Zawodnicy wybrani przez algorytm (relacja wiele do wielu: uruchomienie ↔ zawodnik).

| Kolumna | Typ | Klucz | Wymagane | Opis | Jednostka |
|---|---|---|---|---|---|
| `optimization_run_id` | INTEGER | PK, FK → optimization_runs.optimization_run_id | tak | uruchomienie |  |
| `player_id` | INTEGER | PK, FK → players.player_id | tak | wybrany zawodnik |  |
| `formation_slot_id` | INTEGER | FK → formation_slots.formation_slot_id |  | miejsce w formacji |  |
