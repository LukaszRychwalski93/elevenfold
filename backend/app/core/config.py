"""Konfiguracja aplikacji: ścieżki do danych i bazy oraz parametry.

Wszystkie ścieżki są w jednym miejscu. Jeśli trzeba coś przenieść (np. bazę),
zmieniamy tylko ten plik albo zmienną środowiskową.
"""
import os
from pathlib import Path

# Folder główny projektu: .../elevenfold (ten plik leży w backend/app/core/)
PROJECT_ROOT = Path(__file__).resolve().parents[3]

DATA_DIRECTORY = PROJECT_ROOT / "data"
PROCESSED_DATA_DIRECTORY = DATA_DIRECTORY / "processed"
DATABASE_DIRECTORY = DATA_DIRECTORY / "database"

# Plik bazy SQLite. Można go podmienić zmienną środowiskową (np. w testach).
DATABASE_PATH = Path(os.environ.get("ELEVENFOLD_DATABASE_PATH", DATABASE_DIRECTORY / "elevenfold.sqlite"))

# Schemat bazy – jedyna definicja tabel, kolumn, kluczy i indeksów
DATABASE_SCHEMA_PATH = PROJECT_ROOT / "backend" / "app" / "database" / "schema.sql"

# Folder z danymi do pracy (surowe dane + notatniki czyszczące) – JEDYNE miejsce z tą ścieżką.
# Po przeniesieniu folderu zmień tylko tę linię (albo ustaw zmienną ELEVENFOLD_THESIS_DATA).
THESIS_DATA_DIRECTORY = Path(os.environ.get(
    "ELEVENFOLD_THESIS_DATA",
    Path.home() / "Desktop" / "Praca_Magisterska" / "dane_magisterka",
))
RAW_TRANSFERMARKT_DIRECTORY = THESIS_DATA_DIRECTORY / "transfermarket"   # surowe dane (tylko odczyt)

# Skąd kopiujemy oczyszczone dane (wynik notatników 01–08 w folderze cleaning_data)
CLEANED_DATA_SOURCE_DIRECTORY = Path(os.environ.get(
    "ELEVENFOLD_CLEANED_DATA_SOURCE",
    THESIS_DATA_DIRECTORY / "cleaning_data" / "output",
))

# Pliki oczyszczonych danych potrzebne do importu (kopiowane do data/processed/)
CLEANED_DATA_FILES = [
    "players_clean.csv",            # zawodnicy Transfermarkt (notatnik 01)
    "player_valuations_clean.csv",  # historia wycen (notatnik 02)
    "clubs_clean.csv",              # kluby Transfermarkt (notatnik 03)
    "citizenship_codes.csv",        # obywatelstwo -> kod kraju (notatnik 05)
    "club_map.csv",                 # nazwa klubu FBref -> nazwa Transfermarkt (notatnik 06)
    "player_season_dataset.csv",    # statystyki FBref + player_id (notatnik 07)
    "model_dataset.csv",            # zbiór do modelu (notatnik 08) – używany w testach jako kontrola
]

# PARAMETR MODELU: minimalna liczba minut zawodnika w klubie w sezonie (zatwierdzone 7.12.2026)
MODEL_MINIMUM_MINUTES = 900

# Adresy frontendu, które mogą pobierać dane z API (serwer deweloperski Vite)
FRONTEND_ORIGINS = os.environ.get(
    "ELEVENFOLD_FRONTEND_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
