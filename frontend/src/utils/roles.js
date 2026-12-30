// Polskie skróty ról na boisku (jak w projekcie wyglądu) i linie formacji.
export const ROLE_SHORT = { GK: "BR", CB: "ŚO", LB: "LO", RB: "PO", DM: "ŚPD", CM: "ŚP", AM: "ŚPO", LW: "LS", RW: "PS", ST: "N" };
export const ROLE_NAME = { GK: "bramkarz", CB: "środkowy obrońca", LB: "lewy obrońca", RB: "prawy obrońca", DM: "defensywny pomocnik",
  CM: "środkowy pomocnik", AM: "ofensywny pomocnik", LW: "lewy skrzydłowy", RW: "prawy skrzydłowy", ST: "napastnik" };
export const ROLE_LINE = { GK: "bramka", CB: "obrona", LB: "obrona", RB: "obrona", DM: "pomoc", CM: "pomoc", AM: "pomoc",
  LW: "atak", RW: "atak", ST: "atak" };
export const ROLE_ORDER = ["GK", "CB", "LB", "RB", "DM", "CM", "AM", "LW", "RW", "ST"];

export const roleShort = (role) => ROLE_SHORT[role] || role;

// Kolor oceny jak w projekcie: 75+ zielony, 60–74 złoty, poniżej 60 czerwony
export const ratingColor = (value) => (value >= 75 ? "var(--green)" : value >= 60 ? "var(--gold)" : "var(--red)");

// Przydatność zawodnika na pozycji (tabela z API /rating-model – ta sama co w algorytmach)
export function makeSuitability(model) {
  const pairs = new Map((model?.position_suitability?.pairs || []).map((pair) => [`${pair.player_role}-${pair.slot_role}`, pair.value]));
  return (playerRole, slotRole) => (playerRole === slotRole ? 1 : pairs.get(`${playerRole}-${slotRole}`) || 0);
}

export function fitLabel(value) {
  if (value >= 1) return { text: "100%", tone: "fit-full", description: "nominalna pozycja" };
  if (value >= 0.9) return { text: "90%", tone: "fit-mirror", description: "druga strona boiska" };
  if (value > 0) return { text: `${Math.round(value * 100)}%`, tone: "fit-adjacent", description: "pozycja sąsiednia" };
  return { text: "✕", tone: "fit-none", description: "nie może tu grać" };
}
