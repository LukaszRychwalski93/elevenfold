-- =====================================================================================
-- Elevenfold – schemat bazy danych SQLite (wersja docelowa)
-- =====================================================================================
-- To JEDYNA definicja struktury bazy. Opis każdej kolumny jest w komentarzu obok niej
-- (format: "-- opis [jednostka]") – z tych komentarzy generowany jest słownik zmiennych
-- (scripts/database/generate_data_dictionary.py), więc dokumentacja zawsze zgadza się z bazą.
--
-- Części schematu:
--   A. Słowniki: kraje, ligi, sezony, role na boisku
--   B. Kluby i ich sezony w ligach
--   C. Zawodnicy i historia wycen
--   D. Zawodnik w klubie w sezonie + statystyki (11 tabel tematycznych jak w FBref)
--   E. Dane aplikacji: formacje, scenariusze transferowe, uruchomienia optymalizacji
--   F. Widoki (gotowe zestawienia do zapytań)
--
-- Konwencje: nazwy po angielsku; daty jako tekst ISO "RRRR-MM-DD"; wartości tak/nie jako
-- INTEGER 0/1; sezon = rok jego początku (2018 = sezon 2018/19); pieniądze w euro (EUR).
-- SQL piszemy prosto, żeby ewentualne przeniesienie do PostgreSQL było łatwe.
-- =====================================================================================

PRAGMA foreign_keys = ON;

-- -------------------------------------------------------------------------------------
-- A. SŁOWNIKI
-- -------------------------------------------------------------------------------------

-- Kraje (kody 3-literowe jak w FBref). Używane dla obywatelstwa zawodników i krajów lig.
CREATE TABLE countries (
    country_code TEXT PRIMARY KEY CHECK (length(country_code) = 3), -- kod kraju FBref, np. ENG, POL
    country_name TEXT NOT NULL                                      -- nazwa kraju po angielsku
);

-- Ligi w próbie badawczej (5 lig).
CREATE TABLE competitions (
    competition_id   TEXT PRIMARY KEY,                                  -- kod ligi Transfermarkt, np. GB1
    competition_name TEXT NOT NULL UNIQUE,                              -- nazwa ligi, np. Premier League
    country_code     TEXT NOT NULL REFERENCES countries (country_code)  -- kraj ligi
);

-- Sezony. Obejmują sezony ze statystykami (2018–2024) i sezony, z których są tylko wyceny.
CREATE TABLE seasons (
    season_id             INTEGER PRIMARY KEY,                                        -- rok początku sezonu, np. 2018 = 2018/19
    season_label          TEXT NOT NULL UNIQUE,                                       -- zapis sezonu, np. 2018/19
    start_date            TEXT NOT NULL,                                              -- pierwszy dzień sezonu (1 lipca) [data]
    end_date              TEXT NOT NULL,                                              -- ostatni dzień sezonu (30 czerwca) [data]
    has_player_statistics INTEGER NOT NULL CHECK (has_player_statistics IN (0, 1)),   -- 1 = są statystyki FBref z tego sezonu
    is_complete_in_data   INTEGER NOT NULL CHECK (is_complete_in_data IN (0, 1))      -- 1 = statystyki z pełnego sezonu; 0 = sezon niepełny lub bez statystyk
);

-- Role na boisku (pozycja szczegółowa z Transfermarkt) i grupy pozycji.
CREATE TABLE roles (
    role_code            TEXT PRIMARY KEY,                                                   -- kod roli, np. CB
    role_name            TEXT NOT NULL UNIQUE,                                               -- nazwa w Transfermarkt (sub_position), np. Centre-Back
    role_name_polish     TEXT NOT NULL,                                                      -- nazwa po polsku do interfejsu
    position_group       TEXT NOT NULL CHECK (position_group IN ('GK', 'DEF', 'MID', 'ATT')), -- grupa pozycji: bramkarz, obrona, pomoc, atak
    comparison_role_code TEXT NOT NULL REFERENCES roles (role_code)                          -- rola do porównań (rzadkie role dołączone do najbliższych)
);

-- -------------------------------------------------------------------------------------
-- B. KLUBY
-- -------------------------------------------------------------------------------------

-- Kluby, które grały w 5 ligach w sezonach 2018–2024.
CREATE TABLE clubs (
    club_id    INTEGER PRIMARY KEY,   -- identyfikator klubu z Transfermarkt
    club_name  TEXT NOT NULL,         -- pełna nazwa z Transfermarkt, np. Associazione Sportiva Roma
    short_name TEXT NOT NULL UNIQUE,  -- nazwa z historii wycen Transfermarkt, np. AS Roma
    fbref_name TEXT NOT NULL UNIQUE   -- nazwa w FBref, np. Roma
);

-- Klub w danym sezonie i lidze (klub może spaść lub awansować – liga zależy od sezonu).
CREATE TABLE club_seasons (
    club_season_id INTEGER PRIMARY KEY,                                          -- identyfikator (nadawany przy imporcie)
    club_id        INTEGER NOT NULL REFERENCES clubs (club_id),                  -- klub
    season_id      INTEGER NOT NULL REFERENCES seasons (season_id),              -- sezon
    competition_id TEXT NOT NULL REFERENCES competitions (competition_id),       -- liga, w której klub grał w tym sezonie
    UNIQUE (club_id, season_id)
);

-- -------------------------------------------------------------------------------------
-- C. ZAWODNICY I WYCENY
-- -------------------------------------------------------------------------------------

