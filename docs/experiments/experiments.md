# Eksperymenty (rozdział 5)

## Jak uruchomić

```bash
backend/.venv/bin/python scripts/experiments/run_experiments.py --plan full
```
Plan: `backend/app/core/experiment_plan.py`; kod: `backend/app/algorithms/experiments/`.
Wyniki: `data/experiments/<data_godzina>_<plan>/` (poza Gitem; odtwarzalne – te same seedy dają
te same wartości celu, sprawdza to test).

| Plik | Zawartość |
|---|---|
| `runs.csv` | jedno uruchomienie metody = jeden wiersz: zadanie, wynik, optimum, luka, czas, warianty, koszt, skład |
| `summary.csv` | średnie metod według rozmiaru rynku (tabele do 5.3–5.4) |
| `stability.csv`, `stability_summary.csv` | powtórzenia metod losowych z 10 seedami (H3) |
| `metadata.json` | plan, parametry metod, przydatność pozycji, komputer, wersje bibliotek, commit, data importu |
| `statistics_friedman.json` | test Friedmana (czy metody się różnią) i średnie rangi metod |
| `statistics_h1.csv` | H1: Wilcoxon jednostronny „algorytm > metoda bazowa”, korekta Holma |
| `statistics_pairs.csv` | wszystkie pary metod, Wilcoxon dwustronny, korekta Holma |
| `statistics_runtime.csv`, `statistics_runtime_slopes.csv` | H2: nachylenie log(czas)~log(liczba zmiennych) i test różnicy nachyleń |
| `weight_sensitivity.csv`, `weight_sensitivity_summary.csv` | pytanie 3: wyniki przy zaburzonych wagach oceny (±20%) |
| `charts/*.png` | wykresy do rozdziału 5 (`scripts/experiments/make_charts.py`) |

## Plan „full” (wersja z 9.12.2026)

- sezon 2023/24, formacja 4-3-3, 10 klubów (po 2 losowe z każdej ligi, seed 2026),
- 3 warianty: 20 mln € / 1 transfer, 50 mln € / 3, 100 mln € / 5,
- rozmiar rynku (H2): 50, 200, 500 kandydatów (losowa próbka, seed 7) i cały rynek (ok. 1 585),
- 120 zadań × 8 metod; metody losowe (GA, SA, wybór losowy) – **5 powtórzeń** (seedy 0–4) w każdym
  zadaniu, do porównań i testów – średnia z powtórzeń (procedura ze spisu treści);
- H3: 10 seedów × 3 metody losowe na 10 zadaniach (50 mln €, cały rynek);
- wrażliwość na wagi: 10 zaburzeń wag (każda × losowo [0,8; 1,2], skalowane do sumy 1) × 10 klubów
  (50 mln €/3, cały rynek) × 7 metod.
- Środowisko: Apple M4, 10 rdzeni, 16 GB RAM, macOS 26.4, Python 3.15.2, PuLP 4.3.1, HiGHS 1.16.1.
- Czas całej serii: ok. 8 min.

## Strojenie parametrów GA i SA (9.12.2026)

Uruchomienie: `backend/.venv/bin/python scripts/experiments/tune_metaheuristics.py` (ok. 7 min),
plan: `backend/app/core/tuning_plan.py`, wyniki: `data/experiments/<data>_tuning/`.

Zasady, które chronią przed „dopasowaniem pod wynik”:
- **inne dane niż eksperymenty**: sezon 2022/23 (eksperymenty: 2023/24), 10 klubów (2 na ligę),
  warianty 50 mln €/3 transfery i 100 mln €/5 transferów, cały rynek, seedy 0–2 (60 uruchomień na zestaw),
- **ten sam budżet obliczeń**: każda metoda sprawdza ok. 30 000 składów (GA: populacja × pokolenia),
- **jedno kryterium**: najmniejsza średnia luka do optimum (przy remisie – krótszy czas).

Siatka: GA – populacja 50/100/200, mutacja 0,02/0,05/0,1/0,2, turniej 2/3/5 (36 zestawów);
SA – temperatura początkowa 2/5/20/50, końcowa 0,01/0,1/1, udział ruchu „zamiana” 0/0,2 (24 zestawy).

