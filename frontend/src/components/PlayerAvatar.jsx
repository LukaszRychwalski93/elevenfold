// Okrągły „awatar” zawodnika z inicjałami (w danych nie ma zdjęć).
// Opcjonalnie pierścień oceny: wypełniony w takiej części, jaka jest ocena (0–100), w kolorze poziomu.
// Kolory poziomów jak obręcze kółek zawodników (28.12.2026): złoto 75+, srebro 60–74, brąz 35–59, czerwień poniżej 35.
export function ratingColor(rating) {
  return rating >= 75 ? "var(--tier-gold)" : rating >= 60 ? "var(--tier-silver)" : rating >= 35 ? "var(--tier-bronze)" : "var(--red)";
}

function initials(fullName) {
  return fullName.split(" ").filter(Boolean).slice(0, 2).map((part) => part[0]).join("").toUpperCase();
}

export default function PlayerAvatar({ fullName, rating, size = "medium", muted = false }) {
  const ring = rating !== undefined && rating !== null;
  return (
    <span className={`avatar avatar-${size} ${ring ? "avatar-ring" : ""} ${muted ? "avatar-muted" : ""}`}
          style={ring ? { "--value": `${Math.round(rating)}%`, "--ring": ratingColor(rating) } : undefined}
          aria-hidden="true">
      <span>{initials(fullName)}</span>
    </span>
  );
}
