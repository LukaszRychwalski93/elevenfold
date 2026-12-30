"""Testy systemowe – cała aplikacja „jak użytkownik”, przez API (baza → algorytmy → odpowiedź).

1. Ścieżka użytkownika: Gabinet → wyszukiwarka → profil z oceną → porównanie → skład klubu
   → optymalizacja → scenariusz → usunięcie.
2. Przegląd: każda liga × każda formacja (różne sezony) – optymalizacja wszystkimi metodami;
   każdy wynik sprawdzamy NIEZALEŻNIE od kodu algorytmów (budżet, transfery, duplikaty, pozycje).
"""
import pytest

from app.core.position_suitability import position_suitability

ALL_METHODS = ["integer_programming", "linear_relaxation", "greedy", "genetic_algorithm", "simulated_annealing",
               "random_selection", "rating_ranking", "value_ratio"]
FORMATIONS = ["4-3-3", "4-4-2", "4-2-3-1", "3-5-2"]


def check_result(result: dict, budget_eur: int, max_signings: int, formation_slots: dict) -> None:
    """Niezależne sprawdzenie składu zwróconego przez API."""
    lineup = result["lineup"]
    players = [slot["player"] for slot in lineup if slot["player"]]
    assert len(lineup) == 11 and len(players) == 11, f"{result['method']}: nie wszystkie pozycje obsadzone"
    assert len({player["player_id"] for player in players}) == 11, f"{result['method']}: zawodnik dwa razy"
    signings = [player for player in players if player["is_signing"]]
    assert sum(player["cost_eur"] for player in signings) == result["total_cost_eur"] <= budget_eur
    assert len(signings) == result["signings"] <= max_signings
    assert all(player["cost_eur"] == 0 for player in players if not player["is_signing"])
    for slot in lineup:
        player = slot["player"]
        assert slot["slot_role"] == formation_slots[slot["slot_number"]]
        assert player["suitability"] == position_suitability(player["role_code"], slot["slot_role"]) > 0
        assert player["score"] == pytest.approx(player["rating"] * player["suitability"], abs=0.01)
    assert sum(slot["player"]["score"] for slot in lineup) == pytest.approx(result["objective"], abs=0.05)


def test_user_journey(api_client):
    summary = api_client.get("/api/summary").json()
    assert summary["players"] > 3000

    found = api_client.get("/api/players", params={"search": "rice", "season_id": 2023, "minimum_minutes": 900}).json()
    rice = next(item for item in found["items"] if item["full_name"] == "Declan Rice")
    assert api_client.get(f"/api/players/{rice['player_id']}").status_code == 200
    ratings = api_client.get(f"/api/players/{rice['player_id']}/ratings").json()
    assert any(rating["player_season_id"] == rice["player_season_id"] for rating in ratings)

    compared = api_client.get("/api/comparison", params={"player_season_ids": rice["player_season_id"]}).json()
    assert compared[0]["full_name"] == "Declan Rice"

    squad = api_client.get(f"/api/clubs/{rice['club_id']}/squad", params={"season_id": 2023}).json()
    assert rice["player_id"] in {player["player_id"] for player in squad["players"]}

    run = api_client.post("/api/optimization/run", json={
        "club_id": rice["club_id"], "season_id": 2023, "formation_name": "4-3-3", "budget_eur": 50_000_000,
        "max_signings": 3, "methods": ALL_METHODS, "seed": 0}).json()
    assert run["optimum"] >= squad["objective"] - 1e-6, "optimum nie może być gorsze od obecnej XI"
    scenario = api_client.get(f"/api/scenarios/{run['scenario_id']}").json()
    assert len(scenario["results"]) == len(ALL_METHODS)
    assert api_client.delete(f"/api/scenarios/{run['scenario_id']}").status_code == 204


@pytest.mark.parametrize("formation_name", FORMATIONS)
def test_every_league_every_formation(api_client, formation_name):
    formations = {item["formation_name"]: item for item in api_client.get("/api/formations").json()}
    formation_slots = {slot["slot_number"]: slot["comparison_role_code"] for slot in formations[formation_name]["slots"]}
    competitions = [item["competition_id"] for item in api_client.get("/api/competitions").json()]
    seasons = [2018, 2019, 2020, 2021, 2023]          # różne sezony; 2022 i 2024 mają braki opisane w ograniczeniach
    budget_eur, max_signings = 40_000_000, 3

    for index, competition_id in enumerate(competitions):
        season_id = seasons[(index + FORMATIONS.index(formation_name)) % len(seasons)]
        clubs = [club for club in api_client.get("/api/clubs", params={"season_id": season_id}).json()
                 if club["competition_id"] == competition_id]
        club = clubs[(index * 3 + FORMATIONS.index(formation_name)) % len(clubs)]

        squad = api_client.get(f"/api/clubs/{club['club_id']}/squad",
                               params={"season_id": season_id, "formation_name": formation_name})
        assert squad.status_code == 200, f"{club['club_name']} {season_id}"

        response = api_client.post("/api/optimization/run", json={
            "club_id": club["club_id"], "season_id": season_id, "formation_name": formation_name,
            "budget_eur": budget_eur, "max_signings": max_signings, "methods": ALL_METHODS, "seed": 3})
        assert response.status_code == 200, response.text
        run = response.json()
        by_method = {result["method"]: result for result in run["results"]}
        optimum = by_method["integer_programming"]["objective"]

        assert by_method["linear_relaxation"]["objective"] >= optimum - 1e-6, "relaksacja to górne ograniczenie"
        for method, result in by_method.items():
            if method == "linear_relaxation":
                continue
            assert result["is_feasible"], f"{method} – {run['scenario_name']}"
            assert result["objective"] <= optimum + 1e-6, f"{method} lepszy od optimum?"
            assert result["gap_percent"] >= 0
            check_result(result, budget_eur, max_signings, formation_slots)
        api_client.delete(f"/api/scenarios/{run['scenario_id']}")


def test_same_seed_same_result(api_client):
    """Powtarzalność w aplikacji: ten sam seed → te same składy metod losowych."""
    club = api_client.get("/api/clubs", params={"season_id": 2021}).json()[5]
    request = {"club_id": club["club_id"], "season_id": 2021, "budget_eur": 30_000_000, "max_signings": 2,
               "methods": ["genetic_algorithm", "simulated_annealing", "random_selection"], "seed": 11}
    first, second = (api_client.post("/api/optimization/run", json=request).json() for _ in range(2))
    for one, two in zip(first["results"], second["results"]):
        assert one["objective"] == two["objective"] and one["lineup"] == two["lineup"]
    for run in (first, second):
        api_client.delete(f"/api/scenarios/{run['scenario_id']}")
