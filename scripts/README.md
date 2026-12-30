# scripts – skrypty uruchamiane ręcznie

| Plik | Co robi |
|---|---|
| `database/create_database.py` | tworzy **pustą** bazę z `schema.sql` (tabele, klucze, indeksy, słowniki) |
| `import_data/copy_cleaned_data.py` | kopiuje oczyszczone CSV z `cleaning_data/output/` do `data/processed/` |
| `import_data/import_cleaned_data.py` | buduje bazę od zera i wczytuje do niej oczyszczone dane |
| `database/generate_data_dictionary.py` | generuje słownik zmiennych i diagram ERD ze schematu bazy |

Kolejność (z folderu głównego projektu):
1. `backend/.venv/bin/python scripts/import_data/copy_cleaned_data.py`
2. `backend/.venv/bin/python scripts/import_data/import_cleaned_data.py`
| `experiments/run_experiments.py` | uruchamia eksperymenty z rozdziału 5 i zapisuje wyniki do `data/experiments/` |
