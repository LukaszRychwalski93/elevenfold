"""Testy API oceny, składu, optymalizacji i scenariuszy."""
import pytest

SAKA_ID = 433177


@pytest.fixture()
def arsenal(api_client):
    return api_client.get("/api/players", params={"search": "saka", "season_id": 2023}).json()["items"][0]


def test_rating_model_is_described(api_client):
    model = api_client.get("/api/rating-model").json()
    assert model["minimum_minutes"] == 900 and "ST" in model["criteria"]
    assert {"player_role": "LB", "slot_role": "RB", "value": 0.9} in model["position_suitability"]["pairs"]


def test_player_ratings_with_explanation(api_client):
    ratings = api_client.get(f"/api/players/{SAKA_ID}/ratings").json()
    assert ratings and all(0 <= item["rating"] <= 100 for item in ratings)
    explanation = ratings[0]["explanation"]
    assert sum(item["contribution"] for item in explanation) == pytest.approx(ratings[0]["rating"], abs=0.05)
    assert api_client.get("/api/players/1/ratings").status_code == 404


def test_rating_ranking_and_comparison(api_client, arsenal):
    ranking = api_client.get("/api/ratings", params={"season_id": 2023, "comparison_role_code": "ST", "limit": 5}).json()
    assert len(ranking) == 5 and ranking[0]["rating"] >= ranking[-1]["rating"]
    assert all(item["comparison_role_code"] == "ST" for item in ranking)
    ids = f"{arsenal['player_season_id']},{ranking[0]['player_season_id']}"
    compared = api_client.get("/api/comparison", params={"player_season_ids": ids}).json()
    assert [item["player_season_id"] for item in compared] == [int(value) for value in ids.split(",")]
    assert api_client.get("/api/comparison", params={"player_season_ids": "1,2,3,4,5"}).status_code == 422
    assert api_client.get("/api/comparison", params={"player_season_ids": "abc"}).status_code == 422


def test_formations_and_club_squad(api_client, arsenal):
    formations = api_client.get("/api/formations").json()
    names = {formation["formation_name"] for formation in formations}
    assert {"4-3-3", "4-4-2", "4-2-3-1", "3-5-2", "3-4-3", "5-3-2"} <= names and len(names) == 14
    assert all(len(formation["slots"]) == 11 for formation in formations)
    squad = api_client.get(f"/api/clubs/{arsenal['club_id']}/squad", params={"season_id": 2023}).json()
    assert squad["club_name"] == "Arsenal FC" and len(squad["lineup"]) == 11
    players = [row["player"] for row in squad["lineup"] if row["player"]]
    assert all(not player["is_signing"] and player["cost_eur"] == 0 for player in players)
    assert len({player["player_id"] for player in players}) == len(players)


def test_optimization_run_is_saved_as_scenario(api_client, arsenal):
    request = {"club_id": arsenal["club_id"], "season_id": 2023, "formation_name": "4-3-3",
               "budget_eur": 30_000_000, "max_signings": 2, "methods": ["greedy", "rating_ranking"], "seed": 1}
    result = api_client.post("/api/optimization/run", json=request).json()
    methods = [item["method"] for item in result["results"]]
    assert methods[0] == "integer_programming" and set(methods) == {"integer_programming", "greedy", "rating_ranking"}
    exact = result["results"][0]
    assert exact["is_feasible"] and exact["gap_percent"] == 0 and exact["objective"] >= result["current_objective"]
    for item in result["results"]:
        assert item["total_cost_eur"] <= 30_000_000 and item["signings"] <= 2
        assert item["objective"] <= result["optimum"] + 1e-6

    scenario = api_client.get(f"/api/scenarios/{result['scenario_id']}").json()
    assert len(scenario["results"]) == 3 and scenario["transfer_targets"] == exact["signings"]
    assert scenario["results"][0]["lineup"] == exact["lineup"]
    assert result["scenario_id"] in [item["scenario_id"] for item in api_client.get("/api/scenarios").json()]

    assert api_client.delete(f"/api/scenarios/{result['scenario_id']}").status_code == 204
    assert api_client.get(f"/api/scenarios/{result['scenario_id']}").status_code == 404


