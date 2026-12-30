# Historia projektu Elevenfold – od początku do końca

Ten plik opowiada, **co zrobiliśmy, w jakiej kolejności i dlaczego**. Czytaj go od góry do dołu.
Szczegóły każdego etapu (liczby, problemy, decyzje) są w dzienniku:
`~/Desktop/Praca_Magisterska/dane_magisterka/cleaning_data/work_log.md` (sesje 1–5j).

Stan na 28.12.2026: **aplikacja w wersji ostatecznej** – 9 ekranów, 25 endpointów API, 223 testy automatyczne,
eksperymenty do rozdziału 5 policzone, dokumentacja i przewodnik do pracy aktualne.

## Cała droga w skrócie

| Kiedy | Co zrobiliśmy | Rozdział pracy |
|---|---|---|
| 6–7.12.2026 | dane: oczyszczenie Transfermarkt i FBref, łączenie źródeł (98,1% zawodników) – etap 1 | 4.1, 5.1 |
| 9.12.2026 | baza SQLite, backend FastAPI, pierwsze ekrany – etapy 2–3 | 3.2, 3.3, 4.2, 4.4 |
| 9.12.2026 | model oceny zawodnika, model optymalizacyjny, 8 metod, eksperymenty, testy, H3 – etapy 4–11 | 3.4, 4.3, 4.6, 5 |
| 26.12.2026 | lista obserwowanych, porządki – etap 12 | 3.3, 4.2 |
| 27.12.2026 | nowe menu, News, Gabinet z boiskiem 3D, 14 formacji, Taktyka, styl „Arena” – etapy 13–23 | 3.5, 4.5 |
| 28.12.2026 | paleta „Murawa nocą”, tablica i karta skauta, mapa algorytmów, porządki końcowe – etapy 24–28 | 3.5, 4.5, 5.3 |

---

## Etap 0. Punkt wyjścia

- **Temat:** aplikacja wspierająca decyzje transferowe i taktyczne w piłce nożnej,
  z modelem optymalizacyjnym wyboru zawodników.
- **Spis treści i założenia badawcze** zatwierdził promotor. Cel badań: pokazać, że model
  optymalizacyjny rozwiązywany algorytmami daje lepsze rekomendacje niż proste metody wyboru,
  przy ograniczeniach budżetu i składu. Trzy hipotezy: H1 (jakość), H2 (czas a rozmiar zadania),
  H3 (stabilność metod losowych).
- **Projekt wyglądu:** plik HTML „Elevenfold-projekt-UI-final.html” (styl „transmisja meczowa”).
- **Źródła danych:** Transfermarkt (zawodnicy, kluby, wyceny) i FBref (statystyki meczowe).

## Etap 1. Przygotowanie danych (sesje 1–4, 6–7.12.2026) → rozdział 4.1

Folder `~/Desktop/Praca_Magisterska/dane_magisterka/cleaning_data`, notatniki Jupyter 01–08.

1. **Transfermarkt** (notatniki 01–03): zawodnicy, historia wycen, kluby. Wybór potrzebnych
   kolumn, kontrola braków i duplikatów, ujednolicenie pozycji do 13 ról (GK, CB, LB, … ST),
   cena zawodnika = ostatnia wycena w danym sezonie.
2. **FBref** (notatnik 04): statystyki z sezonów 2018/19–2024/25 dla 5 lig (Premier League,
   LaLiga, Serie A, Bundesliga, Ligue 1), przeliczone na 90 minut.
3. **Kody krajów** (notatnik 05): wspólny zapis obywatelstwa w obu źródłach.
4. **Łączenie źródeł** (notatnik 06, najtrudniejsza część): imię i nazwisko + rok urodzenia,
   potem klub i sezon; 21 decyzji ręcznych z uzasadnieniem. Połączono 98,1% zawodników
   (99,9% rozegranych minut); niepewnych przypadków nie łączyliśmy.
5. **Zbiór wynikowy** (notatniki 07–08): 19 270 wierszy „zawodnik w klubie w sezonie”;
   zbiór do modelu (min. 900 minut): 10 445 wierszy, 3 712 zawodników.

Ważne decyzje: próg 900 minut, sezon 2024/25 niepełny (ok. 40% minut) ale zostaje,
zawodnik z dwoma klubami w sezonie = dwa wiersze. Surowe dane nigdy nie były zmieniane.

## Etap 2. Fundament aplikacji i baza danych (sesja 5) → rozdziały 3.2, 3.3, 4.2

