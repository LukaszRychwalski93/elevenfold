# Przewodnik do pisania pracy magisterskiej

Dopasowany do spisu treści zatwierdzonego przez promotora
(`~/Desktop/Praca_Magisterska/Spis Tresci/Łukasz Rychwalski poprawiony spis_tresci_.pdf`).

Temat: *Projekt i implementacja inteligentnego systemu wspomagania decyzji transferowych
i taktycznych w piłce nożnej z wykorzystaniem analizy danych i algorytmów optymalizacyjnych.*

Stan na 28.12.2026: **aplikacja w wersji ostatecznej** – kod, eksperymenty i dokumentacja skończone;
zostało pisanie tekstu i zrzuty ekranów (lista na końcu pliku).

Przy każdym podrozdziale: **stan**, **co napisać**, **skąd wziąć materiał**.
- ✅ **gotowe do opisania** – praca w kodzie skończona, materiał kompletny,
- 📚 **teoria** – z literatury, nie zależy od kodu (możesz pisać od razu),
- ⚠️ **uwaga** – decyzja autora, którą trzeba w tekście krótko uzasadnić.

Wyniki eksperymentów: `~/Projects/elevenfold/data/experiments/2026-12-09_21-03-46_full/`
(w nim `charts/` – 4 wykresy PNG gotowe do wklejenia). Liczby i proponowane rozstrzygnięcie hipotez:
`docs/experiments/experiments.md`, sekcja „Wyniki – model z korektami oceny i rozszerzeniami”.

---

## ✅ Decyzje ostateczne (28.12.2026)

Promotor: oddać całą pracę po ukończeniu – bez wcześniejszych uzgodnień. Poniższe sprawy rozstrzygnął autor;
w tekście każdą krótko uzasadnij (podane niżej), żeby recenzent widział, że to świadomy wybór.

1. ~~Tytuł 3.3~~ – **rozstrzygnięte 28.12.2026:** tytuł zmieniony na **„Projekt relacyjnej bazy danych SQLite”**
   (w spisie treści było „PostgreSQL”). W tekście krótkie uzasadnienie wyboru: baza w jednym pliku, bez serwera,
   wystarczy dla jednego użytkownika i ok. 20 tys. wierszy; schemat to standardowy SQL, więc przejście na
   PostgreSQL przy wielu użytkownikach jest proste (kierunek rozwoju w 6.3).
2. **„Programowanie liniowe” = relaksacja liniowa** – ten sam model bez wymogu x ∈ {0,1}. Nie daje poprawnego
   składu (zmienne mogą być ułamkowe), więc w pracy jest **górnym ograniczeniem** (żaden skład nie może być
   lepszy) i miarą „trudności” zadania (równa optimum w 18% zadań). Tak opisz w 4.3.1 i 5.2.2.
3. **Wagi kryteriów oceny – zostają takie, jak w aplikacji** (tabele w `docs/model/mathematical_model.md`).
   Uzasadnienie w 3.4.2: wagi jawne, dobrane do zadań roli na boisku, sumują się do 1; w 5.5 pokazujesz,
   że **wnioski są odporne na zmianę wag** (10 zaburzeń ±20% – kolejność metod stabilna, solver zawsze pierwszy; `docs/experiments/experiments.md`).
4. **Korekty oceny – zostają** (siła ligi z zawodników zmieniających ligę, forma z dwóch sezonów, waga 0,52).
   Opisz w 3.4.2 i pokaż w 5.5 wariant „ocena bez korekt” (zmienia ok. 40% składu, wnioski o metodach te same).
5. **Próg stabilności H3 – CV ≤ 2%** zostaje, zawsze z tabelą progów 1/2/3/5%. Uczciwie napisz w 5.2.1,
   że próg ustalono po wstępnych wynikach – dlatego podajesz też progi alternatywne. Wynik: H3 częściowo potwierdzona.

---

## Rozdział 1. Wprowadzenie (ok. 6 stron)

