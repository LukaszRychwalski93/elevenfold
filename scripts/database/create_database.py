"""Tworzy PUSTĄ bazę SQLite według backend/app/database/schema.sql (tabele, klucze, indeksy, słowniki).

Użycie (z folderu głównego projektu):
    backend/.venv/bin/python scripts/database/create_database.py
Uwaga: istniejąca baza zostanie usunięta i utworzona od nowa.
"""
import sys
from pathlib import Path

# Skrypt leży poza backendem – dodajemy folder backend do ścieżki, żeby użyć jego modułów
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))

from app.core.config import DATABASE_PATH  # noqa: E402
from app.database.database_builder import create_empty_database  # noqa: E402

if __name__ == "__main__":
    connection = create_empty_database(DATABASE_PATH)
    tables = connection.execute("SELECT COUNT(*) FROM sqlite_master WHERE type = 'table'").fetchone()[0]
    connection.close()
    print(f"Utworzono pustą bazę: {DATABASE_PATH} ({tables} tabel)")
