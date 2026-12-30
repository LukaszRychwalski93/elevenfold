// „Mój klub” – klub, sezon i formacja wybrane raz (górny pasek) i używane na wszystkich ekranach.
// Zapamiętane w przeglądarce (localStorage), więc po odświeżeniu strony wybór zostaje.
// Tu jest też skład na tablicy taktycznej przekazany z Optymalizacji („Otwórz na tablicy”).
import { createContext, useContext, useEffect, useState } from "react";

const STORAGE_KEY = "elevenfold.myClub";
const DEFAULT_CLUB = { season_id: 2023, club_id: 11, club_name: "Arsenal FC", competition_id: "GB1", formation_name: "4-3-3" };

const ClubContext = createContext(null);

function loadSaved() {
  try {
    return { ...DEFAULT_CLUB, ...JSON.parse(localStorage.getItem(STORAGE_KEY) || "{}") };
  } catch {
    return DEFAULT_CLUB;
  }
}

export function ClubProvider({ children }) {
  const [club, setClub] = useState(loadSaved);
  const [pickerOpen, setPickerOpen] = useState(false);
  const [boardPreset, setBoardPreset] = useState(null);   // skład z Optymalizacji do pokazania na tablicy

  useEffect(() => localStorage.setItem(STORAGE_KEY, JSON.stringify(club)), [club]);

  const updateClub = (changes) => setClub((previous) => ({ ...previous, ...changes }));
  return (
    <ClubContext.Provider value={{ club, updateClub, pickerOpen, setPickerOpen, boardPreset, setBoardPreset }}>
      {children}
    </ClubContext.Provider>
  );
}

export function useClub() {
  return useContext(ClubContext);
}