- Projekt w `~/Projects/elevenfold` (repozytorium Git).
- **Baza SQLite:** 28 tabel, 2 widoki; słowniki (ligi, sezony, role), kluby, zawodnicy, wyceny,
  statystyki, formacje, a także tabele aplikacji (scenariusze, uruchomienia algorytmów).
  Import z oczyszczonych plików jednym skryptem; baza zawsze budowana od zera.
- Testy sprawdzają, że baza zgadza się z plikami źródłowymi (liczby wierszy, sumy, klucze).

## Etap 3. Backend i pierwsze ekrany (sesja 5b) → rozdziały 3.5, 4.4, 4.5

- **Backend FastAPI** (Python): warstwy routes → services → repositories → baza.
- **Frontend React** (Vite): wygląd przeniesiony z projektu HTML.
- Pierwsze ekrany: Gabinet, Baza zawodników (filtry, sortowanie), Profil zawodnika.

## Etap 4. Model oceny zawodnika (sesja 5c) → rozdział 3.4.2

- Każdy zawodnik dostaje **ocenę 0–100** w swojej roli i sezonie: dla każdego kryterium
  (np. przechwyty na 90 min) liczymy **percentyl** wśród zawodników tej samej roli w 5 ligach,
  a ocena to **średnia ważona** percentyli. Wagi dla 8 grup ról.
- Ocena jest **wyjaśnialna**: widać wkład każdego kryterium (suma wkładów = ocena).
- Wynik kontrolny sensowny (np. Wirtz, Palmer, Leão wysoko). Znane słabości: zawodnicy drużyn
  dominujących w posiadaniu (Rodri, Saliba) mają zaniżone oceny defensywne; bramkarze 2022/23
  bez części danych w źródle.

## Etap 5. Model optymalizacyjny i algorytmy (sesja 5d) → rozdziały 3.4.3, 4.3

- **Zadanie:** klub chce uzupełnić wyjściową jedenastkę w danej formacji, mając budżet B i limit
  K transferów. Zmienne x[p,s] = 1, gdy zawodnik p gra na pozycji s. Cel: maksymalna suma
  „ocena × przydatność na pozycji”. Ograniczenia: każda pozycja raz, zawodnik najwyżej raz,
  budżet, limit transferów, tylko dozwolone pozycje.
- **Przydatność na pozycji** (decyzja A): swoja pozycja 100%, druga strona boiska 90%,
  pozycja sąsiednia 80%, pozostałe niedozwolone. Bez tego 63 z 96 klubów nie miałoby
  kompletu zawodników do 4-3-3.
- **8 metod** rozwiązujących dokładnie to samo zadanie: programowanie całkowitoliczbowe
  (PuLP + HiGHS, daje optimum), relaksacja liniowa (górne ograniczenie), algorytm zachłanny,
  algorytm genetyczny, symulowane wyżarzanie oraz 3 metody bazowe (losowy wybór, ranking
  oceny, relacja ocena/cena). Stały seed → wyniki powtarzalne.
- Sprawdzenie poprawności: na małych zadaniach porównanie z przeglądem wszystkich możliwości.

## Etap 6. Eksperymenty (sesja 5e) → rozdział 5

- Skrypt `scripts/experiments/run_experiments.py`: 10 klubów (2 na ligę, losowanie ze stałym
  seedem), 3 warianty budżetu (20/50/100 mln €, 1/3/5 transferów), 4 rozmiary rynku
  (50/200/500/cały), razem 120 zadań i 960 wyników; seria H3 – 10 powtórzeń metod losowych.
- Wyniki zapisują się do plików CSV + opis środowiska (komputer, wersje bibliotek).

## Etap 7. Algorytmy w aplikacji i wszystkie ekrany (sesja 5f) → rozdziały 4.4, 4.5

- API do oceny, składu, optymalizacji, scenariuszy i wyników eksperymentów (21 endpointów).
- Wszystkie 8 modułów: Gabinet, Baza zawodników, Profil (z rozbiciem oceny), Porównywarka,
  Budowanie składu, Taktyka, Optymalizacja, Scenariusze.

## Etap 8. Testy, strojenie, hipoteza H3 (sesje 5g–5i) → rozdziały 4.6, 5

- **Testy systemowe:** cała ścieżka użytkownika oraz optymalizacja w każdej lidze i formacji
  z niezależnym sprawdzeniem wyniku. Test znalazł prawdziwy błąd (metoda mogła zostawić pustą
  pozycję) – poprawiony (rezerwa liczona algorytmem węgierskim).
