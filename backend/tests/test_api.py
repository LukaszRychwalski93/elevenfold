"""Testy API: czy endpointy zwracają poprawne dane, filtrują, sortują i obsługują błędy."""
MBAPPE_ID = 342229


def test_health(api_client):
    assert api_client.get("/api/health").json() == {"status": "ok"}


def test_dictionaries(api_client):
    competitions = api_client.get("/api/competitions").json()
    assert {competition["competition_id"] for competition in competitions} == {"GB1", "ES1", "IT1", "L1", "FR1"}
    seasons = api_client.get("/api/seasons").json()
    assert [season["season_id"] for season in seasons] == list(range(2024, 2017, -1))
    assert [season["season_id"] for season in seasons if not season["is_complete_in_data"]] == [2024]
    roles = api_client.get("/api/roles").json()
    assert len(roles) == 13 and roles[0]["position_group"] == "GK"
    clubs_2023 = api_client.get("/api/clubs", params={"season_id": 2023}).json()
    assert len(clubs_2023) == 96          # 5 lig: 20 + 20 + 20 + 18 + 18 klubów


def test_summary(api_client):
    summary = api_client.get("/api/summary").json()
    assert summary["players"] == 6307 and summary["player_seasons"] == 19125


def test_search_without_filters_returns_all_rows(api_client):
    page = api_client.get("/api/players", params={"limit": 5}).json()
    assert page["total"] == 19125 and len(page["items"]) == 5


def test_search_by_name_ignores_diacritics(api_client):
    for text in ["odegaard", "Ødegaard", "ODEGAARD"]:
        page = api_client.get("/api/players", params={"search": text}).json()
        assert page["total"] > 0
        assert {item["full_name"] for item in page["items"]} == {"Martin Ødegaard"}


def test_filters_match_model_dataset(api_client):
    """Filtr 900 minut + cena = ten sam zbiór co w notatniku 08 (10 445 wierszy)."""
    page = api_client.get("/api/players", params={
        "minimum_minutes": 900, "only_with_market_value": True, "limit": 1}).json()
    assert page["total"] == 10445


def test_filters_are_applied(api_client):
    params = {"season_id": 2022, "competition_id": "GB1", "position_group": "DEF",
              "minimum_minutes": 1500, "maximum_age": 25, "maximum_market_value_eur": 30_000_000, "limit": 200}
    items = api_client.get("/api/players", params=params).json()["items"]
    assert items
    for item in items:
        assert item["season_id"] == 2022 and item["competition_id"] == "GB1"
        assert item["position_group"] == "DEF" and item["minutes"] >= 1500 and item["age"] <= 25
        assert item["market_value_eur"] is None or item["market_value_eur"] <= 30_000_000


def test_sorting_and_paging(api_client):
    params = {"season_id": 2023, "sort_by": "market_value_eur", "sort_descending": True, "limit": 10}
    first_page = api_client.get("/api/players", params=params).json()["items"]
    values = [item["market_value_eur"] for item in first_page]
    assert values == sorted(values, reverse=True)
    second_page = api_client.get("/api/players", params={**params, "offset": 10}).json()["items"]
    assert second_page[0]["market_value_eur"] <= values[-1]
    assert not {item["player_season_id"] for item in first_page} & {item["player_season_id"] for item in second_page}


def test_invalid_parameters_are_rejected(api_client):
    assert api_client.get("/api/players", params={"sort_by": "DROP TABLE players"}).status_code == 422
    assert api_client.get("/api/players", params={"limit": 1000}).status_code == 422
    assert api_client.get("/api/players", params={"position_group": "XYZ"}).status_code == 422
    response = api_client.get("/api/players", params={
        "minimum_market_value_eur": 10, "maximum_market_value_eur": 5})
    assert response.status_code == 422


def test_search_text_is_not_executed_as_sql(api_client):
    response = api_client.get("/api/players", params={"search": "'; DROP TABLE players; --"})
    assert response.status_code == 200 and response.json()["total"] == 0
    assert api_client.get("/api/summary").json()["players"] == 6307


def test_player_profile(api_client):
    profile = api_client.get(f"/api/players/{MBAPPE_ID}").json()
    assert profile["full_name"] == "Kylian Mbappé" and profile["position_group"] == "ATT"
    season_2018 = next(season for season in profile["seasons"] if season["season_id"] == 2018)
    assert season_2018["club_name"] == "Paris Saint-Germain" and season_2018["market_value_eur"] == 200_000_000
    dates = [point["valuation_date"] for point in profile["market_values"]]
    assert dates == sorted(dates)
    assert profile["current_market_value_eur"] == profile["market_values"][-1]["market_value_eur"]


def test_player_statistics(api_client):
    statistics = api_client.get(f"/api/players/{MBAPPE_ID}/statistics", params={"season_id": 2018}).json()
    assert len(statistics) == 1
    assert statistics[0]["statistics"]["standard"]["goals"] == 33       # 33 gole w Ligue 1 2018/19
    assert "goalkeeping" not in statistics[0]["statistics"]            # napastnik bez statystyk bramkarskich


def test_unknown_player_returns_404(api_client):
    assert api_client.get("/api/players/1").status_code == 404
    assert api_client.get("/api/players/1/statistics").status_code == 404


def test_search_results_carry_model_rating(api_client):
    """Wyszukiwarka pokazuje ocenę z modelu; sortowanie po ocenie – malejąco, braki oceny na końcu."""
    page = api_client.get("/api/players", params={"season_id": 2023, "sort_by": "rating", "limit": 30}).json()
    ratings = [item["rating"] for item in page["items"]]
    assert all(rating is not None for rating in ratings) and ratings == sorted(ratings, reverse=True)
    # zawodnik poniżej 900 minut nie ma oceny (model ocenia tylko od 900 minut)
    short = api_client.get("/api/players", params={"season_id": 2023, "sort_by": "minutes",
                                                     "sort_descending": False, "limit": 1}).json()
    assert short["items"][0]["minutes"] < 900 and short["items"][0]["rating"] is None
    # ocena w wyszukiwarce = ocena w profilu (ten sam model)
    profile = api_client.get(f"/api/players/{MBAPPE_ID}/ratings").json()
    rated_2023 = next(row for row in profile if row["season_id"] == 2023)
    search = api_client.get("/api/players", params={"search": "Mbappe", "season_id": 2023}).json()
    assert search["items"][0]["rating"] == rated_2023["rating"]
