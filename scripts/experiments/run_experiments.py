"""Uruchamia eksperymenty porównujące metody (rozdział 5).

Użycie (z folderu głównego projektu):
    backend/.venv/bin/python scripts/experiments/run_experiments.py --plan quick   # sprawdzenie, ok. 1 min
    backend/.venv/bin/python scripts/experiments/run_experiments.py --plan full    # do pracy, kilkanaście minut
Wyniki: data/experiments/<data_godzina>_<plan>/ (opis plików w backend/app/algorithms/experiments/runner.py).
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))

from app.algorithms.experiments.runner import run_experiments  # noqa: E402
from app.database.connection import open_database_connection  # noqa: E402

parser = argparse.ArgumentParser(description="Eksperymenty Elevenfold (rozdział 5)")
parser.add_argument("--plan", choices=["quick", "full"], default="quick")
arguments = parser.parse_args()

connection = open_database_connection(must_exist=True)
try:
    run_experiments(connection, arguments.plan)
finally:
    connection.close()
