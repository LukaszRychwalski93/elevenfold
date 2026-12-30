"""Schematy API dla optymalizacji (dane wejściowe – walidowane przed uruchomieniem algorytmów)."""
from typing import Literal

from pydantic import BaseModel, Field


class OptimizationRequest(BaseModel):
    club_id: int
    season_id: int
    formation_name: str = Field("4-3-3", max_length=10)
    budget_eur: int = Field(ge=0, le=2_000_000_000, description="Budżet transferowy [EUR]")
    max_signings: int = Field(ge=0, le=11, description="Maksymalna liczba transferów")
    methods: list[str] = Field(min_length=1, description="Metody do uruchomienia (optimum liczone zawsze)")
    seed: int = Field(0, ge=0, description="Ziarno metod losowych")
    scenario_name: str | None = Field(None, max_length=120)
    # realizm (9.12.2026) – domyślnie model bazowy
    price_scenario: Literal["valuation", "pessimistic"] = Field("valuation", description="Ceny: wycena albo pesymistyczne")
    max_sales: int = Field(0, ge=0, le=5, description="Ilu własnych zawodników spoza składu można sprzedać")
    max_older_players: int | None = Field(None, ge=0, le=11, description="Limit zawodników w wieku ≥ older_age")
    older_age: int = Field(30, ge=25, le=40)


class FormationComparisonRequest(BaseModel):
    club_id: int
    season_id: int
    budget_eur: int = Field(ge=0, le=2_000_000_000)
    max_signings: int = Field(ge=0, le=11)
    price_scenario: Literal["valuation", "pessimistic"] = "valuation"
    max_sales: int = Field(0, ge=0, le=5)
    max_older_players: int | None = Field(None, ge=0, le=11)
    older_age: int = Field(30, ge=25, le=40)