- **Strojenie GA i SA** na innych danych (sezon 2022/23) niż eksperymenty (2023/24), przy tym
  samym budżecie obliczeń (30 000 składów): GA 4,63% → 2,84% luki do optimum.
- **H3:** stabilność mierzona **wartością celu** (współczynnik zmienności, rozstęp, najgorsza luka);
  próg CV ≤ 2% na zadaniu. Wynik: GA 9/10, SA 7/10 klubów → H3 częściowo potwierdzona.

## Etap 9. Nowocześniejszy wygląd (sesja 5j)

- Boisko z projektu wyglądu, **tablica taktyczna** z przeciąganiem zawodników i podświetlaniem
  dopasowania (100/90/80%), punkty na żywo, przymierzanie transferów z rynku.
- „Mój klub” na górnym pasku zamiast formularzy; Gabinet jako pulpit klubu.
- Wygląd zaakceptowany; drobne poprawki – na końcu.

## Etap 10. Zgodność badań ze spisem treści (sesja 5l)

Spis treści obiecuje: powtarzanie metod losowych w każdym scenariuszu, testy statystyczne (5.2.3)
i zmianę wag (pytanie 3). Dodaliśmy: 5 powtórzeń GA/SA/losowego w każdym z 120 zadań, testy
Friedmana i Wilcoxona z korektą Holma, nachylenie czasu (H2), 10 zaburzeń wag ±20% oraz 4 wykresy PNG.

## Etap 11. Realizm modelu (sesja 5m, decyzja autora)

Z surowych danych policzyliśmy parametry realizmu (`scripts/analysis/realism_parameters.py`):
- **ceny**: 11 920 prawdziwych transferów – typowa kwota ≈ wycena (potwierdza założenie modelu);
  w aplikacji przedział „realnej ceny” i scenariusz cen pesymistycznych,
- **siła lig**: przesunięcie oceny z 492 zawodników zmieniających ligę (PL +3,8 … Bundesliga −2,9 pkt),
  sprawdzone meczami Ligi Mistrzów,
- **forma z dwóch sezonów**: waga poprzedniego sezonu 0,52 (z regresji),
- **model**: sprzedaż własnych zawodników (przychód powiększa budżet) i limit zawodników 30+,
- **porównanie formacji** w aplikacji. GA i SA nastrojone ponownie tą samą procedurą.

## Etap 12. Lista obserwowanych i porządki (sesja 6, 26.12.2026) → rozdziały 3.3, 4.2

- **Pomysły autora:** logowanie trener/skaut oraz nowocześniejsza wyszukiwarka z listą obserwowanych
  i informacją „czy zawodnik pasuje do składu”. Decyzja: najpierw wyszukiwarka; logowanie później
  jako prosty wybór roli (Skaut / Trener) bez haseł – hasła nic nie wnoszą do badań, a to dużo pracy.
- **Baza:** nowa tabela `watchlist_players` (klub, zawodnik w sezonie, notatka skauta, data;
  ten sam zawodnik raz na liście klubu). Utworzona też w istniejącej bazie bez przebudowy, więc
  scenariusze zostały. Baza ma 28 tabel. Ekran wyszukiwarki – 4 kroki w `docs/next_steps.md`.
- **Porządki:** folder z danymi przeniesiony do `~/Desktop/Praca_Magisterska/dane_magisterka`;
  ścieżka w aplikacji jest teraz w jednym miejscu (`backend/app/core/config.py`).
- Model matematyczny i wyniki eksperymentów **bez zmian**. 210 testów przechodzi.

## Etap 13. Nowe menu i News (sesja 7, 27.12.2026) → rozdziały 3.5, 4.4, 4.5

- **Menu boczne** po lewej z ikonami (biblioteka lucide-react, zgoda autora), w grupach jak działy
  klubu: Klub, Skauting, Drużyna, Analiza. Na wąskim ekranie same ikony, na telefonie pasek u góry.
- **News** – codzienne wiadomości dla dyrektora sportowego, liczone przez backend
  (`backend/app/services/club_news_service.py`, adres `/api/clubs/{id}/news`) z tych samych danych
  co Gabinet: najsłabszy punkt XI z kandydatem z rynku, pozycje bez zmiennika (z nazwiskami, także
  rezerwowi bez oceny), gra poza pozycją, największy spadek i zwyżka formy, zawodnicy 30+, zawodnicy
  bez oceny. Wiadomości mają ważność (pilne / uwaga / dobre wieści / informacja) i filtr.
- Zasada: News niczego nie wymyśla – nie ma kontuzji, kontraktów ani celów zarządu, bo nie ma ich w danych.
- Model matematyczny i wyniki eksperymentów bez zmian.