| Podrozdział | Stan | Co napisać | Skąd |
|---|---|---|---|
| 1.1 Charakterystyka problemu budowy składu | 📚 | Dyrektor sportowy wybiera zawodników przy ograniczonym budżecie i limicie transferów; skład musi pasować do formacji; ogromna liczba możliwych kombinacji (ok. 1 600 kandydatów × 11 pozycji). | `docs/model/mathematical_model.md` (opis zadania) |
| 1.2 Cel i zakres pracy | ✅ | System + porównanie metod. Zakres: 5 lig, sezony 2018/19–2024/25, formacje 4-3-3, 4-4-2, 4-2-3-1, 3-5-2; cena = wycena Transfermarkt. | `docs/project_history.md`, `README.md` |
| 1.3 Cele badawcze | ✅ | „Cel badań” z załącznika spisu treści. | załącznik PDF do spisu treści |
| 1.4 Pytania badawcze | ✅ | 3 pytania z załącznika. | jw. |
| 1.5 Hipotezy badawcze | ✅ | H1–H3 z załącznika. | jw. |
| 1.6 Metodyka i układ pracy | ✅ | Dane → model → 8 metod → eksperymenty z powtórzeniami i testami statystycznymi → weryfikacja hipotez; zdanie o każdym rozdziale. | ten plik |

## Rozdział 2. Podstawy teoretyczne i istniejące rozwiązania (ok. 14 stron) – 📚

| Podrozdział | Co opisać (pod to, czego używa praca) |
|---|---|
| 2.1 Analiza danych sportowych i statystyki piłkarskie | dane zdarzeniowe, statystyki na 90 minut, xG / xAG, akcje progresywne; źródła (FBref – dane Opta, Transfermarkt – wyceny); ocena zawodnika percentylami w grupie porównawczej |
| 2.2 Systemy wspomagania decyzji i istniejące rozwiązania | definicja SWD; platformy skautingowe (np. Wyscout, StatsBomb, SciSports, Transfermarkt); gry typu menedżer piłkarski jako inspiracja interfejsu; czym różni się nasz system (jawny model + optymalizacja + porównanie metod) |
| 2.3 Optymalizacja matematyczna i programowanie całkowitoliczbowe | model: zmienne, funkcja celu, ograniczenia; programowanie liniowe i całkowitoliczbowe; relaksacja liniowa jako górne ograniczenie; metoda podziału i ograniczeń; problem przydziału i problem plecakowy |
| 2.4 Algorytmy heurystyczne i metaheurystyczne | heurystyka zachłanna; algorytm genetyczny (populacja, selekcja turniejowa, krzyżowanie, mutacja, elitaryzm); symulowane wyżarzanie (temperatura, chłodzenie, kryterium Metropolisa); kompromis jakość–czas; strojenie parametrów |
| 2.5 Proste metody wyboru jako punkt odniesienia | wybór losowy, ranking według oceny, relacja ocena/cena („moneyball”); po co punkt odniesienia w badaniach |

Do 5.2.3 przyda się też krótka teoria testów: Friedmana, Wilcoxona (rangowany test znaków), korekta Holma.

## Rozdział 3. Analiza i projekt systemu (ok. 17 stron) – ✅

