// Asystent pozycji w Taktyce (27.12.2026): dla wybranego zawodnika – gdzie da najwięcej, jaka jest alternatywa,
// gdzie nie powinien grać. Bez nowego modelu: punkty na pozycji = ocena × przydatność (rozdział 3.4,
// ta sama tabela przydatności co w algorytmach, z API /rating-model). Tu tylko porządkowanie i tekst.
import { ROLE_LINE, ROLE_NAME, ROLE_ORDER } from "./roles.js";

// Wszystkie role od najlepszej do najgorszej dla zawodnika (przydatność i punkty na tej roli)
export function rankRoles(player, suitability) {
  return ROLE_ORDER
    .map((role) => {
      const fit = suitability(player.comparison_role_code, role);
      return { role, fit, points: player.rating * fit };
    })
    .sort((a, b) => b.fit - a.fit || ROLE_ORDER.indexOf(a.role) - ROLE_ORDER.indexOf(b.role));
}

// Zmiana sumy punktów XI, gdyby zawodnik stanął na pozycji docelowej:
// z boiska – zamiana z tym, kto tam stoi; z ławki – wchodzi za tego, kto tam stoi.
function moveGain(player, fromSlot, toSlot, suitability) {
  const pointsAt = (who, slot) => (who ? who.rating * suitability(who.comparison_role_code, slot.slot_role) : 0);
  const occupant = toSlot.player;
  if (fromSlot) {
    const before = pointsAt(player, fromSlot) + pointsAt(occupant, toSlot);
    const after = pointsAt(player, toSlot) + pointsAt(occupant, fromSlot);
    return after - before;
  }
  return pointsAt(player, toSlot) - pointsAt(occupant, toSlot);
}

// Pozycje w obecnej formacji: ile zawodnik da na każdej i jak zmieniłaby się suma XI po przestawieniu
export function rankSlots(player, lineup, suitability, currentSlotNumber) {
  const fromSlot = lineup.find((slot) => slot.slot_number === currentSlotNumber) || null;
  return lineup
    .map((slot) => {
      const fit = suitability(player.comparison_role_code, slot.slot_role);
      const isCurrent = slot.slot_number === currentSlotNumber;
      return { slot, fit, points: player.rating * fit, isCurrent,
        gain: isCurrent ? 0 : moveGain(player, fromSlot, slot, suitability) };
    })
    .sort((a, b) => b.points - a.points || b.gain - a.gain);
}

const pct = (fit) => `${Math.round(fit * 100)}%`;
const pts = (value) => value.toFixed(1).replace(".", ",");
const unique = (items) => [...new Set(items)];

// Krótki komentarz asystenta: 3–4 zdania na podstawie powyższych list
export function positionAdvice(player, lineup, suitability, currentSlotNumber, formationName) {
  const roles = rankRoles(player, suitability);
  const slots = rankSlots(player, lineup, suitability, currentSlotNumber);
  const lines = [];
  const nominal = roles[0];
  lines.push({ tone: "good", text: `Najlepiej: ${ROLE_NAME[nominal.role]} – swoja pozycja, pełna ocena ${pts(nominal.points)} pkt.` });

  const alternatives = roles.filter((item) => item.fit > 0 && item.fit < 1);
  if (alternatives.length) {
    const top = alternatives[0];
    const others = alternatives.slice(1).map((item) => `${ROLE_NAME[item.role]} (${pct(item.fit)})`);
    lines.push({ tone: "warning", text: `Najlepsza alternatywa: ${ROLE_NAME[top.role]} – ${pct(top.fit)}, czyli ${pts(top.points)} pkt`
      + (others.length ? `; dalej ${others.join(", ")}.` : ".") });
  } else {
    lines.push({ tone: "warning", text: "Nie ma pozycji zastępczej – model pozwala mu grać tylko na swojej pozycji." });
  }

  // pozycje z 0 pkt: cała linia, jeśli w żadnej jej roli nie gra (np. „cała obrona”), inaczej nazwy ról
  const zeroRoles = roles.filter((item) => item.fit === 0).map((item) => item.role);
  const wrongParts = [];
  for (const line of unique(ROLE_ORDER.map((role) => ROLE_LINE[role]))) {
    const lineRoles = ROLE_ORDER.filter((role) => ROLE_LINE[role] === line);
    const zero = lineRoles.filter((role) => zeroRoles.includes(role));
    if (zero.length === lineRoles.length) wrongParts.push(lineRoles.length > 1 ? `${line === "atak" ? "cały" : "cała"} ${line}` : line);
    else wrongParts.push(...zero.map((role) => ROLE_NAME[role]));
  }
  if (wrongParts.length) lines.push({ tone: "alert", text: `Najgorzej (0 pkt): ${wrongParts.join(", ")} – algorytmy nigdy go tam nie wystawią.` });

  const current = slots.find((item) => item.isCurrent);
  const bestMove = slots.filter((item) => !item.isCurrent && item.fit > 0).sort((a, b) => b.gain - a.gain)[0];
  if (current && current.fit < 1 && bestMove && bestMove.gain > 0.05) {
    lines.push({ tone: "good", text: `W ${formationName} przestaw go na: ${bestMove.slot.slot_label} – drużyna zyska ${pts(bestMove.gain)} pkt.`, move: bestMove });
  } else if (current) {
    lines.push({ tone: current.fit === 1 ? "good" : "warning",
      text: current.fit === 1 ? `Teraz gra na swojej pozycji (${current.slot.slot_label}) – lepszego miejsca w ${formationName} nie ma.`
        : `Teraz gra jako ${current.slot.slot_label} (${pct(current.fit)}); przestawienie nie da drużynie więcej punktów.` });
  } else if (bestMove) {
    lines.push({ tone: bestMove.gain > 0.05 ? "good" : "warning",
      text: bestMove.gain > 0.05 ? `Z ławki najwięcej da jako ${bestMove.slot.slot_label}: +${pts(bestMove.gain)} pkt dla drużyny.`
        : `Na żadnej pozycji w ${formationName} nie da więcej niż obecny zawodnik – zostaje rezerwowym.`, move: bestMove.gain > 0.05 ? bestMove : null });
  }
  return { roles, slots, lines };
}
