# Model matematyczny (zaakceptowany 9.12.2026)

Rozdział pracy: **3.4** (3.4.1 problem, 3.4.2 ocena zawodnika, 3.4.3 model optymalizacyjny).
Status: ocena zawodnika – zaimplementowana (wagi: **ostateczne – decyzja autora 28.12.2026**);
model optymalizacyjny – **zaakceptowany przez autora 9.12.2026** razem z decyzjami A–D
(„chciałbym, żeby to było jak najbardziej zbliżone do prawdziwej aplikacji” → zawodnik może
grać na pozycji sąsiedniej z obniżoną oceną). Algorytmy – zaimplementowane (`backend/app/algorithms/`).

Decyzje autora z 9.12.2026: zadanie = **uzupełnienie składu klubu**; sezon = **parametr**;
ocena = **percentyle w roli, 5 lig razem**; siła lig – **pominięta** (ograniczenie pracy);
solver – **PuLP + HiGHS** (darmowe; PuLP 4 nie ma już w zestawie solvera CBC, HiGHS go zastępuje).

---

## 1. Ocena zawodnika (3.4.2) – zaimplementowana

Jednostka: zawodnik w klubie w sezonie, minimum **900 minut** (ten sam próg co zbiór do modelu).

1. **Wartość kryterium**: statystyka na 90 minut (np. przechwyty / minuty · 90) albo stosunek
   (np. celność podań = celne / wszystkie).
2. **Percentyl**: jaki procent zawodników tej samej roli w tym samym sezonie (5 lig razem)
   ma wartość niższą lub równą. Przy „mniej = lepiej” (straty, błędy) – odwrotnie. Remisy:
   średnia pozycja.
3. **Ocena** (0–100) = średnia ważona percentyli:
   r_p = Σ_k w_k · pct_{p,k} / Σ_k w_k  (suma po kryteriach, które dało się policzyć).
   Udział policzonych wag zapisujemy jako `rating_coverage` (1 = wszystkie kryteria).

Każdą ocenę da się rozpisać: kryterium → wartość → percentyl → wkład w ocenę
(funkcja `explain_rating`; suma wkładów = ocena, sprawdza to test).

Kod: `backend/app/core/rating_criteria.py` (kryteria i wagi – konfiguracja),
`backend/app/algorithms/player_rating.py` (obliczenia), testy: `backend/tests/test_player_rating.py`.

### Wagi (ostateczne – decyzja autora 28.12.2026)

**Bramkarz (GK)**

| Kryterium | Waga | Kierunek |
|---|---|---|
| Skuteczność obron (obronione / celne strzały) | 0.30 | więcej = lepiej |
| Gole uratowane ponad oczekiwania (PSxG − stracone) / 90 | 0.30 | więcej = lepiej |
| Przechwycone dośrodkowania (%) | 0.15 | więcej = lepiej |
| Interwencje poza polem karnym / 90 | 0.10 | więcej = lepiej |
| Celność długich podań (%) | 0.15 | więcej = lepiej |

**Środkowy obrońca (CB)**

| Kryterium | Waga | Kierunek |
|---|---|---|
| Wygrane odbiory / 90 | 0.10 | więcej = lepiej |
| Przechwyty / 90 | 0.15 | więcej = lepiej |
| Bloki / 90 | 0.10 | więcej = lepiej |
| Wybicia / 90 | 0.15 | więcej = lepiej |
| Wygrane pojedynki główkowe (%) | 0.20 | więcej = lepiej |
| Celność podań (%) | 0.10 | więcej = lepiej |
| Podania progresywne / 90 | 0.15 | więcej = lepiej |
| Błędy prowadzące do strzału / 90 | 0.05 | mniej = lepiej |

**Boczny obrońca (LB, RB)**

