"""Schematy API (Pydantic): dokładny format danych o zawodnikach zwracanych przez API.

Nazwy pól są takie same jak kolumny w bazie (np. `market_value_eur`), żeby jedna nazwa
znaczyła to samo w bazie, w API i we frontendzie.
"""
from pydantic import BaseModel


class PlayerSeasonSummary(BaseModel):
    """Jeden wiersz wyszukiwarki: zawodnik w klubie w sezonie."""
    player_season_id: int
    player_id: int
    full_name: str
    birth_year: int
    nationality_code: str | None
    role_code: str | None
    comparison_role_code: str | None
    position_group: str | None
    season_id: int
    season_label: str
    club_id: int
    club_name: str
    competition_id: str
    competition_name: str
    age: int | None
    fbref_position: str | None
    matches_played: int | None
    starts: int | None
    minutes: int
    market_value_eur: int | None      # ostatnia wycena w sezonie (None = brak wyceny)
    valuation_date: str | None
    clubs_in_season: int              # w ilu klubach zawodnik grał w tym sezonie
    is_main_club_in_season: bool      # klub, w którym zagrał najwięcej minut
    rating: float | None = None       # ocena z modelu 0–100 (min. 900 minut; None = brak oceny)


class PlayerSeasonPage(BaseModel):
    """Strona wyników wyszukiwania (lista jest dzielona na strony)."""
    total: int                         # ile wierszy spełnia filtry (wszystkie strony)
    limit: int
    offset: int
    items: list[PlayerSeasonSummary]


class MarketValuePoint(BaseModel):
    """Jedna wycena z historii zawodnika."""
    valuation_date: str
    season_id: int
    market_value_eur: int
    club_name_at_valuation: str | None


class PlayerProfile(BaseModel):
    """Profil zawodnika: dane osobowe, rola, wszystkie sezony i historia wyceny."""
    player_id: int
    full_name: str
    first_name: str | None
    last_name: str | None
    date_of_birth: str | None
    birth_year: int
    nationality_code: str | None
    nationality_name: str | None
    citizenship_country_code: str | None
    citizenship_name: str | None
    transfermarkt_position: str | None
    role_code: str | None
    role_name_polish: str | None
    position_group: str | None
    comparison_role_code: str | None
    current_market_value_eur: int | None   # ostatnia znana wycena
    seasons: list[PlayerSeasonSummary]
    market_values: list[MarketValuePoint]


class PlayerSeasonStatistics(BaseModel):
    """Statystyki zawodnika w jednym klubie i sezonie, pogrupowane według tabel FBref."""
    player_season_id: int
    season_id: int
    season_label: str
    club_id: int
    club_name: str
    competition_name: str
    matches_played: int | None
    starts: int | None
    minutes: int
    statistics: dict[str, dict[str, float | int | None]]   # np. {"standard": {"goals": 10, ...}}
