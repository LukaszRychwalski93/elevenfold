"""Oceny zawodników dla aplikacji: ocena z wyjaśnieniem, ranking w roli, porównanie zawodników.

Ocena zależy od całego sezonu (percentyle), więc liczymy ją dla całego sezonu naraz i
zapamiętujemy (cache) – kolejne zapytania o ten sam sezon są natychmiastowe. Klucz cache
zawiera datę modyfikacji pliku bazy, więc po ponownym imporcie oceny liczą się od nowa.
"""
import os
import sqlite3
from collections import OrderedDict

import pandas as pd

from app.algorithms.player_rating import explain_rating, rate_players
from app.algorithms.rating_adjustments import adjust_ratings
from app.core.rating_adjustments import LEAGUE_RATING_OFFSET, PREVIOUS_SEASON_WEIGHT
from app.core.position_suitability import ADJACENT_ROLE, MIRRORED_ROLE, SUITABILITY_TABLE
from app.core.rating_criteria import RATING_CRITERIA, RATING_MINIMUM_MINUTES, ROLE_CRITERIA_GROUP
from app.repositories.rating_repository import load_rating_inputs

_CACHE: OrderedDict = OrderedDict()
_CACHE_SIZE = 8


def _database_key(connection: sqlite3.Connection) -> tuple:
    path = connection.execute("PRAGMA database_list").fetchone()["file"]
    return path, os.path.getmtime(path) if path and os.path.exists(path) else 0


def rate_season(connection: sqlite3.Connection, season_id: int, criteria: dict | None = None,
                league: bool = True, form: bool = True) -> pd.DataFrame:
    """Ocena sezonu: percentyle (sezony t i t−1) + korekty siły ligi i formy (bez cache).

    `criteria` – inne wagi (analiza wrażliwości); `league`/`form` = False – model bez korekt.
    """
    inputs = pd.concat([load_rating_inputs(connection, season, RATING_MINIMUM_MINUTES)
                        for season in (season_id - 1, season_id)], ignore_index=True)
    return adjust_ratings(rate_players(inputs, criteria), season_id, league=league, form=form)


def rated_season(connection: sqlite3.Connection, season_id: int) -> pd.DataFrame:
    """Wszystkie wiersze sezonu z min. 900 minutami, z oceną (NaN, gdy brak danych) – z cache."""
    key = (*_database_key(connection), season_id)
    if key not in _CACHE:
        _CACHE[key] = rate_season(connection, season_id)
        if len(_CACHE) > _CACHE_SIZE:
            _CACHE.popitem(last=False)
    _CACHE.move_to_end(key)
    return _CACHE[key]


def _rating_record(row: pd.Series) -> dict:
    rated = pd.notna(row["rating"])
    return {
        "player_season_id": int(row["player_season_id"]), "player_id": int(row["player_id"]),
        "full_name": row["full_name"], "season_id": int(row["season_id"]),
        "season_label": f"{int(row['season_id'])}/{str(int(row['season_id']) + 1)[-2:]}",
        "club_id": int(row["club_id"]), "club_name": row["club_name"], "competition_id": row["competition_id"],
        "role_code": row["role_code"], "comparison_role_code": row["comparison_role_code"],
        "criteria_group": row["criteria_group"],
        "age": None if pd.isna(row["age"]) else int(row["age"]), "minutes": int(row["minutes"]),
        "market_value_eur": None if pd.isna(row["market_value_eur"]) else int(row["market_value_eur"]),
        "rating": round(float(row["rating"]), 2) if rated else None,
        "rating_single_season": round(float(row["rating_single_season"]), 2) if rated else None,
        "league_offset": float(row["league_offset"]),
        "rating_previous_season": None if pd.isna(row["rating_previous_season"]) else round(float(row["rating_previous_season"]), 2),
        "rating_coverage": float(row["rating_coverage"]),
        "explanation": explain_rating(row) if rated else [],
    }


def _season_ids(connection: sqlite3.Connection, player_id: int) -> list[int]:
    rows = connection.execute("""SELECT DISTINCT season_id FROM view_player_season_overview
                                 WHERE player_id = ? AND minutes >= ? ORDER BY season_id DESC""",
                              (player_id, RATING_MINIMUM_MINUTES)).fetchall()
    return [row["season_id"] for row in rows]


def player_ratings(connection: sqlite3.Connection, player_id: int) -> list[dict]:
    """Oceny zawodnika we wszystkich sezonach, w których zagrał min. 900 minut (w danym klubie)."""
    records = []
    for season_id in _season_ids(connection, player_id):
        season = rated_season(connection, season_id)
        for _, row in season[season["player_id"] == player_id].iterrows():
            records.append(_rating_record(row))
    return records


def compare_player_seasons(connection: sqlite3.Connection, player_season_ids: list[int]) -> list[dict]:
    """Oceny wybranych wierszy zawodnik–klub–sezon (kolejność jak w zapytaniu)."""
    placeholders = ",".join("?" * len(player_season_ids))
    rows = connection.execute(f"""SELECT player_season_id, season_id FROM view_player_season_overview
                                  WHERE player_season_id IN ({placeholders})""", player_season_ids).fetchall()
    season_by_id = {row["player_season_id"]: row["season_id"] for row in rows}
    records = []
    for player_season_id in player_season_ids:
        if player_season_id not in season_by_id:
            continue
        season = rated_season(connection, season_by_id[player_season_id])
        match = season[season["player_season_id"] == player_season_id]
        if not match.empty:
            records.append(_rating_record(match.iloc[0]))
    return records


def rating_ranking(connection: sqlite3.Connection, season_id: int, comparison_role_code: str | None,
                   competition_id: str | None, limit: int) -> list[dict]:
    """Najwyżej ocenieni w sezonie (opcjonalnie w roli i lidze) – bez wyjaśnień, dla list."""
    season = rated_season(connection, season_id)
    season = season[season["rating"].notna()]
    if comparison_role_code:
        season = season[season["comparison_role_code"] == comparison_role_code]
    if competition_id:
        season = season[season["competition_id"] == competition_id]
    records = []
    for _, row in season.nlargest(limit, "rating").iterrows():
        record = _rating_record(row)
        record.pop("explanation")
        records.append(record)
    return records


def rating_model_description() -> dict:
    """Kryteria, wagi i przydatność pozycji – żeby użytkownik wiedział, jak liczona jest ocena."""
    return {
        "minimum_minutes": RATING_MINIMUM_MINUTES,
        "league_rating_offset": LEAGUE_RATING_OFFSET, "previous_season_weight": PREVIOUS_SEASON_WEIGHT,
        "role_criteria_group": ROLE_CRITERIA_GROUP,
        "criteria": {group: [{"name": criterion.name, "label": criterion.label, "weight": criterion.weight,
                              "higher_is_better": criterion.higher_is_better} for criterion in criteria]
                     for group, criteria in RATING_CRITERIA.items()},
        "position_suitability": {"same_role": 1.0, "mirrored_role": MIRRORED_ROLE, "adjacent_role": ADJACENT_ROLE,
                                 "pairs": [{"player_role": first, "slot_role": second, "value": value}
                                           for (first, second), value in sorted(SUITABILITY_TABLE.items())]},
    }
