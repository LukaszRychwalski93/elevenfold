# app – kod backendu

Podział na warstwy – każda ma jedno zadanie (zasada projektu: oddzielaj interfejs,
logikę biznesową, dostęp do danych i obliczenia). Kierunek zależności: `api` → `services` →
`repositories` → `database`.

| Folder | Warstwa | Co tu jest |
|---|---|---|
| `core/` | konfiguracja | ścieżki, parametry (np. próg minut) – jedno miejsce dla ustawień |
| `database/` | połączenie z bazą | schemat SQL (`schema.sql`) i funkcja otwierająca połączenie z SQLite |
| `models/` | modele danych | klasy opisujące rekordy z bazy (zawodnik, klub, sezon…) |
| `schemas/` | schematy API | struktury danych wysyłanych i przyjmowanych przez API (Pydantic) |
| `repositories/` | dostęp do danych | **jedyne** miejsce z zapytaniami SQL |
| `services/` | logika biznesowa | np. wyszukiwanie zawodników, ocena, budżet – bez SQL i bez HTTP |
| `api/routes/` | endpointy HTTP | adresy API (np. `GET /players`) – tylko przyjmują żądanie i wołają serwis |
| `algorithms/` | obliczenia | model oceny i algorytmy optymalizacyjne (działają też bez interfejsu) |
| `utils/` | narzędzia | małe funkcje pomocnicze używane w kilku miejscach |

Plik `main.py` (start aplikacji FastAPI) powstanie razem z pierwszymi endpointami.