| Kryterium | Waga | Kierunek |
|---|---|---|
| Wygrane odbiory / 90 | 0.15 | więcej = lepiej |
| Przechwyty / 90 | 0.15 | więcej = lepiej |
| Prowadzenia progresywne / 90 | 0.15 | więcej = lepiej |
| Podania progresywne / 90 | 0.15 | więcej = lepiej |
| Dośrodkowania w pole karne / 90 | 0.10 | więcej = lepiej |
| Oczekiwane asysty (xAG) / 90 | 0.15 | więcej = lepiej |
| Udane dryblingi / 90 | 0.05 | więcej = lepiej |
| Straty piłki / 90 | 0.10 | mniej = lepiej |

**Defensywny pomocnik (DM)**

| Kryterium | Waga | Kierunek |
|---|---|---|
| Wygrane odbiory / 90 | 0.15 | więcej = lepiej |
| Przechwyty / 90 | 0.20 | więcej = lepiej |
| Odzyskane piłki / 90 | 0.15 | więcej = lepiej |
| Celność podań (%) | 0.15 | więcej = lepiej |
| Podania progresywne / 90 | 0.20 | więcej = lepiej |
| Straty piłki / 90 | 0.15 | mniej = lepiej |

**Środkowy pomocnik (CM)**

| Kryterium | Waga | Kierunek |
|---|---|---|
| Podania progresywne / 90 | 0.20 | więcej = lepiej |
| Podania w ostatnią tercję / 90 | 0.15 | więcej = lepiej |
| Celność podań (%) | 0.15 | więcej = lepiej |
| Kluczowe podania / 90 | 0.10 | więcej = lepiej |
| Oczekiwane asysty (xAG) / 90 | 0.10 | więcej = lepiej |
| Odbiory + przechwyty / 90 | 0.15 | więcej = lepiej |
| Prowadzenia progresywne / 90 | 0.15 | więcej = lepiej |

**Ofensywny pomocnik (AM; także SS)**

| Kryterium | Waga | Kierunek |
|---|---|---|
| Oczekiwane asysty (xAG) / 90 | 0.20 | więcej = lepiej |
| Kluczowe podania / 90 | 0.15 | więcej = lepiej |
| Akcje prowadzące do strzału / 90 | 0.20 | więcej = lepiej |
| Oczekiwane gole bez karnych (npxG) / 90 | 0.15 | więcej = lepiej |
| Podania w pole karne / 90 | 0.10 | więcej = lepiej |
| Udane dryblingi / 90 | 0.10 | więcej = lepiej |
| Przyjęte podania progresywne / 90 | 0.10 | więcej = lepiej |

**Skrzydłowy (LW, RW; także LM, RM)**

| Kryterium | Waga | Kierunek |
|---|---|---|
| Oczekiwane gole bez karnych (npxG) / 90 | 0.20 | więcej = lepiej |
| Oczekiwane asysty (xAG) / 90 | 0.15 | więcej = lepiej |
| Akcje prowadzące do strzału / 90 | 0.15 | więcej = lepiej |
| Udane dryblingi / 90 | 0.15 | więcej = lepiej |
| Prowadzenia progresywne / 90 | 0.15 | więcej = lepiej |
| Podania w pole karne / 90 | 0.10 | więcej = lepiej |
| Przyjęte podania progresywne / 90 | 0.10 | więcej = lepiej |

**Napastnik (ST)**

| Kryterium | Waga | Kierunek |
|---|---|---|
| Gole bez karnych / 90 | 0.20 | więcej = lepiej |
| Oczekiwane gole bez karnych (npxG) / 90 | 0.25 | więcej = lepiej |
| Celne strzały / 90 | 0.10 | więcej = lepiej |
| Oczekiwane asysty (xAG) / 90 | 0.10 | więcej = lepiej |
| Akcje prowadzące do strzału / 90 | 0.10 | więcej = lepiej |
| Wygrane pojedynki główkowe / 90 | 0.10 | więcej = lepiej |
| Przyjęte podania progresywne / 90 | 0.15 | więcej = lepiej |

