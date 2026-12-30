"""Zapytania SQL dla słowników: ligi, sezony, role, kluby (np. do list wyboru w filtrach)."""
import sqlite3


def get_competitions(connection: sqlite3.Connection) -> list[sqlite3.Row]:
    return connection.execute("""
        SELECT competition_id, competition_name, competitions.country_code, country_name
        FROM competitions JOIN countries USING (country_code)
        ORDER BY competition_name""").fetchall()


def get_seasons(connection: sqlite3.Connection, only_with_statistics: bool = True) -> list[sqlite3.Row]:
    condition = "WHERE has_player_statistics = 1" if only_with_statistics else ""
    return connection.execute(f"SELECT * FROM seasons {condition} ORDER BY season_id DESC").fetchall()


def get_roles(connection: sqlite3.Connection) -> list[sqlite3.Row]:
    # Kolejność jak na boisku: bramkarz, obrona, pomoc, atak
    return connection.execute("""
        SELECT * FROM roles
        ORDER BY CASE position_group WHEN 'GK' THEN 1 WHEN 'DEF' THEN 2 WHEN 'MID' THEN 3 ELSE 4 END,
                 role_code""").fetchall()


def get_clubs(connection: sqlite3.Connection, season_id: int | None = None) -> list[sqlite3.Row]:
    """Kluby (opcjonalnie tylko te, które grały w danym sezonie) z ligą z tego sezonu."""
    if season_id is None:
        return connection.execute("""
            SELECT club_id, short_name AS club_name, fbref_name, NULL AS competition_id
            FROM clubs ORDER BY short_name""").fetchall()
    return connection.execute("""
        SELECT clubs.club_id, clubs.short_name AS club_name, clubs.fbref_name, club_seasons.competition_id
        FROM club_seasons JOIN clubs USING (club_id)
        WHERE club_seasons.season_id = ? ORDER BY clubs.short_name""", (season_id,)).fetchall()


def get_database_summary(connection: sqlite3.Connection) -> dict:
    """Liczby do kontroli stanu bazy i do ekranu Gabinet."""
    def count(query: str) -> int:
        return connection.execute(query).fetchone()[0]
    last_import = connection.execute(
        "SELECT imported_at FROM import_runs ORDER BY import_run_id DESC LIMIT 1").fetchone()
    return {
        "players": count("SELECT COUNT(*) FROM players"),
        "player_seasons": count("SELECT COUNT(*) FROM player_seasons"),
        "clubs": count("SELECT COUNT(*) FROM clubs"),
        "competitions": count("SELECT COUNT(*) FROM competitions"),
        "seasons_with_statistics": count("SELECT COUNT(*) FROM seasons WHERE has_player_statistics = 1"),
        "player_valuations": count("SELECT COUNT(*) FROM player_valuations"),
        "imported_at": last_import["imported_at"] if last_import else None,
    }