## Etap 14. Nowy Gabinet z boiskiem 3D (sesja 7, 27.12.2026) → rozdziały 3.5, 4.4, 4.5

- **Boisko 3D** (three.js + @react-three/fiber, zgoda autora): widok zza własnej bramki, obracanie
  myszką, przycisk „Widok z ławki”, najechanie unosi zawodnika i pokazuje szczegóły, kliknięcie otwiera
  profil. Biblioteka 3D ładuje się tylko w Gabinecie (osobny plik), a bez WebGL pokazuje się boisko 2D.
- **Siła formacji** jako wykres linii (kropka = zawodnik, romb = średnia) + komentarz aplikacji
  o ustawieniu (najmocniejsza i najsłabsza linia, najsłabszy zawodnik, braki zmienników, gra poza pozycją).
- **Głębia kadry z nazwiskami**: kto gra w XI i kto może go zastąpić (z oceną i bez oceny).
- **Porządek w architekturze:** obliczenia Gabinetu (średnie linii, głębia, najsłabszy punkt) przeniesione
  z Reacta do backendu (`squad_analysis_service.py`, `/api/clubs/{id}/overview`) – zgodnie z zasadą
  „żadnej matematyki w interfejsie”; News korzysta z tej samej analizy głębi kadry.
- Model matematyczny i wyniki eksperymentów bez zmian.
- **Przebudowa tego samego dnia („centrum dowodzenia”, prośba autora: mniej kart, wygląd jak w grze
  menedżerskiej):** górny pasek klubu z liczbami, boisko 3D w środku (★ lider, ⚠ bez zmiennika,
  ! poza pozycją), z lewej segmentowe paski siły linii, z prawej karta wybranego zawodnika (ocena,
  punkty na pozycji, zmiennicy, przy najsłabszym punkcie – transfer), pod boiskiem ławka, na dole
  pasek Asystenta z komentarzem. Usunięte z Gabinetu: osobne kafelki głębi, lista liderów, scenariusze
  (mają własną zakładkę). Dane i API bez zmian.

## Etap 15. Budowanie składu w nowym wyglądzie i 14 formacji (sesja 7, 27.12.2026) → rozdziały 3.3, 3.4.5, 4.5

- **10 nowych formacji** (prośba autora: „wszystkie dostępne ustawienia”): 3-4-3, 4-1-4-1, 4-4-1-1,
  4-1-2-1-2 (romb), 4-2-2-2, 4-3-2-1, 3-4-1-2, 3-4-2-1, 5-3-2, 5-4-1. Dodane jako wiersze danych
  w `schema.sql` (tabele `formations`, `formation_slots`) i w bazie – struktura bazy bez zmian.
  Role na pozycjach z istniejącej listy 13 ról, więc model przydatności (1,0 / 0,9 / 0,8) działa bez zmian.
- **Eksperymenty i porównanie formacji bez zmian** – dalej 4 formacje podstawowe (wyniki z rozdziału 5
  pozostają ważne). Test: dla każdej nowej formacji da się ułożyć XI (11 pozycji, 1 bramkarz).
- **Budowanie składu** w układzie jak Gabinet: górny pasek (siła XI na żywo, różnica do najlepszej XI,
  transfery), z lewej formacje pogrupowane (czwórka / trójka / piątka z tyłu) i siła linii, w środku
  tablica z przeciąganiem, z prawej karta pozycji z „przymierzaniem” z rynku, na dole kadra jako karty.
  Logika tablicy bez zmian.
- **News jako skrzynka wiadomości** (jak w grze menedżerskiej): z lewej lista z filtrem ważności i „nadawcą”
  (etykieta działu klubu według rodzaju wiadomości – np. dział skautingu, sztab), z prawej otwarta wiadomość:
  treść, szczegóły, zawodnicy w sprawie (link do profilu) i przycisk do właściwego modułu. Dane bez zmian.
- Poprawka: style ławki w Gabinecie miały te same nazwy co kadra w Budowaniu składu – rozdzielone (`club-bench`).

## Etap 16. Taktyka jak ekran składu w grze (sesja 7, 27.12.2026) → rozdziały 3.4.5, 3.5, 4.5

- **Pionowe boisko z kartami zawodników** (prośba autora: „jak w FIFIE”): każdego zawodnika można postawić
  na każdej pozycji (przeciąganie lub klikanie, zamiana miejsc, zmiana z rezerwy). Karta od razu pokazuje
  punkty na tej pozycji i spadek (▼): swoja pozycja 100%, druga strona 90%, sąsiednia 80%, obca – 0 pkt
  (czerwona, pulsująca karta i ostrzeżenie „algorytmy nigdy by go tu nie wystawiły”).
