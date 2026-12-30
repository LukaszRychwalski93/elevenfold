"""Budowanie bazy od zera: utworzenie tabel ze `schema.sql` i import oczyszczonych danych.

Dane wejściowe to pliki CSV z czyszczenia (notatniki 01–08 w cleaning_data), skopiowane
do data/processed/. Import niczego nie czyści od nowa – tylko rozkłada gotowe dane na tabele.

Kolumny statystyk NIE są tu wypisane ręcznie: import odczytuje je ze schematu bazy
(PRAGMA table_info), więc schema.sql pozostaje jedyną definicją każdej zmiennej.
"""
import json
import sqlite3
from pathlib import Path

import pandas as pd

from app.core.config import DATABASE_SCHEMA_PATH
from app.database.connection import open_database_connection
from app.utils.text_normalization import normalize_text

# Liga w FBref -> (kod ligi Transfermarkt, kod kraju)
COMPETITIONS = {
    "Premier League": ("GB1", "ENG"),
    "La Liga": ("ES1", "ESP"),
    "Serie A": ("IT1", "ITA"),
    "Bundesliga": ("L1", "GER"),
    "Ligue 1": ("FR1", "FRA"),
}

# Kody krajów, dla których FBref nie podaje nazwy (uzupełnione w notatniku 05)
COUNTRY_NAMES_MISSING_IN_FBREF = {
    "KVX": "Kosovo",
    "MTQ": "Martinique",
    "GLP": "Guadeloupe",
    "GUF": "French Guiana",
    "SMN": "Saint-Martin",
}

# Kluby, których nazwa z historii wycen różni się od pełnej nazwy w clubs.csv
# (sprawdzone ręcznie: ten sam klub, inny zapis) -> club_id z Transfermarkt
CLUB_IDS_WITH_DIFFERENT_NAMES = {
    "Bologna FC 1909": 1025,       # Bologna Football Club 1909
    "AS Roma": 12,                 # Associazione Sportiva Roma
    "SS Lazio": 398,               # Società Sportiva Lazio S.p.A.
    "1.FC Heidenheim 1846": 2036,  # 1. FC Heidenheim 1846
}

# Sezon 2024/25 jest w danych niepełny (ok. 40% minut pełnego sezonu – notatnik 08)
INCOMPLETE_STATISTICS_SEASONS = {2024}


def create_empty_database(database_path: Path) -> sqlite3.Connection:
    """Usuwa starą bazę (jeśli istnieje) i tworzy pustą według schema.sql."""
    database_path = Path(database_path)
    database_path.parent.mkdir(parents=True, exist_ok=True)
    if database_path.exists():
        database_path.unlink()
    connection = open_database_connection(database_path)
    connection.executescript(DATABASE_SCHEMA_PATH.read_text(encoding="utf-8"))
    return connection


def _to_database_values(table: pd.DataFrame) -> list[tuple]:
    """Zamienia tabelę pandas na wiersze dla SQLite: brak -> NULL, liczby całkowite -> int."""
    rows = []
    for row in table.itertuples(index=False):
        values = []
        for value in row:
            if value is None or (isinstance(value, float) and value != value) or value is pd.NA:
                values.append(None)
            elif isinstance(value, float) and value.is_integer():
                values.append(int(value))
            elif hasattr(value, "item"):          # typy numpy -> zwykłe typy Pythona
                values.append(value.item())
            else:
                values.append(value)
        rows.append(tuple(values))
    return rows


def _insert(connection: sqlite3.Connection, table_name: str, table: pd.DataFrame) -> int:
    """Wstawia wszystkie wiersze tabeli pandas do tabeli w bazie (nazwy kolumn muszą się zgadzać)."""
    columns = ", ".join(table.columns)
    placeholders = ", ".join("?" for _ in table.columns)
    connection.executemany(
        f"INSERT INTO {table_name} ({columns}) VALUES ({placeholders})", _to_database_values(table)
    )
    return len(table)


def _table_columns(connection: sqlite3.Connection, table_name: str) -> list[str]:
    """Nazwy kolumn tabeli odczytane ze schematu bazy."""
    return [row["name"] for row in connection.execute(f"PRAGMA table_info({table_name})")]


