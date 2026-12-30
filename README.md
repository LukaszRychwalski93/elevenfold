# Elevenfold

🇵🇱 Polski · [🇬🇧 English](README.en.md)

**Inteligentny system wspomagania decyzji transferowych i taktycznych w piłce nożnej** – część praktyczna
pracy magisterskiej „Projekt i implementacja inteligentnego systemu wspomagania decyzji transferowych
i taktycznych w piłce nożnej z wykorzystaniem analizy danych i algorytmów optymalizacyjnych”.

Elevenfold analizuje dane zawodników 5 najsilniejszych lig Europy (Premier League, LaLiga, Serie A, Bundesliga,
Ligue 1; sezony 2018/19–2024/25), ocenia każdego zawodnika jawnym modelem (percentyle w roli i sezonie, suma ważona)
i szuka najlepszych transferów w budżecie. Robi to siedmioma metodami, które rozwiązują dokładnie to samo zadanie:
programowanie całkowitoliczbowe (solver), algorytm zachłanny, genetyczny, symulowane wyżarzanie i 3 metody bazowe.

**Autor:** Łukasz Rychwalski · praca magisterska, kierunek Informatyka, Akademia Humanistyczno-Ekonomiczna w Łodzi

## O projekcie

Elevenfold to **projekt naukowy** – część praktyczna mojej pracy magisterskiej z informatyki. Ma dwa cele:
1. **badawczy** – sprawdzić, czy model optymalizacyjny rozwiązywany algorytmami daje lepsze rekomendacje
   transferowe niż proste metody wyboru (trzy hipotezy, eksperymenty z testami statystycznymi),
2. **praktyczny** – pokazać moje umiejętności w budowaniu kompletnej aplikacji: od przygotowania danych,
   przez bazę danych, model matematyczny i algorytmy, po serwer API, interfejs użytkownika i testy.

## Dane

**Skąd pochodzą dane** – oba zbiory pobrałem z serwisu Kaggle (licencja obu: **CC0 – domena publiczna**):

