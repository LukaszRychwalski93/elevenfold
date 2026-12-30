"""Kryteria i wagi oceny zawodnika (model oceny – rozdział 3.4.2).

To jest KONFIGURACJA, nie kod obliczeń: tutaj zmieniamy, jakie statystyki liczą się dla
danej roli i z jaką wagą. Obliczenia są w app/algorithms/player_rating.py.

Jak czytać jedno kryterium:
    Criterion("interceptions", "Przechwyty", 0.15, per_ninety="defense.interceptions")
    - nazwa kryterium i opis po polsku (do wyjaśnienia oceny w aplikacji),
    - waga (wagi jednej roli sumują się do 1),
    - jak policzyć wartość:
        per_ninety="tabela.kolumna"  -> kolumna / minuty * 90 (tabela bez przedrostka stats_),
        ratio=(("tabela.licznik",), ("tabela.mianownik",)) -> licznik / mianownik (np. celność podań);
              gdy w nawiasie jest kilka kolumn, są sumowane (np. główki wygrane + przegrane),
    - higher_is_better=False – dla statystyk, gdzie mniej znaczy lepiej (np. straty piłki).

PROPOZYCJA WAG z 9.12.2026 – do zatwierdzenia przez autora pracy (wagi są jawne i można je zmienić).
Siła lig jest pominięta (decyzja 9.12.2026) – porównanie obejmuje 5 lig razem.
"""
from dataclasses import dataclass

# Minimalna liczba minut, od której zawodnik dostaje ocenę (ten sam próg co w zbiorze do modelu)
RATING_MINIMUM_MINUTES = 900


@dataclass(frozen=True)
class Criterion:
    name: str
    label: str
    weight: float
    per_ninety: str | None = None                                # "tabela.kolumna"
    ratio: tuple[tuple[str, ...], tuple[str, ...]] | None = None  # (licznik, mianownik) – sumy kolumn
    higher_is_better: bool = True


# Często używane kryteria
PASS_COMPLETION = dict(ratio=(("passing.passes_completed",), ("passing.passes_attempted",)))
AERIAL_SUCCESS = dict(ratio=(("miscellaneous.aerials_won",), ("miscellaneous.aerials_won", "miscellaneous.aerials_lost")))

