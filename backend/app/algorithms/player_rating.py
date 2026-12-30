"""Model oceny zawodnika (rozdział 3.4.2): percentyle w roli i suma ważona.

Krok po kroku, dla każdego zawodnika (wiersz: zawodnik w klubie w sezonie):
1. wartość kryterium – statystyka na 90 minut albo stosunek (np. celność podań),
2. percentyl – jaki procent zawodników TEJ SAMEJ ROLI w TYM SAMYM SEZONIE ma wartość
   niższą lub równą (0–100; przy „mniej = lepiej” odwrotnie); 5 lig razem,
3. ocena = średnia ważona percentyli (wagi z app/core/rating_criteria.py).
   Gdy brakuje wartości kryterium (np. brak danych w źródle), liczymy średnią z dostępnych
   kryteriów, a udział wag, które się udało policzyć, zapisujemy w `rating_coverage`.

Moduł działa na tabeli pandas – bez bazy i bez interfejsu (można go użyć w eksperymentach).
"""
import numpy as np
import pandas as pd

from app.core.rating_criteria import RATING_CRITERIA, ROLE_CRITERIA_GROUP, Criterion

GROUP_COLUMNS = ["season_id", "comparison_role_code"]


def criterion_value(data: pd.DataFrame, criterion: Criterion) -> pd.Series:
    """Wartość kryterium dla każdego wiersza (NaN, gdy nie da się policzyć, np. dzielenie przez 0)."""
    if criterion.per_ninety:
        return data[criterion.per_ninety] / data["minutes"] * 90
    numerator_columns, denominator_columns = criterion.ratio
    numerator = data[list(numerator_columns)].sum(axis=1, min_count=len(numerator_columns))
    denominator = data[list(denominator_columns)].sum(axis=1, min_count=len(denominator_columns))
    return numerator / denominator.replace(0, np.nan)


def percentile_in_group(values: pd.Series, groups: list[pd.Series], higher_is_better: bool) -> pd.Series:
    """Percentyl 0–100 w grupie; remisy dostają średnią pozycję; NaN zostaje NaN."""
    ranked = values if higher_is_better else -values
    return ranked.groupby(groups).rank(method="average", pct=True) * 100


def rate_players(data: pd.DataFrame, criteria: dict[str, list[Criterion]] | None = None) -> pd.DataFrame:
    """Dodaje do tabeli: wartości i percentyle kryteriów oraz `rating` (0–100) i `rating_coverage` (0–1).

    Wymagane kolumny: minutes, season_id, comparison_role_code i statystyki "tabela.kolumna".
    `criteria` – inne wagi niż w konfiguracji (tylko do analizy wrażliwości w rozdziale 5).
    """
    criteria_by_group = criteria or RATING_CRITERIA
    result = data.copy()
    result["criteria_group"] = result["comparison_role_code"].map(ROLE_CRITERIA_GROUP)
    if result["criteria_group"].isna().any():
        unknown = sorted(result.loc[result["criteria_group"].isna(), "comparison_role_code"].unique())
        raise ValueError(f"Brak kryteriów oceny dla ról: {unknown}")

    weighted_sum = pd.Series(0.0, index=result.index)
    used_weight = pd.Series(0.0, index=result.index)
    groups = [result[column] for column in GROUP_COLUMNS]

    for criteria_group, group_criteria in criteria_by_group.items():
        in_group = result["criteria_group"] == criteria_group
        if not in_group.any():
            continue
        for criterion in group_criteria:
            value = criterion_value(result[in_group], criterion)
            percentile = percentile_in_group(value, [group[in_group] for group in groups], criterion.higher_is_better)
            result.loc[in_group, f"value__{criterion.name}"] = value
            result.loc[in_group, f"percentile__{criterion.name}"] = percentile
            available = percentile.notna()
            weighted_sum[in_group & available.reindex(result.index, fill_value=False)] += (
                percentile[available] * criterion.weight)
            used_weight[in_group & available.reindex(result.index, fill_value=False)] += criterion.weight

    result["rating"] = (weighted_sum / used_weight.replace(0, np.nan)).round(2)
    result["rating_coverage"] = used_weight.round(4)
    return result


def explain_rating(rated_row: pd.Series) -> list[dict]:
    """Wyjaśnienie oceny jednego zawodnika: każde kryterium z wagą, wartością, percentylem i wkładem w ocenę."""
    criteria = RATING_CRITERIA[ROLE_CRITERIA_GROUP[rated_row["comparison_role_code"]]]
    used_weight = rated_row["rating_coverage"] or np.nan
    explanation = []
    for criterion in criteria:
        value = rated_row.get(f"value__{criterion.name}")
        percentile = rated_row.get(f"percentile__{criterion.name}")
        has_value = pd.notna(percentile)
        explanation.append({
            "criterion": criterion.name,
            "label": criterion.label,
            "weight": criterion.weight,
            "higher_is_better": criterion.higher_is_better,
            "value": None if pd.isna(value) else round(float(value), 4),
            "percentile": round(float(percentile), 1) if has_value else None,
            # ile punktów oceny dało to kryterium (suma wkładów = ocena)
            "contribution": round(float(percentile * criterion.weight / used_weight), 2) if has_value else 0.0,
        })
    # korekty (siła ligi, forma z poprzedniego sezonu) – osobne wiersze, żeby suma wkładów = ocena końcowa
    if "rating_single_season" in rated_row and pd.notna(rated_row.get("rating_single_season")):
        league_part = float(rated_row["rating_league_adjusted"] - rated_row["rating_single_season"])
        form_part = float(rated_row["rating"] - rated_row["rating_league_adjusted"])
        has_previous = pd.notna(rated_row.get("rating_previous_season"))
        explanation.append({"criterion": "league_strength", "label": "Korekta: siła ligi", "weight": None,
                            "higher_is_better": True, "value": float(rated_row["league_offset"]),
                            "percentile": None, "contribution": round(league_part, 2), "is_adjustment": True})
        explanation.append({"criterion": "previous_season", "label": "Korekta: forma z poprzedniego sezonu",
                            "weight": None, "higher_is_better": True,
                            "value": round(float(rated_row["rating_previous_season"]), 2) if has_previous else None,
                            "percentile": None, "contribution": round(form_part, 2), "is_adjustment": True})
    return explanation
