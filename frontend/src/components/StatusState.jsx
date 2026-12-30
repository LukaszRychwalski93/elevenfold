// Komunikat o stanie: ładowanie, błąd albo brak wyników.
export default function StatusState({ kind = "empty", title, children }) {
  if (kind === "loading") {
    return (
      <div className="loading-row" role="status">
        <div className="spinner" />
        <span className="muted">{title || "Wczytywanie danych…"}</span>
      </div>
    );
  }
  const icon = kind === "error" ? "!" : "?";
  return (
    <div className={`status-state status-${kind}`} role={kind === "error" ? "alert" : undefined}>
      <div className="status-icon">{icon}</div>
      <h3>{title}</h3>
      {children && <p className="muted">{children}</p>}
    </div>
  );
}