- **Ważne dla pracy:** model przydatności bez zmian – żadnych wymyślonych wartości pośrednich (np. 50%
  dla obrońcy w ataku); tablica pokazuje dokładnie to, co liczą algorytmy.
- Panel: ocena całego ustawienia (kto traci i ile), a dla wybranego – „gdzie zagra najlepiej w tej formacji”.
  Niżej zostały zasady: tabela przydatności i kryteria oceny w roli.
- Wybór formacji jako wspólny komponent (`FormationPicker`) – Taktyka i Budowanie składu.
- Poprawiony nieaktualny opis na ekranie: ocena MA korektę siły ligi i formy z dwóch sezonów (od 9.12.2026).
- Poprawki po uwagach autora: na boisku kółka zamiast kart; zamiast ogólnych kryteriów roli – statystyki
  klikniętego zawodnika (wartość na 90 min, percentyl w roli, waga, wkład, korekty siły ligi i formy) z `/api/players/{id}/ratings`.
- Tabela przydatności jako kolorowa siatka „Gdzie może zagrać zawodnik” (polskie nazwy ról, 100 / 90 / 80 / 0,
  podświetlony wiersz roli klikniętego zawodnika) – materiał do ilustracji w podrozdziale 3.4.5.

## Etap 17. Baza zawodników i profil w nowym wyglądzie (sesja 7, 27.12.2026) → rozdziały 3.5, 4.4, 4.5

- **Wyszukiwarka:** ten sam układ co Gabinet i Taktyka – pasek z liczbami (wyniki, sezon, liga, liczba filtrów),
  filtry jako przyciski po lewej (sezon, liga, formacja, rola, minuty, wiek, wartość), lista zawodników
  z pierścieniem oceny, rolą, klubem, paskiem minut i wartością. Filtry nadal w adresie strony.
- **Ocena w wynikach (API):** `/api/players` zwraca pole `rating` (ocena z modelu, ta sama co w profilu)
  i pozwala sortować po ocenie (`sort_by=rating`). To realizuje „krok 1” planu nowej wyszukiwarki z 26.12.2026.
  Test: `test_search_results_carry_model_rating` (kolejność malejąca, brak oceny poniżej 900 minut,
  ocena w wyszukiwarce = ocena w profilu).
- **Profil:** pasek z zawodnikiem i liczbami, kafelki sezonów z oceną (kliknięcie zmienia sezon), rozbicie oceny
  wybranego sezonu, wartość rynkowa, statystyki. Na start – najnowszy sezon z oceną. Przycisk „Porównaj”.
- Rozbicie oceny to jeden wspólny komponent (`RatingBreakdown`) – profil i Taktyka pokazują ocenę identycznie.
- Model oceny bez zmian.

## Etap 18. Gabinet premium – „stadion nocą” (sesja 7, 27.12.2026) → rozdział 4.5

- Rozwinięcie zatwierdzonego stylu „transmisja meczowa” (v3), bez zmiany treści i danych.
- **Boisko 3D jako scena na całą szerokość:** ciemna murawa w pasy, cztery reflektory w narożnikach,
  bandy LED wzdłuż linii, winieta (ciemne brzegi). Zawodnicy to świecące dyski z poświatą w kolorze oceny,
  wybrany zawodnik „oddycha” światłem, a tabliczki mają ocenę w kółku i nazwisko na plakietce.
- **Panele jako szkło nad stadionem** (półprzezroczyste z rozmyciem): siła linii po lewej, zawodnik po prawej.
  Mniej ramek, jeden kolor akcentu, większe liczby w nagłówku (dwa rzędy: klub i przyciski, pod spodem liczby).
- Płynne wejście elementów po otwarciu strony (wyłączone, gdy system prosi o ograniczenie ruchu).
- Bez nowych bibliotek: tylko three.js (już używany) i CSS; style zawężone do Gabinetu (klasa `command-premium`).

## Etap 19. Gabinet „Arena” – styl menu gry piłkarskiej (sesja 7, 27.12.2026) → rozdziały 3.5, 4.5

- Dwa wcześniejsze warianty („stadion nocą”, czarno-złoty „Matchday Noir”) autor odrzucił jako mało nowoczesne;
  na pytanie o wzór wybrał **menu gry piłkarskiej**. Pliki odrzuconego wariantu usunięto przed zapisem w gicie.