-- Zawodnicy z 5 lig połączeni między FBref a Transfermarkt.
CREATE TABLE players (
    player_id                INTEGER PRIMARY KEY,                                  -- identyfikator zawodnika z Transfermarkt
    full_name                TEXT NOT NULL,                                        -- imię i nazwisko w Transfermarkt
    first_name               TEXT,                                                 -- imię (puste u zawodników znanych z jednego członu, np. Pedri)
    last_name                TEXT NOT NULL,                                        -- nazwisko lub pseudonim
    fbref_name               TEXT NOT NULL,                                        -- zapis w FBref (może się różnić od Transfermarkt)
    search_name              TEXT NOT NULL,                                        -- nazwa do wyszukiwania: małe litery, bez znaków diakrytycznych
    date_of_birth            TEXT,                                                 -- data urodzenia z Transfermarkt (pusta u 2 zawodników) [data]
    birth_year               INTEGER NOT NULL,                                     -- rok urodzenia z FBref [rok]
    nationality_code         TEXT REFERENCES countries (country_code),             -- reprezentacja / narodowość sportowa z FBref
    citizenship_country_code TEXT REFERENCES countries (country_code),             -- obywatelstwo z Transfermarkt jako kod kraju
    citizenship_name         TEXT,                                                 -- obywatelstwo z Transfermarkt w oryginalnym zapisie
    transfermarkt_position   TEXT CHECK (transfermarkt_position IN ('Goalkeeper', 'Defender', 'Midfield', 'Attack')), -- pozycja ogólna z Transfermarkt
    role_code                TEXT REFERENCES roles (role_code),                    -- rola na boisku (obecna pozycja szczegółowa z Transfermarkt)
    match_method             TEXT NOT NULL CHECK (match_method IN (
        'name_and_birth_year', 'club_season_and_similar_name',
        'club_season_and_shared_word', 'manual'))                                  -- sposób połączenia FBref z Transfermarkt (notatnik 06)
);

-- Pełna historia wycen rynkowych z Transfermarkt.
CREATE TABLE player_valuations (
    valuation_id           INTEGER PRIMARY KEY,                               -- identyfikator (nadawany przy imporcie)
    player_id              INTEGER NOT NULL REFERENCES players (player_id),   -- zawodnik
    valuation_date         TEXT NOT NULL,                                     -- dzień wyceny [data]
    season_id              INTEGER NOT NULL REFERENCES seasons (season_id),   -- sezon, do którego należy wycena (lipiec–czerwiec)
    market_value_eur       INTEGER NOT NULL CHECK (market_value_eur > 0),     -- wartość rynkowa [EUR]
    club_name_at_valuation TEXT,                                              -- klub w dniu wyceny wg Transfermarkt (także spoza 5 lig; „Without Club” = bez klubu)
    UNIQUE (player_id, valuation_date)
);

-- -------------------------------------------------------------------------------------
-- D. ZAWODNIK W KLUBIE W SEZONIE + STATYSTYKI
-- -------------------------------------------------------------------------------------
-- Jeden wiersz player_seasons = zawodnik w jednym klubie w jednym sezonie (jak w FBref).
-- Zawodnik, który zmienił klub w trakcie sezonu, ma dwa wiersze (decyzja 7.12.2026).
-- Statystyki są w 11 tabelach tematycznych (jak pliki FBref), połączonych relacją 1:1.
-- Przechowujemy tylko wartości ze źródła (liczniki). Wartości liczone z nich – procenty
-- i statystyki na 90 minut – wylicza aplikacja (nie przechowujemy kopii danych).
-- Kilka kolumn źródłowych da się wyliczyć z innych (np. goals_assists = goals + assists);
-- zostawiamy je w wersji z FBref, bo źródło podaje je zaokrąglone.

CREATE TABLE player_seasons (
    player_season_id INTEGER PRIMARY KEY,                                         -- identyfikator (nadawany przy imporcie)
    player_id        INTEGER NOT NULL REFERENCES players (player_id),             -- zawodnik
    club_season_id   INTEGER NOT NULL REFERENCES club_seasons (club_season_id),   -- klub, sezon i liga
    age              INTEGER NOT NULL,                                            -- wiek zawodnika w sezonie wg FBref [lata]
    fbref_position   TEXT NOT NULL,                                               -- pozycje z FBref w tym sezonie, np. MF,FW (pierwsza = główna)
    matches_played   INTEGER NOT NULL,                                            -- rozegrane mecze [mecze]
    starts           INTEGER NOT NULL,                                            -- mecze w pierwszym składzie [mecze]
    minutes          INTEGER NOT NULL CHECK (minutes > 0),                        -- rozegrane minuty [min]
    nineties_played  REAL NOT NULL,                                               -- minuty / 90, liczba „pełnych meczów” [90 min]
    UNIQUE (player_id, club_season_id)
);

-- Statystyki podstawowe (FBref: standard_stats)
CREATE TABLE stats_standard (
    player_season_id            INTEGER PRIMARY KEY REFERENCES player_seasons (player_season_id) ON DELETE CASCADE, -- zawodnik w klubie w sezonie
    goals                       INTEGER, -- gole (bez samobójczych) [gole]
    assists                     INTEGER, -- asysty [asysty]
    goals_assists               INTEGER, -- gole + asysty [liczba]
    non_penalty_goals           INTEGER, -- gole bez rzutów karnych [gole]
    penalty_kicks               INTEGER, -- gole z rzutów karnych [gole]
    penalty_kicks_attempted     INTEGER, -- wykonane rzuty karne [strzały]
    yellow_cards                INTEGER, -- żółte kartki [kartki]
    red_cards                   INTEGER, -- czerwone kartki [kartki]
    xg                          REAL,    -- gole oczekiwane (xG) – suma szans na gola ze strzałów zawodnika [gole]
    non_penalty_xg              REAL,    -- xG bez rzutów karnych [gole]
    xag                         REAL,    -- oczekiwane gole po podaniach zawodnika (xAG) [gole]
    non_pen_xg_plus_xag         REAL,    -- xG bez karnych + xAG [gole]
    progressive_carries         INTEGER, -- progresywne prowadzenia piłki (wyraźnie w stronę bramki rywala) [akcje]
    progressive_passes          INTEGER, -- progresywne podania (wyraźnie w stronę bramki rywala) [podania]
    progressive_passes_received INTEGER  -- otrzymane progresywne podania [podania]
);

-- Strzały (FBref: shooting)
CREATE TABLE stats_shooting (
    player_season_id           INTEGER PRIMARY KEY REFERENCES player_seasons (player_season_id) ON DELETE CASCADE, -- zawodnik w klubie w sezonie
    shots                      INTEGER, -- strzały (bez rzutów karnych) [strzały]
    shots_on_target            INTEGER, -- strzały celne [strzały]
    free_kick_shots            INTEGER, -- strzały z rzutów wolnych [strzały]
    goals_minus_xg             REAL,    -- gole minus xG – skuteczność ponad oczekiwania [gole]
    non_penalty_goals_minus_xg REAL     -- gole bez karnych minus xG bez karnych [gole]
);

