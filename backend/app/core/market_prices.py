"""Ceny transferów na podstawie prawdziwych transakcji (decyzja 9.12.2026) – KONFIGURACJA.

Policzone skryptem scripts/analysis/realism_parameters.py z transfers.csv (Transfermarkt):
11 920 płatnych transferów 2018/19–2025, iloraz kwota transferu / wycena zawodnika.

Wniosek do pracy: dla zawodników droższych niż 20 mln € kwota transferu to typowo ok. 1,0 × wycena,
więc założenie modelu „cena = wycena” jest zgodne z danymi; rozrzut jest jednak duży (połowa
transferów mieści się w 0,75–1,2 × wycena), a tani zawodnicy bywają kupowani taniej (0,86×).

Zastosowanie w aplikacji:
- „cena realna” – przedział 1. kwartyl – 3. kwartyl (pokazywany przy transferze),
- scenariusz pesymistyczny – koszt = wycena × 3. kwartyl (klub przepłaca jak co czwarty kupujący),
- sprzedaż własnego zawodnika – przychód = wycena × mediana (typowa cena sprzedaży).
"""

# (wycena od, wycena do – None = bez górnej granicy, 1. kwartyl, mediana, 3. kwartyl)
FEE_TO_VALUATION = [
    (0, 5_000_000, 0.466, 0.857, 1.500),
    (5_000_000, 20_000_000, 0.625, 0.955, 1.333),
    (20_000_000, 50_000_000, 0.750, 1.000, 1.200),
    (50_000_000, None, 0.794, 1.012, 1.200),
]

PRICE_SCENARIOS = {"valuation": "cena = wycena (model bazowy)",
                   "pessimistic": "cena pesymistyczna = wycena × 3. kwartyl"}


def _bracket(valuation_eur: float) -> tuple:
    for bracket in FEE_TO_VALUATION:
        lower, upper = bracket[0], bracket[1]
        if valuation_eur >= lower and (upper is None or valuation_eur < upper):
            return bracket
    return FEE_TO_VALUATION[-1]


def price_range(valuation_eur: float) -> tuple[int, int, int]:
    """(niska, typowa, wysoka) cena transferu dla wyceny – kwartyle prawdziwych transakcji."""
    _, _, low, typical, high = _bracket(valuation_eur)
    return round(valuation_eur * low), round(valuation_eur * typical), round(valuation_eur * high)


def purchase_cost(valuation_eur: float, scenario: str = "valuation") -> int:
    if scenario not in PRICE_SCENARIOS:
        raise ValueError(f"Nieznany scenariusz cen: {scenario}")
    return round(valuation_eur) if scenario == "valuation" else price_range(valuation_eur)[2]


def sale_value(valuation_eur: float | None) -> int:
    """Typowa kwota ze sprzedaży zawodnika (mediana kwota/wycena)."""
    if not valuation_eur or valuation_eur <= 0:
        return 0
    return price_range(valuation_eur)[1]
