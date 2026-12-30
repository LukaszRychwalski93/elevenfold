"""Zapytania SQL dotyczące zawodników: wyszukiwanie, profil, sezony, wyceny, statystyki.

Repozytorium tylko pobiera dane – nie decyduje, które filtry są dozwolone (to robi serwis).
Wartości od użytkownika zawsze trafiają do zapytania jako parametry (`?`), nigdy przez
sklejanie tekstu – to chroni przed atakiem SQL injection.
"""
import sqlite3
from dataclasses import dataclass

# Kolumny widoku, po których wolno sortować (nazwa kolumny trafia do SQL, więc tylko z tej listy)
SORTABLE_COLUMNS = {"market_value_eur", "minutes", "age", "full_name", "season_id", "matches_played"}


@dataclass
class PlayerSeasonFilters:
    """Filtry wyszukiwarki zawodników (puste pole = brak filtra)."""
    search_name: str | None = None          # znormalizowany fragment imienia i nazwiska
    season_id: int | None = None
    competition_id: str | None = None
    club_id: int | None = None
    role_code: str | None = None
    comparison_role_code: str | None = None
    position_group: str | None = None
    minimum_minutes: int | None = None
    minimum_market_value_eur: int | None = None
    maximum_market_value_eur: int | None = None
    maximum_age: int | None = None
    only_with_market_value: bool = False


def _where_clause(filters: PlayerSeasonFilters) -> tuple[str, list]:
    """Buduje warunek WHERE z ustawionych filtrów i listę parametrów."""
    conditions, parameters = [], []
    equal_filters = {
        "season_id": filters.season_id,
        "competition_id": filters.competition_id,
        "club_id": filters.club_id,
        "role_code": filters.role_code,
        "comparison_role_code": filters.comparison_role_code,
        "position_group": filters.position_group,
    }
    for column, value in equal_filters.items():
        if value is not None:
            conditions.append(f"{column} = ?")
            parameters.append(value)
    if filters.search_name:
        conditions.append("search_name LIKE ?")
        parameters.append(f"%{filters.search_name}%")
    if filters.minimum_minutes is not None:
        conditions.append("minutes >= ?")
        parameters.append(filters.minimum_minutes)
    if filters.minimum_market_value_eur is not None:
        conditions.append("market_value_eur >= ?")
        parameters.append(filters.minimum_market_value_eur)
    if filters.maximum_market_value_eur is not None:
        conditions.append("market_value_eur <= ?")
        parameters.append(filters.maximum_market_value_eur)
    if filters.maximum_age is not None:
        conditions.append("age <= ?")
        parameters.append(filters.maximum_age)
    if filters.only_with_market_value:
        conditions.append("market_value_eur IS NOT NULL")
    where = ("WHERE " + " AND ".join(conditions)) if conditions else ""
    return where, parameters


def count_player_seasons(connection: sqlite3.Connection, filters: PlayerSeasonFilters) -> int:
    """Liczba wierszy (zawodnik w klubie w sezonie) spełniających filtry."""
    where, parameters = _where_clause(filters)
    return connection.execute(f"SELECT COUNT(*) FROM view_player_season_overview {where}", parameters).fetchone()[0]


def search_player_seasons(connection: sqlite3.Connection, filters: PlayerSeasonFilters, sort_by: str,
                          sort_descending: bool, limit: int, offset: int) -> list[sqlite3.Row]:
    """Wiersze zawodnik–klub–sezon spełniające filtry, posortowane i podzielone na strony."""
    if sort_by not in SORTABLE_COLUMNS:
        raise ValueError(f"Nie można sortować po kolumnie: {sort_by}")
    where, parameters = _where_clause(filters)
    direction = "DESC" if sort_descending else "ASC"
    # Puste wartości (np. brak ceny) zawsze na końcu, a przy remisie – stała kolejność
    query = f"""
        SELECT * FROM view_player_season_overview {where}
        ORDER BY {sort_by} IS NULL, {sort_by} {direction}, player_season_id
        LIMIT ? OFFSET ?"""
    return connection.execute(query, parameters + [limit, offset]).fetchall()


def get_player(connection: sqlite3.Connection, player_id: int) -> sqlite3.Row | None:
    """Dane zawodnika z nazwami kraju i roli (None, jeśli nie ma takiego zawodnika)."""
    return connection.execute("""
        SELECT players.*,
               nationality.country_name AS nationality_name,
               roles.role_name_polish, roles.position_group, roles.comparison_role_code
        FROM players
        LEFT JOIN countries AS nationality ON nationality.country_code = players.nationality_code
        LEFT JOIN roles ON roles.role_code = players.role_code
        WHERE players.player_id = ?""", (player_id,)).fetchone()


def get_player_seasons(connection: sqlite3.Connection, player_id: int) -> list[sqlite3.Row]:
    """Wszystkie sezony zawodnika (klub, liga, minuty, cena), od najnowszego."""
    return connection.execute("""
        SELECT * FROM view_player_season_overview
        WHERE player_id = ? ORDER BY season_id DESC, minutes DESC""", (player_id,)).fetchall()


def get_player_valuations(connection: sqlite3.Connection, player_id: int) -> list[sqlite3.Row]:
    """Historia wycen zawodnika, od najstarszej."""
    return connection.execute("""
        SELECT valuation_date, season_id, market_value_eur, club_name_at_valuation
        FROM player_valuations WHERE player_id = ? ORDER BY valuation_date""", (player_id,)).fetchall()


def get_statistics_table_names(connection: sqlite3.Connection) -> list[str]:
    """Nazwy tabel statystyk (stats_*) odczytane z bazy – bez ręcznej listy w kodzie."""
    rows = connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name LIKE 'stats_%' ORDER BY name")
    return [row["name"] for row in rows]


def get_player_season_statistics(connection: sqlite3.Connection, player_id: int,
                                 season_id: int | None = None) -> list[dict]:
    """Statystyki zawodnika w każdym klubie i sezonie, pogrupowane według tabel stats_*."""
    season_condition = "AND season_id = ?" if season_id is not None else ""
    parameters = [player_id] + ([season_id] if season_id is not None else [])
    player_seasons = connection.execute(f"""
        SELECT player_season_id, season_id, season_label, club_id, club_name, competition_name,
               matches_played, starts, minutes
        FROM view_player_season_overview
        WHERE player_id = ? {season_condition}
        ORDER BY season_id DESC, minutes DESC""", parameters).fetchall()

    results = []
    for player_season in player_seasons:
        statistics = {}
        for table_name in get_statistics_table_names(connection):
            row = connection.execute(f"SELECT * FROM {table_name} WHERE player_season_id = ?",
                                     (player_season["player_season_id"],)).fetchone()
            if row is not None:
                values = dict(row)
                values.pop("player_season_id")
                statistics[table_name.removeprefix("stats_")] = values
        results.append({**dict(player_season), "statistics": statistics})
    return results