| Zbiór | Konto na Kaggle | Co z niego wziąłem | Link |
|---|---|---|---|
| **Football Data from Transfermarkt** | davidcariboo | zawodnicy, kluby, historia wartości rynkowych, transfery | [kaggle.com/datasets/davidcariboo/player-scores](https://www.kaggle.com/datasets/davidcariboo/player-scores) |
| **Football Data Warehouse** | conalhenderson | 11 tabel statystyk meczowych z **FBref** (5 lig, sezony 2018/19–2024/25) | [kaggle.com/datasets/conalhenderson/football-data-warehouse](https://www.kaggle.com/datasets/conalhenderson/football-data-warehouse) |

Pierwotnymi źródłami danych są serwisy [Transfermarkt](https://www.transfermarkt.com) i [FBref](https://fbref.com).

**Co zrobiłem z danymi** – samodzielnie oczyściłem i połączyłem oba zbiory (8 notatników Jupyter):
- wybór potrzebnych kolumn, kontrola braków, duplikatów i typów danych,
- ujednolicenie pozycji do 13 ról (GK, CB, LB, … ST) i kodów krajów,
- cena zawodnika w sezonie = ostatnia wycena Transfermarkt w tym sezonie,
- statystyki przeliczone na 90 minut, próg 900 minut w sezonie dla oceny,
- łączenie zawodników z obu źródeł po imieniu i nazwisku, roku urodzenia, klubie i sezonie
  (z uwzględnieniem znaków diakrytycznych i skrótów) – połączono **98,1% zawodników (99,9% rozegranych minut)**;
  niepewnych przypadków nie łączyłem, 21 decyzji podjąłem ręcznie z uzasadnieniem.

**Jak powstała moja baza danych** – w całości z dwóch zbiorów z Kaggle podanych wyżej:

```
Kaggle: Transfermarkt + Football Data Warehouse (FBref)
   → moje oczyszczanie i łączenie danych (8 notatników Jupyter)
   → oczyszczone pliki CSV
   → import skryptem scripts/import_data/import_cleaned_data.py
   → baza SQLite data/database/elevenfold.sqlite
```

**Baza danych w repozytorium** – gotowy plik [`data/database/elevenfold.sqlite`](data/database/elevenfold.sqlite) (20 MB):
28 tabel, ok. 19 tys. wierszy „zawodnik w klubie w sezonie” i ok. 105 tys. wycen. Wystarczy, żeby od razu uruchomić
aplikację. Surowych i oczyszczonych plików CSV w repozytorium nie ma (można je pobrać z linków powyżej).

## Zrzuty ekranów

Wszystkie zrzuty: folder [`docs/screenshots/`](docs/screenshots/).

**Gabinet** – stan klubu, siła formacji i boisko z kółkami zawodników
![Gabinet](docs/screenshots/01_gabinet.png)

**Baza zawodników** – „tablica skauta”: ranking i szybki podgląd z werdyktem
![Baza zawodników](docs/screenshots/03_baza_zawodnikow.png)

**Profil zawodnika** – kariera, rozbicie oceny na kryteria, wartość rynkowa
![Profil zawodnika](docs/screenshots/04_profil_zawodnika.png)

**Wynik optymalizacji** – kogo kupić, kogo zastąpić i jak poradziło sobie 7 metod
![Wynik optymalizacji](docs/screenshots/09_wynik_optymalizacji.png)

## Najważniejsze liczby (28.12.2026)

| Część | Stan |
|---|---|
| Dane | Transfermarkt + FBref; 19 270 wierszy „zawodnik w klubie w sezonie”, 10 445 w zbiorze do modelu (≥ 900 minut) |
| Baza | SQLite: 28 tabel, 2 widoki (`backend/app/database/schema.sql`) |
| Backend | FastAPI, 25 endpointów REST (`docs/api/api_endpoints.md`) |
| Frontend | React + Vite, 9 ekranów w stylu „Arena” (paleta „Murawa nocą”) |
| Algorytmy | 4 optymalizacyjne + relaksacja liniowa + 3 bazowe (`backend/app/algorithms/optimization/`) |
| Testy | 223 testy (poprawność algorytmów na małych zadaniach z przeglądem zupełnym, API, dane, system) |
| Eksperymenty | rozdział 5 pracy: `scripts/experiments/`, wyniki w `docs/experiments/experiments.md` |

## Ekrany aplikacji

| Ekran | Co robi |
|---|---|
| **Gabinet** | stan klubu: siła wyjściowej XI, siła linii, zadania sztabu, boisko z kółkami zawodników (2D lub 3D), „ruch, który da najwięcej” |
| **News** | wiadomości klubu wygenerowane z danych (najsłabszy punkt, brak zmiennika, okazje) |
| **Baza zawodników** | „tablica skauta”: wyszukiwanie, filtry-pigułki, ranking z paskiem oceny, szybki podgląd z werdyktem skauta |
| **Profil zawodnika** | werdykt, kariera jako kółka sezonów, skąd ocena (percentyle, wagi, korekty), wartość rynkowa, statystyki |
| **Porównywarka** | percentyle do 4 zawodników obok siebie |
| **Budowanie składu** | tablica taktyczna, 14 formacji, przymierzanie zawodników z rynku |
| **Taktyka** | kliknięcie = statystyki zawodnika, przeciąganie = zmiana, mapa „Gdzie zagra” z asystentem pozycji |
| **Optymalizacja** | werdykt „kup N zawodników za X”, tablica zmian „schodzi → wchodzi”, mapa algorytmów (jakość ↔ czas), porównanie formacji |
| **Scenariusze** | zapisane uruchomienia optymalizacji do porównania |

Kolor obręczy kółka zawodnika = punkty na pozycji: złota 75+, srebrna 60–74, brązowa poniżej 60,
czerwona – pozycja obca (0 pkt). Wszystkie obliczenia robi backend w Pythonie; frontend tylko wyświetla wyniki z API.

## Uruchomienie

Wymagania: macOS / Linux, Python 3.15, Node.js (np. przez nvm). Baza danych jest już w repozytorium.

**Pierwsze uruchomienie (raz):**
```bash
python3.15 -m venv backend/.venv
```
```bash
backend/.venv/bin/pip install -r backend/requirements.txt
```
```bash
cd frontend && npm install
```
(Opcjonalnie – budowa bazy od zera z oczyszczonych plików CSV: `scripts/import_data/copy_cleaned_data.py`,
potem `scripts/import_data/import_cleaned_data.py`; opis w `docs/database/data_import.md`.)

**Codzienne uruchomienie – dwa okna terminala:**
```bash
cd backend && .venv/bin/uvicorn app.main:app --port 8000
```
```bash
cd frontend && npm run dev
```
Aplikacja: http://localhost:5173 · dokumentacja API: http://127.0.0.1:8000/docs · zatrzymanie: Ctrl + C w każdym oknie.

**Testy (backend + budowa frontendu, ok. 5 minut):**
```bash
bash scripts/checks/check_all.sh
```

**Eksperymenty do rozdziału 5:**
```bash
backend/.venv/bin/python scripts/experiments/run_experiments.py --plan full
```

## Struktura

| Folder | Zawartość |
|---|---|
| `backend/` | baza, model oceny, algorytmy, API (Python, FastAPI) – `backend/README.md` |
| `frontend/` | interfejs (React, Vite) – `frontend/README.md` |
| `scripts/` | budowa bazy, import, eksperymenty, wykresy, testy całości |
| `data/` | baza danych `elevenfold.sqlite` (w repozytorium); oczyszczone CSV i wyniki eksperymentów – tylko lokalnie |
| `docs/` | dokumentacja techniczna, materiały do pracy, zrzuty ekranów (`docs/screenshots/`) |

## Dokumentacja

- `docs/project_history.md` – cała historia projektu od początku, etap po etapie,
- `docs/thesis_guide.md` – przewodnik do pisania pracy: rozdział po rozdziale, co napisać i skąd wziąć materiał,
- `docs/next_steps.md` – co zostało do zrobienia,
- architektura `docs/architecture/architecture.md` · baza `docs/database/database_design.md`, `docs/database/erd.md`
  · import `docs/database/data_import.md` · API `docs/api/api_endpoints.md` · model `docs/model/mathematical_model.md`
  · eksperymenty `docs/experiments/experiments.md` · słownik zmiennych `docs/data_dictionary/data_dictionary.md`
  · wygląd `docs/design/README.md`.

## Ograniczenia

Wynik aplikacji to rekomendacja oparta na danych i założeniach modelu, a nie pewna prawda sportowa.
Najważniejsze ograniczenia (m.in. niepełny sezon 2024/25, braki danych bramkarzy 2022/23 w FBref, cena = wycena
Transfermarkt) są opisane w `docs/next_steps.md` i w pracy.
