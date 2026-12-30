# Elevenfold

[🇵🇱 Polski](README.md) · 🇬🇧 English

**An intelligent decision support system for football transfers and tactics.** It is the practical part of my
master's thesis, *"Design and implementation of an intelligent decision support system for transfer and tactical
decisions in football using data analysis and optimization algorithms"*.

Elevenfold analyses player data from Europe's top 5 leagues (Premier League, LaLiga, Serie A, Bundesliga, Ligue 1;
seasons 2018/19–2024/25). It rates every player with a transparent model (percentiles within role and season,
weighted sum) and searches for the best transfers within a budget. Seven methods solve exactly the same problem:
integer programming (solver), a greedy algorithm, a genetic algorithm, simulated annealing and 3 baseline methods.

**Author:** Łukasz Rychwalski · master's thesis in Computer Science, University of Humanities and Economics in Lodz (AHE Łódź)

## About the project

Elevenfold is a **research project**, built as the practical part of my master's thesis in computer science.
It has two goals:
1. **Research:** test whether an optimization model solved by algorithms gives better transfer recommendations
   than simple selection methods (three hypotheses, experiments with statistical tests).
2. **Practical:** show my skills in building a complete application, from data preparation through the database,
   mathematical model and algorithms to the API server, user interface and tests.

The documentation inside the repository (`docs/`, code comments) is written in Polish. Names in the code are in English.

## Data

**Where the data comes from.** I downloaded both datasets from Kaggle. Both are licensed **CC0 (public domain)**:

