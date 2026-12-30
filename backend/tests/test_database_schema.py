"""Czy baza powstaje od zera poprawnie: tabele, klucze obce, indeksy, widoki, słowniki."""
import sqlite3

import pytest

from app.database.database_builder import create_empty_database

EXPECTED_TABLES = {
    "countries", "competitions", "seasons", "roles", "clubs", "club_seasons", "players",
    "player_valuations", "player_seasons", "stats_standard", "stats_shooting", "stats_passing",
    "stats_pass_types", "stats_shot_creation", "stats_defense", "stats_possession",
    "stats_miscellaneous", "stats_playing_time", "stats_goalkeeping", "stats_goalkeeping_advanced",
    "formations", "formation_slots", "scenarios", "scenario_players", "import_runs",
    "optimization_runs", "optimization_run_players", "watchlist_players",
}


@pytest.fixture()
def empty_database(tmp_path):
    connection = create_empty_database(tmp_path / "empty.sqlite")
    yield connection
    connection.close()


def names_of(connection, object_type):
    rows = connection.execute("SELECT name FROM sqlite_master WHERE type = ?", (object_type,))
    return {row["name"] for row in rows if not row["name"].startswith("sqlite_")}


def test_all_tables_are_created(empty_database):
    assert names_of(empty_database, "table") == EXPECTED_TABLES


def test_views_are_created(empty_database):
    assert names_of(empty_database, "view") == {"view_player_season_market_values", "view_player_season_overview"}


def test_indexes_are_created(empty_database):
    assert len(names_of(empty_database, "index")) == 12   # 11 + lista obserwowanych (26.12.2026)


def test_foreign_key_control_is_enabled(empty_database):
    assert empty_database.execute("PRAGMA foreign_keys").fetchone()[0] == 1


def test_key_relations_are_defined(empty_database):
    """Najważniejsze klucze obce: zawodnik w sezonie -> zawodnik i klub w sezonie."""
    references = {row["table"] for row in empty_database.execute("PRAGMA foreign_key_list(player_seasons)")}
    assert references == {"players", "club_seasons"}
    statistics_reference = empty_database.execute("PRAGMA foreign_key_list(stats_passing)").fetchone()
    assert statistics_reference["table"] == "player_seasons"


def test_foreign_keys_reject_missing_player(empty_database):
    """Baza nie przyjmie wyceny zawodnika, którego nie ma w tabeli players."""
    with pytest.raises(sqlite3.IntegrityError):
        empty_database.execute(
            "INSERT INTO player_valuations (player_id, valuation_date, season_id, market_value_eur) "
            "VALUES (999999999, '2020-01-01', 2019, 1000000)")


def test_check_constraints_reject_wrong_values(empty_database):
    with pytest.raises(sqlite3.IntegrityError):
        empty_database.execute("INSERT INTO countries VALUES ('POLAND', 'Poland')")   # kod musi mieć 3 litery


def test_roles_dictionary(empty_database):
    roles = {row["role_code"]: row["comparison_role_code"] for row in empty_database.execute("SELECT * FROM roles")}
    assert len(roles) == 13
    assert roles["LM"] == "LW" and roles["RM"] == "RW" and roles["SS"] == "AM"   # decyzja 7.12.2026
    assert roles["CB"] == "CB"


def test_every_formation_has_eleven_slots_with_one_goalkeeper(empty_database):
    rows = empty_database.execute("""
        SELECT formation_id, COUNT(*) AS slots, SUM(role_code = 'GK') AS goalkeepers
        FROM formation_slots GROUP BY formation_id""").fetchall()
    assert len(rows) == 14   # 4 formacje z eksperymentów + 10 dodatkowych (27.12.2026)
    assert all(row["slots"] == 11 and row["goalkeepers"] == 1 for row in rows)


def test_watchlist_rejects_unknown_players(empty_database):
    """Lista obserwowanych przyjmuje tylko istniejące kluby i wiersze zawodnik–sezon (klucze obce)."""
    with pytest.raises(sqlite3.IntegrityError):
        empty_database.execute("INSERT INTO watchlist_players (club_id, player_season_id) VALUES (1, 999999)")