| Metoda | parametry przed | luka przed | wybrane parametry | luka po |
|---|---|---|---|---|
| GA | populacja 100, mutacja 0,1, turniej 3 | 4,63% | populacja 200 (149 pokoleń), mutacja 0,1, turniej 5 | 2,84% |
| SA | T 20 → ok. 0 (×0,999) | – | T 20 → 0,1, zamiana 0,2 | 2,50% |

Uwagi do pracy: najlepszy zestaw GA leży na brzegu siatki (największa populacja i turniej) –
większe wartości nie były sprawdzane. Wyraźnie szkodzi wysoka mutacja (0,2: luka 18–20%) i brak
ruchu „zamiana” w SA (luka ok. 8%).

## Poprawka metod konstrukcyjnych (10.12.2026)

Test systemowy znalazł zadanie (Lille 2018/19, 3-5-2), w którym „ranking oceny” zostawił 2 puste
pozycje. Przyczyna: rezerwa na pozostałe pozycje liczona osobno dla każdej pozycji – ten sam tani
zawodnik mógł być rezerwą dla dwóch pozycji. Teraz rezerwa to najtańsze przypisanie różnych
zawodników (algorytm węgierski). Wyniki serii z sezonu 2023/24 się nie zmieniły (tam problem nie
wystąpił); czas metod konstrukcyjnych wzrósł z ok. 0,002 do 0,008 s.

## Wyniki – model z korektami oceny i rozszerzeniami (seria 2026-12-09_21-03-46_full) – AKTUALNE

Zmiany względem poprzedniej serii (decyzja autora 9.12.2026): ocena z korektą siły ligi i formy
z dwóch sezonów; ponowne strojenie GA i SA tą samą procedurą (sezon 2022/23, folder
`2026-12-09_20-55-42_tuning`): GA mutacja 0,05 (było 0,1), SA temperatura końcowa 0,01 (było 0,1);
nowa seria wariantów modelu. 120 zadań, 2 400 wyników – **wszystkie spełniają ograniczenia**.
Wykresy: `charts/` w folderze serii.

**Średnia luka do optimum [%]** (metody losowe – średnia z 5 powtórzeń)

| Metoda | rynek 50 | 200 | 500 | cały (~1 585) | maks. (cały) | optimum (cały) |
|---|---|---|---|---|---|---|
| programowanie całkowitoliczbowe | 0,00 | 0,00 | 0,00 | 0,00 | 0,00 | 100% |
| algorytm genetyczny | 0,95 | 1,51 | 1,89 | 2,08 | 8,45 | 6% |
| ranking oceny (bazowa) | 2,75 | 3,89 | 3,10 | 2,09 | 7,10 | 13% |
| symulowane wyżarzanie | 0,56 | 1,15 | 1,88 | 2,63 | 13,17 | 15% |
| algorytm zachłanny | 0,99 | 2,61 | 2,90 | 4,67 | 23,39 | 33% |
| ocena/cena (bazowa) | 11,74 | 14,53 | 16,06 | 17,71 | 40,90 | 0% |
| wybór losowy (bazowa) | 26,72 | 28,64 | 31,36 | 32,05 | 57,47 | 0% |

**Średni czas [s]**: całkowitoliczbowe 0,008 → 0,045 → 0,163 → 1,147 (×145); relaksacja 0,002 → 0,055;
GA 0,151 → 0,171; SA 0,062 → 0,065; zachłanny 0,001 → 0,009.

**Ważna obserwacja (uczciwie):** przy ocenie z korektami prosty **ranking oceny na pełnym rynku jest
tak dobry jak GA (2,09% vs 2,08%) i lepszy od SA i zachłannego**. Średnio po wszystkich 120 zadaniach
algorytmy nadal wygrywają (testy niżej), ale przewaga nad rankingiem jest mała i zależy od zadania:
ranking przegrywa przy małych próbkach rynku i dużym budżecie (luka 4,28% przy 100 mln €).
Możliwe wyjaśnienie (do dyskusji, nie sprawdzone osobnym eksperymentem): korekta formy „wygładza”
oceny, więc najwyżej oceniany dostępny zawodnik częściej jest też najlepszym wyborem na pozycję.