| Dataset | Kaggle account | What I used | Link |
|---|---|---|---|
| **Football Data from Transfermarkt** | davidcariboo | players, clubs, market value history, transfers | [kaggle.com/datasets/davidcariboo/player-scores](https://www.kaggle.com/datasets/davidcariboo/player-scores) |
| **Football Data Warehouse** | conalhenderson | 11 match statistics tables from **FBref** (5 leagues, 2018/19–2024/25) | [kaggle.com/datasets/conalhenderson/football-data-warehouse](https://www.kaggle.com/datasets/conalhenderson/football-data-warehouse) |

The original sources of the data are [Transfermarkt](https://www.transfermarkt.com) and [FBref](https://fbref.com).

**What I did with the data.** I cleaned and joined both datasets myself in 8 Jupyter notebooks:
- I selected the columns I needed and checked missing values, duplicates and data types.
- I mapped positions to 13 roles (GK, CB, LB, … ST) and unified country codes.
- A player's price in a season is his last Transfermarkt valuation in that season.
- Statistics are converted to per-90-minute values, and a player needs 900 minutes in a season to get a rating.
- I matched players across both sources by name, birth year, club and season, handling diacritics and
  abbreviations. 98.1% of players were matched, covering 99.9% of minutes played. Uncertain cases were left
  unmatched, and 21 matches were decided by hand with a written reason.

**How my database was built.** It was built entirely from the two Kaggle datasets listed above:

```
Kaggle: Transfermarkt + Football Data Warehouse (FBref)
   → my cleaning and matching (8 Jupyter notebooks)
   → cleaned CSV files
   → import with scripts/import_data/import_cleaned_data.py
   → SQLite database data/database/elevenfold.sqlite
```

**Database included.** The ready-made file [`data/database/elevenfold.sqlite`](data/database/elevenfold.sqlite)
(20 MB) is in the repository. It has 28 tables, about 19,000 "player at a club in a season" rows and about 105,000
valuations, which is enough to run the app straight away. Raw and cleaned CSV files are not included; you can
download them from the links above.

## Screenshots

All screenshots are in [`docs/screenshots/`](docs/screenshots/). The interface is in Polish.

**Office (Gabinet):** club overview, strength by line and a pitch with player circles.
![Office](docs/screenshots/01_gabinet.png)

**Player database:** a "scout board" with a ranking and a quick preview with a verdict.
![Player database](docs/screenshots/03_baza_zawodnikow.png)

**Player profile:** career, the rating broken down into criteria, and market value.
![Player profile](docs/screenshots/04_profil_zawodnika.png)

**Optimization result:** whom to buy, whom they replace, and how the 7 methods compared.
![Optimization result](docs/screenshots/09_wynik_optymalizacji.png)

## Key numbers

| Part | Status |
|---|---|
| Data | Transfermarkt + FBref: 19,270 "player at a club in a season" rows; 10,445 in the model dataset (≥ 900 minutes) |
| Database | SQLite: 28 tables, 2 views (`backend/app/database/schema.sql`) |
| Backend | FastAPI, 25 REST endpoints (`docs/api/api_endpoints.md`) |
| Frontend | React + Vite, 9 screens |
| Algorithms | 4 optimization methods, linear relaxation and 3 baselines (`backend/app/algorithms/optimization/`) |
| Tests | 223 automated tests: algorithm correctness checked against exhaustive search on small instances, plus API, data and system tests |
| Experiments | thesis chapter 5: `scripts/experiments/`, results in `docs/experiments/experiments.md` |

## Screens

| Screen | What it does |
|---|---|
| **Office** (Gabinet) | club overview: starting XI strength, strength by line, staff tasks, pitch with player circles (2D or 3D), "the move that helps most" |
| **News** | club news generated from the data (weakest spot, missing backup, opportunities) |
| **Player database** | "scout board": search, filter pills, ranking with a rating bar, quick preview with a scout verdict |
| **Player profile** | verdict, career as season circles, how the rating was built (percentiles, weights, adjustments), market value, statistics |
| **Comparison** | percentiles of up to 4 players side by side |
| **Squad builder** | tactics board, 14 formations, trying players from the market |
| **Tactics** | click = player statistics, drag = swap, "Where can he play" map with a position assistant |
| **Optimization** | verdict "buy N players for X", "out → in" swap board, algorithm map (quality vs time), formation comparison |
| **Scenarios** | saved optimization runs |

The ring colour of a player circle shows the points the player brings in that position:
- gold: 75 and above;
- silver: 60–74;
- bronze: below 60;
- red: the player can't play in that position (0 points).

All calculations run in the Python backend. The frontend only displays results from the API.

## Tech stack

- **Backend:** Python, pandas, FastAPI, Pydantic, SQLite, PuLP with the HiGHS solver, SciPy, matplotlib, pytest
- **Frontend:** React, Vite, React Router, lucide-react, three.js

## Running the app

Requirements: macOS or Linux, Python 3.15 and Node.js. The database is already in the repository.

**First run (once):**
```bash
python3.15 -m venv backend/.venv
```
```bash
backend/.venv/bin/pip install -r backend/requirements.txt
```
```bash
cd frontend && npm install
```
Building the database from scratch from the cleaned CSV files is optional: run
`scripts/import_data/copy_cleaned_data.py`, then `scripts/import_data/import_cleaned_data.py`
(described in `docs/database/data_import.md`).

**Every day, in two terminal windows:**
```bash
cd backend && .venv/bin/uvicorn app.main:app --port 8000
```
```bash
cd frontend && npm run dev
```
The app runs at http://localhost:5173, and the API docs at http://127.0.0.1:8000/docs.

**Tests (backend and frontend build, about 5 minutes):**
```bash
bash scripts/checks/check_all.sh
```

**Thesis experiments:**
```bash
backend/.venv/bin/python scripts/experiments/run_experiments.py --plan full
```

## Repository structure

| Folder | Contents |
|---|---|
| `backend/` | database access, rating model, algorithms, API (Python, FastAPI) |
| `frontend/` | user interface (React, Vite) |
| `scripts/` | database build, data import, experiments, charts, full test run |
| `data/` | the `elevenfold.sqlite` database (included); cleaned CSV files and experiment results stay local |
| `docs/` | technical documentation, thesis materials and screenshots (`docs/screenshots/`), in Polish |

## Limitations

The output is a recommendation based on data and the model's assumptions, not certain sporting truth.
The main limitations are:
- the 2024/25 season is incomplete;
- FBref is missing goalkeeper data for 2022/23;
- the player's price is the Transfermarkt valuation.

They are described in `docs/next_steps.md` and in the thesis.
