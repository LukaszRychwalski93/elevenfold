# components – elementy używane na wielu ekranach

Komponent niczego nie liczy z modelu – dostaje gotowe liczby z API (przez ekran z `pages/` albo sam
pobiera dane serwisem z `services/`). Wygląd: styl „Arena” (`styles/global.css`, decyzja autora 27.12.2026).

| Plik | Co robi | Gdzie używany |
|---|---|---|
| `ArenaToken.jsx` | kółko zawodnika: obręcz złota 75+ / srebrna 60–74 / brązowa < 60 punktów na pozycji, czerwona przy pozycji obcej (0 pkt); duża wersja z percentylami | Gabinet, Taktyka, Optymalizacja, Scenariusze |
| `ArenaPitch.jsx` | pionowe boisko z kółkami; opcjonalnie przeciąganie, wersja mała (`compact`), znacznik NOWY przy transferze | Gabinet, Taktyka, Optymalizacja, Scenariusze |
| `Pitch.jsx` | proste boisko 2D (zapas dla widoku 3D, Budowanie składu) | Gabinet, Budowanie składu |
| `Pitch3D.jsx` | boisko 3D (three.js) – drugi widok w Gabinecie | Gabinet |
| `OptimizationResults.jsx` | wynik optymalizacji: werdykt, transfery „kto wchodzi → kogo zastępuje”, algorytmy na paskach | Optymalizacja, Scenariusze |
| `ExperimentSummary.jsx` | wyniki serii eksperymentów (rozdział 5) | Optymalizacja |
| `RatingBreakdown.jsx` | tabela: kryteria oceny, percentyl, waga, wkład (rozdział 3.4.2) | Profil zawodnika |
| `MethodChart.jsx` | „mapa algorytmów”: punkt = metoda, jakość (% najlepszego wyniku) ↔ czas działania (skala log.), strefa 98–100% | Optymalizacja, Scenariusze |
| `ScoutList.jsx` | ranking wyników wyszukiwarki: inicjały, pasek oceny w kolorze poziomu, cena (wariant B, 28.12.2026) | Baza zawodników |
| `PlayerPeek.jsx` | szybki podgląd zawodnika obok listy: kółko oceny, werdykt skauta, 5 najlepszych kryteriów w kółkach | Baza zawodników |
| `MarketValueChart.jsx` | wykres wartości rynkowej | Profil zawodnika |
| `SeasonStatistics.jsx` | statystyki zawodnika w sezonie | Profil zawodnika |
| `FormationPicker.jsx` | wybór formacji (14) | Budowanie składu, Taktyka |
| `ClubPicker.jsx` | okno wyboru „Mojego klubu” (klub, sezon, formacja) | układ strony |
| `PlayerAvatar.jsx`, `ScoreRing.jsx`, `RatingPill.jsx` | inicjały, pierścień i plakietka oceny | różne ekrany |
| `PageHeader.jsx`, `StatusState.jsx`, `Toast.jsx` | nagłówek ekranu, stany ładowania/błędu, komunikat | różne ekrany |

Nieużywane komponenty (AssistantTicker, BenchStrip, ClubSelector, LineStrengthPanel, PlayerPanel, PlayerTable,
TacticsPitch) usunięto 28.12.2026 za zgodą autora – zostały w historii Gita.
