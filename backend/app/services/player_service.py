"""Logika dotycząca zawodników: walidacja filtrów, wyszukiwanie, składanie profilu.

Serwis stoi między endpointem (api/routes) a repozytorium (SQL). Tu decydujemy np.,
że wyszukiwany tekst normalizujemy tak samo jak przy imporcie ("Ødegaard" = "odegaard").
"""
import sqlite3

from app.repositories import player_repository
from app.services import rating_service
from app.repositories.player_repository import PlayerSeasonFilters
from app.utils.text_normalization import normalize_text


class PlayerNotFoundError(LookupError):
    """Nie ma zawodnika o podanym identyfikatorze."""


def _ratings_by_player_season(connection: sqlite3.Connection, season_ids: set[int]) -> dict[int, float]:
    """Ocena z modelu (rozdział 3.4.2) dla wierszy zawodnik–sezon z podanych sezonów (min. 900 minut).
    Liczy rating_service (z pamięcią podręczną) – ta sama ocena co w algorytmach i profilu."""
    ratings: dict[int, float] = {}
    for season_id in season_ids:
        rated = rating_service.rated_season(connection, season_id)
        rated = rated[rated["rating"].notna()]
        ratings.update(zip(rated["player_season_id"].astype(int), rated["rating"].round(2)))
    return ratings


def search_player_seasons(connection: sqlite3.Connection, filters: PlayerSeasonFilters, sort_by: str,
                          sort_descending: bool, limit: int, offset: int) -> dict:
    """Zwraca stronę wyników wyszukiwarki wraz z łączną liczbą trafień.
    Każdy wiersz ma ocenę z modelu (None, gdy poniżej 900 minut albo brak danych).
    Sortowanie po ocenie: ocena nie jest kolumną bazy, więc sortujemy wszystkie trafienia w Pythonie."""
    if filters.search_name:
        # ten sam sposób zapisu co kolumna search_name w bazie
        filters.search_name = normalize_text(filters.search_name)
    total = player_repository.count_player_seasons(connection, filters)
    if sort_by == "rating":
        rows = [dict(row) for row in player_repository.search_player_seasons(
            connection, filters, "market_value_eur", True, max(total, 1), 0)]
        ratings = _ratings_by_player_season(connection, {row["season_id"] for row in rows})
        for row in rows:
            row["rating"] = ratings.get(row["player_season_id"])
        rated = sorted((row for row in rows if row["rating"] is not None),
                       key=lambda row: (row["rating"], -row["player_season_id"]), reverse=sort_descending)
        items = (rated + [row for row in rows if row["rating"] is None])[offset:offset + limit]
    else:
        items = [dict(row) for row in player_repository.search_player_seasons(
            connection, filters, sort_by, sort_descending, limit, offset)]
        ratings = _ratings_by_player_season(connection, {row["season_id"] for row in items})
        for row in items:
            row["rating"] = ratings.get(row["player_season_id"])
    return {"total": total, "limit": limit, "offset": offset, "items": items}


def get_player_profile(connection: sqlite3.Connection, player_id: int) -> dict:
    """Profil zawodnika: dane, sezony i historia wycen."""
    player = player_repository.get_player(connection, player_id)
    if player is None:
        raise PlayerNotFoundError(player_id)
    market_values = [dict(row) for row in player_repository.get_player_valuations(connection, player_id)]
    return {
        **dict(player),
        "current_market_value_eur": market_values[-1]["market_value_eur"] if market_values else None,
        "seasons": [dict(row) for row in player_repository.get_player_seasons(connection, player_id)],
        "market_values": market_values,
    }


def get_player_statistics(connection: sqlite3.Connection, player_id: int, season_id: int | None) -> list[dict]:
    """Statystyki zawodnika (wszystkie sezony albo jeden wybrany)."""
    if player_repository.get_player(connection, player_id) is None:
        raise PlayerNotFoundError(player_id)
    return player_repository.get_player_season_statistics(connection, player_id, season_id)