### Testy statystyczne (5.2.3)

- **Friedman** (7 metod, 120 zadań): χ² = 584,5, p ≈ 5·10⁻¹²³. Średnie rangi: całkowitoliczbowe 1,28;
  zachłanny 2,86; SA 3,30; GA 3,67; ranking 3,90; ocena/cena 6,00; losowy 7,00.
- **H1 – Wilcoxon jednostronny, Holm: 12/12 istotnych.** Wobec rankingu oceny:

| Algorytm vs ranking oceny | średnia różnica [pkt] | lepszy / remis / gorszy | p (Holm) |
|---|---|---|---|
| programowanie całkowitoliczbowe | +21,0 | 88% / 12% / 0% | 1,2·10⁻¹⁸ |
| symulowane wyżarzanie | +10,3 | 68% / 1% / 32% | 5,2·10⁻⁶ |
| algorytm genetyczny | +10,0 | 62% / 0% / 38% | 5,6·10⁻⁵ |
| algorytm zachłanny | +1,1 | 60% / 14% / 26% | 0,006 |

  Wobec wyboru losowego i relacji ocena/cena – 100% zadań.
- Pary algorytmów (dwustronnie, Holm): GA vs SA, zachłanny vs GA, zachłanny vs SA – **różnice nieistotne**.
- **H2 – nachylenie log(czas)~log(zmienne)**: całkowitoliczbowe 1,45 (±0,05), zachłanny 0,75, GA 0,04,
  SA 0,01; różnice nachyleń istotne (p < 10⁻³⁶).

### Stabilność (H3) – próg CV ≤ 2%

| Metoda | CV średnio / maks. [%] | rozstęp [% opt.] | najgorsza luka [%] | kluby z CV ≤ 2% | H3 wg zasady | CV ≤ 1 / 2 / 3 / 5% |
|---|---|---|---|---|---|---|
| algorytm genetyczny | 1,37 / 2,31 | 4,04 | 4,60 | 9/10 | częściowo potwierdzona | 3 / 9 / 10 / 10 |
| symulowane wyżarzanie | 2,22 / 3,86 | 6,77 | 6,93 | 5/10 | **niepotwierdzona** | 2 / 5 / 7 / 10 |
| wybór losowy (odniesienie) | 6,42 / 8,51 | 14,89 | 39,12 | 0/10 | – | 0 / 0 / 1 / 2 |

SA po ponownym strojeniu (niższa temperatura końcowa) jest mniej stabilne niż wcześniej (7/10 → 5/10).
Najgorsze z 10 uruchomień GA i SA bije ranking oceny tylko w 1 klubie na 10.

### Wrażliwość na wagi (±20%, 10 zaburzeń) – pytanie 3

Oceny prawie się nie zmieniają (Spearman 0,998), optymalny skład podobny (Jaccard 0,90). Średnia luka:
ranking 1,56%, SA 1,95%, GA 2,78%, zachłanny 5,09%, ocena/cena 18,78%, losowy 32,46%; kolejność
stabilna (całkowitoliczbowe zawsze 1., ranking i SA 2.–3., GA 4., zachłanny 5.).

### Warianty modelu (10 klubów, 50 mln €/3, cały rynek)

| Wariant | średnie optimum [pkt] | podobieństwo składu do bazowego (Jaccard) | luka GA / SA / zachłanny / ranking [%] |
|---|---|---|---|
| bazowy (ocena z korektami) | 724,1 | 1,00 | 2,13 / 3,26 / 4,75 / 1,66 |
| ocena bez korekt (1 sezon, bez ligi) | 736,3 | 0,61 | 2,36 / 3,09 / 4,51 / 4,30 |
| ceny pesymistyczne | 721,8 | 0,83 | 2,31 / 2,63 / 0,59 / 1,65 |
| sprzedaż do 2 zawodników | 728,1 | 0,81 | 2,13 / 3,74 / 1,28 / 2,45 |
| limit 3 zawodników 30+ | 722,3 | 0,89 | 2,96 / 3,43 / 5,88 / 1,67 |
| wszystkie rozszerzenia | 723,7 | 0,78 | 3,01 / 3,24 / 2,62 / 2,31 |

