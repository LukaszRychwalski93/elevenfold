# Diagram relacji (ERD)

Generowany automatycznie ze schematu bazy. Przy tabelach pokazano tylko klucze;
pełna lista kolumn: `docs/data_dictionary/data_dictionary.md`.

Oznaczenia: `||--o{` jeden do wielu, `||--o|` jeden do jednego (opcjonalnie).

```mermaid
erDiagram
    countries {
        text country_code PK
    }
    competitions {
        text competition_id PK
        text country_code FK
    }
    seasons {
        integer season_id PK
    }
    roles {
        text role_code PK
        text comparison_role_code FK
    }
    clubs {
        integer club_id PK
    }
    club_seasons {
        integer club_season_id PK
        integer club_id FK
        integer season_id FK
        text competition_id FK
    }
    players {
        integer player_id PK
        text nationality_code FK
        text citizenship_country_code FK
        text role_code FK
    }
    player_valuations {
        integer valuation_id PK
        integer player_id FK
        integer season_id FK
    }
    player_seasons {
        integer player_season_id PK
        integer player_id FK
        integer club_season_id FK
    }
    stats_standard {
        integer player_season_id PK, FK
    }
    stats_shooting {
        integer player_season_id PK, FK
    }
    stats_passing {
        integer player_season_id PK, FK
    }
    stats_pass_types {
        integer player_season_id PK, FK
    }
    stats_shot_creation {
        integer player_season_id PK, FK
    }
    stats_defense {
        integer player_season_id PK, FK
    }
    stats_possession {
        integer player_season_id PK, FK
    }
    stats_miscellaneous {
        integer player_season_id PK, FK
    }
    stats_playing_time {
        integer player_season_id PK, FK
    }
    stats_goalkeeping {
        integer player_season_id PK, FK
    }
    stats_goalkeeping_advanced {
        integer player_season_id PK, FK
    }
    formations {
        integer formation_id PK
    }
    formation_slots {
        integer formation_slot_id PK
        integer formation_id FK
        text role_code FK
    }
    scenarios {
        integer scenario_id PK
        integer club_id FK
        integer season_id FK
        integer formation_id FK
    }
    scenario_players {
        integer scenario_id PK, FK
        integer player_id PK, FK
        integer formation_slot_id FK
    }
    watchlist_players {
        integer watchlist_player_id PK
        integer club_id FK
        integer player_season_id FK
    }
    import_runs {
        integer import_run_id PK
    }
    optimization_runs {
        integer optimization_run_id PK
        integer scenario_id FK
        integer import_run_id FK
    }
    optimization_run_players {
        integer optimization_run_id PK, FK
        integer player_id PK, FK
        integer formation_slot_id FK
    }
    countries ||--o{ competitions : "country_code"
    competitions ||--o{ club_seasons : "competition_id"
    seasons ||--o{ club_seasons : "season_id"
    clubs ||--o{ club_seasons : "club_id"
    roles ||--o{ players : "role_code"
    countries ||--o{ players : "citizenship_country_code"
    countries ||--o{ players : "nationality_code"
    seasons ||--o{ player_valuations : "season_id"
    players ||--o{ player_valuations : "player_id"
    club_seasons ||--o{ player_seasons : "club_season_id"
    players ||--o{ player_seasons : "player_id"
    player_seasons ||--o| stats_standard : "player_season_id"
    player_seasons ||--o| stats_shooting : "player_season_id"
    player_seasons ||--o| stats_passing : "player_season_id"
    player_seasons ||--o| stats_pass_types : "player_season_id"
    player_seasons ||--o| stats_shot_creation : "player_season_id"
    player_seasons ||--o| stats_defense : "player_season_id"
    player_seasons ||--o| stats_possession : "player_season_id"
    player_seasons ||--o| stats_miscellaneous : "player_season_id"
    player_seasons ||--o| stats_playing_time : "player_season_id"
    player_seasons ||--o| stats_goalkeeping : "player_season_id"
    player_seasons ||--o| stats_goalkeeping_advanced : "player_season_id"
    roles ||--o{ formation_slots : "role_code"
    formations ||--o{ formation_slots : "formation_id"
    formations ||--o{ scenarios : "formation_id"
    seasons ||--o{ scenarios : "season_id"
    clubs ||--o{ scenarios : "club_id"
    formation_slots ||--o{ scenario_players : "formation_slot_id"
    players ||--o{ scenario_players : "player_id"
    scenarios ||--o{ scenario_players : "scenario_id"
    player_seasons ||--o{ watchlist_players : "player_season_id"
    clubs ||--o{ watchlist_players : "club_id"
    import_runs ||--o{ optimization_runs : "import_run_id"
    scenarios ||--o{ optimization_runs : "scenario_id"
    formation_slots ||--o{ optimization_run_players : "formation_slot_id"
    players ||--o{ optimization_run_players : "player_id"
    optimization_runs ||--o{ optimization_run_players : "optimization_run_id"
```
