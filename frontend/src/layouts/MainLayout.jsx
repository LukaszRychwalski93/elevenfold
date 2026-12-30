// Wspólny układ każdej strony: menu boczne po lewej (logo, moduły z ikonami w grupach, „Mój klub”)
// + treść ekranu po prawej. Zmiana 27.12.2026: menu z górnego paska przeniesione na lewą stronę.
import { NavLink, Outlet } from "react-router-dom";
import { PencilLine } from "lucide-react";
import ClubPicker from "../components/ClubPicker.jsx";
import { useClub } from "../context/ClubContext.jsx";
import { MODULE_GROUPS, MODULES } from "../modules.js";

export default function MainLayout() {
  const { club, setPickerOpen } = useClub();
  const seasonLabel = `${club.season_id}/${String(club.season_id + 1).slice(-2)}`;
  return (
    <div className="shell with-sidebar">
      <aside className="sidebar">
        <NavLink to="/" className="brand" aria-label="Elevenfold – Gabinet">
          <span className="brand-mark">11</span>
          <span className="brand-text">
            <span className="brand-name">Elevenfold</span>
            <span className="brand-sub" style={{ display: "block" }}>centrum decyzji transferowych</span>
          </span>
        </NavLink>

        <nav className="side-nav" aria-label="Moduły aplikacji">
          {MODULE_GROUPS.map((group) => (
            <div key={group.key} className="nav-group">
              <span className="nav-group-label">{group.label}</span>
              {MODULES.filter((module) => module.group === group.key).map(({ key, path, label, icon: Icon }) => (
                <NavLink key={key} to={path} end={path === "/"} className="nav-link" title={label}>
                  <Icon aria-hidden="true" strokeWidth={1.9} />
                  <span className="nav-label">{label}</span>
                </NavLink>
              ))}
            </div>
          ))}
        </nav>

        <button type="button" className="my-club" onClick={() => setPickerOpen(true)} title="Zmień klub, sezon lub formację">
          <span className="context-label">Mój klub</span>
          <span className="context-value">{club.club_name}</span>
          <span className="my-club-sub">{seasonLabel} · {club.formation_name} <PencilLine aria-hidden="true" size={12} /></span>
        </button>
      </aside>
      <main>
        <Outlet />
        <footer className="app-footer">
          <span>Elevenfold · praca magisterska</span>
          <span>Dane: Transfermarkt, FBref · 5 lig · sezony 2018/19–2024/25</span>
        </footer>
      </main>
      <ClubPicker />
    </div>
  );
}
