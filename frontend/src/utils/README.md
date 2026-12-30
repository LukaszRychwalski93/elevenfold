# utils – funkcje pomocnicze

Proste funkcje bez stanu, używane na wielu ekranach. Nie zawierają modelu oceny ani algorytmów
(te są w backendzie, rozdział 3.4 i 4.3).

| Plik | Co robi |
|---|---|
| `formatters.js` | zapis liczb, cen („85 mln €”), dat, statystyk na 90 minut |
| `roles.js` | skróty i nazwy ról, linie formacji, tabela przydatności z API (`/rating-model`) |
| `formationLayout.js` | położenie 11 pozycji na boisku dla 14 formacji |
| `playerSummary.js` | „werdykt skauta”: kryteria oceny posortowane po percentylu z API, mocne strony (75+) i do poprawy (< 35) jako jedno zdanie – bez nowych obliczeń |
| `positionAdvice.js` | asystent pozycji w Taktyce: ranking ról zawodnika, ile da na każdej pozycji (ocena × przydatność), najlepsza alternatywa, gdzie daje 0 pkt, które przestawienie zwiększy sumę XI – opis zdaniami |
