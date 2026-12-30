"""Endpointy optymalizacji składu, scenariuszy i wyników eksperymentów."""
import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from app.database.connection import get_database_connection
from app.schemas.optimization_schemas import FormationComparisonRequest, OptimizationRequest
from app.services import experiment_service, optimization_service

router = APIRouter(prefix="/api", tags=["Optymalizacja"])
DatabaseConnection = Annotated[sqlite3.Connection, Depends(get_database_connection)]


@router.get("/optimization/methods", summary="Dostępne metody")
def get_methods():
    return optimization_service.available_methods()


@router.post("/optimization/run", summary="Uruchom optymalizację (tworzy scenariusz i zapisuje wyniki)")
def run_optimization(request: OptimizationRequest, connection: DatabaseConnection):
    try:
        return optimization_service.run_optimization(connection, **request.model_dump())
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))


@router.post("/optimization/formations", summary="Porównanie formacji: która najlepiej pasuje do kadry")
def compare_formations(request: FormationComparisonRequest, connection: DatabaseConnection):
    try:
        return optimization_service.compare_formations(connection, **request.model_dump())
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))


@router.get("/scenarios", summary="Zapisane scenariusze")
def list_scenarios(connection: DatabaseConnection):
    return optimization_service.list_scenarios(connection)


@router.get("/scenarios/{scenario_id}", summary="Scenariusz z wynikami wszystkich metod")
def get_scenario(scenario_id: int, connection: DatabaseConnection):
    try:
        return optimization_service.get_scenario(connection, scenario_id)
    except optimization_service.ScenarioNotFoundError:
        raise HTTPException(status_code=404, detail=f"Nie ma scenariusza o id {scenario_id}.")


@router.delete("/scenarios/{scenario_id}", status_code=204, summary="Usuń scenariusz")
def delete_scenario(scenario_id: int, connection: DatabaseConnection):
    try:
        optimization_service.delete_scenario(connection, scenario_id)
    except optimization_service.ScenarioNotFoundError:
        raise HTTPException(status_code=404, detail=f"Nie ma scenariusza o id {scenario_id}.")


@router.get("/experiments/latest", summary="Wyniki ostatniej serii eksperymentów (rozdział 5)")
def get_latest_experiment():
    experiment = experiment_service.latest_experiment()
    if experiment is None:
        raise HTTPException(status_code=404, detail="Brak wyników. Uruchom scripts/experiments/run_experiments.py.")
    return experiment
