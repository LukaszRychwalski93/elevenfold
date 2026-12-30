"""Testy modelu oceny zawodnika: małe przykłady liczone ręcznie + sprawdzenie na prawdziwych danych."""
import math

import numpy as np
import pandas as pd
import pytest

from app.algorithms import player_rating
from app.algorithms.player_rating import criterion_value, explain_rating, percentile_in_group, rate_players
from app.core.rating_criteria import RATING_CRITERIA, ROLE_CRITERIA_GROUP, Criterion
from app.repositories.rating_repository import load_rating_inputs


# --- konfiguracja ---------------------------------------------------------------------

def test_weights_of_each_role_sum_to_one():
    for group, criteria in RATING_CRITERIA.items():
        assert math.isclose(sum(criterion.weight for criterion in criteria), 1.0), group
        assert all(criterion.weight > 0 for criterion in criteria)
        assert len({criterion.name for criterion in criteria}) == len(criteria)   # bez powtórzeń


def test_every_comparison_role_has_criteria(connection):
    roles = {row[0] for row in connection.execute("SELECT DISTINCT comparison_role_code FROM roles")}
    assert roles == set(ROLE_CRITERIA_GROUP)
    assert set(ROLE_CRITERIA_GROUP.values()) == set(RATING_CRITERIA)


# --- małe przykłady liczone ręcznie ---------------------------------------------------

def test_per_ninety_and_ratio_values():
    data = pd.DataFrame({"minutes": [900, 1800], "defense.interceptions": [10, 10],
                         "passing.passes_completed": [80, 0], "passing.passes_attempted": [100, 0]})
    per_ninety = criterion_value(data, Criterion("x", "x", 1, per_ninety="defense.interceptions"))
    assert per_ninety.tolist() == [1.0, 0.5]                         # 10 / 900 * 90 = 1, 10 / 1800 * 90 = 0,5
    ratio = criterion_value(data, Criterion("x", "x", 1, ratio=(("passing.passes_completed",), ("passing.passes_attempted",))))
    assert ratio[0] == 0.8 and math.isnan(ratio[1])                   # dzielenie przez 0 -> brak wartości


def test_percentile_ranks_and_reverse_direction():
    values = pd.Series([1.0, 2.0, 3.0, 4.0])
    group = [pd.Series(["A"] * 4)]
    assert percentile_in_group(values, group, True).tolist() == [25.0, 50.0, 75.0, 100.0]
    assert percentile_in_group(values, group, False).tolist() == [100.0, 75.0, 50.0, 25.0]
    # remis: obaj dostają średnią pozycję, NaN zostaje pusty
    tied = percentile_in_group(pd.Series([1.0, 1.0, np.nan]), [pd.Series(["A"] * 3)], True)
    assert tied[0] == tied[1] == 75.0 and math.isnan(tied[2])


def test_percentiles_are_computed_separately_in_each_group():
    values = pd.Series([1.0, 2.0, 100.0, 200.0])
    groups = [pd.Series(["A", "A", "B", "B"])]
    assert percentile_in_group(values, groups, True).tolist() == [50.0, 100.0, 50.0, 100.0]


def test_rating_is_weighted_mean_and_skips_missing_values(monkeypatch):
    """Dwa kryteria z wagami 0,75 i 0,25; trzech zawodników – ocenę liczymy ręcznie."""
    criteria = {"ST": [Criterion("goals", "Gole", 0.75, per_ninety="standard.goals"),
                       Criterion("losses", "Straty", 0.25, per_ninety="possession.dispossessed", higher_is_better=False)]}
    monkeypatch.setattr(player_rating, "RATING_CRITERIA", criteria)
    data = pd.DataFrame({
        "season_id": [2023] * 3, "comparison_role_code": ["ST"] * 3, "minutes": [900] * 3,
        "standard.goals": [3, 6, 9],                     # percentyle: 33,3 / 66,7 / 100
        "possession.dispossessed": [3, 6, np.nan],       # mniej = lepiej: 100 / 50 / brak
    })
    rated = rate_players(data)
    assert rated["rating"].tolist() == [pytest.approx(0.75 * 100 / 3 + 0.25 * 100, abs=0.01),
                                        pytest.approx(0.75 * 200 / 3 + 0.25 * 50, abs=0.01),
                                        100.0]           # trzeci: tylko gole (100), bez brakującego kryterium
    assert rated["rating_coverage"].tolist() == [1.0, 1.0, 0.75]


# --- prawdziwe dane -------------------------------------------------------------------

@pytest.fixture(scope="module")
def rated_2023(built_database):
    from app.database.connection import open_database_connection
    connection = open_database_connection(built_database[0])
    rated = rate_players(load_rating_inputs(connection, 2023, 900))
    connection.close()
    return rated