- Korekty oceny **zmieniają rekomendację najbardziej** (ok. 40% składu inne) – to najważniejsza decyzja
  modelowa; wszystkie metody działają w każdym wariancie (100% składów dopuszczalnych).
- Sprzedaż daje średnio +4 pkt i ok. 33 mln € przychodu; solver liczy wtedy szybciej (0,4 s vs 2,0 s).
- Ceny pesymistyczne kosztują tylko ok. 2 pkt – rekomendacje są odporne na przepłacanie.

### Weryfikacja hipotez – proponowane rozstrzygnięcie do 5.6 (do akceptacji autora)

- **H1 – potwierdzona, z zastrzeżeniem.** Każdy algorytm ma istotnie wyższą wartość celu niż każda
  metoda bazowa (12/12 testów, Friedman p ≈ 10⁻¹²³). Zastrzeżenie: przewaga nad rankingiem oceny jest
  mała (zachłanny +1 pkt; GA/SA +10 pkt, wygrywają w 62–68% zadań), a na pełnym rynku ranking dorównuje GA.
  Praktyczny wniosek: optymalizacja opłaca się najbardziej przy dużym budżecie; tylko metoda dokładna
  zawsze bije ranking.
- **H2 – potwierdzona, z zastrzeżeniem skali.** Czas metody dokładnej rośnie istotnie szybciej (nachylenie
  1,45 vs 0,01–0,75), ale na pełnym rynku to wciąż ok. 1,1 s – dla zadań tej wielkości metoda dokładna
  jest praktyczna i daje gwarancję optimum.
- **H3 – częściowo potwierdzona.** GA spełnia próg w 9/10 zadań (częściowo), SA tylko w 5/10
  (niepotwierdzona). Dla obu metod pojedyncze uruchomienie bywa gorsze od rankingu.
- **Pytanie 2 (kompromis jakość–czas):** przy tej wielkości zadań najlepszy kompromis daje metoda
  dokładna (optimum w ok. 1 s); z metod przybliżonych – GA (najstabilniejsza, luka ok. 2%).
- **Pytanie 3:** wnioski odporne na wagi (±20%), ceny i budżet; wrażliwe na sposób liczenia oceny
  (korekty zmieniają ok. 40% składu).

## Wyniki z powtórzeniami i testami statystycznymi (seria 2026-12-09_19-20-42_full) – POPRZEDNIA (ocena bez korekt)

120 zadań, 2 400 wyników; **wszystkie spełniają ograniczenia** (budżet, limit transferów, pozycje).
Wykresy: `charts/` w folderze serii. Metody losowe: średnia z 5 powtórzeń.

**Średnia luka do optimum [%]**

| Metoda | rynek 50 | 200 | 500 | cały (~1 585) | maks. (cały) | optimum znalezione (cały) |
|---|---|---|---|---|---|---|
| programowanie całkowitoliczbowe | 0,00 | 0,00 | 0,00 | 0,00 | 0,00 | 100% |
| symulowane wyżarzanie | 0,42 | 0,89 | 1,17 | 2,51 | 10,73 | 8% |
| algorytm zachłanny | 1,31 | 2,18 | 2,89 | 2,76 | 17,82 | 30% |
| algorytm genetyczny | 0,49 | 1,18 | 1,56 | 2,79 | 8,68 | 3% |
| ranking oceny (bazowa) | 2,58 | 2,56 | 2,22 | 4,46 | 10,48 | 10% |
| ocena/cena (bazowa) | 11,64 | 14,64 | 16,09 | 17,55 | 38,37 | 0% |
| wybór losowy (bazowa) | 26,92 | 29,06 | 31,76 | 32,44 | 58,25 | 0% |

