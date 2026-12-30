"""Integralność i sens danych: relacje, unikalność, zgodność ze zbiorem do modelu."""
import pandas as pd

from app.core.config import MODEL_MINIMUM_MINUTES
from app.utils.text_normalization import normalize_text


def test_sqlite_integrity_and_foreign_keys(connection):
    assert connection.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    assert connection.execute("PRAGMA foreign_key_check").fetchall() == []


def test_every_player_has_at_least_one_season(connection):
    without_season = connection.execute("""
        SELECT COUNT(*) FROM players
        WHERE player_id NOT IN (SELECT player_id FROM player_seasons)""").fetchone()[0]
    assert without_season == 0


def test_every_player_season_has_standard_statistics(connection):
    missing = connection.execute("""
        SELECT COUNT(*) FROM player_seasons
        WHERE player_season_id NOT IN (SELECT player_season_id FROM stats_standard)""").fetchone()[0]
    assert missing == 0


def test_valuation_dates_belong_to_their_season(connection):
    outside = connection.execute("""
        SELECT COUNT(*) FROM player_valuations JOIN seasons USING (season_id)
        WHERE valuation_date NOT BETWEEN seasons.start_date AND seasons.end_date""").fetchone()[0]
    assert outside == 0


def test_view_reproduces_model_dataset(connection, processed_directory):
    """Widok + próg minut daje dokładnie zbiór do modelu z notatnika 08 (10 445 wierszy)."""
    model_dataset = pd.read_csv(processed_directory / "model_dataset.csv", low_memory=False)
    rows, players = connection.execute("""
        SELECT COUNT(*), COUNT(DISTINCT player_id) FROM view_player_season_overview
        WHERE minutes >= ? AND market_value_eur IS NOT NULL""", (MODEL_MINIMUM_MINUTES,)).fetchone()
    assert rows == len(model_dataset)
    assert players == model_dataset["player_id"].nunique()


def test_season_prices_match_model_dataset(connection, processed_directory):
    """Cena w sezonie z widoku (ostatnia wycena) = cena w zbiorze do modelu."""
    model_dataset = pd.read_csv(processed_directory / "model_dataset.csv", low_memory=False,
                                usecols=["player_id", "season", "market_value_in_eur"]).drop_duplicates()
    database_prices = pd.read_sql_query(
        "SELECT player_id, season_id AS season, market_value_eur FROM view_player_season_market_values",
        connection)
    compared = model_dataset.merge(database_prices, on=["player_id", "season"], how="left")
    assert compared["market_value_eur"].notna().all()
    assert (compared["market_value_eur"] == compared["market_value_in_eur"]).all()


def test_known_example_mbappe(connection):
    row = connection.execute("""
        SELECT club_name, competition_name, market_value_eur FROM view_player_season_overview
        WHERE full_name = 'Kylian Mbappé' AND season_id = 2018""").fetchone()
    assert row["club_name"] == "Paris Saint-Germain"
    assert row["competition_name"] == "Ligue 1"
    assert row["market_value_eur"] == 200_000_000


def test_player_with_two_clubs_in_one_season(connection):
    """Aubameyang 2021/22: Arsenal i Barcelona – dwa wiersze, jeden klub główny."""
    rows = connection.execute("""
        SELECT club_name, clubs_in_season, is_main_club_in_season FROM view_player_season_overview
        WHERE full_name = 'Pierre-Emerick Aubameyang' AND season_id = 2021""").fetchall()
    assert {row["club_name"] for row in rows} == {"Arsenal FC", "FC Barcelona"}
    assert all(row["clubs_in_season"] == 2 for row in rows)
    assert sum(row["is_main_club_in_season"] for row in rows) == 1


def test_search_by_name_without_diacritics(connection):
    query = f"%{normalize_text('Odegaard')}%"
    names = [row["full_name"] for row in connection.execute(
        "SELECT full_name FROM players WHERE search_name LIKE ?", (query,))]
    assert "Martin Ødegaard" in names


def test_text_normalization_rule():
    assert normalize_text("Leart Paçarada") == "leart pacarada"
    assert normalize_text("Obite N'Dicka") == "obite ndicka"
    assert normalize_text("Dong-jun Lee") == "dong jun lee"
    assert normalize_text(None) is None
