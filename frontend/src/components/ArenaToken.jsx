// Kółko zawodnika w stylu „Arena” (27.12.2026; kółka zamiast kart – czytelniejsze, decyzja autora).
// Kolor obręczy wynika z punktów na pozycji (ocena × przydatność, z API): 75+ złota, 60–74 srebrna, poniżej 60 brązowa.
// Duże kółko dodatkowo pokazuje percentyle kryteriów oceny roli (model z rozdziału 3.4.2). Bez obliczeń modelu.
import { roleShort } from "../utils/roles.js";

export const tokenTier = (score) => (score == null ? "empty" : score >= 75 ? "gold" : score >= 60 ? "silver" : "bronze");
export const TIER_NAME = { gold: "złota", silver: "srebrna", bronze: "brązowa", wrong: "czerwona – pozycja obca", empty: "brak" };

function surname(fullName) {
  const parts = fullName.split(" ");
  return parts.length > 1 ? parts.slice(1).join(" ") : fullName;
}

// Skrót kryterium (np. „Oczekiwane asysty (xAG) / 90” → „xAG”), pełna nazwa w podpowiedzi
function shortCriterion(label) {
  const inBrackets = label.match(/\(([^)]+)\)/);
  if (inBrackets && inBrackets[1].length <= 6) return inBrackets[1];
  const words = label.replace(" / 90", "").replace(/[()%]/g, "").split(" ").filter((word) => word.length > 2);
  return words.slice(0, 2).map((word) => word.slice(0, 4)).join(". ").toUpperCase();
}

export default function ArenaToken({ player, slotRole, score, fit = 1, size = "small", criteria = [], active = false, onClick, label, showName = true }) {
  // przydatność 0 (pozycja obca) – czerwona obręcz, bo zawodnik daje tu 0 pkt
  const tier = player && fit === 0 ? "wrong" : tokenTier(player ? score : null);
  const Tag = onClick ? "button" : "div";
  return (
    <Tag type={onClick ? "button" : undefined} className={`arena-token arena-${size} tier-${tier} ${active ? "is-active" : ""}`}
         onClick={onClick} aria-pressed={onClick ? active : undefined}
         aria-label={label || (player ? `${player.full_name}, ${Math.round(score)} pkt, obręcz ${TIER_NAME[tier]}` : undefined)}>
      <span className="arena-token-disc">
        {player ? <b>{Math.round(score)}</b> : <b className="arena-token-plus">+</b>}
        <small>{roleShort(slotRole)}</small>
        {player && fit < 1 && <i className="arena-token-fit" title="Gra poza nominalną pozycją">{Math.round(fit * 100)}%</i>}
      </span>
      {player && showName && <span className="arena-token-name">{surname(player.full_name)}</span>}
      {size === "large" && criteria.length > 0 && (
        <span className="arena-token-stats">
          {criteria.slice(0, 6).map((item) => (
            <span key={item.criterion} title={`${item.label.replace(" / 90", "")}: percentyl ${Math.round(item.percentile)}`}>
              <b>{Math.round(item.percentile)}</b><small>{shortCriterion(item.label)}</small>
            </span>
          ))}
        </span>
      )}
    </Tag>
  );
}
