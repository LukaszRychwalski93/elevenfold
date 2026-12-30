# frontend – interfejs użytkownika (React)

Całkowicie oddzielony od backendu: dane pobiera **wyłącznie przez API** (`src/services/`),
nie zna bazy danych i nie zawiera SQL. Vite + React, zwykły JavaScript.
Wygląd: styl „Arena” (decyzja autora 27.12.2026) – tokeny kolorów na górze `src/styles/global.css`;
układ wywodzi się z projektu `docs/design/Elevenfold-projekt-UI-final.html` (v3).

| Folder | Przeznaczenie |
|---|---|
| `public/` | pliki statyczne podawane bez zmian (np. ikona) |
| `src/pages/` | ekrany – jeden folder na moduł aplikacji |
| `src/layouts/` | wspólny układ strony (menu boczne, nagłówek) |
| `src/components/` | komponenty używane na wielu ekranach (tabela, karta zawodnika, filtry) |
| `src/services/` | **jedyne miejsce komunikacji z API** backendu |
| `src/hooks/` | własne hooki React (np. pobieranie danych z obsługą ładowania i błędów) |
| `src/styles/` | style globalne i zmienne kolorów z projektu wyglądu |
| `src/assets/` | obrazy, ikony, czcionki |
| `src/utils/` | funkcje pomocnicze (formatowanie cen, dat, statystyk na 90 minut) |

Pliki startowe: `index.html`, `src/main.jsx` (start), `src/App.jsx` (adresy ekranów),
`src/modules.js` (lista modułów – z niej powstaje menu), `vite.config.js` (przekazywanie `/api`
do backendu na porcie 8000).

Uruchomienie: `npm install` (raz), potem `npm run dev` → http://localhost:5173 (backend musi działać).
Gotowe ekrany (27.12.2026): wszystkie 9 – opis w `src/pages/README.md`. Biblioteki: lucide-react (ikony),
three / @react-three/fiber / drei (boisko 3D). Rozdział pracy: 4.5.
