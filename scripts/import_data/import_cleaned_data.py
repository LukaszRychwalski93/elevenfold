"""Buduje bazę od zera i importuje oczyszczone dane z data/processed/.

Użycie (z folderu głównego projektu):
    backend/.venv/bin/python scripts/import_data/import_cleaned_data.py
Wcześniej: scripts/import_data/copy_cleaned_data.py. Opis procesu: docs/database/data_import.md.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))

from app.core.config import DATABASE_PATH, PROCESSED_DATA_DIRECTORY  # noqa: E402
from app.database.database_builder import build_database  # noqa: E402

if __name__ == "__main__":
    row_counts = build_database(DATABASE_PATH, PROCESSED_DATA_DIRECTORY)
    print(f"Zbudowano bazę: {DATABASE_PATH}")
    print("Rekordów w tabelach:")
    for table_name, count in row_counts.items():
        print(f"  {table_name:<32} {count:>8,}".replace(",", " "))
