"""Strojenie parametrów algorytmu genetycznego i symulowanego wyżarzania (rozdział 5).

Użycie (z folderu głównego projektu, ok. 5–8 minut):
    backend/.venv/bin/python scripts/experiments/tune_metaheuristics.py
Plan: backend/app/core/tuning_plan.py. Wyniki: data/experiments/<data_godzina>_tuning/.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))

from app.algorithms.experiments.tuning import run_tuning  # noqa: E402
from app.database.connection import open_database_connection  # noqa: E402

connection = open_database_connection(must_exist=True)
try:
    run_tuning(connection)
finally:
    connection.close()