### Wyniki kontrolne (sezon 2023/24, 1 608 ocenionych)
Średnia ocena w każdej roli ≈ 50 (z definicji percentyli). Najwyżej w rolach m.in.: AM – Wirtz,
Palmer, Musiala; LW – Leão, Coman; ST – Guirassy, Boniface, Mbappé; CM – de Jong, Modrić,
Valverde. Ocena 10 468 wierszy ze wszystkich sezonów trwa ok. 0,3 s.

### Ograniczenia oceny (do rozdziału 3.4.2 / 5)
- ~~**Siła lig pominięta**~~ – **dodana 9.12.2026** (korekta oceny, sekcja 1a).
- **Statystyki defensywne zależą od posiadania piłki** – zawodnik drużyny, która często ma
  piłkę, ma mniej odbiorów i przechwytów (przykład: Rodri 2023/24 – 62 pkt, bo przechwyty
  w 18. percentylu, mimo 99. percentyla podań progresywnych). Znane ograniczenie modeli opartych
  na percentylach; możliwe rozszerzenie: wyrównanie do posiadania piłki.
- **Bramkarze 2022/23** – plik bramkarzy FBref ma dla tego sezonu tylko 111 wierszy (inne sezony
  ok. 200): 59 ze 126 bramkarzy nie ma statystyk bramkarskich i nie dostaje oceny.
- Rola zawodnika to obecna pozycja z Transfermarkt – jedna dla wszystkich sezonów.

### 1a. Korekty oceny (dodane 9.12.2026, za zgodą autora) – do 3.4.2

Parametry w `backend/app/core/rating_adjustments.py`, policzone z danych skryptem
`scripts/analysis/realism_parameters.py` (wynik: `data/analysis/realism_parameters.json`).

1. **Siła ligi.** Do oceny z jednego sezonu dodajemy przesunięcie ligi (w punktach, obcięte do 0–100):
   Premier League +3,78; LaLiga +1,46; Serie A −0,05; Ligue 1 −2,32; Bundesliga −2,87.
   Oszacowanie: 492 zawodników, którzy zmienili ligę (ta sama rola, min. 900 minut w obu sezonach),
   na tle 5 864 par sezonów: ocena_{t+1} = a + b·ocena_t + p_{liga t} − p_{liga t+1}, średnia p = 0
   (b = 0,66 – powrót do średniej). Błąd standardowy ok. ±0,7 pkt.
   Sprawdzenie niezależną metodą – mecze Ligi Mistrzów 2018–2024 (888 meczów klubów z różnych lig,
   różnica bramek z przewagą gospodarza): PL +0,45, LaLiga +0,03, Bundesliga −0,07, Serie A −0,16,
   Ligue 1 −0,25 bramki/mecz. Obie metody: PL najsilniejsza, LaLiga druga; kolejność trzech pozostałych
   różni się, ale mieści się w błędzie.
2. **Forma z dwóch sezonów.** ocena = (ocena_t + 0,52 · ocena_{t−1}) / 1,52, gdy zawodnik grał
   w poprzednim sezonie w tej samej roli (przy dwóch klubach – średnia ważona minutami); obie po korekcie
   ligi. Waga 0,52 z regresji: ocena w następnym sezonie ≈ 0,50·ocena_t + 0,26·ocena_{t−1}
   (3 450 zawodników z 3 kolejnymi sezonami).
3. W wyjaśnieniu oceny obie korekty są osobnymi wierszami (suma wkładów = ocena końcowa).
   Model bez korekt da się odtworzyć (`adjustments=False`) – porównanie w eksperymentach (wariant
   `no_rating_adjustments`).

---

## 2. Model optymalizacyjny (3.4.3) – zaakceptowany

**Zadanie:** klub X po sezonie t chce wzmocnić wyjściową jedenastkę w formacji F,
mając budżet B i limit K transferów. Którzy zawodnicy (własni lub kupieni) powinni zagrać na
których pozycjach, aby suma ocen była jak największa?