-- Podania (FBref: passing)
CREATE TABLE stats_passing (
    player_season_id          INTEGER PRIMARY KEY REFERENCES player_seasons (player_season_id) ON DELETE CASCADE, -- zawodnik w klubie w sezonie
    passes_completed          INTEGER, -- podania celne [podania]
    passes_attempted          INTEGER, -- podania wykonane [podania]
    total_pass_distance       INTEGER, -- łączna odległość celnych podań [jardy]
    progressive_pass_distance INTEGER, -- odległość celnych podań w stronę bramki rywala [jardy]
    short_passes_completed    INTEGER, -- celne podania krótkie (5–15 jardów) [podania]
    short_passes_attempted    INTEGER, -- wykonane podania krótkie [podania]
    medium_passes_completed   INTEGER, -- celne podania średnie (15–30 jardów) [podania]
    medium_passes_attempted   INTEGER, -- wykonane podania średnie [podania]
    long_passes_completed     INTEGER, -- celne podania długie (ponad 30 jardów) [podania]
    long_passes_attempted     INTEGER, -- wykonane podania długie [podania]
    xa                        REAL,    -- oczekiwane asysty (xA) – szansa, że podanie stanie się asystą [asysty]
    assists_minus_xag         REAL,    -- asysty minus xAG [asysty]
    key_passes                INTEGER, -- podania kluczowe (bezpośrednio przed strzałem) [podania]
    passes_into_final_third   INTEGER, -- celne podania w ostatnią tercję boiska [podania]
    passes_into_penalty_area  INTEGER, -- celne podania w pole karne [podania]
    crosses_into_penalty_area INTEGER  -- celne dośrodkowania w pole karne [podania]
);

-- Rodzaje podań (FBref: passing_type)
CREATE TABLE stats_pass_types (
    player_season_id    INTEGER PRIMARY KEY REFERENCES player_seasons (player_season_id) ON DELETE CASCADE, -- zawodnik w klubie w sezonie
    live_ball_passes    INTEGER, -- podania w grze [podania]
    dead_ball_passes    INTEGER, -- podania ze stałych fragmentów [podania]
    free_kick_passes    INTEGER, -- podania z rzutów wolnych [podania]
    through_balls       INTEGER, -- podania prostopadłe [podania]
    switches            INTEGER, -- zmiany strony gry (ponad 40 jardów szerokości boiska) [podania]
    crosses             INTEGER, -- dośrodkowania [podania]
    throw_ins           INTEGER, -- wrzuty z autu [podania]
    corner_kicks        INTEGER, -- rzuty rożne [podania]
    inswinging_corners  INTEGER, -- rzuty rożne dokręcane do bramki [podania]
    outswinging_corners INTEGER, -- rzuty rożne odkręcane od bramki [podania]
    straight_corners    INTEGER, -- rzuty rożne proste [podania]
    passes_offside      INTEGER, -- podania zakończone spalonym [podania]
    own_passes_blocked  INTEGER  -- podania zawodnika zablokowane przez rywala [podania]
);

-- Akcje prowadzące do strzału i gola (FBref: gca)
CREATE TABLE stats_shot_creation (
    player_season_id      INTEGER PRIMARY KEY REFERENCES player_seasons (player_season_id) ON DELETE CASCADE, -- zawodnik w klubie w sezonie
    shot_creating_actions INTEGER, -- akcje prowadzące do strzału (SCA; 2 akcje przed strzałem) [akcje]
    pass_live_sca         INTEGER, -- SCA: podanie w grze [akcje]
    pass_dead_sca         INTEGER, -- SCA: podanie ze stałego fragmentu [akcje]
    take_on_sca           INTEGER, -- SCA: udany drybling [akcje]
    shot_sca              INTEGER, -- SCA: strzał, po którym był kolejny strzał [akcje]
    foul_drawn_sca        INTEGER, -- SCA: wywalczony faul [akcje]
    defensive_action_sca  INTEGER, -- SCA: akcja obronna [akcje]
    goal_creating_actions INTEGER, -- akcje prowadzące do gola (GCA) [akcje]
    pass_live_gca         INTEGER, -- GCA: podanie w grze [akcje]
    pass_dead_gca         INTEGER, -- GCA: podanie ze stałego fragmentu [akcje]
    take_on_gca           INTEGER, -- GCA: udany drybling [akcje]
    shot_gca              INTEGER, -- GCA: strzał, po którym padł gol z dobitki [akcje]
    foul_drawn_gca        INTEGER, -- GCA: wywalczony faul [akcje]
    defensive_action_gca  INTEGER  -- GCA: akcja obronna [akcje]
);

-- Obrona (FBref: defense)
CREATE TABLE stats_defense (
    player_season_id        INTEGER PRIMARY KEY REFERENCES player_seasons (player_season_id) ON DELETE CASCADE, -- zawodnik w klubie w sezonie
    tackles                 INTEGER, -- odbiory (wślizgi i atakowanie rywala) [akcje]
    tackles_won             INTEGER, -- odbiory, po których drużyna przejęła piłkę [akcje]
    def_third_tackles       INTEGER, -- odbiory we własnej tercji [akcje]
    mid_third_tackles       INTEGER, -- odbiory w środkowej tercji [akcje]
    att_third_tackles       INTEGER, -- odbiory w tercji rywala [akcje]
    dribblers_tackled       INTEGER, -- zatrzymani dryblujący rywale [akcje]
    dribblers_challenged    INTEGER, -- próby zatrzymania dryblującego rywala [akcje]
    challenges_lost         INTEGER, -- przegrane próby zatrzymania dryblującego [akcje]
    blocks                  INTEGER, -- bloki (strzały i podania) [akcje]
    shots_blocked           INTEGER, -- zablokowane strzały rywali [akcje]
    opponent_passes_blocked INTEGER, -- zablokowane podania rywali [akcje]
    interceptions           INTEGER, -- przechwyty [akcje]
    tackles_interceptions   INTEGER, -- odbiory + przechwyty [akcje]
    clearances              INTEGER, -- wybicia [akcje]
    errors                  INTEGER  -- błędy prowadzące do strzału rywala [akcje]
);

