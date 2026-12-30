"""Endpointy oceny zawodników: ocena z wyjaśnieniem, ranking, porównanie, opis modelu."""
import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query

from app.database.connection import get_database_connection
from app.services import rating_service

router = APIRouter(prefix="/api", tags=["Ocena zawodników"])
DatabaseConnection = Annotated[sqlite3.Connection, Depends(get_database_connection)]


@router.get("/rating-model", summary="Kryteria, wagi i przydatność pozycji (jak liczona jest ocena)")
def get_rating_model():
    return rating_service.rating_model_description()


@router.get("/players/{player_id}/ratings", summary="Oceny zawodnika w sezonach (z wyjaśnieniem)")
def get_player_ratings(player_id: int, connection: DatabaseConnection):
    if connection.execute("SELECT 1 FROM players WHERE player_id = ?", (player_id,)).fetchone() is None:
        raise HTTPException(status_code=404, detail=f"Nie ma zawodnika o id {player_id}.")
    return rating_service.player_ratings(connection, player_id)


@router.get("/ratings", summary="Ranking ocen w sezonie")
def get_rating_ranking(connection: DatabaseConnection, season_id: int,
                       comparison_role_code: Annotated[str | None, Query(max_length=3)] = None,
                       competition_id: Annotated[str | None, Query(max_length=4)] = None,
                       limit: Annotated[int, Query(ge=1, le=200)] = 50):
    return rating_service.rating_ranking(connection, season_id, comparison_role_code, competition_id, limit)


@router.get("/comparison", summary="Porównanie zawodników (wiersze zawodnik–klub–sezon)")
def compare(connection: DatabaseConnection,
            player_season_ids: Annotated[str, Query(description="Identyfikatory oddzielone przecinkami, max 4")]):
    try:
        identifiers = [int(value) for value in player_season_ids.split(",") if value.strip()]
    except ValueError:
        raise HTTPException(status_code=422, detail="Identyfikatory muszą być liczbami.")
    if not 1 <= len(identifiers) <= 4:
        raise HTTPException(status_code=422, detail="Porównać można od 1 do 4 zawodników.")
    return rating_service.compare_player_seasons(connection, identifiers)
