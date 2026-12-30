"""Czy import przenosi oczyszczone dane w całości (liczby rekordów zgodne z plikami)."""
import pandas as pd


def test_players_match_source(built_database, season_dataset):
    _, row_counts = built_database
    matched = season_dataset[season_dataset["player_id"].notna()]
    assert row_counts["players"] == matched["player_id"].nunique() == 6307


def test_player_seasons_match_source(built_database, season_dataset):
    _, row_counts = built_database
    assert row_counts["player_seasons"] == season_dataset["player_id"].notna().sum() == 19125


def test_valuations_match_source(built_database, processed_directory, season_dataset):
    _, row_counts = built_database
    valuations = pd.read_csv(processed_directory / "player_valuations_clean.csv")
    player_ids = season_dataset["player_id"].dropna().unique()
    assert row_counts["player_valuations"] == valuations["player_id"].isin(player_ids).sum()


def test_clubs_and_club_seasons_match_source(built_database, season_dataset):
    _, row_counts = built_database
    assert row_counts["clubs"] == season_dataset["squad"].nunique() == 144
    assert row_counts["club_seasons"] == len(season_dataset[["squad", "season"]].drop_duplicates())


def test_five_competitions_and_seasons(connection):
    assert connection.execute("SELECT COUNT(*) FROM competitions").fetchone()[0] == 5
    seasons = connection.execute(
        "SELECT season_id FROM seasons WHERE has_player_statistics = 1 ORDER BY season_id").fetchall()
    assert [row[0] for row in seasons] == list(range(2018, 2025))
    incomplete = connection.execute(
        "SELECT season_id FROM seasons WHERE has_player_statistics = 1 AND is_complete_in_data = 0").fetchall()
    assert [row[0] for row in incomplete] == [2024]


def test_total_minutes_unchanged(connection, season_dataset):
    """Suma minut w bazie = suma minut połączonych wierszy w pliku."""
    database_minutes = connection.execute("SELECT SUM(minutes) FROM player_seasons").fetchone()[0]
    assert database_minutes == season_dataset.loc[season_dataset["player_id"].notna(), "min"].sum()


def test_statistics_values_unchanged(connection, season_dataset):
    """Przykładowe sumy statystyk z różnych tabel – takie same jak w pliku."""
    matched = season_dataset[season_dataset["player_id"].notna()]
    for table, column in [("stats_standard", "goals"), ("stats_passing", "passes_completed"),
                          ("stats_defense", "tackles"), ("stats_goalkeeping", "saves")]:
        database_sum = connection.execute(f"SELECT SUM({column}) FROM {table}").fetchone()[0]
        assert database_sum == matched[column].sum(), f"{table}.{column}"
    database_xg = connection.execute("SELECT SUM(xg) FROM stats_standard").fetchone()[0]
    assert abs(database_xg - matched["xg"].sum()) < 0.01


def test_playing_time_almost_missing_for_season_2020(connection):
    """Plik czasu gry FBref ma dla sezonu 2020/21 tylko 82 wiersze (65 połączonych) –
    ograniczenie źródła; w pozostałych sezonach ponad 2 000 wierszy."""
    rows_per_season = dict(connection.execute("""
        SELECT club_seasons.season_id, COUNT(*) FROM stats_playing_time
        JOIN player_seasons USING (player_season_id)
        JOIN club_seasons USING (club_season_id)
        GROUP BY club_seasons.season_id""").fetchall())
    assert rows_per_season[2020] == 65
    assert all(count > 2000 for season, count in rows_per_season.items() if season != 2020)


def test_import_run_is_registered(connection):
    assert connection.execute("SELECT COUNT(*) FROM import_runs").fetchone()[0] == 1


def test_goalkeeping_statistics_half_missing_for_season_2022(connection):
    """Ograniczenie źródła: plik bramkarzy FBref ma dla 2022/23 tylko 111 wierszy (inne sezony ok. 200)."""
    counts = dict(connection.execute("""
        SELECT club_seasons.season_id, COUNT(*) FROM stats_goalkeeping
        JOIN player_seasons USING (player_season_id) JOIN club_seasons USING (club_season_id)
        GROUP BY club_seasons.season_id""").fetchall())
    assert counts[2022] < 0.6 * counts[2021]
