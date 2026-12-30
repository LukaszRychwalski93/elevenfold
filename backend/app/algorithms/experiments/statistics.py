"""Testy statystyczne do porównania metod (rozdział 5.2.3).

Dane: jedno zadanie (klub × wariant budżetu × rozmiar rynku) = jedna obserwacja; dla metod
losowych bierzemy średnią z powtórzeń. Metody porównujemy na TYCH SAMYCH zadaniach, więc
używamy testów dla prób zależnych i nieparametrycznych (nie zakładamy rozkładu normalnego):
- test Friedmana – czy metody w ogóle różnią się wartością funkcji celu (wszystkie naraz),
  oraz średnie rangi metod (1 = najlepsza),
- test Wilcoxona (rangowany test znaków) dla par metod; przy wielu porównaniach
  wartości p poprawiamy metodą Holma (kontrola błędu I rodzaju dla całej rodziny testów),
- H1: test jednostronny „algorytm > metoda bazowa” dla każdej pary algorytm–metoda bazowa,
- H2: nachylenie zależności log(czas) od log(liczby zmiennych decyzyjnych) – o ile procent
  rośnie czas, gdy zadanie rośnie o 1% (regresja liniowa z błędem standardowym).
Relaksacja liniowa nie daje składu (to górne ograniczenie), więc nie bierze udziału w testach jakości.
"""
import itertools

import numpy as np
import pandas as pd
from scipy import stats

OPTIMIZATION_METHODS = ["integer_programming", "greedy", "genetic_algorithm", "simulated_annealing"]
BASELINE_METHODS = ["random_selection", "rating_ranking", "value_ratio"]


def objective_matrix(runs: pd.DataFrame, value: str = "objective") -> pd.DataFrame:
    """Tabela zadanie × metoda (średnia z powtórzeń metod losowych); tylko metody dające skład."""
    methods = [method for method in OPTIMIZATION_METHODS + BASELINE_METHODS if method in set(runs["method"])]
    table = runs[runs["method"].isin(methods)].groupby(["problem_id", "method"])[value].mean().unstack()
    return table[methods].dropna()


def holm_correction(p_values: list[float]) -> list[float]:
    """Poprawka Holma: najmniejsze p mnożymy przez m, kolejne przez m−1 itd. (wynik monotoniczny, ≤ 1)."""
    order = np.argsort(p_values)
    adjusted = np.empty(len(p_values))
    running_max = 0.0
    for position, index in enumerate(order):
        running_max = max(running_max, min(1.0, (len(p_values) - position) * p_values[index]))
        adjusted[index] = running_max
    return adjusted.tolist()


def wilcoxon_p_value(first: pd.Series, second: pd.Series, alternative: str = "two-sided") -> float:
    """Test Wilcoxona dla par; gdy wszystkie różnice są zerowe (metody identyczne), p = 1."""
    differences = (first - second).round(9)
    if (differences == 0).all():
        return 1.0
    return float(stats.wilcoxon(first, second, zero_method="wilcox", alternative=alternative).pvalue)


def friedman_test(matrix: pd.DataFrame) -> dict:
    statistic, p_value = stats.friedmanchisquare(*[matrix[column] for column in matrix.columns])
    # rangi w każdym zadaniu: 1 = najwyższa wartość celu (remisy – średnia ranga)
    mean_ranks = matrix.rank(axis=1, ascending=False, method="average").mean()
    return {"problems": len(matrix), "methods": len(matrix.columns), "statistic": round(float(statistic), 3),
            "p_value": float(p_value), "mean_ranks": mean_ranks.round(3).to_dict()}


def _pair_row(matrix, first, second, alternative):
    difference = matrix[first] - matrix[second]
    return {"method": first, "compared_with": second, "alternative": alternative,
            "mean_difference": round(float(difference.mean()), 3),
            "median_difference": round(float(difference.median()), 3),
            "better_share": round(float((difference > 1e-9).mean()), 4),
            "equal_share": round(float((difference.abs() <= 1e-9).mean()), 4),
            "worse_share": round(float((difference < -1e-9).mean()), 4),
            "p_value": wilcoxon_p_value(matrix[first], matrix[second], alternative)}


def pairwise_tests(matrix: pd.DataFrame, pairs: list[tuple[str, str]], alternative: str, alpha: float) -> pd.DataFrame:
    rows = [_pair_row(matrix, first, second, alternative) for first, second in pairs]
    for row, adjusted in zip(rows, holm_correction([row["p_value"] for row in rows])):
        row["p_value_holm"] = adjusted
        row["significant"] = adjusted < alpha
    return pd.DataFrame(rows)


def h1_tests(matrix: pd.DataFrame, alpha: float) -> pd.DataFrame:
    """H1: czy każdy algorytm daje wyższą wartość celu niż każda metoda bazowa (test jednostronny)."""
    pairs = [(method, baseline) for method in OPTIMIZATION_METHODS for baseline in BASELINE_METHODS
             if method in matrix and baseline in matrix]
    return pairwise_tests(matrix, pairs, "greater", alpha)


def all_pairs_tests(matrix: pd.DataFrame, alpha: float) -> pd.DataFrame:
    """Wszystkie pary metod, test dwustronny – pełny obraz różnic (np. GA vs SA)."""
    return pairwise_tests(matrix, list(itertools.combinations(matrix.columns, 2)), "two-sided", alpha)


def runtime_scaling(runs: pd.DataFrame) -> pd.DataFrame:
    """H2: nachylenie log(czas) ~ log(liczba zmiennych) dla każdej metody + wzrost średniego czasu."""
    rows = []
    for method, group in runs.groupby("method", sort=False):
        group = group[group["runtime_seconds"] > 0]
        fit = stats.linregress(np.log(group["decision_variables"]), np.log(group["runtime_seconds"]))
        by_size = group.groupby("decision_variables")["runtime_seconds"].mean()
        means = group.groupby("market_size_requested", sort=False)["runtime_seconds"].mean()
        rows.append({"method": method, "slope": round(float(fit.slope), 4), "slope_std_error": round(float(fit.stderr), 4),
                     "r_squared": round(float(fit.rvalue ** 2), 4), "observations": len(group),
                     "runtime_growth_smallest_to_full": round(float(means.iloc[-1] / means.iloc[0]), 2)
                     if len(means) > 1 else None,
                     "min_variables": int(by_size.index.min()), "max_variables": int(by_size.index.max())})
    return pd.DataFrame(rows)


def slope_difference_test(scaling: pd.DataFrame, first: str, second: str) -> dict:
    """Czy nachylenie (tempo wzrostu czasu) metody `first` jest większe niż `second` – test z (jednostronny)."""
    a = scaling.set_index("method").loc[first]
    b = scaling.set_index("method").loc[second]
    z = (a["slope"] - b["slope"]) / np.hypot(a["slope_std_error"], b["slope_std_error"])
    return {"method": first, "compared_with": second, "slope_difference": round(float(a["slope"] - b["slope"]), 4),
            "z": round(float(z), 3), "p_value": float(stats.norm.sf(z))}