-- Posiadanie piłki (FBref: possession)
CREATE TABLE stats_possession (
    player_season_id             INTEGER PRIMARY KEY REFERENCES player_seasons (player_season_id) ON DELETE CASCADE, -- zawodnik w klubie w sezonie
    touches                      INTEGER, -- kontakty z piłką [kontakty]
    def_pen_area_touches         INTEGER, -- kontakty we własnym polu karnym [kontakty]
    def_third_touches            INTEGER, -- kontakty we własnej tercji [kontakty]
    mid_third_touches            INTEGER, -- kontakty w środkowej tercji [kontakty]
    att_third_touches            INTEGER, -- kontakty w tercji rywala [kontakty]
    att_pen_area_touches         INTEGER, -- kontakty w polu karnym rywala [kontakty]
    live_ball_touches            INTEGER, -- kontakty w grze (bez stałych fragmentów) [kontakty]
    take_ons_attempted           INTEGER, -- próby dryblingu [akcje]
    take_ons_successful          INTEGER, -- udane dryblingi [akcje]
    take_ons_tackled             INTEGER, -- dryblingi zatrzymane przez rywala [akcje]
    carries                      INTEGER, -- prowadzenia piłki [akcje]
    total_distance_carried       INTEGER, -- łączny dystans prowadzenia piłki [jardy]
    progressive_carries_distance INTEGER, -- dystans prowadzenia w stronę bramki rywala [jardy]
    carries_into_final_third     INTEGER, -- prowadzenia do ostatniej tercji [akcje]
    carries_into_penalty_area    INTEGER, -- prowadzenia w pole karne [akcje]
    miscontrols                  INTEGER, -- nieudane przyjęcia piłki [akcje]
    dispossessed                 INTEGER, -- straty piłki po ataku rywala [akcje]
    passes_received              INTEGER  -- otrzymane celne podania [podania]
);

-- Pozostałe (FBref: misc)
CREATE TABLE stats_miscellaneous (
    player_season_id    INTEGER PRIMARY KEY REFERENCES player_seasons (player_season_id) ON DELETE CASCADE, -- zawodnik w klubie w sezonie
    second_yellow_cards INTEGER, -- drugie żółte kartki [kartki]
    fouls               INTEGER, -- popełnione faule [faule]
    fouls_drawn         INTEGER, -- wywalczone faule [faule]
    offsides            INTEGER, -- spalone [liczba]
    penalties_won       INTEGER, -- wywalczone rzuty karne [liczba]
    penalties_conceded  INTEGER, -- spowodowane rzuty karne [liczba]
    own_goals           INTEGER, -- gole samobójcze [gole]
    ball_recoveries     INTEGER, -- odzyskane wolne piłki [akcje]
    aerials_won         INTEGER, -- wygrane pojedynki główkowe [pojedynki]
    aerials_lost        INTEGER  -- przegrane pojedynki główkowe [pojedynki]
);

-- Czas gry i wynik drużyny z zawodnikiem na boisku (FBref: playing_time).
-- Sezon 2020/21 prawie pusty: w pliku FBref tylko 82 wiersze (zamiast ok. 2 700) – ograniczenie źródła.
CREATE TABLE stats_playing_time (
    player_season_id                   INTEGER PRIMARY KEY REFERENCES player_seasons (player_season_id) ON DELETE CASCADE, -- zawodnik w klubie w sezonie
    complete_matches_played            INTEGER, -- mecze rozegrane w całości [mecze]
    subs                               INTEGER, -- wejścia z ławki [mecze]
    unused_sub                         INTEGER, -- mecze na ławce bez wejścia [mecze]
    team_goals_while_on_pitch          INTEGER, -- gole drużyny, gdy zawodnik był na boisku [gole]
    team_goals_conceded_while_on_pitch INTEGER, -- gole stracone, gdy zawodnik był na boisku [gole]
    goals_minus_conceded_while_on_pitch INTEGER, -- bilans bramek z zawodnikiem na boisku [gole]
    team_xg_while_on_pitch             REAL,    -- xG drużyny z zawodnikiem na boisku [gole]
    team_xg_conceded_while_on_pitch    REAL,    -- xG rywali z zawodnikiem na boisku [gole]
    team_xg_minus_xga_while_on_pitch   REAL     -- bilans xG z zawodnikiem na boisku [gole]
);

-- Bramkarze (FBref: keeper). Wiersze tylko dla bramkarzy.
CREATE TABLE stats_goalkeeping (
    player_season_id        INTEGER PRIMARY KEY REFERENCES player_seasons (player_season_id) ON DELETE CASCADE, -- zawodnik w klubie w sezonie
    goals_against           INTEGER, -- stracone gole [gole]
    shots_on_target_against INTEGER, -- celne strzały rywali [strzały]
    saves                   INTEGER, -- obronione strzały [strzały]
    wins                    INTEGER, -- zwycięstwa w meczach bramkarza [mecze]
    draws                   INTEGER, -- remisy w meczach bramkarza [mecze]
    losses                  INTEGER, -- porażki w meczach bramkarza [mecze]
    clean_sheets            INTEGER, -- mecze bez straconego gola [mecze]
    penalties_faced         INTEGER, -- rzuty karne przeciwko bramkarzowi [liczba]
    penalties_allowed       INTEGER, -- rzuty karne zamienione na gola [liczba]
    penalties_saved         INTEGER, -- obronione rzuty karne [liczba]
    penalties_missed        INTEGER  -- rzuty karne niecelne [liczba]
);

-- Bramkarze – statystyki zaawansowane (FBref: keeper_adv). Wiersze tylko dla bramkarzy.
CREATE TABLE stats_goalkeeping_advanced (
    player_season_id                       INTEGER PRIMARY KEY REFERENCES player_seasons (player_season_id) ON DELETE CASCADE, -- zawodnik w klubie w sezonie
    free_kick_goals_allowed                INTEGER, -- stracone gole z rzutów wolnych [gole]
    corner_goals_allowed                   INTEGER, -- stracone gole po rzutach rożnych [gole]
    own_goals_against                      INTEGER, -- gole samobójcze drużyny przeciwko bramkarzowi [gole]
    post_shot_xg                           REAL,    -- PSxG – oczekiwane gole z celnych strzałów rywali (po strzale) [gole]
    post_shot_xg_on_target                 REAL,    -- PSxG na jeden celny strzał rywala [gole na strzał]
    post_shot_xg_minus_ga                  REAL,    -- PSxG minus stracone gole – obronione „ponad oczekiwania” [gole]
    passes_completed_plus_40_yards         INTEGER, -- celne podania dłuższe niż 40 jardów [podania]
    passes_attempted_plus_40_yards         INTEGER, -- podania dłuższe niż 40 jardów [podania]
    total_passes_attempted                 INTEGER, -- podania bramkarza (bez wykopów od bramki) [podania]
    throws_attempted                       INTEGER, -- wyrzuty piłki ręką [podania]
    goal_kicks_attempted                   INTEGER, -- wykopy od bramki [podania]
    crosses_faced                          INTEGER, -- dośrodkowania rywali w pole karne [liczba]
    crosses_stopped                        INTEGER, -- dośrodkowania przechwycone przez bramkarza [liczba]
    defensive_actions_outside_penalty_area INTEGER  -- interwencje poza polem karnym [akcje]
);

