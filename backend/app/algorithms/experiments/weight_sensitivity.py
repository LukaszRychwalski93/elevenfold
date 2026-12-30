"""Wrażliwość rekomendacji na wagi oceny zawodnika (pytanie badawcze 3, rozdział 5.5).

Wagi nie są „prawdą” – to założenie autora. Sprawdzamy więc, czy wnioski się utrzymają, gdy
wagi będą trochę inne: każdą wagę mnożymy przez losową liczbę z przedziału [1 − s, 1 + s]
(s = 20%), a wagi jednej roli skalujemy z powrotem do sumy 1. Model i ograniczenia się nie
zmieniają – zmieniają się tylko oceny zawodników.
"""
import random
from dataclasses import replace

from app.core.rating_criteria import RATING_CRITERIA, Criterion


def perturbed_criteria(seed: int, spread: float) -> dict[str, list[Criterion]]:
    generator = random.Random(seed)
    result = {}
    for group, criteria in RATING_CRITERIA.items():
        raw = [criterion.weight * generator.uniform(1 - spread, 1 + spread) for criterion in criteria]
        total = sum(raw)
        result[group] = [replace(criterion, weight=weight / total) for criterion, weight in zip(criteria, raw)]
    return result