Uwaga: SA na całym rynku ma teraz 2,51%, a nie 1,98% jak w poprzedniej serii – wtedy był jeden
seed (0), teraz średnia z 5; to uczciwsza liczba (seed 0 był akurat szczęśliwy).

**Średni czas [s]** – programowanie całkowitoliczbowe 0,009 → 0,045 → 0,171 → 1,251 (wzrost ok. 134×);
relaksacja 0,002 → 0,057; GA 0,145 → 0,167; SA 0,052 → 0,054; zachłanny 0,0007 → 0,008.

### Testy statystyczne (rozdział 5.2.3)

Obserwacja = zadanie (120), metody porównywane na tych samych zadaniach → testy dla prób zależnych,
nieparametryczne; α = 0,05; korekta Holma na wiele porównań. Kod: `backend/app/algorithms/experiments/statistics.py`.

- **Test Friedmana** (7 metod dających skład, 120 zadań): χ² = 594,7, p ≈ 3·10⁻¹²⁵ – metody istotnie
  się różnią. Średnie rangi (1 = najlepsza): całkowitoliczbowe 1,28; zachłanny 2,97; SA 3,04; GA 3,50;
  ranking oceny 4,22; ocena/cena 6,00; losowy 7,00.
- **H1 – Wilcoxon jednostronny „algorytm > bazowa”** (12 par, Holm): **wszystkie 12 istotne**
  (największe skorygowane p = 1,4·10⁻⁴: zachłanny vs ranking oceny).

| Algorytm vs ranking oceny | średnia różnica [pkt] | lepszy / remis / gorszy (zadania) | p (Holm) |
|---|---|---|---|
| programowanie całkowitoliczbowe | +21,5 | 91% / 9% / 0% | 2,6·10⁻¹⁹ |
| symulowane wyżarzanie | +12,8 | 78% / 3% / 19% | 5,5·10⁻¹¹ |
| algorytm genetyczny | +10,9 | 76% / 1% / 23% | 3,7·10⁻⁹ |
| algorytm zachłanny | +5,0 | 66% / 10% / 24% | 1,4·10⁻⁴ |

  Wobec wyboru losowego i relacji ocena/cena każdy algorytm wygrywa w 100% zadań.
- Pary algorytmów (dwustronnie, Holm): **SA lepsze od GA** (p = 0,0006; SA lepsze w 66% zadań);
  zachłanny vs GA i zachłanny vs SA – różnica nieistotna.
- **H2 – tempo wzrostu czasu**: nachylenie log(czas) względem log(liczby zmiennych):
  całkowitoliczbowe 1,46 (±0,05), zachłanny 0,74, GA 0,04, SA 0,01. Czas metody dokładnej rośnie
  szybciej niż każdej metaheurystyki (test z różnicy nachyleń, Holm: p < 10⁻³⁶ dla wszystkich trzech).

### Wrażliwość na wagi oceny (pytanie badawcze 3)

10 zaburzeń wag (±20%), 10 klubów, 50 mln €/3 transfery, cały rynek:
- oceny prawie się nie zmieniają: korelacja Spearmana z ocenami bazowymi średnio 0,997,
- optymalny skład przy innych wagach jest podobny do bazowego: Jaccard średnio 0,88 (ok. 1–2 zawodników inaczej),
- kolejność metod stabilna: programowanie całkowitoliczbowe zawsze 1., SA 2.–3., GA 2.–3., ranking 4.–5.,
  zachłanny 4.–5., ocena/cena 6., losowy 7.; średnie luki: SA 2,00%, GA 2,36%, ranking 4,29%,
  zachłanny 5,06%, ocena/cena 18,60%, losowy 32,53%,
- uwaga: zachłanny jest w tym wariancie (50 mln €/3) gorszy od rankingu także przy wagach bazowych
  (4,51% vs 4,30%) – to cecha wariantu budżetu, nie wpływ wag; zachłanny traci przy większym budżecie
  (luka: 20 mln € 0,31%, 50 mln € 2,46%, 100 mln € 4,10% – średnio po rozmiarach rynku).

### Weryfikacja hipotez w tamtej serii (nieaktualna – patrz seria 21-03-46)

