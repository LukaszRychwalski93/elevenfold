# Co dalej – stan na 28.12.2026 (wersja ostateczna aplikacji)

Aplikacja jest skończona, wszystkie decyzje podjęte. Zostało: zrzuty ekranów i pisanie pracy (promotor: oddać całą pracę po ukończeniu).

## Aplikacja – 9 ekranów
Styl „Arena”, paleta „Murawa nocą” (ciemna zieleń + złoto, szklane panele); kółka zawodników z obręczą złotą (75+),
srebrną (60–74), brązową (< 60) albo czerwoną (pozycja obca, 0 pkt). Wszystkie liczby z API (backend w Pythonie).

1. **Gabinet** – siła wyjściowej XI, siła linii, zadania sztabu, boisko z kółkami (2D albo 3D), duże kółko
   klikniętego zawodnika, ławka, „ruch, który da najwięcej”.
2. **News** – wiadomości klubu z danych: najsłabszy punkt, brak zmiennika, gra poza pozycją, zawodnicy 30+.
3. **Baza zawodników** – „tablica skauta”: wyszukiwanie, filtry-pigułki, szybkie skróty, ranking z paskiem oceny,
   szybki podgląd z werdyktem skauta i 5 najlepszymi kryteriami.
4. **Profil zawodnika** – werdykt skauta, kariera jako kółka sezonów, skąd ocena (percentyl, waga, wkład, korekty),
   wartość rynkowa, statystyki FBref.
5. **Porównywarka** – do 4 zawodników, percentyle obok siebie.
6. **Budowanie składu** – tablica: przeciąganie, punkty na żywo, „Przymierz z rynku”, 14 formacji.
7. **Taktyka** – kliknięcie = statystyki zawodnika, przeciąganie = zmiana, „Gdzie zagra” z asystentem pozycji.
8. **Optymalizacja** – werdykt „kup N zawodników za X”, tablica zmian „schodzi → wchodzi → zysk”, najlepsza XI
   linia po linii, mapa algorytmów (jakość ↔ czas) z podium 7 metod, porównanie formacji, wyniki badań.
9. **Scenariusze** – zapisane uruchomienia optymalizacji.

Jak uruchomić i jak puścić testy: `README.md` (sekcja „Uruchomienie”). Testy: `bash scripts/checks/check_all.sh`
(223 testy + budowa frontendu – wszystko przechodzi, 28.12.2026).

## Decyzje ostateczne (autor, 28.12.2026 – bez wcześniejszych uzgodnień z promotorem)
1. **Wagi kryteriów oceny** – zostają jak w aplikacji; **korekty oceny** (siła ligi, forma) – zostają.
2. **Próg stabilności H3** – CV ≤ 2%, zawsze z tabelą progów 1/2/3/5% (`docs/experiments/experiments.md`).
3. **Relaksacja liniowa** jako „programowanie liniowe” z listy metod – służy jako górne ograniczenie.

## Pisanie pracy
- Tytuł 3.3 zmieniony na „Projekt relacyjnej bazy danych SQLite” (rozstrzygnięte 28.12.2026).
- Przewodnik rozdział po rozdziale: **`docs/thesis_guide.md`** (na końcu lista zrzutów ekranów).
- Historia projektu: **`docs/project_history.md`** (etapy 0–28 i najważniejsze wyniki).
- Wyniki eksperymentów: `data/experiments/2026-12-09_21-03-46_full/` (wykresy w `charts/`).

## Znane ograniczenia (do 6.3)
- Bramkarze 2022/23: FBref ma tylko część danych – 59 ze 126 bramkarzy bez oceny.
- Siła ligi = jedno przesunięcie na ligę (z zawodników zmieniających ligę); bez siły drużyny i rywali.
- Wiek tylko jako opcjonalny limit 30+; cena = wycena Transfermarkt (opcjonalnie ceny pesymistyczne).
- Sezon 2024/25 niepełny (ok. 40% minut).
- Przebudowa bazy usuwa zapisane scenariusze.

## GitHub (28.12.2026)
Repozytorium **publiczne**: https://github.com/LukaszRychwalski93/elevenfold – README po polsku i angielsku,
z bazą `data/database/elevenfold.sqlite` (dane z Kaggle, licencja CC0) i zrzutami ekranów w `docs/screenshots/`;
bez plików CSV, bez haseł i kluczy (sprawdzone w całej historii).
Wysyłanie kolejnych zmian: `git push` (logowanie przez GitHub CLI `~/.local/bin/gh`).

## Możliwy rozwój (po obronie, poza zakresem pracy)
- Obserwowani: gwiazdka „Obserwuj” i panel (tabela `watchlist_players` już jest w bazie).
- W podglądzie zawodnika: „czy pasuje do mojego składu”, podobni tańsi zawodnicy, forma z kilku sezonów.
- Role użytkowników (Skaut / Trener), PostgreSQL przy wielu użytkownikach, wersja na telefon, więcej lig.
