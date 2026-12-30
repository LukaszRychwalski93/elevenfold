// Hook: pobiera dane z API i pamięta stan „ładowanie / błąd / dane”.
// `load` – funkcja zwracająca Promise; `dependencies` – kiedy pobrać ponownie.
import { useEffect, useState } from "react";

export default function useApiData(load, dependencies) {
  const [state, setState] = useState({ data: null, error: null, loading: true });

  useEffect(() => {
    let isCurrent = true; // ignorujemy odpowiedź, jeśli w międzyczasie zmieniły się filtry
    setState((previous) => ({ ...previous, error: null, loading: true }));
    load()
      .then((data) => isCurrent && setState({ data, error: null, loading: false }))
      .catch((error) => isCurrent && setState({ data: null, error, loading: false }));
    return () => {
      isCurrent = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, dependencies);

  return state;
}