- Świecące tło (fiolet, turkus, róż), szklane panele, gradientowe przyciski, animacje wejścia (wyłączane
  przy „ogranicz ruch” w systemie).
- **Karty zawodników** (`ArenaCard.jsx`) w trzech poziomach według punktów na pozycji z API: złota 75+,
  srebrna 60–74, brązowa poniżej 60; różowy znaczek % przy grze poza pozycją.
- Boisko pionowe z kartami (`ArenaPitch.jsx`, pozycje z `formationLayout.js`), widok 3D jako drugi (przełącznik).
- Lewy panel: ocena drużyny w sześciokącie, paski linii (ATK/POM/OBR/BR), zadania sztabu (wnioski Asystenta).
- Prawy panel: duża karta klikniętego zawodnika z 6 percentylami kryteriów oceny (`/api/players/{id}/ratings`),
  ocena / na pozycji / dopasowanie, zmiennik, przyciski Profil i Zamień.
- Dół: ławka jako rząd kart (bez oceny = pusta karta), „Ruch, który da najwięcej” – karta teraz → zysk → karta kandydata.
- Bez nowych bibliotek i bez zmian w backendzie; model i dane bez zmian.

## Etap 20. Styl „Arena” w całej aplikacji, kółka zamiast kart (sesja 7, 27.12.2026) → rozdział 4.5

- Decyzja autora: ten sam wygląd na wszystkich ekranach; w Gabinecie kółka zamiast kart (czytelniejsze).
- `ArenaCard.jsx` → `ArenaToken.jsx`: kółko z obręczą złotą / srebrną / brązową (te same progi 75 / 60
  punktów na pozycji), w środku punkty i rola, pod spodem nazwisko; duże kółko z 6 percentylami w panelu zawodnika.
- Motyw ciemny przestawiony na paletę „Arena” w tokenach (`:root` w `global.css`) – granat, szklane panele,
  turkus/róż/fiolet, świecące tło na całej stronie, gradientowe przyciski główne, aktywna pozycja menu z gradientem.
  Dzięki tokenom nowy wygląd dostały od razu wszystkie ekrany, bez zmian w ich kodzie. Motyw jasny bez zmian.
- Sprawdzone w przeglądarce: Gabinet, News, Baza zawodników, Profil, Porównywarka, Budowanie składu, Taktyka,
  Optymalizacja, Scenariusze. Model, dane i backend bez zmian.

## Etap 21. Taktyka w stylu „Arena” (sesja 7, 27.12.2026) → rozdział 4.5

- Autor: boisko w Taktyce za duże i niepasujące do reszty – ekran przebudowany na układ Gabinetu.
- Trzy kolumny: formacja i legenda po lewej, mniejsze boisko (do 430 px szerokości) w środku, ocena ustawienia
  albo kliknięty zawodnik po prawej (duże kółko, ocena, dopasowanie, punkty tutaj, „gdzie zagra najlepiej”).
- Kółka jak w Gabinecie (`ArenaToken`): obręcz złota / srebrna / brązowa według punktów na pozycji,
  **czerwona przy pozycji obcej (przydatność 0 → 0 pkt)**, różowy znaczek 90% / 80% przy pozycji sąsiedniej.
- `ArenaPitch` dostał opcjonalne przeciąganie (zawodnik na zawodnika = zamiana, z rezerwy na pozycję = zmiana);
  rezerwowi jako rząd kółek, po kliknięciu pozycji pokazują punkty, jakie daliby na niej.
- Pod spodem bez zmian w treści: statystyki klikniętego zawodnika i siatka „Gdzie może zagrać zawodnik”.
- Zasady liczenia (ocena × przydatność z modelu) bez zmian; `TacticsPitch.jsx` nie jest już używany.

## Etap 22. Taktyka „żyje”: kliknięcie = wybór zawodnika, asystent pozycji (sesja 7, 27.12.2026) → rozdziały 3.4, 4.5

- Problem zgłoszony przez autora: po kliknięciu innego zawodnika statystyki zostawały dla poprzedniego.
  Przyczyna: kliknięcie drugiego zawodnika przy zaznaczonym pierwszym **zamieniało ich miejscami** i zaznaczenie
  przechodziło na starego zawodnika. Teraz: kliknięcie (boisko albo ławka) = wybór, zamiana = przeciąganie
  albo przycisk asystenta / kliknięcie pozycji na małym boisku.
- Prawy panel: statystyki wybranego zawodnika (kryteria roli z percentylem w roli i sezonie, korekty) –
  dane z `/api/players/{id}/ratings`; dla rezerwowego – ocena, wiek, minuty.
