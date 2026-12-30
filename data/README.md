# data – dane aplikacji

W repozytorium jest **tylko baza `database/elevenfold.sqlite`** (decyzja autora 28.12.2026). Oczyszczone pliki CSV
i wyniki eksperymentów zostają lokalnie (zasady w `.gitignore`).

| Folder | Co zawiera | Skąd |
|---|---|---|
| `raw/` | – (surowe dane trzymamy poza projektem) | opis w `raw/README.md` |
| `processed/` | oczyszczone pliki CSV – wejście do importu | kopiowane skryptem `scripts/import_data/copy_cleaned_data.py` |
| `database/` | plik bazy `elevenfold.sqlite` | budowany skryptem `scripts/import_data/import_cleaned_data.py` |

Zasada: surowe dane tylko do odczytu, a każdy plik w `processed/` i `database/` można
odtworzyć skryptem.