| Podrozdział | Co napisać | Skąd |
|---|---|---|
| 3.1 Wymagania | Funkcjonalne: 9 modułów (w Optymalizacji: realizm rynku – ceny, sprzedaż, wiek – i porównanie formacji) (Gabinet, News, Baza zawodników, Profil, Porównywarka, Budowanie składu, Taktyka, Optymalizacja, Scenariusze). Niefunkcjonalne: powtarzalność (seed), wyjaśnialność oceny, czas odpowiedzi, działanie lokalne, algorytmy niezależne od interfejsu. | `docs/architecture/architecture.md`, `docs/next_steps.md` |
| 3.2 Architektura i technologie | SQLite → backend Python/FastAPI (routes → services → repositories) → frontend React/Vite. Biblioteki: pandas, PuLP + HiGHS, scipy, matplotlib. Diagram warstw. | `docs/architecture/architecture.md` |
| 3.3 Projekt relacyjnej bazy danych SQLite | 28 tabel w grupach (słowniki, kluby, zawodnicy i wyceny, statystyki, dane aplikacji), relacje, 2 widoki, indeksy, diagram ERD. | `docs/database/database_design.md`, `docs/database/erd.md`, `docs/data_dictionary/data_dictionary.md` |
| 3.4.1 Zmienne i oznaczenia | Zbiory S (pozycje), P = P_own ∪ P_market; parametry r_p, c_p, a_{p,s}, B, K; zmienna x_{p,s} ∈ {0,1}. | `docs/model/mathematical_model.md` rozdz. 2 |
| 3.4.2 Model oceny zawodnika | Percentyl kryterium w roli i sezonie (5 lig razem), średnia ważona, wagi 8 grup ról (tabele), wyjaśnienie oceny (wkład kryteriów), próg 900 minut. **Korekty:** siła ligi (przesunięcie oszacowane na 492 zawodnikach zmieniających ligę, sprawdzone meczami Ligi Mistrzów) i forma z dwóch sezonów (waga 0,52 z regresji). Ograniczenia (posiadanie piłki – Rodri, Saliba). | `mathematical_model.md` rozdz. 1 i 1a, `backend/app/core/rating_criteria.py`, `backend/app/core/rating_adjustments.py` |
| 3.4.3 Funkcja celu | max Σ a_{p,s} · r_p · x_{p,s} – suma „punktów na pozycji”. | `mathematical_model.md` |
| 3.4.4 Ograniczenia | Każda pozycja raz; zawodnik najwyżej raz; budżet; limit transferów; tylko dozwolone pozycje. **Rozszerzenia:** sprzedaż własnych zawodników (zmienne y, przychód powiększa budżet), ceny pesymistyczne. Uzasadnienie „koszt = wycena” danymi: 11 920 prawdziwych transferów, mediana kwota/wycena ≈ 1,0. | `mathematical_model.md` („Rozszerzenia modelu”), `backend/app/core/market_prices.py` |
| 3.4.5 Wymagania taktyczne | Formacja = 11 pozycji z rolami (14 formacji w aplikacji; eksperymenty i porównanie formacji na 4 podstawowych); limit zawodników 30+; porównanie formacji (która najlepiej pasuje do kadry). Przydatność: swoja pozycja 1,0; ta sama rola po drugiej stronie 0,9; sąsiednia 0,8; pozostałe 0; bramkarz tylko w bramce. Bez tego 63 z 96 klubów nie ma kompletu do 4-3-3. | jw. (decyzja A), `backend/app/core/position_suitability.py` |
| 3.4.6 Klasyfikacja i złożoność | Bez budżetu i limitu – **problem przydziału** (wielomianowy, np. algorytm węgierski). Budżet czyni zadanie **NP-trudnym**: zawiera problem plecakowy 0-1 (np. przy jednej pozycji i samych kandydatach z rynku to dokładnie plecak). Do ok. 6 000 zmiennych binarnych (kolumna `decision_variables` w `runs.csv`); liczba składów rośnie wykładniczo – stąd porównanie metody dokładnej z heurystykami. | `mathematical_model.md` |
| 3.5 Interfejs i API | Projekt wyglądu: najpierw v3 („transmisja meczowa”, 2.12.2026) – układ ekranów i nawigacja; od 27.12.2026 styl „Arena” (wzór: menu gry piłkarskiej), od 28.12.2026 paleta „Murawa nocą” (ciemna zieleń + złoto; fiolet i róż usunięte, żeby nie kopiować wyglądu gry) – kolory jako tokeny, kółka zawodników z obręczą złotą/srebrną/brązową według punktów na pozycji (czerwona = pozycja obca, 0 pkt). Zasady projektowe: jedno zdanie werdyktu zamiast tabeli liczb, asystent tekstowy, szczegółowe tabele zwinięte; kolory ocen = poziomy złoto / srebro / brąz w całej aplikacji; „Mój klub” wybierany raz. Wybór wariantów na podglądach HTML przed wdrożeniem (np. dwa warianty listy wyszukiwarki). REST API: 25 endpointów, JSON. Zrzuty ekranów. | `docs/design/README.md`, `docs/design/Elevenfold-projekt-UI-final.html`, `docs/api/api_endpoints.md` |

## Rozdział 4. Implementacja systemu (ok. 17 stron) – ✅

