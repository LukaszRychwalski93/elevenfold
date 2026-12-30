"""Budowa zadania optymalizacyjnego z bazy: klub + sezon + formacja + budżet -> SquadProblem.

Reguły (model, decyzje B i C z 9.12.2026):
- zawodnicy własni = zawodnicy klubu w tym sezonie z oceną (min. 900 minut), koszt 0,
- rynek = wszyscy pozostali z oceną i wyceną w tym sezonie; koszt = wycena z sezonu,
- zawodnik z dwoma klubami w sezonie – liczy się wiersz z największą liczbą minut
  (chyba że grał w wybranym klubie – wtedy jest zawodnikiem własnym),
- `market_sample_size` – losowa próbka rynku (rozmiary zadań w eksperymentach, H2).
"""
import random
import sqlite3

import pandas as pd

from app.algorithms.optimization.squad_problem import Candidate, Slot, SquadProblem
from app.core.market_prices import purchase_cost, sale_value
from app.repositories import formation_repository


def load_rated_players(connection: sqlite3.Connection, season_id: int, criteria: dict | None = None,
                       adjustments: bool = True) -> pd.DataFrame:
    """Wszyscy ocenieni zawodnicy sezonu (wiersze zawodnik–klub–sezon), ocena po korektach (liga, forma).

    `criteria` – inne wagi; `adjustments=False` – ocena z jednego sezonu bez korekt (analiza wrażliwości).
    """
    from app.services.rating_service import rate_season
    rated = rate_season(connection, season_id, criteria, league=adjustments, form=adjustments)
    return rated[rated["rating"].notna()]


def build_squad_problem(connection: sqlite3.Connection, club_id: int, season_id: int, formation_name: str,
                        budget_eur: int, max_signings: int, market_sample_size: int | None = None,
                        sample_seed: int = 0, rated_players: pd.DataFrame | None = None,
                        price_scenario: str = "valuation", max_sales: int = 0,
                        max_older_players: int | None = None, older_age: int = 30) -> SquadProblem:
    """Zadanie dla klubu. Rozszerzenia (domyślnie wyłączone): scenariusz cen (core/market_prices.py),
    sprzedaż do `max_sales` własnych zawodników, limit zawodników w wieku ≥ `older_age`."""
    slot_rows = formation_repository.get_formation_slots(connection, formation_name)
    if not slot_rows:
        raise ValueError(f"Nie ma formacji {formation_name}")
    slots = [Slot(row["slot_number"], row["comparison_role_code"], row["slot_label"]) for row in slot_rows]

    rated = rated_players if rated_players is not None else load_rated_players(connection, season_id)
    own_rows = rated[rated["club_id"] == club_id]
    if own_rows.empty:
        raise ValueError(f"Klub {club_id} nie ma w sezonie {season_id} zawodników z oceną")
    own_player_ids = set(own_rows["player_id"])

    market_rows = rated[~rated["player_id"].isin(own_player_ids) & rated["market_value_eur"].notna()]
    market_rows = market_rows.sort_values(["player_id", "minutes"], ascending=[True, False]).drop_duplicates("player_id")
    if market_sample_size is not None and market_sample_size < len(market_rows):
        sampled_ids = random.Random(sample_seed).sample(sorted(market_rows["player_id"]), market_sample_size)
        market_rows = market_rows[market_rows["player_id"].isin(sampled_ids)]

    def to_candidate(row, is_own: bool) -> Candidate:
        valuation = 0 if pd.isna(row.market_value_eur) else int(row.market_value_eur)
        return Candidate(
            player_id=int(row.player_id), full_name=row.full_name, role_code=row.comparison_role_code,
            rating=float(row.rating), cost_eur=0 if is_own else purchase_cost(valuation, price_scenario),
            is_own_player=is_own, club_name=row.club_name, age=None if pd.isna(row.age) else int(row.age),
            valuation_eur=valuation, sale_value_eur=sale_value(valuation) if is_own else 0)

    own_rows = own_rows.sort_values("minutes", ascending=False).drop_duplicates("player_id")
    # własni na początku listy – przyspiesza szukanie najtańszego obsadzenia pozycji
    candidates = ([to_candidate(row, True) for row in own_rows.itertuples()]
                  + [to_candidate(row, False) for row in market_rows.sort_values("player_id").itertuples()])
    club_name = own_rows["club_name"].iloc[0]
    description = (f"{club_name}, sezon {season_id}/{str(season_id + 1)[-2:]}, {formation_name}, "
                   f"budżet {budget_eur / 1_000_000:g} mln €, max {max_signings} transferów, "
                   f"{len(own_rows)} własnych + {len(market_rows)} z rynku")
    if max_sales:
        description += f", sprzedaż do {max_sales}"
    if max_older_players is not None:
        description += f", max {max_older_players} zawodników {older_age}+"
    if price_scenario != "valuation":
        description += ", ceny pesymistyczne"
    return SquadProblem(slots, candidates, budget_eur, max_signings, description, max_sales=max_sales,
                        max_older_players=max_older_players, older_age=older_age)