def test_optimization_rejects_bad_requests(api_client, arsenal):
    base = {"club_id": arsenal["club_id"], "season_id": 2023, "budget_eur": 1, "max_signings": 1}
    assert api_client.post("/api/optimization/run", json={**base, "methods": ["magic"]}).status_code == 422
    assert api_client.post("/api/optimization/run", json={**base, "methods": []}).status_code == 422
    assert api_client.post("/api/optimization/run", json={**base, "methods": ["greedy"], "budget_eur": -5}).status_code == 422
    assert api_client.post("/api/optimization/run", json={**base, "methods": ["greedy"], "formation_name": "9-9-9"}).status_code == 422
    assert api_client.get("/api/scenarios/999999").status_code == 404


def test_methods_list(api_client):
    methods = api_client.get("/api/optimization/methods").json()
    assert len(methods) == 8 and {item["method"] for item in methods if item["is_stochastic"]} == {
        "genetic_algorithm", "simulated_annealing", "random_selection"}


def test_slot_upgrades(api_client, arsenal):
    upgrades = api_client.get(f"/api/clubs/{arsenal['club_id']}/upgrades",
                              params={"season_id": 2023, "slot_number": 2, "budget_eur": 30_000_000, "limit": 4}).json()
    assert upgrades["slot_role"] == "RB" and 1 <= len(upgrades["candidates"]) <= 4
    scores = [candidate["score"] for candidate in upgrades["candidates"]]
    assert scores == sorted(scores, reverse=True)
    assert all(candidate["is_signing"] and candidate["cost_eur"] <= 30_000_000 and candidate["suitability"] > 0
               and candidate["club_name"] != "Arsenal FC" for candidate in upgrades["candidates"])
    assert api_client.get(f"/api/clubs/{arsenal['club_id']}/upgrades",
                          params={"season_id": 2023, "slot_number": 12}).status_code == 404


def test_formation_comparison_and_extended_run(api_client):
    body = {"club_id": 11, "season_id": 2023, "budget_eur": 30_000_000, "max_signings": 2,
            "max_sales": 1, "max_older_players": 3, "price_scenario": "pessimistic"}
    formations = api_client.post("/api/optimization/formations", json=body).json()
    assert {row["formation_name"] for row in formations} == {"4-3-3", "4-2-3-1", "4-4-2", "3-5-2"}
    assert formations == sorted(formations, key=lambda row: -row["optimum"])
    run = api_client.post("/api/optimization/run", json={**body, "formation_name": "4-3-3",
                                                         "methods": ["integer_programming", "greedy"]}).json()
    assert run["options"]["max_sales"] == 1
    for result in run["results"]:
        assert result["is_feasible"]
        assert result["total_cost_eur"] <= 30_000_000 + result["sale_revenue_eur"]
        assert len(result["sales"]) <= 1
        older = [row for row in result["lineup"] if row["player"] and (row["player"]["age"] or 0) >= 30]
        assert len(older) <= 3
        for row in result["lineup"]:
            if row["player"] and row["player"]["is_signing"]:
                assert row["player"]["price_range_eur"]["high"] == row["player"]["cost_eur"]   # ceny pesymistyczne
    assert api_client.post("/api/optimization/run", json={**body, "formation_name": "4-3-3", "methods": ["greedy"],
                                                          "max_sales": 9}).status_code == 422