| Podrozdział | Co napisać | Skąd |
|---|---|---|
| 4.1 Dane piłkarskie | Źródła, zakres, czyszczenie, łączenie FBref ↔ Transfermarkt (98,1% zawodników, 99,9% minut), zbiór wynikowy (19 270 wierszy; do modelu 10 445), ograniczenia danych. **Masz gotowy plan podrozdziału.** | `~/Desktop/Praca_Magisterska/dane_magisterka/cleaning_data/rozdzial_4_1_plan.md`, `notes.md`, `work_log.md` (sesje 1–4), `docs/database/data_import.md` |
| 4.2 Baza danych i SQL | Budowa bazy od zera skryptem, import, widoki, przykładowe zapytania, kontrola spójności. | `docs/database/database_design.md` (rozdz. 4–6), `backend/app/database/schema.sql`, `scripts/import_data/` |
| 4.3 (wstęp) | Wspólne zadanie (`SquadProblem`) i wynik (`SquadSolution`), jedna funkcja oceny składu, stały seed. Strojenie GA/SA: siatka parametrów, inny sezon (2022/23), ten sam budżet 30 000 ocen składu. | `backend/app/algorithms/optimization/squad_problem.py`, `methods.py`; strojenie: `experiments.md`, `backend/app/core/tuning_plan.py` |
| 4.3.1 Programowanie liniowe i całkowitoliczbowe | PuLP + solver HiGHS; model 1:1 z 3.4; relaksacja jako górne ograniczenie ⚠️. | `integer_programming.py` |
| 4.3.2 Algorytm zachłanny | Pozycje i kandydaci według punktów; rezerwa budżetu liczona dokładnym przydziałem (algorytm węgierski) – błąd wykryty testem i poprawka. | `greedy.py`, `construction.py`, `work_log.md` (sesja 5g) |
| 4.3.3 Algorytm genetyczny | Kodowanie, naprawa, selekcja turniejowa, krzyżowanie, mutacja, elita; parametry po strojeniu (populacja 200, mutacja 0,05, turniej 5; strojenie powtórzone po korektach oceny). | `genetic_algorithm.py`, `backend/app/core/algorithm_parameters.py` |
| 4.3.4 Symulowane wyżarzanie | Sąsiedztwo (wymiana zawodnika / zamiana pozycji), temperatura 20 → 0,01, 30 000 kroków. | `simulated_annealing.py`, jw. |
| 4.3.5 Metody bazowe | Wybór losowy, ranking oceny, relacja ocena/cena – te same ograniczenia. | `baseline_methods.py` |
| 4.4 Backend FastAPI | Warstwy, endpointy, walidacja (Pydantic), zapis wyników jako scenariusze, obsługa błędów (404/422). Analiza składu dla Gabinetu i News liczona w backendzie (`squad_analysis_service.py`, `club_news_service.py`), nie w interfejsie. | `docs/api/api_endpoints.md`, `backend/app/api/routes/`, `backend/app/services/` |
| 4.5 Interfejs React | 9 modułów w menu bocznym z ikonami (lucide-react), jeden styl „Arena” (tokeny w `global.css`) i wspólne komponenty: `ArenaToken` (kółko zawodnika), `ArenaPitch` (boisko: przeciąganie, wersja mała, plakietki z zyskiem transferu), `OptimizationResults`, `MethodChart` (mapa algorytmów, SVG bez dodatkowej biblioteki), boisko 3D (three.js, ładowane osobno, zapasowy widok 2D). Ekrany: Gabinet (siła XI, boisko z kółkami lub 3D, duże kółko z percentylami, siła linii, zadania sztabu, ławka, „ruch, który da najwięcej”); News (wiadomości klubu z danych); Baza zawodników („tablica skauta”: filtry-pigułki, szybkie skróty, ranking `ScoutList` z paskiem oceny, szybki podgląd `PlayerPeek` z werdyktem skauta `utils/playerSummary.js`); Profil („karta skauta”: werdykt, kariera jako kółka sezonów, rozbicie oceny); Porównywarka; Budowanie składu (tablica, 14 formacji, przymierzanie z rynku); Taktyka (kliknięcie = statystyki zawodnika, przeciąganie = zamiana, asystent pozycji `utils/positionAdvice.js` – tylko porządkuje wyniki ocena × przydatność, bez nowego modelu); Optymalizacja (werdykt jednym zdaniem, tablica zmian „schodzi → wchodzi → zysk”, najlepsza XI linia po linii, „mapa algorytmów” jakość ↔ czas z podium 7 metod, porównanie formacji); Scenariusze. Kontekst „Mój klub”, komunikacja wyłącznie przez API (`services/`), żadnych obliczeń modelu w komponentach. Zrzuty ekranów. | `frontend/src/pages/README.md`, `frontend/src/components/README.md` |
| 4.6 Testowanie | 223 testy automatyczne (w tym sprawdzenie każdej z 10 dodatkowych formacji) (w tym rozszerzony model: solver = przegląd zupełny na 100 losowych zadaniach ze sprzedażą i limitem wieku): baza vs pliki źródłowe, API, model oceny, algorytmy (porównanie z przeglądem zupełnym), testy systemowe (każda liga × każda formacja), eksperymenty i testy statystyczne (liczone też ręcznie); błąd znaleziony testem. Komenda: `bash scripts/checks/check_all.sh`. | `backend/tests/` (opis na górze każdego pliku) |

