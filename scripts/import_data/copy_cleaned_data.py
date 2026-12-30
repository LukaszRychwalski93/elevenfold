"""Kopiuje oczyszczone pliki CSV z cleaning_data/output/ do data/processed/.

Pliki źródłowe są tylko czytane – nic w nich nie zmieniamy.
Użycie (z folderu głównego projektu):
    backend/.venv/bin/python scripts/import_data/copy_cleaned_data.py
Inny folder źródłowy: zmienna środowiskowa ELEVENFOLD_CLEANED_DATA_SOURCE.
"""
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))

from app.core.config import (  # noqa: E402
    CLEANED_DATA_FILES, CLEANED_DATA_SOURCE_DIRECTORY, PROCESSED_DATA_DIRECTORY)

if __name__ == "__main__":
    PROCESSED_DATA_DIRECTORY.mkdir(parents=True, exist_ok=True)
    for file_name in CLEANED_DATA_FILES:
        source = CLEANED_DATA_SOURCE_DIRECTORY / file_name
        if not source.exists():
            sys.exit(f"Brak pliku {source} – najpierw uruchom czyszczenie (cleaning_data/run_all.py)")
        shutil.copy2(source, PROCESSED_DATA_DIRECTORY / file_name)
        print(f"Skopiowano {file_name}")
    print(f"Gotowe: {len(CLEANED_DATA_FILES)} plików w {PROCESSED_DATA_DIRECTORY}")