-- -------------------------------------------------------------------------------------
-- E. DANE APLIKACJI (tworzone przez użytkownika i algorytmy)
-- -------------------------------------------------------------------------------------
-- Struktura ogólna – szczegóły (funkcja celu, ograniczenia) doprecyzuje model z rozdziału 3.4.
-- Parametry metod zapisujemy jako tekst JSON, żeby nie zmieniać schematu przy każdym
-- nowym parametrze algorytmu.

-- Formacje (moduł Taktyka) – słownik, można dopisywać kolejne.
CREATE TABLE formations (
    formation_id   INTEGER PRIMARY KEY, -- identyfikator formacji
    formation_name TEXT NOT NULL UNIQUE, -- nazwa, np. 4-3-3
    description    TEXT                 -- krótki opis
);

-- Pozycje w formacji = wymagania pozycyjne (11 miejsc na formację).
CREATE TABLE formation_slots (
    formation_slot_id INTEGER PRIMARY KEY,                                     -- identyfikator miejsca w formacji
    formation_id      INTEGER NOT NULL REFERENCES formations (formation_id),   -- formacja
    slot_number       INTEGER NOT NULL CHECK (slot_number BETWEEN 1 AND 11),   -- numer miejsca (1 = bramkarz)
    role_code         TEXT NOT NULL REFERENCES roles (role_code),              -- wymagana rola na tym miejscu
    slot_label        TEXT NOT NULL,                                           -- opis miejsca po polsku, np. lewy obrońca
    UNIQUE (formation_id, slot_number)
);

-- Scenariusze transferowe (moduły Budowanie składu i Scenariusze).
CREATE TABLE scenarios (
    scenario_id   INTEGER PRIMARY KEY,                                 -- identyfikator scenariusza
    scenario_name TEXT NOT NULL,                                       -- nazwa nadana przez użytkownika
    description   TEXT,                                                -- opis / notatki
    club_id       INTEGER REFERENCES clubs (club_id),                  -- klub, dla którego budujemy skład (puste = skład od zera)
    season_id     INTEGER NOT NULL REFERENCES seasons (season_id),     -- sezon danych, na których oparto scenariusz
    formation_id  INTEGER REFERENCES formations (formation_id),        -- wybrana formacja
    budget_eur    INTEGER CHECK (budget_eur >= 0),                     -- budżet transferowy [EUR]
    max_signings  INTEGER CHECK (max_signings >= 0),                   -- maksymalna liczba transferów [zawodnicy]
    created_at    TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP              -- data utworzenia [data i czas]
);

-- Zawodnicy w scenariuszu (relacja wiele do wielu: scenariusz ↔ zawodnik).
CREATE TABLE scenario_players (
    scenario_id       INTEGER NOT NULL REFERENCES scenarios (scenario_id) ON DELETE CASCADE, -- scenariusz
    player_id         INTEGER NOT NULL REFERENCES players (player_id),                      -- zawodnik
    formation_slot_id INTEGER REFERENCES formation_slots (formation_slot_id),               -- przypisane miejsce w formacji (puste = rezerwa)
    player_status     TEXT NOT NULL CHECK (player_status IN ('current_squad', 'transfer_target')), -- obecny zawodnik klubu czy cel transferowy
    cost_eur          INTEGER CHECK (cost_eur >= 0),                                        -- koszt przyjęty w scenariuszu (wartość z chwili decyzji) [EUR]
    PRIMARY KEY (scenario_id, player_id)
);

-- Lista obserwowanych zawodników (praca skauta) – dla wybranego klubu (dodane 26.12.2026).
-- Zapisujemy wiersz zawodnik–klub–sezon, bo ocena i cena zależą od sezonu.
CREATE TABLE watchlist_players (
    watchlist_player_id INTEGER PRIMARY KEY,                                            -- identyfikator wpisu
    club_id             INTEGER NOT NULL REFERENCES clubs (club_id),                    -- klub, dla którego skaut obserwuje zawodnika
    player_season_id    INTEGER NOT NULL REFERENCES player_seasons (player_season_id),  -- obserwowany zawodnik w klubie w sezonie
    note                TEXT,                                                           -- notatka skauta (opcjonalna)
    added_at            TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,                        -- kiedy dodano [data i czas]
    UNIQUE (club_id, player_season_id)                                                  -- ten sam zawodnik tylko raz na liście klubu
);

-- Rejestr importów danych – pozwala powiązać wyniki algorytmów z wersją danych.
CREATE TABLE import_runs (
    import_run_id          INTEGER PRIMARY KEY,                   -- identyfikator importu
    imported_at            TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, -- kiedy zbudowano bazę [data i czas]
    source_directory       TEXT NOT NULL,                         -- folder z oczyszczonymi danymi
    table_row_counts_json  TEXT NOT NULL                          -- liczba rekordów w każdej tabeli (JSON)
);