## Rozdział 5. Badania eksperymentalne i analiza wyników (ok. 16 stron) – ✅

| Podrozdział | Co napisać | Skąd |
|---|---|---|
| 4.1 (dodatek) | Analiza realizmu z surowych danych: kwoty transferów vs wyceny, siła lig (zmiany ligi + Liga Mistrzów), waga poprzedniego sezonu. | `scripts/analysis/realism_parameters.py`, `data/analysis/realism_parameters.json` |
| 5.1 Środowisko i dane | Apple M4, 16 GB, macOS, Python 3.15, PuLP/HiGHS; sezon 2023/24, ok. 1 585 kandydatów z rynku, 10 klubów (2 na ligę, losowanie ze stałym seedem). | `metadata.json` (`environment`), `experiments.md` |
| 5.2.1 Metryki jakości | Luka do optimum, czas, liczba sprawdzonych wariantów, stabilność (CV, rozstęp, najgorsza luka), spełnienie ograniczeń – dokładnie te z załącznika. | `backend/app/algorithms/experiments/metrics.py` |
| 5.2.2 Rozwiązanie referencyjne i metody bazowe | Optimum z programowania całkowitoliczbowego; relaksacja – górne ograniczenie (równa optimum w 18% zadań); 3 metody bazowe. | `experiments.md` |
| 5.2.3 Procedura i testy statystyczne | Metody losowe: 5 powtórzeń w każdym zadaniu (do porównań – średnia); seria H3: 10 powtórzeń. Testy nieparametryczne dla prób zależnych: Friedman + średnie rangi; Wilcoxon dla par z korektą Holma (α = 0,05); H1 – jednostronnie „algorytm > bazowa”; H2 – nachylenie log(czas) od log(liczby zmiennych) i test różnicy nachyleń. | `backend/app/algorithms/experiments/statistics.py`, `experiments.md` |
| 5.3 Scenariusze | 10 klubów × 3 warianty budżetu (20 mln/1, 50 mln/3, 100 mln/5) × 4 rozmiary rynku (50/200/500/cały) = 120 zadań; seria H3; 10 zaburzeń wag (±20%); **6 wariantów modelu** (bazowy, bez korekt oceny, ceny pesymistyczne, sprzedaż, limit wieku, wszystko razem). | `backend/app/core/experiment_plan.py`, `experiments.md` |
| 5.4 Porównanie z metodami bazowymi (H1) | Tabela luk, wykres `5_4_luka_do_optimum.png`, Friedman, tabela Wilcoxona vs ranking oceny, odsetek wygranych zadań. | `summary.csv`, `statistics_friedman.json`, `statistics_h1.csv`, `statistics_pairs.csv` |
| 5.5 Czas i stabilność (H2, H3, pytanie 3) | `5_5_czas_a_rozmiar.png` + nachylenia; `5_5_stabilnosc_h3.png` + tabela H3 z progiem; `5_5_wrazliwosc_wag.png` + kolejność metod przy innych wagach; warianty modelu (sprzedaż, wiek, ceny, ocena bez korekt); wpływ budżetu i rozmiaru rynku. | `statistics_runtime*.csv`, `stability_overview.csv`, `weight_sensitivity_summary.csv`, `model_variants_summary.csv`, `summary.csv` |
| 5.6 Weryfikacja hipotez | H1 potwierdzona z zastrzeżeniem (przewaga nad rankingiem oceny mała), H2 potwierdzona z zastrzeżeniem skali, H3 częściowo (GA 9/10, SA 5/10) – liczby i uzasadnienie gotowe. | `experiments.md` („Weryfikacja hipotez”) |