RATING_CRITERIA: dict[str, list[Criterion]] = {
    "GK": [
        Criterion("save_percentage", "Skuteczność obron (obronione / celne strzały)", 0.30,
                  ratio=(("goalkeeping.saves",), ("goalkeeping.shots_on_target_against",))),
        Criterion("goals_prevented", "Gole uratowane ponad oczekiwania (PSxG − stracone) / 90", 0.30,
                  per_ninety="goalkeeping_advanced.post_shot_xg_minus_ga"),
        Criterion("crosses_stopped", "Przechwycone dośrodkowania (%)", 0.15,
                  ratio=(("goalkeeping_advanced.crosses_stopped",), ("goalkeeping_advanced.crosses_faced",))),
        Criterion("sweeper_actions", "Interwencje poza polem karnym / 90", 0.10,
                  per_ninety="goalkeeping_advanced.defensive_actions_outside_penalty_area"),
        Criterion("long_pass_completion", "Celność długich podań (%)", 0.15,
                  ratio=(("goalkeeping_advanced.passes_completed_plus_40_yards",), ("goalkeeping_advanced.passes_attempted_plus_40_yards",))),
    ],
    "CB": [
        Criterion("tackles_won", "Wygrane odbiory / 90", 0.10, per_ninety="defense.tackles_won"),
        Criterion("interceptions", "Przechwyty / 90", 0.15, per_ninety="defense.interceptions"),
        Criterion("blocks", "Bloki / 90", 0.10, per_ninety="defense.blocks"),
        Criterion("clearances", "Wybicia / 90", 0.15, per_ninety="defense.clearances"),
        Criterion("aerial_success", "Wygrane pojedynki główkowe (%)", 0.20, **AERIAL_SUCCESS),
        Criterion("pass_completion", "Celność podań (%)", 0.10, **PASS_COMPLETION),
        Criterion("progressive_passes", "Podania progresywne / 90", 0.15, per_ninety="standard.progressive_passes"),
        Criterion("errors", "Błędy prowadzące do strzału / 90", 0.05, per_ninety="defense.errors",
                  higher_is_better=False),
    ],
    "FB": [  # boczni obrońcy: LB i RB (patrz ROLE_CRITERIA_GROUP)
        Criterion("tackles_won", "Wygrane odbiory / 90", 0.15, per_ninety="defense.tackles_won"),
        Criterion("interceptions", "Przechwyty / 90", 0.15, per_ninety="defense.interceptions"),
        Criterion("progressive_carries", "Prowadzenia progresywne / 90", 0.15, per_ninety="standard.progressive_carries"),
        Criterion("progressive_passes", "Podania progresywne / 90", 0.15, per_ninety="standard.progressive_passes"),
        Criterion("crosses_into_penalty_area", "Dośrodkowania w pole karne / 90", 0.10,
                  per_ninety="passing.crosses_into_penalty_area"),
        Criterion("expected_assists", "Oczekiwane asysty (xAG) / 90", 0.15, per_ninety="standard.xag"),
        Criterion("successful_take_ons", "Udane dryblingi / 90", 0.05, per_ninety="possession.take_ons_successful"),
        Criterion("dispossessed", "Straty piłki / 90", 0.10, per_ninety="possession.dispossessed",
                  higher_is_better=False),
    ],
    "DM": [
        Criterion("tackles_won", "Wygrane odbiory / 90", 0.15, per_ninety="defense.tackles_won"),
        Criterion("interceptions", "Przechwyty / 90", 0.20, per_ninety="defense.interceptions"),
        Criterion("ball_recoveries", "Odzyskane piłki / 90", 0.15, per_ninety="miscellaneous.ball_recoveries"),
        Criterion("pass_completion", "Celność podań (%)", 0.15, **PASS_COMPLETION),
        Criterion("progressive_passes", "Podania progresywne / 90", 0.20, per_ninety="standard.progressive_passes"),
        Criterion("dispossessed", "Straty piłki / 90", 0.15, per_ninety="possession.dispossessed",
                  higher_is_better=False),
    ],
    "CM": [
        Criterion("progressive_passes", "Podania progresywne / 90", 0.20, per_ninety="standard.progressive_passes"),
        Criterion("passes_into_final_third", "Podania w ostatnią tercję / 90", 0.15,
                  per_ninety="passing.passes_into_final_third"),
        Criterion("pass_completion", "Celność podań (%)", 0.15, **PASS_COMPLETION),
        Criterion("key_passes", "Kluczowe podania / 90", 0.10, per_ninety="passing.key_passes"),
        Criterion("expected_assists", "Oczekiwane asysty (xAG) / 90", 0.10, per_ninety="standard.xag"),
        Criterion("tackles_interceptions", "Odbiory + przechwyty / 90", 0.15,
                  per_ninety="defense.tackles_interceptions"),
        Criterion("progressive_carries", "Prowadzenia progresywne / 90", 0.15, per_ninety="standard.progressive_carries"),
    ],
    "AM": [
        Criterion("expected_assists", "Oczekiwane asysty (xAG) / 90", 0.20, per_ninety="standard.xag"),
        Criterion("key_passes", "Kluczowe podania / 90", 0.15, per_ninety="passing.key_passes"),
        Criterion("shot_creating_actions", "Akcje prowadzące do strzału / 90", 0.20,
                  per_ninety="shot_creation.shot_creating_actions"),
        Criterion("non_penalty_xg", "Oczekiwane gole bez karnych (npxG) / 90", 0.15, per_ninety="standard.non_penalty_xg"),
        Criterion("passes_into_penalty_area", "Podania w pole karne / 90", 0.10,
                  per_ninety="passing.passes_into_penalty_area"),
        Criterion("successful_take_ons", "Udane dryblingi / 90", 0.10, per_ninety="possession.take_ons_successful"),
        Criterion("progressive_passes_received", "Przyjęte podania progresywne / 90", 0.10,
                  per_ninety="standard.progressive_passes_received"),
    ],
    "W": [  # skrzydłowi: LW i RW
        Criterion("non_penalty_xg", "Oczekiwane gole bez karnych (npxG) / 90", 0.20, per_ninety="standard.non_penalty_xg"),
        Criterion("expected_assists", "Oczekiwane asysty (xAG) / 90", 0.15, per_ninety="standard.xag"),
        Criterion("shot_creating_actions", "Akcje prowadzące do strzału / 90", 0.15,
                  per_ninety="shot_creation.shot_creating_actions"),
        Criterion("successful_take_ons", "Udane dryblingi / 90", 0.15, per_ninety="possession.take_ons_successful"),
        Criterion("progressive_carries", "Prowadzenia progresywne / 90", 0.15, per_ninety="standard.progressive_carries"),
        Criterion("passes_into_penalty_area", "Podania w pole karne / 90", 0.10,
                  per_ninety="passing.passes_into_penalty_area"),
        Criterion("progressive_passes_received", "Przyjęte podania progresywne / 90", 0.10,
                  per_ninety="standard.progressive_passes_received"),
    ],
    "ST": [
        Criterion("non_penalty_goals", "Gole bez karnych / 90", 0.20, per_ninety="standard.non_penalty_goals"),
        Criterion("non_penalty_xg", "Oczekiwane gole bez karnych (npxG) / 90", 0.25, per_ninety="standard.non_penalty_xg"),
        Criterion("shots_on_target", "Celne strzały / 90", 0.10, per_ninety="shooting.shots_on_target"),
        Criterion("expected_assists", "Oczekiwane asysty (xAG) / 90", 0.10, per_ninety="standard.xag"),
        Criterion("shot_creating_actions", "Akcje prowadzące do strzału / 90", 0.10,
                  per_ninety="shot_creation.shot_creating_actions"),
        Criterion("aerials_won", "Wygrane pojedynki główkowe / 90", 0.10, per_ninety="miscellaneous.aerials_won"),
        Criterion("progressive_passes_received", "Przyjęte podania progresywne / 90", 0.15,
                  per_ninety="standard.progressive_passes_received"),
    ],
}

# Rola do porównań (roles.comparison_role_code) -> zestaw kryteriów.
# Lewi i prawi grają tak samo, więc mają wspólne kryteria; porównujemy ich jednak osobno w swojej roli.
ROLE_CRITERIA_GROUP = {
    "GK": "GK", "CB": "CB", "LB": "FB", "RB": "FB", "DM": "DM", "CM": "CM",
    "AM": "AM", "LW": "W", "RW": "W", "ST": "ST",
}