-- Uruchomienia algorytmów optymalizacyjnych (moduł Optymalizacja, rozdział 5).
CREATE TABLE optimization_runs (
    optimization_run_id INTEGER PRIMARY KEY,                                        -- identyfikator uruchomienia
    scenario_id         INTEGER NOT NULL REFERENCES scenarios (scenario_id) ON DELETE CASCADE, -- scenariusz (dane wejściowe problemu)
    method              TEXT NOT NULL CHECK (method IN (
        'integer_programming', 'linear_relaxation', 'greedy', 'genetic_algorithm', 'simulated_annealing',
        'random_selection', 'rating_ranking', 'value_ratio')),                      -- metoda: 4 optymalizacyjne + relaksacja + 3 bazowe (rozdz. 4.3)
    parameters_json     TEXT,                                                       -- parametry metody (JSON)
    random_seed         INTEGER,                                                    -- ziarno losowania (dla metod losowych)
    import_run_id       INTEGER REFERENCES import_runs (import_run_id),             -- wersja danych użyta w obliczeniach
    started_at          TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,                    -- początek obliczeń [data i czas]
    duration_seconds    REAL CHECK (duration_seconds >= 0),                         -- czas obliczeń [s]
    objective_value     REAL,                                                       -- wartość funkcji celu
    total_cost_eur      INTEGER,                                                    -- łączny koszt wybranego składu [EUR]
    signings_count      INTEGER CHECK (signings_count >= 0),                        -- liczba transferów w wybranym składzie [zawodnicy]
    evaluated_variants  INTEGER,                                                    -- liczba sprawdzonych wariantów (puste dla solvera)
    is_feasible         INTEGER NOT NULL CHECK (is_feasible IN (0, 1)),             -- 1 = skład spełnia wszystkie ograniczenia
    details_json        TEXT,                                                       -- szczegóły wyniku: skład z ocenami, górne ograniczenie, historia (JSON)
    status              TEXT NOT NULL CHECK (status IN (
        'completed', 'time_limit', 'failed', 'no_feasible_solution'))               -- wynik: zakończone, limit czasu, błąd, brak dopuszczalnego składu
);

-- Zawodnicy wybrani przez algorytm (relacja wiele do wielu: uruchomienie ↔ zawodnik).
CREATE TABLE optimization_run_players (
    optimization_run_id INTEGER NOT NULL REFERENCES optimization_runs (optimization_run_id) ON DELETE CASCADE, -- uruchomienie
    player_id           INTEGER NOT NULL REFERENCES players (player_id),                                    -- wybrany zawodnik
    formation_slot_id   INTEGER REFERENCES formation_slots (formation_slot_id),                             -- miejsce w formacji
    PRIMARY KEY (optimization_run_id, player_id)
);

-- -------------------------------------------------------------------------------------
-- INDEKSY (dla pól często używanych w wyszukiwaniu i łączeniu tabel)
-- -------------------------------------------------------------------------------------
-- Klucze główne i kolumny UNIQUE mają indeksy automatycznie.
CREATE INDEX index_players_search_name ON players (search_name);
CREATE INDEX index_players_role_code ON players (role_code);
CREATE INDEX index_players_nationality_code ON players (nationality_code);
CREATE INDEX index_club_seasons_season_competition ON club_seasons (season_id, competition_id);
CREATE INDEX index_player_seasons_club_season_id ON player_seasons (club_season_id);
CREATE INDEX index_player_seasons_minutes ON player_seasons (minutes);
CREATE INDEX index_player_valuations_player_season ON player_valuations (player_id, season_id, valuation_date);
CREATE INDEX index_formation_slots_role_code ON formation_slots (role_code);
CREATE INDEX index_scenario_players_player_id ON scenario_players (player_id);
CREATE INDEX index_optimization_runs_scenario_id ON optimization_runs (scenario_id);
CREATE INDEX index_optimization_run_players_player_id ON optimization_run_players (player_id);
CREATE INDEX index_watchlist_players_player_season_id ON watchlist_players (player_season_id);

-- -------------------------------------------------------------------------------------
-- F. WIDOKI
-- -------------------------------------------------------------------------------------

-- Cena zawodnika w sezonie = OSTATNIA wycena w danym sezonie (decyzja 7.12.2026).
CREATE VIEW view_player_season_market_values AS
SELECT player_id, season_id, valuation_date, market_value_eur, club_name_at_valuation
FROM (
    SELECT player_valuations.*,
           ROW_NUMBER() OVER (PARTITION BY player_id, season_id ORDER BY valuation_date DESC) AS position_in_season
    FROM player_valuations
)
WHERE position_in_season = 1;

-- Zawodnik w klubie w sezonie z opisem (zawodnik, klub, liga, rola, cena) – podstawa
-- wyszukiwarki i modelu. Gotowy do modelu = ma cenę i co najmniej 900 minut (filtr w zapytaniu).
CREATE VIEW view_player_season_overview AS
SELECT
    player_seasons.player_season_id,
    player_seasons.player_id,
    players.full_name,
    players.search_name,
    players.birth_year,
    players.nationality_code,
    players.role_code,
    roles.comparison_role_code,
    roles.position_group,
    club_seasons.season_id,
    seasons.season_label,
    club_seasons.club_id,
    clubs.short_name AS club_name,
    club_seasons.competition_id,
    competitions.competition_name,
    player_seasons.age,
    player_seasons.fbref_position,
    player_seasons.matches_played,
    player_seasons.starts,
    player_seasons.minutes,
    market_values.market_value_eur,
    market_values.valuation_date,
    COUNT(*) OVER (PARTITION BY player_seasons.player_id, club_seasons.season_id) AS clubs_in_season,
    CASE WHEN ROW_NUMBER() OVER (
        PARTITION BY player_seasons.player_id, club_seasons.season_id
        ORDER BY player_seasons.minutes DESC, player_seasons.player_season_id) = 1
         THEN 1 ELSE 0 END AS is_main_club_in_season
FROM player_seasons
JOIN players ON players.player_id = player_seasons.player_id
JOIN club_seasons ON club_seasons.club_season_id = player_seasons.club_season_id
JOIN clubs ON clubs.club_id = club_seasons.club_id
JOIN competitions ON competitions.competition_id = club_seasons.competition_id
JOIN seasons ON seasons.season_id = club_seasons.season_id
LEFT JOIN roles ON roles.role_code = players.role_code
LEFT JOIN view_player_season_market_values AS market_values
       ON market_values.player_id = player_seasons.player_id
      AND market_values.season_id = club_seasons.season_id;

-- -------------------------------------------------------------------------------------
-- DANE SŁOWNIKOWE (wpisywane razem ze schematem)
-- -------------------------------------------------------------------------------------

