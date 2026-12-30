"""Wspólne przygotowanie testów: baza zbudowana od zera w folderze tymczasowym.

Testy nie dotykają właściwej bazy w data/database/ – budują własną kopię z tych samych
plików z data/processed/. Jeśli tych plików brak, testy importu są pomijane z komunikatem.
"""
import pandas as pd
import pytest

from app.core.config import PROCESSED_DATA_DIRECTORY
from app.database.connection import open_database_connection
from app.database.database_builder import build_database


@pytest.fixture(scope="session")
def processed_directory():
    """Folder z oczyszczonymi danymi (wejście importu)."""
    if not (PROCESSED_DATA_DIRECTORY / "player_season_dataset.csv").exists():
        pytest.skip("Brak danych w data/processed/ – uruchom scripts/import_data/copy_cleaned_data.py")
    return PROCESSED_DATA_DIRECTORY


@pytest.fixture(scope="session")
def built_database(tmp_path_factory, processed_directory):
    """Ścieżka do bazy zbudowanej od zera i liczby rekordów w tabelach."""
    database_path = tmp_path_factory.mktemp("database") / "test_elevenfold.sqlite"
    row_counts = build_database(database_path, processed_directory)
    return database_path, row_counts


@pytest.fixture()
def connection(built_database):
    """Połączenie z bazą testową (zamykane po teście)."""
    database_path, _ = built_database
    connection = open_database_connection(database_path)
    yield connection
    connection.close()


@pytest.fixture(scope="session")
def season_dataset(processed_directory):
    """Pełny zbiór z notatnika 07 – źródło do porównań."""
    return pd.read_csv(processed_directory / "player_season_dataset.csv", low_memory=False)


@pytest.fixture()
def api_client(built_database):
    """Klient testowy API podłączony do bazy testowej (zamiast właściwej bazy)."""
    from fastapi.testclient import TestClient

    from app.database.connection import get_database_connection
    from app.main import app

    database_path, _ = built_database

    def test_database_connection():
        connection = open_database_connection(database_path)
        try:
            yield connection
        finally:
            connection.close()

    app.dependency_overrides[get_database_connection] = test_database_connection
    yield TestClient(app)
    app.dependency_overrides.clear()