def import_cleaned_data(connection: sqlite3.Connection, processed_directory: Path) -> dict:
    """Importuje oczyszczone dane do pustej bazy. Zwraca liczbę rekordów w każdej tabeli."""
    processed_directory = Path(processed_directory)
    season_dataset = pd.read_csv(processed_directory / "player_season_dataset.csv", low_memory=False)
    players_clean = pd.read_csv(processed_directory / "players_clean.csv")
    valuations_clean = pd.read_csv(processed_directory / "player_valuations_clean.csv")
    clubs_clean = pd.read_csv(processed_directory / "clubs_clean.csv")
    club_map = pd.read_csv(processed_directory / "club_map.csv")
    citizenship_codes = pd.read_csv(processed_directory / "citizenship_codes.csv")

    # Tylko wiersze połączone z Transfermarkt (mają player_id) trafiają do bazy
    matched_rows = season_dataset[season_dataset["player_id"].notna()].copy()
    matched_rows["player_id"] = matched_rows["player_id"].astype(int)

    # --- A. Kraje: pary (kod, nazwa) z FBref + nazwy uzupełnione w notatniku 05
    countries = (season_dataset[["nation", "country"]].dropna(subset=["nation"])
                 .drop_duplicates(subset=["nation"])
                 .rename(columns={"nation": "country_code", "country": "country_name"}))
    countries["country_name"] = countries["country_name"].fillna(
        countries["country_code"].map(COUNTRY_NAMES_MISSING_IN_FBREF))
    _insert(connection, "countries", countries)

    # --- Ligi
    competitions = pd.DataFrame(
        [(code, name, country) for name, (code, country) in COMPETITIONS.items()],
        columns=["competition_id", "competition_name", "country_code"])
    _insert(connection, "competitions", competitions)

    # --- Sezony: wszystkie, z których są wyceny lub statystyki
    statistics_seasons = set(season_dataset["season"].unique())
    all_seasons = sorted(statistics_seasons | set(valuations_clean["season"].unique()))
    seasons = pd.DataFrame({"season_id": all_seasons})
    seasons["season_label"] = seasons["season_id"].map(lambda year: f"{year}/{str(year + 1)[-2:]}")
    seasons["start_date"] = seasons["season_id"].map(lambda year: f"{year}-07-01")
    seasons["end_date"] = seasons["season_id"].map(lambda year: f"{year + 1}-06-30")
    seasons["has_player_statistics"] = seasons["season_id"].isin(statistics_seasons).astype(int)
    seasons["is_complete_in_data"] = (seasons["has_player_statistics"].astype(bool)
                                      & ~seasons["season_id"].isin(INCOMPLETE_STATISTICS_SEASONS)).astype(int)
    _insert(connection, "seasons", seasons)

    # --- B. Kluby: nazwa FBref -> nazwa z wycen -> club_id z Transfermarkt
    club_ids_by_name = dict(zip(clubs_clean["name"], clubs_clean["club_id"]))
    club_ids_by_name.update(CLUB_IDS_WITH_DIFFERENT_NAMES)
    clubs = club_map.rename(columns={"fbref_squad": "fbref_name", "tm_club_name": "short_name"})
    clubs["club_id"] = clubs["short_name"].map(club_ids_by_name)
    if clubs["club_id"].isna().any():
        raise ValueError(f"Kluby bez club_id: {clubs.loc[clubs['club_id'].isna(), 'short_name'].tolist()}")
    clubs["club_name"] = clubs["club_id"].map(dict(zip(clubs_clean["club_id"], clubs_clean["name"])))
    _insert(connection, "clubs", clubs[["club_id", "club_name", "short_name", "fbref_name"]])

    # --- Klub w sezonie i lidze
    club_ids_by_fbref_name = dict(zip(clubs["fbref_name"], clubs["club_id"]))
    club_seasons = (season_dataset[["squad", "season", "comp"]].drop_duplicates()
                    .sort_values(["season", "comp", "squad"]).reset_index(drop=True))
    club_seasons["club_season_id"] = club_seasons.index + 1
    club_seasons["club_id"] = club_seasons["squad"].map(club_ids_by_fbref_name)
    club_seasons["competition_id"] = club_seasons["comp"].map(lambda name: COMPETITIONS[name][0])
    _insert(connection, "club_seasons", club_seasons.rename(columns={"season": "season_id"})[
        ["club_season_id", "club_id", "season_id", "competition_id"]])

    # --- C. Zawodnicy: dane z FBref (jedna wartość na zawodnika) + dane z Transfermarkt
    role_codes_by_name = {row["role_name"]: row["role_code"] for row in connection.execute("SELECT * FROM roles")}
    fbref_people = (matched_rows.groupby("player_id")
                    .agg(fbref_name=("player", "first"), birth_year=("born", "first"),
                         nationality_code=("nation", "first"), match_method=("match_method", "first"))
                    .reset_index())
    players = fbref_people.merge(players_clean, on="player_id", how="left", validate="one_to_one")
    players["full_name"] = players["name"]
    players["citizenship_name"] = players["country_of_citizenship"]
    players["citizenship_country_code"] = players["citizenship_name"].map(
        dict(zip(citizenship_codes["tm_country"], citizenship_codes["nation_code"])))
    players["transfermarkt_position"] = players["position"]
    players["role_code"] = players["sub_position"].map(role_codes_by_name)
    # Nazwa do wyszukiwania: zapis z Transfermarkt, a jeśli FBref zapisuje inaczej – oba zapisy
    normalized_full = players["full_name"].map(normalize_text)
    normalized_fbref = players["fbref_name"].map(normalize_text)
    players["search_name"] = normalized_full.where(normalized_full == normalized_fbref,
                                                   normalized_full + " " + normalized_fbref)
    _insert(connection, "players", players[_table_columns(connection, "players")])

    # --- Wyceny zawodników z bazy
    valuations = valuations_clean[valuations_clean["player_id"].isin(players["player_id"])].rename(columns={
        "date": "valuation_date", "season": "season_id", "market_value_in_eur": "market_value_eur",
        "current_club_name": "club_name_at_valuation"})
    valuations = valuations.sort_values(["player_id", "valuation_date"]).reset_index(drop=True)
    valuations["valuation_id"] = valuations.index + 1
    _insert(connection, "player_valuations", valuations[_table_columns(connection, "player_valuations")])

    # --- D. Zawodnik w klubie w sezonie
    club_season_ids = {(row.squad, row.season): row.club_season_id for row in club_seasons.itertuples()}
    matched_rows = matched_rows.sort_values(["player_id", "season", "squad"]).reset_index(drop=True)
    matched_rows["player_season_id"] = matched_rows.index + 1
    matched_rows["club_season_id"] = [club_season_ids[(squad, season)]
                                      for squad, season in zip(matched_rows["squad"], matched_rows["season"])]
    player_seasons = matched_rows.rename(columns={
        "position": "fbref_position", "mp": "matches_played", "min": "minutes",
        "ninety_mins_played": "nineties_played"})
    _insert(connection, "player_seasons", player_seasons[_table_columns(connection, "player_seasons")])

    # --- Statystyki: 11 tabel; wiersz tylko wtedy, gdy zawodnik ma choć jedną wartość w tej tabeli
    #     (np. statystyki bramkarskie tylko dla bramkarzy)
    statistics_tables = [row["name"] for row in connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name LIKE 'stats_%' ORDER BY name")]
    for table_name in statistics_tables:
        columns = _table_columns(connection, table_name)
        value_columns = [column for column in columns if column != "player_season_id"]
        rows = matched_rows[columns]
        rows = rows[rows[value_columns].notna().any(axis=1)]
        _insert(connection, table_name, rows)

    # --- Rejestr importu
    table_names = [row["name"] for row in connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
    row_counts = {name: connection.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0] for name in table_names}
    connection.execute("INSERT INTO import_runs (source_directory, table_row_counts_json) VALUES (?, ?)",
                       (str(processed_directory), json.dumps(row_counts, ensure_ascii=False)))
    connection.commit()
    return row_counts


def build_database(database_path: Path, processed_directory: Path) -> dict:
    """Pełna budowa: pusta baza + import. Zwraca liczbę rekordów w każdej tabeli."""
    connection = create_empty_database(database_path)
    try:
        row_counts = import_cleaned_data(connection, processed_directory)
        problems = connection.execute("PRAGMA foreign_key_check").fetchall()
        if problems:
            raise ValueError(f"Naruszone klucze obce: {len(problems)}")
        return row_counts
    finally:
        connection.close()
