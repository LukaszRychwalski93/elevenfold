"""Zapytania SQL potrzebne do oceny zawodników: wiersze zawodnik–klub–sezon ze statystykami."""
import sqlite3

import pandas as pd

from app.core.rating_criteria import RATING_CRITERIA


def required_statistic_columns() -> set[str]:
    """Wszystkie kolumny "tabela.kolumna" użyte w kryteriach oceny."""
    columns = set()
    for criteria in RATING_CRITERIA.values():
        for criterion in criteria:
            if criterion.per_ninety:
                columns.add(criterion.per_ninety)
            if criterion.ratio:
                columns.update(criterion.ratio[0] + criterion.ratio[1])
    return columns


def _check_columns_exist(connection: sqlite3.Connection, columns: set[str]) -> None:
    """Nazwy tabel i kolumn trafiają do SQL – sprawdzamy je ze schematem bazy (błąd w konfiguracji = wyjątek)."""
    for column in columns:
        table, name = column.split(".")
        existing = {row["name"] for row in connection.execute(f"PRAGMA table_info(stats_{table})")}
        if name not in existing:
            raise ValueError(f"Kryterium oceny używa nieistniejącej kolumny: stats_{table}.{name}")


def load_rating_inputs(connection: sqlite3.Connection, season_id: int | None, minimum_minutes: int) -> pd.DataFrame:
    """Wiersze zawodnik–klub–sezon (min. `minimum_minutes` minut, z rolą) i statystyki potrzebne do oceny.

    Kolumny statystyk mają nazwy "tabela.kolumna", np. "defense.interceptions".
    `season_id=None` – wszystkie sezony (percentyle i tak liczymy osobno w każdym sezonie).
    """
    columns = required_statistic_columns()
    _check_columns_exist(connection, columns)
    tables = sorted({column.split(".")[0] for column in columns})
    selected = ", ".join(f'stats_{column.split(".")[0]}.{column.split(".")[1]} AS "{column}"' for column in sorted(columns))
    joins = "\n".join(
        f"LEFT JOIN stats_{table} ON stats_{table}.player_season_id = overview.player_season_id" for table in tables)
    season_condition = "AND overview.season_id = ?" if season_id is not None else ""
    parameters = [minimum_minutes] + ([season_id] if season_id is not None else [])
    query = f"""
        SELECT overview.player_season_id, overview.player_id, overview.full_name, overview.season_id,
               overview.club_id, overview.club_name, overview.competition_id, overview.role_code,
               overview.comparison_role_code, overview.age, overview.minutes, overview.market_value_eur,
               {selected}
        FROM view_player_season_overview AS overview
        {joins}
        WHERE overview.minutes >= ? AND overview.comparison_role_code IS NOT NULL {season_condition}
        ORDER BY overview.player_season_id"""
    return pd.read_sql_query(query, connection, params=parameters)
