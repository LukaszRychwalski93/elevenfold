"""Wyniki eksperymentów do wyświetlenia w aplikacji (tylko odczyt plików z data/experiments/)."""
import json
import math

import pandas as pd

from app.algorithms.experiments.runner import EXPERIMENTS_DIRECTORY


def _records(path) -> list[dict]:
    if not path.exists() or path.stat().st_size == 0:
        return []
    table = pd.read_csv(path)
    return [{key: (None if isinstance(value, float) and math.isnan(value) else value) for key, value in row.items()}
            for row in table.to_dict(orient="records")]


def latest_experiment() -> dict | None:
    """Ostatnie uruchomienie planu „full” (a jeśli go nie ma – ostatnie jakiekolwiek)."""
    if not EXPERIMENTS_DIRECTORY.exists():
        return None
    folders = sorted(path for path in EXPERIMENTS_DIRECTORY.iterdir() if (path / "summary.csv").exists())
    full = [path for path in folders if path.name.endswith("_full")]
    chosen = (full or folders)[-1] if (full or folders) else None
    if chosen is None:
        return None
    metadata_path = chosen / "metadata.json"
    return {
        "name": chosen.name,
        "metadata": json.loads(metadata_path.read_text(encoding="utf-8")) if metadata_path.exists() else {},
        "summary": _records(chosen / "summary.csv"),
        "stability_summary": _records(chosen / "stability_summary.csv"),
        "stability_overview": _records(chosen / "stability_overview.csv"),
    }
