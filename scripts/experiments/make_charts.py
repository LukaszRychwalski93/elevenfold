"""Wykresy do rozdziału 5 z wyników serii eksperymentów (pliki PNG, 200 dpi – do wklejenia w pracę).

Użycie (z folderu głównego projektu):
    backend/.venv/bin/python scripts/experiments/make_charts.py                       # najnowsza seria „full”
    backend/.venv/bin/python scripts/experiments/make_charts.py data/experiments/<folder>
Wykresy zapisują się w podfolderze charts/ serii:
- 5_4_luka_do_optimum.png     – średnia luka do optimum metod (pełny rynek) – H1,
- 5_5_czas_a_rozmiar.png      – czas działania od liczby zmiennych decyzyjnych (skala log) – H2,
- 5_5_stabilnosc_h3.png       – rozrzut luki w 10 powtórzeniach metod losowych – H3,
- 5_5_wrazliwosc_wag.png      – luka metod przy wagach bazowych i zaburzonych – pytanie 3.
Wykresy tylko pokazują liczby z plików CSV – niczego nie liczą od nowa.
"""
import sys
from pathlib import Path

import matplotlib
import matplotlib.ticker

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

PROJECT_ROOT = Path(__file__).resolve().parents[2]
METHOD_NAMES = {
    "integer_programming": "Programowanie całkowitoliczbowe", "linear_relaxation": "Relaksacja liniowa",
    "greedy": "Algorytm zachłanny", "genetic_algorithm": "Algorytm genetyczny",
    "simulated_annealing": "Symulowane wyżarzanie", "random_selection": "Wybór losowy (bazowa)",
    "rating_ranking": "Ranking oceny (bazowa)", "value_ratio": "Relacja ocena/cena (bazowa)",
}
BASELINES = {"random_selection", "rating_ranking", "value_ratio"}
# paleta kategoryczna (sprawdzona pod kątem daltonizmu), kolejność stała
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600"]
GRAY, TEXT, TEXT_SECONDARY, GRID = "#9c9c9c", "#191919", "#666666", "#e6e6e6"
MARKERS = ["o", "s", "^", "D"]

plt.rcParams.update({
    "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": TEXT_SECONDARY, "xtick.color": TEXT_SECONDARY,
    "ytick.color": TEXT_SECONDARY, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True, "savefig.dpi": 200,
    "savefig.bbox": "tight", "figure.facecolor": "white",
})


def latest_full_series() -> Path:
    folders = sorted((PROJECT_ROOT / "data" / "experiments").glob("*_full"))
    if not folders:
        sys.exit("Brak serii „full” – najpierw uruchom run_experiments.py --plan full")
    return folders[-1]


def gap_chart(runs: pd.DataFrame, path: Path) -> None:
    full = runs[(runs["market_size_requested"] == "all") & (runs["method"] != "linear_relaxation")]
    gaps = full.groupby("method")["gap_percent"].mean().sort_values(ascending=False)
    figure, axis = plt.subplots(figsize=(7, 3.6))
    colors = [GRAY if method in BASELINES else SERIES[0] for method in gaps.index]
    bars = axis.barh([METHOD_NAMES[m] for m in gaps.index], gaps.values, color=colors, height=0.6)
    for bar, value in zip(bars, gaps.values):
        axis.text(bar.get_width() + 0.4, bar.get_y() + bar.get_height() / 2, f"{value:.2f}%".replace(".", ","),
                  va="center", color=TEXT, fontsize=9)
    axis.set_xlabel("średnia luka do optimum [%] (mniej = lepiej)")
    axis.grid(axis="y", visible=False)
    axis.set_xlim(0, gaps.max() * 1.15)
    handles = [plt.Rectangle((0, 0), 1, 1, color=SERIES[0]), plt.Rectangle((0, 0), 1, 1, color=GRAY)]
    axis.legend(handles, ["algorytmy optymalizacyjne", "metody bazowe"], loc="upper right", frameon=False)
    axis.set_title("Jakość rozwiązań na pełnym rynku (średnia z zadań i powtórzeń)", loc="left", color=TEXT)
    figure.savefig(path)
    plt.close(figure)


def runtime_chart(runs: pd.DataFrame, path: Path) -> None:
    methods = ["integer_programming", "greedy", "genetic_algorithm", "simulated_annealing"]
    figure, axis = plt.subplots(figsize=(7, 4))
    for index, method in enumerate(methods):
        data = (runs[runs["method"] == method].groupby("market_size_requested", sort=False)
                .agg(variables=("decision_variables", "mean"), runtime=("runtime_seconds", "mean")))
        axis.plot(data["variables"], data["runtime"], color=SERIES[index], marker=MARKERS[index], linewidth=2,
                  markersize=7, markeredgecolor="white", markeredgewidth=1.5, label=METHOD_NAMES[method])
        axis.annotate(METHOD_NAMES[method], (data["variables"].iloc[-1], data["runtime"].iloc[-1]),
                      xytext=(6, 0), textcoords="offset points", va="center", color=TEXT, fontsize=8.5)
    axis.set_xscale("log")
    axis.set_yscale("log")
    axis.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())   # bez nachodzących podpisów pośrednich
    axis.set_xticks([250, 500, 1000, 2000, 5000], ["250", "500", "1 000", "2 000", "5 000"])
    axis.set_xlabel("liczba zmiennych decyzyjnych (skala logarytmiczna)")
    axis.set_ylabel("średni czas [s] (skala log.)")
    axis.legend(frameon=False, loc="upper left", fontsize=8.5)
    axis.set_title("Czas działania a rozmiar zadania", loc="left", color=TEXT)
    figure.savefig(path)
    plt.close(figure)