- Dół: „Gdzie zagra” – małe boisko z tym zawodnikiem na każdej pozycji formacji (obręcz = punkty tam),
  ranking 10 ról od najlepszej do najgorszej (pasek = przydatność) i **asystent tekstowy**
  (`utils/positionAdvice.js`): najlepsza pozycja, najlepsza alternatywa, gdzie daje 0 pkt i jakie przestawienie
  zwiększy sumę XI (z przyciskiem „Ustaw jako …”).
- Liczenie bez zmian modelu: punkty = ocena × przydatność (ta sama tabela co w algorytmach); asystent tylko
  porządkuje te liczby i opisuje je zdaniami. Pełna tabela przydatności zwinięta pod spodem (rysunek do 3.4).

## Etap 23. Optymalizacja czytelna dla człowieka (sesja 7, 27.12.2026) → rozdziały 4.5, 5

- Autor: „nie wiem, co ta zakładka w ogóle pokazuje”. Ekran przebudowany w stylu „Arena” tak, żeby
  opowiadał wynik zamiast pokazywać tabelę liczb.
- Na górze trzy kroki „jak to działa” (ustawiasz zadanie → algorytmy szukają → dostajesz plan); ustawienia
  uproszczone do budżetu i liczby transferów, realizm rynku / metody / seed zwinięte w „Więcej ustawień”.
- Wynik (`OptimizationResults.jsx`, też w Scenariuszach): werdykt jednym zdaniem („Kup 3 zawodników za 30 mln €,
  drużyna 728,6 → 821,1 pkt”), karty transferów **kto wchodzi → kogo zastępuje → zysk na pozycji** (obecna XI
  z pola `current_lineup` odpowiedzi API), boisko z kółkami i znacznikiem NOWY.
- „Jak poradziły sobie algorytmy”: każda metoda z jednym zdaniem opisu (rozdział 4.3), pasek = % najlepszego
  wyniku, ocena słowna (optimum / bardzo blisko / blisko / daleko / łamie ograniczenia), czas; kliknięcie pokazuje
  skład tej metody. Pełna tabela zwinięta „do pracy”.
- Porównanie formacji na paskach; wyniki eksperymentów (rozdział 5) zwinięte na dole z dopiskiem, że to średnie
  dla wielu klubów, a nie wynik wybranego klubu.
- Bez zmian w backendzie, modelu i algorytmach. Test w przeglądarce utworzył scenariusz nr 9 – usunięty po sprawdzeniu.

## Etap 24. Paleta „Murawa nocą” (sesja 8, 28.12.2026) → rozdziały 3.5, 4.5
- Powód (autor): fioletowo-różowe akcenty kojarzyły się z grą EA FC – aplikacja nie ma kopiować gry.
- Porównane warianty: zieleń, grafit + pomarańcz (B1, B2), stal + lód; autor wybrał zieleń z gradientem i szkłem.
- Ciemnozielone tło z poświatą, gradient szmaragd → mięta (przyciski, aktywne elementy), złoto jako drugi kolor
  (wyróżnienia, „ruch, który da najwięcej”, znacznik NOWY, % dopasowania), jasna mięta = dobra wiadomość, czerwień = problem.
- Boisko z miętową krawędzią i jaśniejszą murawą, żeby nie zlewało się z zielonym tłem.
- Zmiana tylko w `frontend/src/styles/global.css` (tokeny i kolory wpisane wprost); układ ekranów, model, algorytmy i baza bez zmian.

## Etap 25. Wyszukiwarka i profil zawodnika – jaśniej i czytelniej (sesja 8, 28.12.2026) → rozdział 4.5
- Prośba autora: w wyszukiwarce „za dużo zieleni, ciężko coś zobaczyć”; profil bardziej profesjonalny.
- Oceny w całej aplikacji w kolorach poziomów jak obręcze kółek: złoto 75+, srebro 60–74, brąz 35–59, czerwień < 35
  (`ratingColor` w `PlayerAvatar.jsx`, tokeny `--tier-gold/silver/bronze`); zieleń zostaje tylko jako akcent wyboru.
- Wyszukiwarka: jaśniejsze neutralne panele, naprzemienne wiersze, szare paski minut, widoczne inicjały w kółkach,
  delikatniejsze zaznaczenie filtrów.
- Profil: duże kółko oceny z obręczą poziomu, „Mocne strony” (percentyl 75+) i „Do poprawy” (poniżej 35) – tylko
  posortowane percentyle z API, bez nowych obliczeń; jaśniejsze panele.

