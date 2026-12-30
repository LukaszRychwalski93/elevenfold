"""Przydatność zawodnika na pozycji innej niż jego własna (model – decyzja A, zaakceptowana 9.12.2026).

Wynik zawodnika na pozycji = ocena zawodnika × przydatność (a_{p,s} w modelu).
Role to role do porównań (roles.comparison_role_code), np. LM w formacji 4-4-2 traktujemy jak LW.
Pary nie wymienione poniżej mają przydatność 0 (zawodnik nie może tam grać); bramkarz gra tylko w bramce.
"""

SAME_ROLE = 1.0        # zawodnik na swojej pozycji
MIRRORED_ROLE = 0.9    # ta sama rola po drugiej stronie boiska
ADJACENT_ROLE = 0.8    # pozycja sąsiednia

MIRRORED_ROLES = [("LB", "RB"), ("LW", "RW")]
ADJACENT_ROLES = [
    ("DM", "CM"), ("CM", "AM"),
    ("AM", "LW"), ("AM", "RW"),
    ("LW", "ST"), ("RW", "ST"),
    ("CB", "DM"), ("LB", "CB"), ("RB", "CB"),
]


def build_suitability_table() -> dict[tuple[str, str], float]:
    """Tabela (rola zawodnika, rola pozycji) -> przydatność; obie strony par (A->B i B->A)."""
    table = {}
    for roles, value in ((MIRRORED_ROLES, MIRRORED_ROLE), (ADJACENT_ROLES, ADJACENT_ROLE)):
        for first, second in roles:
            table[(first, second)] = value
            table[(second, first)] = value
    return table


SUITABILITY_TABLE = build_suitability_table()


def position_suitability(player_role: str, slot_role: str) -> float:
    """Przydatność zawodnika o roli `player_role` na pozycji `slot_role` (0–1)."""
    if player_role == slot_role:
        return SAME_ROLE
    return SUITABILITY_TABLE.get((player_role, slot_role), 0.0)
