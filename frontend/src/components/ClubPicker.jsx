// Panel wyboru „Mój klub” (wysuwany z prawej): sezon, liga, klub z wyszukiwaniem, formacja.
import { useState } from "react";
import { useClub } from "../context/ClubContext.jsx";
import useApiData from "../hooks/useApiData.js";
import { getCompetitions, getSeasons } from "../services/dictionaryService.js";
import { getClubs, getFormations } from "../services/squadService.js";

export default function ClubPicker() {
  const { club, updateClub, pickerOpen, setPickerOpen } = useClub();
  const [seasonId, setSeasonId] = useState(club.season_id);
  const [competitionId, setCompetitionId] = useState(club.competition_id || "");
  const [search, setSearch] = useState("");
  const seasons = useApiData(getSeasons, []);
  const competitions = useApiData(getCompetitions, []);
  const clubs = useApiData(() => getClubs(seasonId), [seasonId]);
  const formations = useApiData(getFormations, []);
  const visible = (clubs.data || []).filter((item) => (!competitionId || item.competition_id === competitionId)
    && item.club_name.toLowerCase().includes(search.trim().toLowerCase()));

  const choose = (item) => {
    updateClub({ season_id: Number(seasonId), club_id: item.club_id, club_name: item.club_name, competition_id: item.competition_id });
    setPickerOpen(false);
  };

  return (
    <>
      <div className={`drawer-backdrop ${pickerOpen ? "open" : ""}`} onClick={() => setPickerOpen(false)} />
      <aside className={`drawer glass ${pickerOpen ? "open" : ""}`} aria-hidden={!pickerOpen} aria-label="Wybór klubu">
        <div className="section-title">
          <div><span className="chapter-tag">Mój klub</span><h2 style={{ fontSize: "1.4rem" }}>Którym klubem zarządzasz?</h2></div>
          <button type="button" className="icon-button" aria-label="Zamknij" onClick={() => setPickerOpen(false)}>✕</button>
        </div>
        <span className="field-label">Formacja</span>
        <div className="chip-row" style={{ margin: "6px 0 16px" }}>
          {(formations.data || []).map((item) => (
            <button key={item.formation_name} type="button" className="chip" aria-pressed={item.formation_name === club.formation_name}
                    onClick={() => updateClub({ formation_name: item.formation_name })}>{item.formation_name}</button>
          ))}
        </div>
        <span className="field-label">Sezon</span>
        <div className="chip-row" style={{ margin: "6px 0 16px" }}>
          {(seasons.data || []).map((season) => (
            <button key={season.season_id} type="button" className="chip" aria-pressed={season.season_id === Number(seasonId)}
                    onClick={() => setSeasonId(season.season_id)}>{season.season_label}</button>
          ))}
        </div>
        <span className="field-label">Liga</span>
        <div className="chip-row" style={{ margin: "6px 0 16px" }}>
          <button type="button" className="chip" aria-pressed={!competitionId} onClick={() => setCompetitionId("")}>Wszystkie</button>
          {(competitions.data || []).map((item) => (
            <button key={item.competition_id} type="button" className="chip" aria-pressed={item.competition_id === competitionId}
                    onClick={() => setCompetitionId(item.competition_id)}>{item.competition_name}</button>
          ))}
        </div>
        <input className="input" placeholder="Szukaj klubu…" value={search} onChange={(event) => setSearch(event.target.value)} />
        <div className="club-list">
          {visible.map((item) => (
            <button key={item.club_id} type="button" className="club-list-item" aria-pressed={item.club_id === club.club_id && Number(seasonId) === club.season_id}
                    onClick={() => choose(item)}>
              <span className="club-crest">{item.club_name.replace(/^(FC|AC|AS|SS|US|1\.FC|SC|RC|CA|CD|SV|VfL|VfB|TSG|RB)\s+/i, "").slice(0, 2).toUpperCase()}</span>
              <span>{item.club_name}</span>
            </button>
          ))}
          {clubs.data && visible.length === 0 && <p className="muted small">Brak klubów dla tych filtrów.</p>}
        </div>
      </aside>
    </>
  );
}
