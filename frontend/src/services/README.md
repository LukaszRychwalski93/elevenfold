# services – komunikacja z API

**Jedyne miejsce, które wysyła zapytania do backendu** (np. `apiClient.js` – adres API
i obsługa błędów, `playerService.js` – zawodnicy). Ekrany nie wywołują `fetch` bezpośrednio.