def test_every_player_with_900_minutes_gets_a_rating(rated_2023, connection):
    expected = connection.execute("""SELECT COUNT(*) FROM view_player_season_overview
                                     WHERE season_id = 2023 AND minutes >= 900 AND role_code IS NOT NULL""").fetchone()[0]
    assert len(rated_2023) == expected
    assert rated_2023["rating"].between(0, 100).all()
    assert rated_2023["rating_coverage"].min() > 0.5


def test_ratings_are_centered_within_each_role(rated_2023):
    """Percentyle w roli -> średnia ocena w każdej roli bliska 50."""
    means = rated_2023.groupby("comparison_role_code")["rating"].mean()
    assert means.between(45, 55).all(), means.to_dict()


def test_explanation_adds_up_to_rating(rated_2023):
    for _, row in rated_2023.sample(25, random_state=1).iterrows():
        explanation = explain_rating(row)
        assert sum(item["contribution"] for item in explanation) == pytest.approx(row["rating"], abs=0.05)


def test_rating_is_deterministic(rated_2023, built_database):
    from app.database.connection import open_database_connection
    connection = open_database_connection(built_database[0])
    again = rate_players(load_rating_inputs(connection, 2023, 900))
    connection.close()
    assert again["rating"].tolist() == rated_2023["rating"].tolist()


# --- korekty oceny: siła ligi i forma z dwóch sezonów; ceny z prawdziwych transferów (9.12.2026) ----------

def test_rating_adjustments_by_hand():
    from app.algorithms.rating_adjustments import adjust_ratings
    from app.core.rating_adjustments import LEAGUE_RATING_OFFSET, PREVIOUS_SEASON_WEIGHT
    rows = pd.DataFrame([
        # ten sam zawodnik: sezon 2022 w Bundeslidze (dwa kluby), 2023 w Premier League
        {"player_id": 1, "season_id": 2022, "competition_id": "L1", "comparison_role_code": "CB", "minutes": 1000, "rating": 60.0},
        {"player_id": 1, "season_id": 2022, "competition_id": "L1", "comparison_role_code": "CB", "minutes": 3000, "rating": 80.0},
        {"player_id": 1, "season_id": 2023, "competition_id": "GB1", "comparison_role_code": "CB", "minutes": 2000, "rating": 70.0},
        # zawodnik bez poprzedniego sezonu i zawodnik, który zmienił rolę
        {"player_id": 2, "season_id": 2023, "competition_id": "IT1", "comparison_role_code": "ST", "minutes": 1500, "rating": 50.0},
        {"player_id": 3, "season_id": 2022, "competition_id": "ES1", "comparison_role_code": "CM", "minutes": 2000, "rating": 90.0},
        {"player_id": 3, "season_id": 2023, "competition_id": "ES1", "comparison_role_code": "AM", "minutes": 2000, "rating": 40.0},
    ])
    result = adjust_ratings(rows, 2023).set_index("player_id")
    previous = (60 * 1000 + 80 * 3000) / 4000 + LEAGUE_RATING_OFFSET["L1"]
    current = 70 + LEAGUE_RATING_OFFSET["GB1"]
    assert result.loc[1, "rating_previous_season"] == pytest.approx(previous)
    assert result.loc[1, "rating"] == pytest.approx((current + PREVIOUS_SEASON_WEIGHT * previous) / (1 + PREVIOUS_SEASON_WEIGHT), abs=0.01)
    assert result.loc[2, "rating"] == pytest.approx(50 + LEAGUE_RATING_OFFSET["IT1"])          # bez poprzedniego sezonu
    assert result.loc[3, "rating"] == pytest.approx(40 + LEAGUE_RATING_OFFSET["ES1"])          # inna rola – bez formy
    plain = adjust_ratings(rows, 2023, league=False, form=False).set_index("player_id")
    assert (plain["rating"] == plain["rating_single_season"]).all()


def test_adjusted_explanation_sums_to_rating(built_database):
    from app.database.connection import open_database_connection
    from app.services.rating_service import rate_season
    connection = open_database_connection(built_database[0])
    try:
        rated = rate_season(connection, 2023)
    finally:
        connection.close()
    rated = rated[rated["rating"].notna()]
    for _, row in rated.sample(40, random_state=1).iterrows():
        explanation = explain_rating(row)
        assert sum(item["contribution"] for item in explanation) == pytest.approx(row["rating"], abs=0.1)
        assert explanation[-2]["criterion"] == "league_strength" and explanation[-1]["criterion"] == "previous_season"


def test_market_prices():
    from app.core.market_prices import price_range, purchase_cost, sale_value
    assert price_range(30_000_000) == (22_500_000, 30_000_000, 36_000_000)    # przedział 20–50 mln: 0,75 / 1,0 / 1,2
    assert purchase_cost(30_000_000) == 30_000_000 and purchase_cost(30_000_000, "pessimistic") == 36_000_000
    assert sale_value(2_000_000) == 1_714_000 and sale_value(None) == 0
    with pytest.raises(ValueError):
        purchase_cost(1, "unknown")
