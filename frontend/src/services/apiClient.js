// Wspólna funkcja do zapytań do backendu: buduje adres, sprawdza odpowiedź, zwraca JSON.
// Adres /api przekazuje dalej serwer Vite (vite.config.js) do FastAPI.

export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.status = status;
  }
}

export async function getJson(path, params = {}) {
  return request("GET", path, params);
}

// Wysyła dane (np. ustawienia optymalizacji) i zwraca odpowiedź JSON
export async function postJson(path, body) {
  return request("POST", path, {}, body);
}

export async function deleteResource(path) {
  return request("DELETE", path);
}

async function request(method, path, params = {}, body = undefined) {
  const query = new URLSearchParams();
  for (const [name, value] of Object.entries(params)) {
    // puste filtry nie trafiają do adresu
    if (value !== null && value !== undefined && value !== "") query.set(name, value);
  }
  const url = query.size ? `/api${path}?${query}` : `/api${path}`;
  let response;
  try {
    response = await fetch(url, {
      method,
      headers: body === undefined ? undefined : { "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError("Brak połączenia z serwerem API. Czy backend jest uruchomiony?", 0);
  }
  if (!response.ok) {
    const errorBody = await response.json().catch(() => ({}));
    const detail = typeof errorBody.detail === "string" ? errorBody.detail
      : Array.isArray(errorBody.detail) ? "Sprawdź wpisane wartości – część z nich jest niepoprawna." : "Nieprawidłowe zapytanie.";
    throw new ApiError(detail, response.status);
  }
  return response.status === 204 ? null : response.json();
}