### Zbiory i parametry
- S – 11 pozycji formacji F (np. 4-3-3: GK, RB, CB, CB, LB, DM, CM, CM, RW, ST, LW),
- P = P_own ∪ P_market – zawodnicy klubu X z oceną w sezonie t oraz zawodnicy innych klubów
  z oceną i wyceną w sezonie t (ok. 1 600 w sezonie 2023/24),
- r_p – ocena zawodnika (0–100); c_p – koszt: wycena z sezonu t dla P_market, 0 dla własnych,
- a_{p,s} – przydatność zawodnika p na pozycji s (0–1, patrz decyzja A),
- B – budżet [EUR]; K – maksymalna liczba transferów.

### Zmienne decyzyjne
x_{p,s} ∈ {0, 1} – 1, gdy zawodnik p gra na pozycji s.

### Funkcja celu
max Σ_p Σ_s a_{p,s} · r_p · x_{p,s}

### Ograniczenia
1. każda pozycja obsadzona dokładnie raz: Σ_p x_{p,s} = 1 dla każdego s,
2. zawodnik gra najwyżej na jednej pozycji: Σ_s x_{p,s} ≤ 1 dla każdego p,
3. budżet: Σ_{p ∈ P_market} Σ_s c_p · x_{p,s} ≤ B,
4. limit transferów: Σ_{p ∈ P_market} Σ_s x_{p,s} ≤ K,
5. tylko dopuszczalne pozycje: x_{p,s} = 0, gdy a_{p,s} = 0.

Ten sam model (te same dane, cel i ograniczenia) rozwiązuje każda metoda: programowanie
całkowitoliczbowe (optimum – punkt odniesienia), relaksacja liniowa (górne ograniczenie),
algorytm zachłanny, genetyczny, symulowane wyżarzanie oraz metody bazowe (losowy wybór,
ranking oceny, relacja ocena/cena).

### Decyzje (zaakceptowane 9.12.2026)

**A. Czy zawodnik może grać na innej pozycji niż swoja?** (najważniejsza)
Gdyby tylko na swojej: 63 z 96 klubów w 2023/24 nie ma kompletu do 4-3-3 (np. brak
nominalnego lewoskrzydłowego) – algorytm musiałby kupować „na siłę” albo zadanie nie miałoby
rozwiązania. Propozycja – tabela przydatności:

| Pozycja zawodnika → pozycja w składzie | a_{p,s} |
|---|---|
| ta sama rola | 1,0 |
| ta sama rola po drugiej stronie (LB↔RB, LW↔RW) | 0,9 |
| sąsiednia rola (DM↔CM, CM↔AM, AM↔LW/RW, LW/RW↔ST, CB↔DM, LB/RB↔CB) | 0,8 |
| pozostałe | 0 (niedozwolone); bramkarz tylko w bramce |

**B. Kandydaci z rynku** – wszyscy z oceną i wyceną w sezonie t (bez zawodników klubu X).
Zawodnik z dwoma klubami w sezonie – liczy się wiersz klubu, w którym grał najwięcej.

**C. Koszt** – wycena Transfermarkt z sezonu t (bez marży, pensji i sprzedaży własnych
zawodników – uproszczenie opisane w pracy).

**D. Rozmiary zadań do eksperymentów (H2)** – propozycja: losowe podzbiory kandydatów
50 / 200 / 500 / wszyscy (ok. 1 600) / wszystkie sezony razem (ok. 10 000); budżety
20 / 50 / 100 mln €; K = 1, 3, 5. Uwaga: ten model ma strukturę przydziału, więc solver
może go rozwiązywać bardzo szybko także dla dużych zadań – wtedy H2 może się nie potwierdzić,
a to też jest poprawny wynik badań (zasada projektu: nie dopasowujemy modelu do hipotez).

### Rozszerzenia modelu (dodane 9.12.2026, za zgodą autora; domyślnie wyłączone) – do 3.4.4 / 3.4.5

