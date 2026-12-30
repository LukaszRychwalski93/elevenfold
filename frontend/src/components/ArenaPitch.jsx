// Boisko Gabinetu „Arena”: pionowe (atak do góry), jak ekran składu w grze; na pozycjach kółka zawodników.
// Pozycje z formationLayout.js, punkty z API – tu tylko układ, kliknięcie i (w Taktyce) przeciąganie:
// zawodnik na zawodnika = zamiana miejsc, zawodnik z rezerwy na pozycję = zmiana.
import ArenaToken from "./ArenaToken.jsx";
import { FORMATION_SPOTS } from "../utils/formationLayout.js";

// długość boiska (0 = własna bramka) → od dołu do góry; szerokość → od lewej do prawej
const spot = ([length, width]) => ({ left: `${6 + width * 0.88}%`, top: `${93 - length * 0.86}%` });

// compact – małe boisko bez nazwisk (mapa pozycji jednego zawodnika w Taktyce)
// badges – opcjonalnie {numer_pozycji: "tekst"}: plakietka nad kółkiem (np. zysk punktów transferu w Optymalizacji)
export default function ArenaPitch({ formationName, lineup, selectedSlot, onSelect, onDropOnSlot, compact = false, slotLabel, badges }) {
  const spots = FORMATION_SPOTS[formationName] || FORMATION_SPOTS["4-3-3"];
  return (
    <div className={`arena-pitch ${compact ? "arena-pitch-compact" : ""}`} role="group" aria-label={`Wyjściowa jedenastka, formacja ${formationName}`}>
      <svg className="arena-pitch-lines" viewBox="0 0 68 105" preserveAspectRatio="none" aria-hidden="true">
        <g fill="none" stroke="rgba(255,255,255,.28)" strokeWidth=".35">
          <rect x="1" y="1" width="66" height="103" rx=".5" />
          <line x1="1" x2="67" y1="52.5" y2="52.5" />
          <circle cx="34" cy="52.5" r="9.15" />
          <rect x="13.85" y="1" width="40.3" height="16.5" />
          <rect x="24.85" y="1" width="18.3" height="5.5" />
          <rect x="13.85" y="87.5" width="40.3" height="16.5" />
          <rect x="24.85" y="98.5" width="18.3" height="5.5" />
        </g>
      </svg>
      {lineup.map((slot) => {
        const position = spot(spots[slot.slot_number - 1] || [50, 50]);
        return (
          <div key={slot.slot_number} className={`arena-slot ${slot.player?.is_signing ? "is-signing" : ""} ${badges?.[slot.slot_number] ? "has-badge" : ""}`} style={position}
               draggable={Boolean(onDropOnSlot && slot.player)}
               onDragStart={(event) => event.dataTransfer.setData("text/plain", `slot:${slot.slot_number}`)}
               onDragOver={onDropOnSlot ? (event) => event.preventDefault() : undefined}
               onDrop={onDropOnSlot ? (event) => { event.preventDefault(); onDropOnSlot(slot.slot_number, event.dataTransfer.getData("text/plain")); } : undefined}>
            <ArenaToken player={slot.player} slotRole={slot.slot_role} score={slot.player?.score} fit={slot.player?.suitability ?? 1}
                       active={selectedSlot === slot.slot_number} onClick={onSelect ? () => onSelect(slot.slot_number) : undefined}
                       showName={!compact} label={slotLabel ? slotLabel(slot) : slot.player ? undefined : `${slot.slot_label}: wolne miejsce`} />
            {badges?.[slot.slot_number] && <i className="arena-slot-badge">{badges[slot.slot_number]}</i>}
          </div>
        );
      })}
    </div>
  );
}
