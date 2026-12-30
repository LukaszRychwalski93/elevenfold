"""Schematy API dla słowników (ligi, sezony, role, kluby) i podsumowania bazy."""
from pydantic import BaseModel


class Competition(BaseModel):
    competition_id: str
    competition_name: str
    country_code: str
    country_name: str


class Season(BaseModel):
    season_id: int                 # rok rozpoczęcia sezonu, np. 2023 = 2023/24
    season_label: str
    start_date: str
    end_date: str
    has_player_statistics: bool
    is_complete_in_data: bool      # False dla 2024/25 (dane niepełne)


class Role(BaseModel):
    role_code: str
    role_name: str
    role_name_polish: str
    position_group: str            # GK / DEF / MID / ATT
    comparison_role_code: str      # rola, w której porównujemy zawodnika


class Club(BaseModel):
    club_id: int
    club_name: str
    fbref_name: str | None
    competition_id: str | None     # liga w wybranym sezonie (None, gdy bez sezonu)


class DatabaseSummary(BaseModel):
    players: int
    player_seasons: int
    clubs: int
    competitions: int
    seasons_with_statistics: int
    player_valuations: int
    imported_at: str | None
