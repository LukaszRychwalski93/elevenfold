"""Endpointy formacji i składu klubu."""
import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query

from app.database.connection import get_database_connection
from app.services import club_news_service, squad_analysis_service, squad_service

router = APIRouter(prefix="/api", tags=["Skład i taktyka"])
DatabaseConnection = Annotated[sqlite3.Connection, Depends(get_database_connection)]


@router.get("/formations", summary="Formacje z pozycjami i wymaganymi rolami")
def get_formations(connection: DatabaseConnection):
    return squad_service.formations_with_slots(connection)


@router.get("/clubs/{club_id}/squad", summary="Skład klubu w sezonie i najlepsza jedenastka z własnych zawodników")
def get_club_squad(club_id: int, season_id: int, connection: DatabaseConnection, formation_name: str = "4-3-3"):
    try:
        return squad_service.club_squad(connection, club_id, season_id, formation_name)
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error))


@router.get("/clubs/{club_id}/upgrades", summary="Najlepsi kandydaci z rynku na jedną pozycję w budżecie")
def get_slot_upgrades(club_id: int, season_id: int, slot_number: int, connection: DatabaseConnection,
                      formation_name: str = "4-3-3", budget_eur: Annotated[int, Query(ge=0)] = 50_000_000,
                      limit: Annotated[int, Query(ge=1, le=20)] = 5):
    try:
        return squad_service.slot_upgrades(connection, club_id, season_id, formation_name, slot_number, budget_eur, limit)
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error))


@router.get("/clubs/{club_id}/news", summary="News – codzienne informacje klubu liczone z danych")
def get_club_news(club_id: int, season_id: int, connection: DatabaseConnection, formation_name: str = "4-3-3",
                  budget_eur: Annotated[int, Query(ge=0)] = 50_000_000):
    try:
        return club_news_service.club_news(connection, club_id, season_id, formation_name, budget_eur)
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error))


@router.get("/clubs/{club_id}/overview", summary="Gabinet: skład, siła linii, głębia kadry i komentarz o ustawieniu")
def get_club_overview(club_id: int, season_id: int, connection: DatabaseConnection, formation_name: str = "4-3-3",
                      budget_eur: Annotated[int, Query(ge=0)] = 50_000_000):
    try:
        return squad_analysis_service.club_overview(connection, club_id, season_id, formation_name, budget_eur)
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error))
