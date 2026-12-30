"""Metryki porównania metod (rozdział 5.2.1).

- luka do optimum [%] = (optimum − wynik) / optimum · 100   (0 = metoda znalazła optimum),
- STABILNOŚĆ (hipoteza H3) mierzymy WARTOŚCIĄ CELU (decyzja 9.12.2026) – w powtórzeniach
  z różnym seedem na tym samym zadaniu:
    * współczynnik zmienności CV [%] = odchylenie standardowe / średnia · 100,
    * rozstęp [% optimum] = (najlepszy − najgorszy wynik) / optimum · 100,
    * najgorsza luka do optimum [%] – jak źle może wypaść pojedyncze uruchomienie,
- informacyjnie (nie do H3): podobieństwo składów – średnie podobieństwo Jaccarda między
  składami z różnych uruchomień (1 = zawsze ten sam skład, 0 = zawsze inni zawodnicy).
"""
import itertools
import statistics


def optimality_gap_percent(objective: float | None, optimum: float | None) -> float | None:
    if objective is None or optimum is None or optimum <= 0:
        return None
    return round((optimum - objective) / optimum * 100, 4)


def jaccard_similarity(first: set, second: set) -> float:
    if not first and not second:
        return 1.0
    return len(first & second) / len(first | second)


def mean_pairwise_jaccard(lineups: list[set]) -> float | None:
    """Średnie podobieństwo wszystkich par składów (zbiory player_id)."""
    pairs = list(itertools.combinations(lineups, 2))
    if not pairs:
        return None
    return round(statistics.mean(jaccard_similarity(first, second) for first, second in pairs), 4)


def stability_summary(objectives: list[float], lineups: list[set], optimum: float | None = None) -> dict:
    """Podsumowanie powtórzeń jednej metody na jednym zadaniu (hipoteza H3)."""
    mean = statistics.mean(objectives)
    std = statistics.pstdev(objectives)
    has_optimum = optimum is not None and optimum > 0
    return {
        "runs": len(objectives),
        "objective_mean": round(mean, 4),
        "objective_std": round(std, 4),
        "objective_min": round(min(objectives), 4),
        "objective_max": round(max(objectives), 4),
        # miary H3 (wartość celu)
        "coefficient_of_variation_percent": round(std / mean * 100, 4) if mean > 0 else None,
        "range_percent_of_optimum": round((max(objectives) - min(objectives)) / optimum * 100, 4) if has_optimum else None,
        "mean_gap_percent": optimality_gap_percent(mean, optimum),
        "worst_gap_percent": optimality_gap_percent(min(objectives), optimum),
        # informacyjnie – skład
        "distinct_lineups": len({frozenset(lineup) for lineup in lineups}),
        "mean_pairwise_jaccard": mean_pairwise_jaccard(lineups),
    }


H3_COLUMNS = ["coefficient_of_variation_percent", "range_percent_of_optimum", "mean_gap_percent", "worst_gap_percent"]


def h3_rule(share: float) -> str:
    """Zasada rozstrzygania H3 (experiment_plan): udział zadań spełniających próg → werdykt."""
    if share == 1:
        return "potwierdzona"
    return "częściowo potwierdzona" if share > 0.5 else "niepotwierdzona"


def stability_overview(stability_rows: list[dict], threshold: float | None = None,
                       sensitivity: list[float] | None = None) -> list[dict]:
    """Zbiorcza tabela H3: dla każdej metody średnia i maksimum miar po wszystkich zadaniach,
    ile zadań spełnia próg CV (i progi alternatywne) oraz werdykt według przyjętej zasady."""
    overview = []
    for method in dict.fromkeys(row["method"] for row in stability_rows):
        rows = [row for row in stability_rows if row["method"] == method]
        record = {"method": method, "problems": len(rows)}
        for column in H3_COLUMNS + ["objective_std", "mean_pairwise_jaccard"]:
            values = [row[column] for row in rows if row[column] is not None]
            record[f"{column}_mean"] = round(statistics.mean(values), 4) if values else None
            record[f"{column}_max"] = round(max(values), 4) if values else None
        variation = [row["coefficient_of_variation_percent"] for row in rows]
        if threshold is not None:
            meeting = sum(value is not None and value <= threshold for value in variation)
            record.update({"cv_threshold_percent": threshold, "problems_meeting_threshold": meeting,
                           "h3_by_rule": h3_rule(meeting / len(rows))})
        for value in sensitivity or []:
            record[f"problems_cv_le_{value:g}"] = sum(cv is not None and cv <= value for cv in variation)
        worst_vs_ranking = [row["worst_beats_rating_ranking"] for row in rows if row.get("worst_beats_rating_ranking") is not None]
        if worst_vs_ranking:
            record["problems_worst_beats_rating_ranking"] = sum(worst_vs_ranking)
        overview.append(record)
    return overview
