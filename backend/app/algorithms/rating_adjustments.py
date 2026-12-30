"""Korekty oceny (rozdział 3.4.2): siła ligi i forma z dwóch sezonów. Parametry: core/rating_adjustments.py.

Kolejność dla zawodnika w sezonie t:
1. ocena z jednego sezonu (percentyle, player_rating.rate_players) – `rating_single_season`,
2. + przesunięcie ligi, obcięte do 0–100 – `rating_league_adjusted`,
3. forma: (ocena_t + w · ocena_{t−1}) / (1 + w), gdy zawodnik grał w poprzednim sezonie w tej samej
   roli (ocena_{t−1} też po korekcie ligi; przy dwóch klubach – średnia ważona minutami) – `rating`.
Korekty da się wyłączyć (analiza wrażliwości: model bez korekt = ocena z jednego sezonu).
"""
import numpy as np
import pandas as pd

from app.core.rating_adjustments import LEAGUE_RATING_OFFSET, PREVIOUS_SEASON_WEIGHT


def adjust_ratings(rated: pd.DataFrame, season_id: int, league: bool = True, form: bool = True) -> pd.DataFrame:
    """`rated` – wynik rate_players dla sezonów t i t−1; zwraca wiersze sezonu t z oceną po korektach."""
    data = rated.copy()
    data["rating_single_season"] = data["rating"]
    data["league_offset"] = data["competition_id"].map(LEAGUE_RATING_OFFSET).fillna(0.0) if league else 0.0
    data["rating_league_adjusted"] = (data["rating"] + data["league_offset"]).clip(0, 100)

    current = data[data["season_id"] == season_id].copy()
    previous = data[(data["season_id"] == season_id - 1) & data["rating_league_adjusted"].notna()]
    if form and not previous.empty:
        weighted = previous.assign(points=previous["rating_league_adjusted"] * previous["minutes"])
        previous_rating = (weighted.groupby(["player_id", "comparison_role_code"])
                           .agg(points=("points", "sum"), minutes=("minutes", "sum")))
        previous_rating = (previous_rating["points"] / previous_rating["minutes"]).rename("rating_previous_season")
        current = current.join(previous_rating, on=["player_id", "comparison_role_code"])
    else:
        current["rating_previous_season"] = np.nan

    has_previous = current["rating_previous_season"].notna() & current["rating_league_adjusted"].notna()
    current["rating"] = current["rating_league_adjusted"]
    current.loc[has_previous, "rating"] = ((current.loc[has_previous, "rating_league_adjusted"]
                                            + PREVIOUS_SEASON_WEIGHT * current.loc[has_previous, "rating_previous_season"])
                                           / (1 + PREVIOUS_SEASON_WEIGHT))
    current["rating"] = current["rating"].round(2)
    return current