- **H1 – potwierdzona.** Każdy algorytm optymalizacyjny ma istotnie wyższą wartość celu niż każda
  metoda bazowa (12/12 testów Wilcoxona istotnych po korekcie Holma; Friedman p ≈ 10⁻¹²⁵).
  Zastrzeżenie: przewaga zachłannego nad rankingiem oceny jest mała (+5 pkt, wygrywa w 66% zadań).
- **H2 – potwierdzona (z zastrzeżeniem skali).** Metoda dokładna zawsze daje optimum, a jej czas rośnie
  istotnie szybciej (nachylenie 1,46 vs 0,01–0,74); na pełnym rynku SA jest ok. 23× szybsze
  (0,054 s vs 1,25 s) przy luce 2,5%. Zastrzeżenie: w liczbach bezwzględnych metoda dokładna nadal liczy
  w ok. 1 s – dla zadań tej wielkości jest praktycznie użyteczna; przewaga czasowa metaheurystyk
  ujawniłaby się przy większych zadaniach (np. kilka sezonów naraz, więcej formacji).
- **H3 – częściowo potwierdzona.** Według przyjętej zasady (CV ≤ 2%): GA 9/10, SA 7/10 zadań
  (tabela niżej, bez zmian – seria H3 ma te same seedy).
- **Pytanie 3** – wnioski są odporne na zmianę wag (±20%), budżetu i rozmiaru rynku: kolejność metod
  się nie zmienia; rośnie tylko luka metaheurystyk wraz z rozmiarem rynku.

## Wyniki po strojeniu, jeden seed (seria 2026-12-09_18-21-15_full) – POPRZEDNIA

120 zadań (10 klubów × 3 budżety × 4 rozmiary rynku), 960 wyników; **wszystkie spełniają
ograniczenia**. Seria jest powtarzalna (stałe seedy).

**Średnia luka do optimum [%]** (0 = optimum)

| Metoda | rynek 50 | 200 | 500 | cały (~1 585) |
|---|---|---|---|---|
| programowanie całkowitoliczbowe | 0,00 | 0,00 | 0,00 | 0,00 |
| symulowane wyżarzanie | 0,42 | 0,90 | 1,08 | 1,98 |
| algorytm genetyczny | 0,62 | 1,10 | 1,45 | 2,85 |
| algorytm zachłanny | 1,31 | 2,18 | 2,89 | 2,76 |
| ranking oceny (bazowa) | 2,58 | 2,56 | 2,22 | 4,46 |
| ocena/cena (bazowa) | 11,64 | 14,64 | 16,09 | 17,55 |
| wybór losowy (bazowa) | 25,77 | 30,22 | 30,41 | 32,39 |

**Średni czas [s]**

| Metoda | rynek 50 | 200 | 500 | cały |
|---|---|---|---|---|
| programowanie całkowitoliczbowe | 0,009 | 0,044 | 0,170 | 1,220 |
| relaksacja liniowa | 0,002 | 0,006 | 0,015 | 0,054 |
| algorytm genetyczny | 0,146 | 0,148 | 0,152 | 0,166 |
| symulowane wyżarzanie | 0,052 | 0,053 | 0,053 | 0,054 |
| algorytm zachłanny | 0,001 | 0,001 | 0,003 | 0,008 |

**Stabilność (H3) – mierzona WARTOŚCIĄ CELU (decyzja 9.12.2026)**

Każda metoda losowa uruchamiana 10 razy (seedy 0–9) na tym samym zadaniu: 10 klubów,
50 mln €/3 transfery, cały rynek. Dla każdego klubu liczymy:
- **współczynnik zmienności** CV = odchylenie standardowe wyników / średni wynik · 100%,
- **rozstęp** = (najlepszy − najgorszy wynik) / optimum · 100%,
- **najgorszą lukę do optimum** – jak daleko od optimum wypada najsłabsze z 10 uruchomień.
Tabela: średnia / maksimum po 10 klubach (plik stability_overview.csv).

