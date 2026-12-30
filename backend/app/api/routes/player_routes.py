"""Endpointy API dotyczące zawodników (adresy zaczynają się od /api/players)."""
import sqlite3
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query

from app.database.connection import get_database_connection
from app.repositories.player_repository import PlayerSeasonFilters
from app.schemas.player_schemas import PlayerProfile, PlayerSeasonPage, PlayerSeasonStatistics
from app.services import player_service

router = APIRouter(prefix="/api/players", tags=["Zawodnicy"])

DatabaseConnection = Annotated[sqlite3.Connection, Depends(get_database_connection)]
SortColumn = Literal["market_value_eur", "minutes", "age", "full_name", "season_id", "matches_played", "rating"]


@router.get("", response_model=PlayerSeasonPage, summary="Wyszukiwarka zawodników (zawodnik w klubie w sezonie)")
def search_players(
    connection: DatabaseConnection,
    search: Annotated[str | None, Query(max_length=100, description="Fragment imienia lub nazwiska")] = None,
    season_id: Annotated[int | None, Query(description="Rok początku sezonu, np. 2023")] = None,
    competition_id: Annotated[str | None, Query(description="Kod ligi, np. GB1")] = None,
    club_id: int | None = None,
    role_code: Annotated[str | None, Query(description="Rola szczegółowa, np. CB")] = None,
    comparison_role_code: Annotated[str | None, Query(description="Rola do porównań")] = None,
    position_group: Literal["GK", "DEF", "MID", "ATT"] | None = None,
    minimum_minutes: Annotated[int | None, Query(ge=0)] = None,
    minimum_market_value_eur: Annotated[int | None, Query(ge=0)] = None,
    maximum_market_value_eur: Annotated[int | None, Query(ge=0)] = None,
    maximum_age: Annotated[int | None, Query(ge=15, le=50)] = None,
    only_with_market_value: bool = False,
    sort_by: SortColumn = "market_value_eur",
    sort_descending: bool = True,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    if (minimum_market_value_eur is not None and maximum_market_value_eur is not None
            and minimum_market_value_eur > maximum_market_value_eur):
        raise HTTPException(status_code=422, detail="Minimalna cena jest większa od maksymalnej.")
    filters = PlayerSeasonFilters(
        search_name=search, season_id=season_id, competition_id=competition_id, club_id=club_id,
        role_code=role_code, comparison_role_code=comparison_role_code, position_group=position_group,
        minimum_minutes=minimum_minutes, minimum_market_value_eur=minimum_market_value_eur,
        maximum_market_value_eur=maximum_market_value_eur, maximum_age=maximum_age,
        only_with_market_value=only_with_market_value,
    )
    return player_service.search_player_seasons(connection, filters, sort_by, sort_descending, limit, offset)


@router.get("/{player_id}", response_model=PlayerProfile, summary="Profil zawodnika")
def get_player_profile(player_id: int, connection: DatabaseConnection):
    try:
        return player_service.get_player_profile(connection, player_id)
    except player_service.PlayerNotFoundError:
        raise HTTPException(status_code=404, detail=f"Nie ma zawodnika o id {player_id}.")


@router.get("/{player_id}/statistics", response_model=list[PlayerSeasonStatistics],
            summary="Statystyki zawodnika w klubach i sezonach")
def get_player_statistics(player_id: int, connection: DatabaseConnection, season_id: int | None = None):
    try:
        return player_service.get_player_statistics(connection, player_id, season_id)
    except player_service.PlayerNotFoundError:
        raise HTTPException(status_code=404, detail=f"Nie ma zawodnika o id {player_id}.")