## Etap 26. Wyszukiwarka jako „tablica skauta”, profil jako „karta skauta” (sesja 8, 28.12.2026) → rozdział 4.5
- Autor obejrzał podgląd koncepcji i dwa warianty listy (A – siatka danych, B – ranking z paskiem oceny); wybrał B.
- Wyszukiwarka: duże pole wyszukiwania, filtry jako pigułki z listą rozwijaną (zamiast kolumny przycisków), szybkie
  skróty (najwyżej oceniani, młode talenty ≤ 21, do 20 mln €, najdrożsi – gotowe zestawy istniejących filtrów),
  ranking `ScoutList` i szybki podgląd `PlayerPeek` obok (kliknięcie = podgląd, dwuklik / przycisk = pełny profil).
- Profil: werdykt skauta w nagłówku, kariera jako rząd kółek sezonów (obręcz według oceny, kliknięcie zmienia sezon).
- Werdykt (`utils/playerSummary.js`) tylko porządkuje percentyle z API – bez nowych obliczeń i bez zmian w backendzie.
- Odłożone (wymagają nowych funkcji backendu, decyzja autora): „podobni, tańsi zawodnicy”, dopasowanie do mojego
  składu w podglądzie, forma z kilku sezonów na liście, wyszukiwanie opisem, obserwowani.

## Etap 27. Optymalizacja: mapa algorytmów, tablica zmian, najlepsza XI (sesja 8, 28.12.2026) → rozdziały 4.5, 5.3
- Prośba autora: wyniki algorytmów nowocześniej (wykres), transfery i najlepsza XI czytelniej.
- „Mapa algorytmów” (`MethodChart.jsx`): każda metoda to punkt – w poziomie czas działania (skala logarytmiczna),
  w pionie % najlepszego wyniku; kolor = rodzaj metody (dokładna / optymalizacyjna / bazowa), pas = strefa 98–100%.
  Pokazuje wprost kompromis jakość ↔ czas (pytanie badawcze 2, H2). Obok podium metod (1.–7.), kliknięcie wybiera skład.
- Transfery jako tablica zmian: schodzi (wyszarzone kółko) → wchodzi (kółko z oceną) → cena → zysk na pozycji.
- Na boisku przy nowych zawodnikach złota plakietka z zyskiem punktów (np. +38,7) zamiast samego „NOWY”
  (`ArenaPitch` – nowy parametr `badges`); pod tablicą zmian najlepsza XI linia po linii.
- Liczby wyłącznie z API; w komponentach tylko przeliczenie wyniku na % najlepszego i rozmieszczenie punktów.
  Test w przeglądarce utworzył scenariusz nr 12 – usunięty.

## Etap 28. Porządki końcowe i wersja ostateczna (sesja 8, 28.12.2026)
- Usunięte nieużywane komponenty (decyzja autora): AssistantTicker, BenchStrip, ClubSelector, LineStrengthPanel,
  PlayerPanel, PlayerTable, TacticsPitch i ich style – zostają w historii Gita. Sprawdzone: aplikacja buduje się,
  wszystkie ekrany działają, testy przechodzą.
- Zaktualizowane: `README.md` (opis dla czytelnika repozytorium), ta historia, `docs/thesis_guide.md`, zasady projektu.
- Przegląd gotowości do publikacji na GitHubie – wynik w `docs/next_steps.md`.

## Najważniejsze wyniki (seria 2026-12-09_21-03-46_full, do rozdziału 5)

| Metoda | luka do optimum, cały rynek | czas, cały rynek |
|---|---|---|
| programowanie całkowitoliczbowe | 0% (optimum) | ok. 1,15 s |
| algorytm genetyczny | 2,08% | 0,17 s |
| ranking oceny (bazowa) | 2,09% | 0,02 s |
| symulowane wyżarzanie | 2,63% | 0,06 s |
| algorytm zachłanny | 4,67% | 0,009 s |
| relacja ocena/cena (bazowa) | 17,71% | 0,008 s |
| wybór losowy (bazowa) | 32,05% | 0,02 s |

Proponowane rozstrzygnięcie: H1 potwierdzona z zastrzeżeniem (12/12 testów istotnych, ale przewaga nad
rankingiem oceny mała), H2 potwierdzona z zastrzeżeniem skali (metoda dokładna ok. 1 s), H3 częściowo
potwierdzona (GA 9/10, SA 5/10). Wnioski odporne na wagi; korekty oceny zmieniają ok. 40% składu.
Pełne tabele: `docs/experiments/experiments.md`.
