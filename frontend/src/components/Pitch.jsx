// Boisko 2D (poziome, jak w projekcie wyglądu): żetony zawodników z pierścieniem oceny.
// Liczba w żetonie = punkty na tej pozycji (ocena × przydatność). Pierścień wypełnia się do tej wartości.
//
// Tryb interaktywny (tablica taktyczna): przekaż `interactive` i funkcje obsługi.
// - `highlight` – mapa {numer pozycji: przydatność} dla przeciąganego/wybranego zawodnika:
//   pozycje świecą na zielono (100%), niebiesko (90%), złoto (80%) lub są wygaszone (nie może grać).
import { spotToPercent } from "../utils/formationLayout.js";
import { fitLabel, ratingColor, roleShort } from "../utils/roles.js";
import { formatMoney } from "../utils/formatters.js";

export default function Pitch({ formationName, lineup, mini = false, interactive = false, selectedSlot = null,
  highlight = null, showRoles = false, onSlotClick, onSlotDrop, onTokenDragStart, onDragEnd }) {
  return (
    <div className={`pitch ${mini ? "pitch-mini" : ""} ${interactive ? "pitch-draggable" : ""} ${highlight ? "pitch-highlighting" : ""}`}
         role="group" aria-label={`Boisko – ustawienie ${formationName}`}>
      <PitchLines />
      {lineup.map((slot) => {
        const position = spotToPercent(formationName, slot.slot_number);
        const player = slot.player;
        const score = player ? player.score ?? player.rating : 0;
        const fit = highlight ? highlight[slot.slot_number] : undefined;
        const fitInfo = fit === undefined ? null : fitLabel(fit);
        const classes = ["token", player?.is_signing ? "new-signing" : "", selectedSlot === slot.slot_number ? "selected" : "",
          fitInfo ? fitInfo.tone : "", !player && !showRoles ? "token-empty" : ""].join(" ");
        return (
          <div key={slot.slot_number} className={classes} style={{ left: `${position.left}%`, top: `${position.top}%` }}
               role={interactive ? "button" : undefined} tabIndex={interactive && !mini ? 0 : -1}
               aria-label={`${slot.slot_label}: ${player ? `${player.full_name}, ${Math.round(score)} pkt` : "pozycja wolna"}`}
               draggable={interactive && Boolean(player)}
               onDragStart={(event) => { event.dataTransfer.setData("text/plain", `slot:${slot.slot_number}`); onTokenDragStart?.(slot); }}
               onDragEnd={() => onDragEnd?.()}
               onDragOver={(event) => interactive && event.preventDefault()}
               onDrop={(event) => { event.preventDefault(); onSlotDrop?.(slot.slot_number, event.dataTransfer.getData("text/plain")); }}
               onClick={() => onSlotClick?.(slot)}
               onKeyDown={(event) => (event.key === "Enter" || event.key === " ") && onSlotClick?.(slot)}>
            <div className="token-body">
              <span className="token-role">{roleShort(slot.slot_role)}</span>
              <div className="token-ring" style={{ "--token-color": player ? ratingColor(score) : "rgba(255,255,255,.45)",
                "--rating": player ? Math.round(score) : 0 }}>
                <div className="token-core">{player ? Math.round(score) : showRoles ? roleShort(slot.slot_role) : "+"}</div>
              </div>
              {player && player.suitability < 1 && <span className="token-warning" title={`Gra poza nominalną pozycją (${roleShort(player.role_code)}): ×${player.suitability}`}>!</span>}
              {fitInfo && <span className="token-fit">{fitInfo.text}</span>}
            </div>
            <span className="token-plate">{player ? surname(player.full_name) : showRoles ? slot.slot_label : "wolne"}</span>
            {player?.is_signing && <span className="token-price">{formatMoney(player.cost_eur)}</span>}
          </div>
        );
      })}
    </div>
  );
}

function surname(fullName) {
  const parts = fullName.split(" ");
  return parts.length > 1 ? parts.slice(1).join(" ") : fullName;
}

function PitchLines() {
  return (
    <svg className="pitch-lines" viewBox="-3 -2 111 72" preserveAspectRatio="none" aria-hidden="true">
      <g fill="none" stroke="rgba(255,255,255,.8)" strokeWidth=".3">
        <rect x="0" y="0" width="105" height="68" /><path d="M52.5 0v68" /><circle cx="52.5" cy="34" r="9.15" />
        <rect x="0" y="13.84" width="16.5" height="40.32" /><rect x="88.5" y="13.84" width="16.5" height="40.32" />
        <rect x="0" y="24.84" width="5.5" height="18.32" /><rect x="99.5" y="24.84" width="5.5" height="18.32" />
        <path d="M16.5 26.69A9.15 9.15 0 0 1 16.5 41.31M88.5 26.69A9.15 9.15 0 0 0 88.5 41.31" />
        <path d="M0 1A1 1 0 0 0 1 0M104 0A1 1 0 0 0 105 1M105 67A1 1 0 0 0 104 68M1 68A1 1 0 0 0 0 67" />
        <rect x="-1.9" y="30.34" width="1.9" height="7.32" fill="rgba(255,255,255,.14)" />
        <rect x="105" y="30.34" width="1.9" height="7.32" fill="rgba(255,255,255,.14)" />
      </g>
      <g fill="rgba(255,255,255,.85)"><circle cx="52.5" cy="34" r=".45" /><circle cx="11" cy="34" r=".38" /><circle cx="94" cy="34" r=".38" /></g>
    </svg>
  );
}