## Rozdział 6. Podsumowanie i wnioski (ok. 5 stron) – po rozdziale 5

| Podrozdział | Co napisać | Skąd |
|---|---|---|
| 6.1 Podsumowanie prac | Zbiór danych, baza, model oceny, model optymalizacyjny, 8 metod, aplikacja, eksperymenty. | `docs/project_history.md` |
| 6.2 Cel i pytania badawcze | Pytanie 1 → H1; pytanie 2 → kompromis jakość/czas (SA: luka 2,5% w 0,05 s; metoda dokładna: optimum w ok. 1,25 s; zachłanny najszybszy, ale do 18% luki); pytanie 3 → H3 + odporność na wagi, budżet, rozmiar rynku. | `experiments.md` |
| 6.3 Ograniczenia i rozwój | Siła ligi tylko jako korekta oceny (bez siły drużyny i rywali); wiek tylko jako opcjonalny limit 30+ (bez wpływu na ocenę i cenę); cena = wycena Transfermarkt (bez pensji i kosztów; ceny pesymistyczne i sprzedaż jako opcjonalne rozszerzenia); bias posiadania w ocenie; bramkarze 2022/23; sezon 2024/25 niepełny; SQLite → PostgreSQL przy wielu użytkownikach; wersja na telefon; więcej sezonów i lig. | `docs/next_steps.md`, `mathematical_model.md` |

## Bibliografia, spisy, załączniki

- Spis rysunków: 4 wykresy z `charts/`, diagram architektury, ERD, zrzuty ekranów (w tym „mapa algorytmów” z Optymalizacji – ilustracja H2 na przykładzie jednego klubu).
- Spis tabel: wagi kryteriów, przydatność na pozycjach, wyniki metod, testy statystyczne, H3, wrażliwość na wagi.
- Załączniki: założenia części badawczej (z PDF), lista endpointów API, instrukcja uruchomienia (`README.md`).

## Zrzuty ekranów do pracy

Uruchom aplikację (instrukcja w `README.md`, sekcja „Uruchomienie”) i zrób zrzuty (styl „Arena”, paleta „Murawa nocą”, okno ok. 1440×900):
- **Gabinet** – kółka zawodników z obręczą złotą/srebrną/brązową, duże kółko z percentylami, siła linii, zadania sztabu, „ruch, który da najwięcej” (4.5);
- **Baza zawodników** („tablica skauta”: ranking posortowany po ocenie + szybki podgląd z werdyktem) i **Profil** (kariera jako kółka sezonów, rozbicie oceny) – rysunek do 3.4.2;
- **Porównywarka** – percentyle kilku zawodników obok siebie;
- **Budowanie składu** – tablica, wybór z 14 formacji, przymierzanie z rynku;
- **Taktyka** – zawodnik poza pozycją (czerwone kółko, 0 pkt), statystyki klikniętego zawodnika, mapa „Gdzie zagra” z asystentem; rozwinięta pełna tabela przydatności – rysunek do 3.4.5;
- **Optymalizacja** – werdykt, tablica zmian „schodzi → wchodzi → zysk”, najlepsza XI linia po linii, „mapa algorytmów” (jakość ↔ czas, rysunek do 5.3 i H2) z podium metod; porównanie formacji;
- **Scenariusze** i rozwinięte „Wyniki badań” (tabela H3) – do rozdziału 5.
