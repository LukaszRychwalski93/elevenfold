"""Połączenie z bazą SQLite.

Każde połączenie w aplikacji powinno powstawać przez `open_database_connection`,
bo SQLite domyślnie NIE sprawdza kluczy obcych – trzeba to włączyć dla każdego połączenia.
"""
import sqlite3
from collections.abc import Iterator
from pathlib import Path

from app.core import config


class DatabaseNotFoundError(RuntimeError):
    """Plik bazy nie istnieje – trzeba ją najpierw zbudować skryptem importu."""


def open_database_connection(database_path: Path | None = None, must_exist: bool = False) -> sqlite3.Connection:
    """Otwiera połączenie z bazą z włączoną kontrolą kluczy obcych.

    - wiersze wyników można odczytywać po nazwie kolumny, np. `row["player_id"]`,
    - `must_exist=True` – błąd, jeśli pliku bazy nie ma (zamiast tworzyć pustą bazę),
    - `check_same_thread=False` – FastAPI może obsłużyć jedno żądanie w kilku wątkach;
      każde żądanie i tak dostaje własne połączenie.
    """
    database_path = Path(database_path or config.DATABASE_PATH)
    if must_exist and not database_path.exists():
        raise DatabaseNotFoundError(
            f"Brak bazy {database_path}. Uruchom: scripts/import_data/import_cleaned_data.py")
    connection = sqlite3.connect(database_path, check_same_thread=False)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def get_database_connection() -> Iterator[sqlite3.Connection]:
    """Zależność FastAPI: osobne połączenie dla każdego żądania, zamykane po odpowiedzi."""
    connection = open_database_connection(must_exist=True)
    try:
        yield connection
    finally:
        connection.close()