-- Role: najpierw role „podstawowe”, potem rzadkie (ich rola do porównań musi już istnieć).
INSERT INTO roles (role_code, role_name, role_name_polish, position_group, comparison_role_code) VALUES
    ('GK', 'Goalkeeper',         'bramkarz',               'GK',  'GK'),
    ('CB', 'Centre-Back',        'środkowy obrońca',       'DEF', 'CB'),
    ('LB', 'Left-Back',          'lewy obrońca',           'DEF', 'LB'),
    ('RB', 'Right-Back',         'prawy obrońca',          'DEF', 'RB'),
    ('DM', 'Defensive Midfield', 'defensywny pomocnik',    'MID', 'DM'),
    ('CM', 'Central Midfield',   'środkowy pomocnik',      'MID', 'CM'),
    ('AM', 'Attacking Midfield', 'ofensywny pomocnik',     'MID', 'AM'),
    ('LW', 'Left Winger',        'lewy skrzydłowy',        'ATT', 'LW'),
    ('RW', 'Right Winger',       'prawy skrzydłowy',       'ATT', 'RW'),
    ('ST', 'Centre-Forward',     'środkowy napastnik',     'ATT', 'ST'),
    ('LM', 'Left Midfield',      'lewy pomocnik',          'MID', 'LW'),
    ('RM', 'Right Midfield',     'prawy pomocnik',         'MID', 'RW'),
    ('SS', 'Second Striker',     'cofnięty napastnik',     'ATT', 'AM');

-- Formacje i wymagane role (najpopularniejsze ustawienia; listę można rozszerzać).
INSERT INTO formations (formation_id, formation_name, description) VALUES
    (1, '4-3-3',   'czterech obrońców, trzech pomocników, skrzydłowi i napastnik'),
    (2, '4-4-2',   'czterech obrońców, czterech pomocników (w tym boczni), dwóch napastników'),
    (3, '4-2-3-1', 'dwóch defensywnych pomocników, trzech ofensywnych za napastnikiem'),
    (4, '3-5-2',   'trzech środkowych obrońców, wahadłowi, dwóch napastników');

INSERT INTO formation_slots (formation_id, slot_number, role_code, slot_label) VALUES
    (1, 1, 'GK', 'bramkarz'), (1, 2, 'RB', 'prawy obrońca'), (1, 3, 'CB', 'środkowy obrońca'),
    (1, 4, 'CB', 'środkowy obrońca'), (1, 5, 'LB', 'lewy obrońca'), (1, 6, 'DM', 'defensywny pomocnik'),
    (1, 7, 'CM', 'środkowy pomocnik'), (1, 8, 'CM', 'środkowy pomocnik'), (1, 9, 'RW', 'prawy skrzydłowy'),
    (1, 10, 'ST', 'środkowy napastnik'), (1, 11, 'LW', 'lewy skrzydłowy'),

    (2, 1, 'GK', 'bramkarz'), (2, 2, 'RB', 'prawy obrońca'), (2, 3, 'CB', 'środkowy obrońca'),
    (2, 4, 'CB', 'środkowy obrońca'), (2, 5, 'LB', 'lewy obrońca'), (2, 6, 'RM', 'prawy pomocnik'),
    (2, 7, 'CM', 'środkowy pomocnik'), (2, 8, 'CM', 'środkowy pomocnik'), (2, 9, 'LM', 'lewy pomocnik'),
    (2, 10, 'ST', 'napastnik'), (2, 11, 'ST', 'napastnik'),

    (3, 1, 'GK', 'bramkarz'), (3, 2, 'RB', 'prawy obrońca'), (3, 3, 'CB', 'środkowy obrońca'),
    (3, 4, 'CB', 'środkowy obrońca'), (3, 5, 'LB', 'lewy obrońca'), (3, 6, 'DM', 'defensywny pomocnik'),
    (3, 7, 'DM', 'defensywny pomocnik'), (3, 8, 'RW', 'prawy skrzydłowy'), (3, 9, 'AM', 'ofensywny pomocnik'),
    (3, 10, 'LW', 'lewy skrzydłowy'), (3, 11, 'ST', 'środkowy napastnik'),

    (4, 1, 'GK', 'bramkarz'), (4, 2, 'CB', 'środkowy obrońca'), (4, 3, 'CB', 'środkowy obrońca'),
    (4, 4, 'CB', 'środkowy obrońca'), (4, 5, 'RB', 'prawy wahadłowy'), (4, 6, 'CM', 'środkowy pomocnik'),
    (4, 7, 'DM', 'defensywny pomocnik'), (4, 8, 'CM', 'środkowy pomocnik'), (4, 9, 'LB', 'lewy wahadłowy'),
    (4, 10, 'ST', 'napastnik'), (4, 11, 'ST', 'napastnik');

-- Dodatkowe formacje (27.12.2026, prośba autora: „wszystkie dostępne ustawienia”). Tylko nowe wiersze danych –
-- struktura tabel bez zmian; eksperymenty z rozdziału 5 używają wyłącznie formacji 1–4.
INSERT INTO formations (formation_id, formation_name, description) VALUES
    (5, '3-4-3', 'trzech środkowych obrońców, wahadłowi, dwóch środkowych pomocników, trzech napastników'),
    (6, '4-1-4-1', 'defensywny pomocnik przed obroną, czterech pomocników, jeden napastnik'),
    (7, '4-4-1-1', 'czterech pomocników w linii, cofnięty napastnik za napastnikiem'),
    (8, '4-1-2-1-2', 'romb w pomocy, dwóch napastników'),
    (9, '4-2-2-2', 'dwóch defensywnych pomocników, dwóch ofensywnych, dwóch napastników'),
    (10, '4-3-2-1', '„choinka”: trzech pomocników, dwóch ofensywnych za napastnikiem'),
    (11, '3-4-1-2', 'trzech środkowych obrońców, wahadłowi, ofensywny pomocnik i dwóch napastników'),
    (12, '3-4-2-1', 'trzech środkowych obrońców, wahadłowi, dwóch ofensywnych za napastnikiem'),
    (13, '5-3-2', 'pięciu obrońców (wahadłowi cofnięci), trzech pomocników, dwóch napastników'),
    (14, '5-4-1', 'pięciu obrońców, czterech pomocników, jeden napastnik');

