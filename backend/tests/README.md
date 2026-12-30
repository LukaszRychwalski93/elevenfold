# tests – testy backendu (pytest)

Uruchomienie (w folderze `backend`): `.venv/bin/python -m pytest`

| Plik | Co sprawdza |
|---|---|
| `conftest.py` | wspólne przygotowanie: tymczasowa baza zbudowana od zera na potrzeby testów |
| `test_database_schema.py` | czy baza powstaje od zera: tabele, klucze obce, indeksy, widoki, dane słownikowe |
| `test_data_import.py` | czy import przenosi dane w całości (liczby rekordów zgodne z plikami) |
| `test_data_integrity.py` | integralność: brak osieroconych rekordów, unikalność, znane przykłady (np. cena Mbappé) |

Rozdział pracy: 4.6 (testy poprawności).
