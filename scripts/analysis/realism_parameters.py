"""Parametry realizmu liczone z surowych danych Transfermarkt (decyzja 9.12.2026).

Użycie (z folderu głównego projektu):
    backend/.venv/bin/python scripts/analysis/realism_parameters.py
Wynik: tabela na ekranie + data/analysis/realism_parameters.json. Liczby przepisujemy do
backend/app/core/market_prices.py i backend/app/core/league_strength.py (tam też jest opis).

1. Cena transferu a wycena – płatne transfery 2018/19–2025 (transfers.csv): iloraz
   kwota / wycena w przedziałach wyceny; mediana = typowa cena, 3. kwartyl = cena pesymistyczna.
2. Siła lig – mecze Ligi Mistrzów i eliminacji (games.csv) między klubami z różnych lig, sezony
   2018–2024. Model: różnica bramek = przewaga gospodarza + siła ligi gospodarza − siła ligi gościa
   (metoda najmniejszych kwadratów; ligę klubu bierzemy z jego meczów ligowych w tym sezonie).
   Siła 5 lig podana względem ich średniej (0 = przeciętna z 5 lig) w bramkach na mecz.
   To SPRAWDZENIE – do modelu bierzemy punkt 3 (ta sama skala co ocena).
3. Siła lig w punktach oceny – zawodnicy, którzy zmienili ligę (ta sama rola, min. 900 minut w obu
   sezonach). Model: ocena_{t+1} = a + b·ocena_t + p_{liga t} − p_{liga t+1}; p – „przesunięcie”
   ligi (średnia 5 lig = 0). Zawodnicy bez zmiany ligi kontrolują powrót do średniej (b < 1).
   Interpretacja: przejście do ligi silniejszej o 1 pkt obniża ocenę średnio o 1 pkt.
4. Waga poprzedniego sezonu – zawodnicy z 3 kolejnymi sezonami w tej samej roli: regresja
   ocena_{t+1} = a + b1·ocena_t + b2·ocena_{t−1}; waga poprzedniego sezonu = b2 / b1.
"""
import json
from pathlib import Path

import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))

from app.core.config import RAW_TRANSFERMARKT_DIRECTORY as RAW  # noqa: E402 – ścieżka w jednym miejscu
OUTPUT = Path(__file__).resolve().parents[2] / "data" / "analysis"
FIVE_LEAGUES = ["GB1", "ES1", "IT1", "L1", "FR1"]
VALUATION_BRACKETS = [(0, 5_000_000), (5_000_000, 20_000_000), (20_000_000, 50_000_000), (50_000_000, None)]


def fee_ratios() -> list[dict]:
    transfers = pd.read_csv(RAW / "transfers.csv")
    transfers["date"] = pd.to_datetime(transfers["transfer_date"], errors="coerce")
    paid = transfers[(transfers["date"] >= "2018-07-01") & (transfers["date"] <= "2025-09-01")
                     & (transfers["transfer_fee"] > 0) & (transfers["market_value_in_eur"] > 0)].copy()
    paid["ratio"] = paid["transfer_fee"] / paid["market_value_in_eur"]
    rows = []
    for lower, upper in VALUATION_BRACKETS:
        bracket = paid[(paid["market_value_in_eur"] >= lower) & ((upper is None) | (paid["market_value_in_eur"] < (upper or 0)))] \
            if upper else paid[paid["market_value_in_eur"] >= lower]
        rows.append({"valuation_from_eur": lower, "valuation_to_eur": upper, "transfers": len(bracket),
                     "q25": round(bracket["ratio"].quantile(0.25), 3), "median": round(bracket["ratio"].median(), 3),
                     "q75": round(bracket["ratio"].quantile(0.75), 3)})
    return rows


def league_strength() -> dict:
    games = pd.read_csv(RAW / "games.csv", usecols=["competition_id", "competition_type", "season", "home_club_id",
                                                    "away_club_id", "home_club_goals", "away_club_goals"])
    games = games[(games["season"] >= 2018) & (games["season"] <= 2024)]
    league_games = games[games["competition_type"] == "domestic_league"]
    club_league = pd.concat([
        league_games[["season", "home_club_id", "competition_id"]].rename(columns={"home_club_id": "club_id"}),
        league_games[["season", "away_club_id", "competition_id"]].rename(columns={"away_club_id": "club_id"}),
    ]).drop_duplicates(["season", "club_id"]).set_index(["season", "club_id"])["competition_id"]

    european = games[games["competition_id"].isin(["CL", "CLQ"])].dropna(subset=["home_club_goals", "away_club_goals"]).copy()
    european["home_league"] = [club_league.get((s, c)) for s, c in zip(european["season"], european["home_club_id"])]
    european["away_league"] = [club_league.get((s, c)) for s, c in zip(european["season"], european["away_club_id"])]
    european = european.dropna(subset=["home_league", "away_league"])
    european = european[european["home_league"] != european["away_league"]]

    leagues = sorted(set(european["home_league"]) | set(european["away_league"]))
    index = {league: number for number, league in enumerate(leagues)}
    design = np.zeros((len(european), len(leagues) + 1))
    design[:, 0] = 1.0                                             # przewaga gospodarza
    for row, (home, away) in enumerate(zip(european["home_league"], european["away_league"])):
        design[row, 1 + index[home]] += 1
        design[row, 1 + index[away]] -= 1
    # siły są określone z dokładnością do stałej – dodajemy warunek: średnia 5 lig = 0
    constraint = np.zeros(len(leagues) + 1)
    for league in FIVE_LEAGUES:
        constraint[1 + index[league]] = 1 / len(FIVE_LEAGUES)
    design = np.vstack([design, constraint * 1000])
    target = np.append((european["home_club_goals"] - european["away_club_goals"]).to_numpy(float), 0.0)
    coefficients, *_ = np.linalg.lstsq(design, target, rcond=None)
    residuals = target[:-1] - design[:-1] @ coefficients
    sigma2 = residuals @ residuals / (len(residuals) - len(coefficients))
    covariance = sigma2 * np.linalg.pinv(design[:-1].T @ design[:-1])
    five = european[european["home_league"].isin(FIVE_LEAGUES) | european["away_league"].isin(FIVE_LEAGUES)]
    return {
        "matches": int(len(european)), "matches_with_top5_club": int(len(five)),
        "home_advantage_goals": round(float(coefficients[0]), 3),
        "strength_goals_per_match": {league: round(float(coefficients[1 + index[league]]), 3) for league in FIVE_LEAGUES},
        "standard_error": {league: round(float(np.sqrt(abs(covariance[1 + index[league], 1 + index[league]]))), 3)
                           for league in FIVE_LEAGUES},
    }