def test_club_news_comes_from_squad_data(api_client, arsenal):
    """News: każda wiadomość wynika z danych składu (te same liczby co Gabinet i tablica taktyczna)."""
    club_id = arsenal["club_id"]
    params = {"season_id": 2023, "formation_name": "4-3-3"}
    news = api_client.get(f"/api/clubs/{club_id}/news", params=params).json()
    squad = api_client.get(f"/api/clubs/{club_id}/squad", params=params).json()
    items = news["items"]
    assert items, "klub z pełną kadrą powinien mieć choć jedną wiadomość"
    order = {"alert": 0, "warning": 1, "good": 2, "info": 3}
    assert [order[item["tone"]] for item in items] == sorted(order[item["tone"]] for item in items)

    # najsłabszy punkt = zawodnik XI z najmniejszą liczbą punktów
    weakest = min((slot for slot in squad["lineup"] if slot["player"]), key=lambda slot: slot["player"]["score"])
    weakest_item = next(item for item in items if item["kind"] == "weakest_slot")
    assert weakest_item["players"][0]["player_id"] == weakest["player"]["player_id"]

    # „bez zmiennika” tylko dla zawodników z XI, a „poza pozycją” tylko przy przydatności < 100%
    lineup_ids = {slot["player"]["player_id"] for slot in squad["lineup"] if slot["player"]}
    for item in items:
        if item["kind"] == "no_backup":
            assert {player["player_id"] for player in item["players"]} <= lineup_ids
        if item["kind"] == "out_of_position":
            misplaced = {slot["player"]["player_id"] for slot in squad["lineup"]
                         if slot["player"] and slot["player"]["suitability"] < 1}
            assert {player["player_id"] for player in item["players"]} == misplaced
        assert item["title"] and item["text"]

    assert api_client.get(f"/api/clubs/{club_id}/news", params={"season_id": 2023, "formation_name": "9-9-9"}).status_code == 404


def test_club_overview_analysis(api_client, arsenal):
    """Gabinet: siła linii, głębia kadry i komentarz liczone w backendzie z najlepszej XI."""
    params = {"season_id": 2023, "formation_name": "4-3-3"}
    overview = api_client.get(f"/api/clubs/{arsenal['club_id']}/overview", params=params).json()
    lineup = overview["lineup"]
    assert [line["line"] for line in overview["lines"]] == ["GK", "DEF", "MID", "ATT"]
    assert sum(line["slots"] for line in overview["lines"]) == 11
    for line in overview["lines"]:
        scores = [player["score"] for player in line["players"]]
        assert scores == sorted(scores)                                    # od najsłabszego
        assert line["average_score"] == pytest.approx(sum(scores) / line["slots"], abs=0.01)   # puste miejsce = 0 pkt
    for role in overview["depth"]:
        slots = [slot for slot in lineup if slot["slot_role"] == role["role_code"]]
        assert role["needed"] == len(slots)
        expected = "missing" if role["rated_players"] == 0 else "no_backup" if role["rated_players"] <= len(slots) else "ok"
        assert role["status"] == expected
    assert overview["commentary"] and all(sentence["text"] for sentence in overview["commentary"])
    assert overview["summary"]["rated_players"] == len([p for p in overview["players"] if p["rating"] is not None])
    weakest = overview["weakest"]
    assert weakest["slot"]["player"]["score"] == min(slot["player"]["score"] for slot in lineup if slot["player"])
    if weakest["upgrade"]:
        assert weakest["upgrade"]["cost_eur"] <= weakest["budget_eur"] and weakest["gain"] > 0


@pytest.mark.parametrize("formation_name", ["3-4-3", "4-1-4-1", "4-4-1-1", "4-1-2-1-2", "4-2-2-2",
                                            "4-3-2-1", "3-4-1-2", "3-4-2-1", "5-3-2", "5-4-1"])
def test_new_formations_build_a_lineup(api_client, formation_name):
    """Dodatkowe formacje (27.12.2026): dla każdej da się ułożyć XI klubu – 11 pozycji, jeden bramkarz."""
    overview = api_client.get(f"/api/clubs/11/overview?season_id=2023&formation_name={formation_name}").json()
    assert len(overview["lineup"]) == 11
    assert sum(slot["slot_role"] == "GK" for slot in overview["lineup"]) == 1
    assert overview["empty_slots"] == 0