**Ceny z prawdziwych transferów** (`backend/app/core/market_prices.py`): 11 920 płatnych transferów
2018/19–2025 (transfers.csv), iloraz kwota / wycena:

| Wycena | transferów | 1. kwartyl | mediana | 3. kwartyl |
|---|---|---|---|---|
| < 5 mln € | 8 939 | 0,47 | 0,86 | 1,50 |
| 5–20 mln € | 2 292 | 0,63 | 0,96 | 1,33 |
| 20–50 mln € | 570 | 0,75 | 1,00 | 1,20 |
| ≥ 50 mln € | 119 | 0,79 | 1,01 | 1,20 |

Wniosek: założenie C („koszt = wycena”) jest zgodne z typową kwotą transferu (mediana ≈ 1,0 dla droższych
zawodników). Użycie: przedział „realnej ceny” (kwartyle) przy transferach w aplikacji; scenariusz
pesymistyczny c_p = wycena × 3. kwartyl; przychód ze sprzedaży = wycena × mediana.

**Sprzedaż własnych zawodników.** Zmienne y_p ∈ {0,1} dla zawodników klubu (v_p – przychód ze sprzedaży):
- Σ_s x_{p,s} + y_p ≤ 1 (sprzedany zawodnik nie gra),
- Σ_p y_p ≤ L (limit sprzedaży),
- budżet: Σ c_p x_{p,s} ≤ B + Σ v_p y_p.
Dla ustalonego składu najlepiej sprzedać L najdroższych zawodników spoza składu, więc heurystyki liczą
sprzedaż tą samą funkcją oceny składu – wszystkie metody rozwiązują ten sam model (sprawdzone testem:
solver = przegląd zupełny na 100 losowych małych zadaniach).

**Limit wieku (wymaganie taktyczne / sportowe).** Σ_{p: wiek_p ≥ 30} Σ_s x_{p,s} ≤ A.

Przy L = 0 i bez limitu A model jest identyczny z bazowym. Złożoność się nie zmienia (dalej NP-trudny);
zmienne y dodają najwyżej kilkadziesiąt zmiennych.

---

## 3. Pierwszy wynik na prawdziwych danych (kontrola, nie eksperyment)

Arsenal FC, sezon 2023/24, 4-3-3, budżet 50 mln €, maks. 3 transfery
(16 własnych zawodników z oceną, 1 586 z rynku, 5 928 zmiennych decyzyjnych):

| Metoda | Wartość celu | Koszt | Czas |
|---|---|---|---|
| programowanie całkowitoliczbowe (optimum) | 798,35 | 17,5 mln € | ok. 1,8 s |
| relaksacja liniowa (górne ograniczenie) | 798,35 | – | 0,06 s |
| algorytm zachłanny | 798,35 | 17,5 mln € | 0,002 s |
| symulowane wyżarzanie | 780,10 | 32,0 mln € | 0,05 s |
| algorytm genetyczny | 774,70 | 25,0 mln € | 0,13 s |
| ranking oceny (bazowa) | 772,87 | 50,0 mln € | 0,001 s |
| relacja ocena/cena (bazowa) | 685,77 | 0 € | 0,002 s |
| wybór losowy (bazowa) | 529,04 | 24,0 mln € | 0,001 s |

Obserwacje do dalszej pracy (nie wnioski – te dopiero z eksperymentów w rozdziale 5):
- relaksacja dała tę samą wartość co optimum – model ma strukturę przydziału, więc relaksacja
  bywa całkowitoliczbowa; to ważne dla H2,
- optimum kupuje tanich zawodników z wysokimi percentylami (Murić, Hübers, Hummels) – skutek
  pominięcia siły lig i wieku w ocenie; do opisania jako ograniczenie albo rozszerzenie modelu,
- parametry GA i SA wybrane strojeniem na sezonie 2022/23 (opis: docs/experiments/experiments.md).