def _season_ratings() -> pd.DataFrame:
    """Ocena z jednego sezonu (bez korekt); jeden wiersz na zawodnika i sezon – klub z największą liczbą minut."""
    from app.algorithms.player_rating import rate_players
    from app.core.rating_criteria import RATING_MINIMUM_MINUTES
    from app.database.connection import open_database_connection
    from app.repositories.rating_repository import load_rating_inputs
    connection = open_database_connection(must_exist=True)
    try:
        rated = rate_players(load_rating_inputs(connection, None, RATING_MINIMUM_MINUTES))
    finally:
        connection.close()
    rated = rated[rated["rating"].notna()]
    return rated.sort_values("minutes", ascending=False).drop_duplicates(["player_id", "season_id"])


def _with_season(rated: pd.DataFrame, shift: int, suffix: str) -> pd.DataFrame:
    other = rated[["player_id", "season_id", "competition_id", "rating", "comparison_role_code"]].copy()
    other["season_id"] -= shift
    return other.rename(columns={column: column + suffix for column in other.columns if column not in ("player_id", "season_id")})


def league_offsets_from_movers(rated: pd.DataFrame) -> dict:
    pairs = rated.merge(_with_season(rated, 1, "_next"), on=["player_id", "season_id"])
    pairs = pairs[pairs["comparison_role_code"] == pairs["comparison_role_code_next"]]
    leagues = sorted(pairs["competition_id"].unique())
    index = {league: number for number, league in enumerate(leagues)}
    design = np.zeros((len(pairs), 2 + len(leagues)))
    design[:, 0], design[:, 1] = 1.0, pairs["rating"]
    for row, (before, after) in enumerate(zip(pairs["competition_id"], pairs["competition_id_next"])):
        design[row, 2 + index[before]] += 1
        design[row, 2 + index[after]] -= 1
    target = pairs["rating_next"].to_numpy(float)
    constraint = np.zeros(2 + len(leagues))
    constraint[2:] = 1000 / len(leagues)                           # średnia przesunięć = 0
    coefficients, *_ = np.linalg.lstsq(np.vstack([design, constraint]), np.append(target, 0.0), rcond=None)
    residuals = target - design @ coefficients
    covariance = residuals @ residuals / (len(target) - design.shape[1]) * np.linalg.pinv(design.T @ design)
    return {"season_pairs": int(len(pairs)), "league_changes": int((pairs["competition_id"] != pairs["competition_id_next"]).sum()),
            "persistence_b": round(float(coefficients[1]), 3),
            "offset_points": {league: round(float(coefficients[2 + index[league]]), 2) for league in leagues},
            "standard_error": {league: round(float(np.sqrt(abs(covariance[2 + index[league], 2 + index[league]]))), 2)
                               for league in leagues}}


def previous_season_weight(rated: pd.DataFrame) -> dict:
    data = (rated.merge(_with_season(rated, 1, "_next"), on=["player_id", "season_id"])
            .merge(_with_season(rated, -1, "_prev"), on=["player_id", "season_id"]))
    data = data[(data["comparison_role_code"] == data["comparison_role_code_next"])
                & (data["comparison_role_code"] == data["comparison_role_code_prev"])]
    design = np.column_stack([np.ones(len(data)), data["rating"], data["rating_prev"]])
    coefficients, *_ = np.linalg.lstsq(design, data["rating_next"].to_numpy(float), rcond=None)
    return {"players_with_three_seasons": int(len(data)), "b_current": round(float(coefficients[1]), 3),
            "b_previous": round(float(coefficients[2]), 3),
            "previous_season_weight": round(float(coefficients[2] / coefficients[1]), 3)}


if __name__ == "__main__":
    OUTPUT.mkdir(parents=True, exist_ok=True)
    season_ratings = _season_ratings()
    result = {"fee_to_valuation": fee_ratios(), "league_strength_champions_league": league_strength(),
              "league_offsets_from_movers": league_offsets_from_movers(season_ratings),
              "previous_season_weight": previous_season_weight(season_ratings)}
    (OUTPUT / "realism_parameters.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
