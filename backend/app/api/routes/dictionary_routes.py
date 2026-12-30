"""Endpointy słowników (listy wyboru w filtrach) i stanu bazy."""
import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends

from app.database.connection import get_database_connection
from app.repositories import dictionary_repository
from app.schemas.dictionary_schemas import Club, Competition, DatabaseSummary, Role, Season

router = APIRouter(prefix="/api", tags=["Słowniki"])

DatabaseConnection = Annotated[sqlite3.Connection, Depends(get_database_connection)]


def _as_dicts(rows) -> list[dict]:
    return [dict(row) for row in rows]


@router.get("/competitions", response_model=list[Competition], summary="Ligi")
def get_competitions(connection: DatabaseConnection):
    return _as_dicts(dictionary_repository.get_competitions(connection))


@router.get("/seasons", response_model=list[Season], summary="Sezony ze statystykami")
def get_seasons(connection: DatabaseConnection):
    return _as_dicts(dictionary_repository.get_seasons(connection))


@router.get("/roles", response_model=list[Role], summary="Role na boisku")
def get_roles(connection: DatabaseConnection):
    return _as_dicts(dictionary_repository.get_roles(connection))


@router.get("/clubs", response_model=list[Club], summary="Kluby (opcjonalnie w sezonie)")
def get_clubs(connection: DatabaseConnection, season_id: int | None = None):
    return _as_dicts(dictionary_repository.get_clubs(connection, season_id))


@router.get("/summary", response_model=DatabaseSummary, summary="Podsumowanie bazy")
def get_summary(connection: DatabaseConnection):
    return dictionary_repository.get_database_summary(connection)