| Metoda | CV [%] | rozstęp [% optimum] | średnia luka [%] | najgorsza luka [%] | odchylenie [pkt] |
|---|---|---|---|---|---|
| algorytm genetyczny | 1,65 / 2,54 | 4,99 / 6,94 | 2,50 / 3,75 | 5,32 / 7,36 | 11,8 / 15,8 |
| symulowane wyżarzanie | 1,66 / 2,88 | 5,21 / 7,47 | 2,86 / 6,08 | 5,59 / 8,77 | 11,8 / 20,0 |
| wybór losowy (punkt odniesienia) | 6,51 / 9,42 | 15,18 / 21,67 | 32,32 / 43,23 | 39,40 / 51,52 | 32,0 / 44,9 |

Informacyjnie (nie do H3): podobieństwo składów (Jaccard) – GA 0,60, SA 0,55, losowy 0,27;
GA i SA dają prawie za każdym razem inny skład o podobnej wartości.

**Próg stabilności i zasada rozstrzygania H3 (decyzja 9.12.2026; kod: core/experiment_plan.py)**

- Metoda jest stabilna na danym zadaniu, gdy **CV ≤ 2%**. Uzasadnienie: średni skład ma ok. 645 pkt,
  2% to ok. 13 pkt – tyle, co zamiana jednego zawodnika na wyraźnie słabszego (o ok. 13 punktów
  percentylowych). Mniejsze wahania nie zmieniają praktycznej jakości rekomendacji.
- Zasada: próg spełniony we **wszystkich** zadaniach – H3 potwierdzona; w **większości** – częściowo
  potwierdzona; w połowie lub mniej – niepotwierdzona.
- Uczciwie: próg ustalony po obejrzeniu wstępnych wyników, dlatego raportujemy też progi alternatywne.
- Próg ostateczny (decyzja autora 28.12.2026); w pracy zawsze razem z tabelą progów 1/2/3/5%.

| Metoda | kluby z CV ≤ 2% | H3 wg zasady | CV ≤ 1% | ≤ 2% | ≤ 3% | ≤ 5% | najgorsze uruchomienie lepsze od rankingu oceny |
|---|---|---|---|---|---|---|---|
| algorytm genetyczny | 9/10 | częściowo potwierdzona | 1/10 | 9/10 | 10/10 | 10/10 | 3/10 |
| symulowane wyżarzanie | 7/10 | częściowo potwierdzona | 1/10 | 7/10 | 10/10 | 10/10 | 4/10 |
| wybór losowy (odniesienie) | 0/10 | – | 0/10 | 0/10 | 1/10 | 2/10 | 0/10 |

Obserwacja praktyczna: średnio GA i SA są lepsze od metod bazowych (H1), ale pojedyncze „pechowe”
uruchomienie bywa gorsze od prostego rankingu oceny (tylko w 3–4 klubach na 10 najgorsze uruchomienie
go wyprzedza). W praktyce warto uruchomić metodę kilka razy i wziąć najlepszy wynik – do dyskusji
wyników i ograniczeń (5.6).

**Obserwacje (nie wnioski – te w rozdziale 5.6):**
- strojenie poprawiło GA i SA na wszystkich rozmiarach rynku; na całym rynku SA jest lepsze od
  zachłannego, GA – na poziomie zachłannego,
- H1: GA i SA są lepsze od wszystkich metod bazowych na każdym rozmiarze rynku,
- H2: czas metody dokładnej rośnie ok. 135× (rynek 50 → cały), GA i SA – prawie stały,
  ale ich luka rośnie; w liczbach bezwzględnych metoda dokładna wciąż liczy w ok. 1 s,
- relaksacja liniowa była równa optimum w 29% zadań,
- H3 (wartość celu): wyniki GA i SA wahają się średnio o ok. 1,7% (CV), ok. 4× mniej niż wybór
  losowy; najgorsze z 10 uruchomień jest średnio ok. 5,5% od optimum; według przyjętej zasady
  (CV ≤ 2%) H3 częściowo potwierdzona dla obu metod (GA 9/10, SA 7/10).

Poprzednia seria (przed strojeniem, 2026-12-09_17-19-06_full) zostaje w data/experiments/ do porównania.