INSERT INTO formation_slots (formation_id, slot_number, role_code, slot_label) VALUES
    (5, 1, 'GK', 'bramkarz'), (5, 2, 'CB', 'środkowy obrońca'), (5, 3, 'CB', 'środkowy obrońca'),
    (5, 4, 'CB', 'środkowy obrońca'), (5, 5, 'RB', 'prawy wahadłowy'), (5, 6, 'CM', 'środkowy pomocnik'),
    (5, 7, 'CM', 'środkowy pomocnik'), (5, 8, 'LB', 'lewy wahadłowy'), (5, 9, 'RW', 'prawy skrzydłowy'),
    (5, 10, 'ST', 'środkowy napastnik'), (5, 11, 'LW', 'lewy skrzydłowy'),

    (6, 1, 'GK', 'bramkarz'), (6, 2, 'RB', 'prawy obrońca'), (6, 3, 'CB', 'środkowy obrońca'),
    (6, 4, 'CB', 'środkowy obrońca'), (6, 5, 'LB', 'lewy obrońca'), (6, 6, 'DM', 'defensywny pomocnik'),
    (6, 7, 'RM', 'prawy pomocnik'), (6, 8, 'CM', 'środkowy pomocnik'), (6, 9, 'CM', 'środkowy pomocnik'),
    (6, 10, 'LM', 'lewy pomocnik'), (6, 11, 'ST', 'środkowy napastnik'),

    (7, 1, 'GK', 'bramkarz'), (7, 2, 'RB', 'prawy obrońca'), (7, 3, 'CB', 'środkowy obrońca'),
    (7, 4, 'CB', 'środkowy obrońca'), (7, 5, 'LB', 'lewy obrońca'), (7, 6, 'RM', 'prawy pomocnik'),
    (7, 7, 'CM', 'środkowy pomocnik'), (7, 8, 'CM', 'środkowy pomocnik'), (7, 9, 'LM', 'lewy pomocnik'),
    (7, 10, 'SS', 'cofnięty napastnik'), (7, 11, 'ST', 'środkowy napastnik'),

    (8, 1, 'GK', 'bramkarz'), (8, 2, 'RB', 'prawy obrońca'), (8, 3, 'CB', 'środkowy obrońca'),
    (8, 4, 'CB', 'środkowy obrońca'), (8, 5, 'LB', 'lewy obrońca'), (8, 6, 'DM', 'defensywny pomocnik'),
    (8, 7, 'CM', 'środkowy pomocnik'), (8, 8, 'CM', 'środkowy pomocnik'), (8, 9, 'AM', 'ofensywny pomocnik'),
    (8, 10, 'ST', 'napastnik'), (8, 11, 'ST', 'napastnik'),

    (9, 1, 'GK', 'bramkarz'), (9, 2, 'RB', 'prawy obrońca'), (9, 3, 'CB', 'środkowy obrońca'),
    (9, 4, 'CB', 'środkowy obrońca'), (9, 5, 'LB', 'lewy obrońca'), (9, 6, 'DM', 'defensywny pomocnik'),
    (9, 7, 'DM', 'defensywny pomocnik'), (9, 8, 'AM', 'ofensywny pomocnik'), (9, 9, 'AM', 'ofensywny pomocnik'),
    (9, 10, 'ST', 'napastnik'), (9, 11, 'ST', 'napastnik'),

    (10, 1, 'GK', 'bramkarz'), (10, 2, 'RB', 'prawy obrońca'), (10, 3, 'CB', 'środkowy obrońca'),
    (10, 4, 'CB', 'środkowy obrońca'), (10, 5, 'LB', 'lewy obrońca'), (10, 6, 'CM', 'środkowy pomocnik'),
    (10, 7, 'DM', 'defensywny pomocnik'), (10, 8, 'CM', 'środkowy pomocnik'), (10, 9, 'AM', 'ofensywny pomocnik'),
    (10, 10, 'AM', 'ofensywny pomocnik'), (10, 11, 'ST', 'środkowy napastnik'),

    (11, 1, 'GK', 'bramkarz'), (11, 2, 'CB', 'środkowy obrońca'), (11, 3, 'CB', 'środkowy obrońca'),
    (11, 4, 'CB', 'środkowy obrońca'), (11, 5, 'RB', 'prawy wahadłowy'), (11, 6, 'CM', 'środkowy pomocnik'),
    (11, 7, 'CM', 'środkowy pomocnik'), (11, 8, 'LB', 'lewy wahadłowy'), (11, 9, 'AM', 'ofensywny pomocnik'),
    (11, 10, 'ST', 'napastnik'), (11, 11, 'ST', 'napastnik'),

    (12, 1, 'GK', 'bramkarz'), (12, 2, 'CB', 'środkowy obrońca'), (12, 3, 'CB', 'środkowy obrońca'),
    (12, 4, 'CB', 'środkowy obrońca'), (12, 5, 'RB', 'prawy wahadłowy'), (12, 6, 'CM', 'środkowy pomocnik'),
    (12, 7, 'CM', 'środkowy pomocnik'), (12, 8, 'LB', 'lewy wahadłowy'), (12, 9, 'AM', 'ofensywny pomocnik'),
    (12, 10, 'AM', 'ofensywny pomocnik'), (12, 11, 'ST', 'środkowy napastnik'),

    (13, 1, 'GK', 'bramkarz'), (13, 2, 'RB', 'prawy wahadłowy'), (13, 3, 'CB', 'środkowy obrońca'),
    (13, 4, 'CB', 'środkowy obrońca'), (13, 5, 'CB', 'środkowy obrońca'), (13, 6, 'LB', 'lewy wahadłowy'),
    (13, 7, 'CM', 'środkowy pomocnik'), (13, 8, 'DM', 'defensywny pomocnik'), (13, 9, 'CM', 'środkowy pomocnik'),
    (13, 10, 'ST', 'napastnik'), (13, 11, 'ST', 'napastnik'),

    (14, 1, 'GK', 'bramkarz'), (14, 2, 'RB', 'prawy wahadłowy'), (14, 3, 'CB', 'środkowy obrońca'),
    (14, 4, 'CB', 'środkowy obrońca'), (14, 5, 'CB', 'środkowy obrońca'), (14, 6, 'LB', 'lewy wahadłowy'),
    (14, 7, 'RM', 'prawy pomocnik'), (14, 8, 'CM', 'środkowy pomocnik'), (14, 9, 'CM', 'środkowy pomocnik'),
    (14, 10, 'LM', 'lewy pomocnik'), (14, 11, 'ST', 'środkowy napastnik');