def stability_chart(stability: pd.DataFrame, path: Path) -> None:
    methods = [m for m in ["genetic_algorithm", "simulated_annealing", "random_selection"] if m in set(stability["method"])]
    figure, axes = plt.subplots(1, 2, figsize=(8, 3.6), gridspec_kw={"width_ratios": [2, 1]})
    for axis, group in zip(axes, [methods[:2], methods[2:]]):
        data = [stability.loc[stability["method"] == m, "gap_percent"].dropna() for m in group]
        box = axis.boxplot(data, widths=0.5, patch_artist=True, medianprops={"color": TEXT, "linewidth": 2},
                           flierprops={"marker": "o", "markersize": 4, "markerfacecolor": GRAY, "markeredgecolor": "white"})
        for patch, method in zip(box["boxes"], group):
            patch.set_facecolor(GRAY if method in BASELINES else SERIES[0])
            patch.set_alpha(0.55)
            patch.set_edgecolor("white")
        axis.set_xticks(range(1, len(group) + 1), [METHOD_NAMES[m] for m in group], fontsize=8.5)
        axis.grid(axis="x", visible=False)
    axes[0].set_ylabel("luka do optimum [%] w powtórzeniu")
    repetitions = stability.groupby(["problem_id", "method"]).size().max()
    axes[0].set_title(f"Rozrzut wyników w {repetitions} powtórzeniach ({stability['problem_id'].nunique()} klubów)",
                      loc="left", color=TEXT)
    figure.savefig(path)
    plt.close(figure)


def weight_chart(runs: pd.DataFrame, weights: pd.DataFrame, variant: tuple[int, int], path: Path) -> None:
    """Wagi bazowe = te same kluby i ten sam wariant budżetu (co w serii H3) na pełnym rynku."""
    if weights.empty:
        return
    base = runs[(runs["market_size_requested"] == "all") & runs["club_id"].isin(set(weights["club_id"]))
                & (runs["budget_eur"] == variant[0]) & (runs["max_signings"] == variant[1])]
    methods = [m for m in METHOD_NAMES if m in set(weights["method"])]
    base_gap = base.groupby("method")["gap_percent"].mean().reindex(methods)
    new_gap = weights.groupby("method")["gap_percent"].mean().reindex(methods)
    positions = list(range(len(methods)))[::-1]          # pierwsza metoda na górze
    figure, axis = plt.subplots(figsize=(7.5, 4.2))
    axis.barh([p + 0.2 for p in positions], base_gap.values, height=0.38, color=SERIES[0], label="wagi bazowe")
    axis.barh([p - 0.2 for p in positions], new_gap.values, height=0.38, color=SERIES[1], label="wagi zaburzone ±20%")
    axis.set_yticks(positions, [METHOD_NAMES[m] for m in methods], fontsize=9)
    axis.set_xlabel("średnia luka do optimum [%] (mniej = lepiej)")
    axis.grid(axis="y", visible=False)
    axis.legend(frameon=False, loc="upper right")
    axis.set_title("Wrażliwość wyników na wagi oceny zawodnika", loc="left", color=TEXT)
    figure.savefig(path)
    plt.close(figure)


def main() -> None:
    directory = Path(sys.argv[1]) if len(sys.argv) > 1 else latest_full_series()
    runs = pd.read_csv(directory / "runs.csv")
    runs["market_size_requested"] = runs["market_size_requested"].astype(str)
    charts = directory / "charts"
    charts.mkdir(exist_ok=True)
    gap_chart(runs, charts / "5_4_luka_do_optimum.png")
    runtime_chart(runs, charts / "5_5_czas_a_rozmiar.png")
    stability = pd.read_csv(directory / "stability.csv")
    stability_chart(stability, charts / "5_5_stabilnosc_h3.png")
    variant = (int(stability["budget_eur"].iloc[0]), int(stability["max_signings"].iloc[0]))
    weights_file = directory / "weight_sensitivity.csv"
    if weights_file.exists() and weights_file.stat().st_size > 1:
        weight_chart(runs, pd.read_csv(weights_file), variant, charts / "5_5_wrazliwosc_wag.png")
    print(f"Wykresy zapisane w: {charts}")


if __name__ == "__main__":
    main()
