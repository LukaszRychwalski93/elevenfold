// News – skrzynka wiadomości klubu (wygląd jak skrzynka w grze menedżerskiej, 27.12.2026):
// z lewej lista wiadomości z filtrem ważności, z prawej wybrana wiadomość w całości.
// Wiadomości liczy backend (club_news_service.py) z tych samych danych co Gabinet; ekran tylko wyświetla.
import { useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, ArrowDownRight, Hourglass, Inbox, ShieldAlert, Shuffle, Siren, TrendingUp, UserMinus, UserX } from "lucide-react";
import PlayerAvatar from "../../components/PlayerAvatar.jsx";
import StatusState from "../../components/StatusState.jsx";
import { useClub } from "../../context/ClubContext.jsx";
import useApiData from "../../hooks/useApiData.js";
import { getClubNews } from "../../services/squadService.js";

// Ważność wiadomości: nazwa w filtrze i kolor
const TONES = {
  alert: { label: "Pilne", color: "var(--red)" },
  warning: { label: "Uwaga", color: "var(--sand)" },
  good: { label: "Dobre wieści", color: "var(--teal)" },
  info: { label: "Informacja", color: "var(--sky)" },
};
// Ikona i nadawca dla rodzaju wiadomości (kto w klubie „zgłasza” sprawę)
const KINDS = {
  weakest_slot: { Icon: Siren, from: "Dział skautingu" },
  missing_role: { Icon: UserX, from: "Sztab szkoleniowy" },
  no_backup: { Icon: UserMinus, from: "Sztab szkoleniowy" },
  out_of_position: { Icon: Shuffle, from: "Analityk taktyczny" },
  form_drop: { Icon: ArrowDownRight, from: "Dział analiz" },
  form_rise: { Icon: TrendingUp, from: "Dział analiz" },
  older_players: { Icon: Hourglass, from: "Dyrektor sportowy" },
  unrated_players: { Icon: ShieldAlert, from: "Dział analiz" },
};
const LINK_LABELS = { "/squad": "Otwórz tablicę taktyczną", "/players": "Szukaj zawodnika", "/optimization": "Przejdź do optymalizacji" };

export default function NewsPage() {
  const { club } = useClub();
  const [tone, setTone] = useState("all");
  const [openedKey, setOpenedKey] = useState(null);
  const news = useApiData(() => getClubNews(club.club_id, club.season_id, club.formation_name),
    [club.club_id, club.season_id, club.formation_name]);
  const items = (news.data?.items || []).map((item) => ({ ...item, key: `${item.kind}-${item.title}` }));
  const visible = tone === "all" ? items : items.filter((item) => item.tone === tone);
  const opened = visible.find((item) => item.key === openedKey) || visible[0];
  const seasonLabel = `${club.season_id}/${String(club.season_id + 1).slice(-2)}`;
  const clubName = news.data?.club_name || club.club_name;

  if (news.loading && !news.data) return <StatusState kind="loading" title="Przeglądanie kadry…" />;
  if (news.error) return <StatusState kind="error" title="Nie udało się wczytać wiadomości">{news.error.message}</StatusState>;
  if (!news.data) return null;

  return (
    <div className="command">
      <header className="command-bar">
        <div className="command-club">
          <span className="club-crest">{clubName.split(" ").map((word) => word[0]).join("").slice(0, 3)}</span>
          <div>
            <small>News · skrzynka klubu</small>
            <h1>{clubName}</h1>
            <span className="muted small">Sezon {seasonLabel} · formacja {club.formation_name}</span>
          </div>
        </div>
        <div className="command-kpis">
          <dl>
            {Object.entries(TONES).map(([key, value]) => (
              <div key={key}><dt>{value.label}</dt><dd style={{ color: value.color }}>{items.filter((item) => item.tone === key).length}</dd></div>
            ))}
          </dl>
        </div>
      </header>

      <div className="command-main inbox">
        {/* Lista wiadomości */}
        <aside className="inbox-list">
          <div className="inbox-tabs" role="group" aria-label="Filtr ważności">
            <button type="button" className={`formation-chip ${tone === "all" ? "is-active" : ""}`} onClick={() => setTone("all")}>Wszystkie · {items.length}</button>
            {Object.entries(TONES).map(([key, value]) => {
              const count = items.filter((item) => item.tone === key).length;
              return count > 0 && (
                <button key={key} type="button" className={`formation-chip ${tone === key ? "is-active" : ""}`} onClick={() => setTone(key)}>
                  {value.label} · {count}
                </button>
              );
            })}
          </div>
          <ol>
            {visible.map((item) => {
              const { Icon, from } = KINDS[item.kind] || { Icon: ShieldAlert, from: "Klub" };
              return (
                <li key={item.key}>
                  <button type="button" className={`inbox-row ${opened?.key === item.key ? "is-open" : ""}`}
                          style={{ "--tone": TONES[item.tone].color }} onClick={() => setOpenedKey(item.key)}>
                    <span className="inbox-icon"><Icon size={17} aria-hidden="true" /></span>
                    <span className="inbox-text">
                      <small>{from} · {TONES[item.tone].label}</small>
                      <b>{item.title}</b>
                      <span>{item.text}</span>
                    </span>
                  </button>
                </li>
              );
            })}
          </ol>
          {visible.length === 0 && <p className="muted small" style={{ padding: 16 }}>Nic ważnego w tej kategorii.</p>}
        </aside>

        {/* Otwarta wiadomość */}
        <article className="inbox-read" aria-live="polite">
          {!opened && <div className="player-panel empty"><Inbox size={30} /><p>Brak wiadomości.</p></div>}
          {opened && (() => {
            const { Icon, from } = KINDS[opened.kind] || { Icon: ShieldAlert, from: "Klub" };
            return (
              <div className="inbox-message" key={opened.key} style={{ "--tone": TONES[opened.tone].color }}>
                <div className="inbox-message-head">
                  <span className="inbox-icon big"><Icon size={26} aria-hidden="true" /></span>
                  <div>
                    <small>Od: {from} · do: dyrektor sportowy · <b>{TONES[opened.tone].label}</b></small>
                    <h2>{opened.title}</h2>
                  </div>
                </div>
                <p className="inbox-lead">{opened.text}</p>
                {opened.details?.length > 0 && (
                  <ul className="inbox-details">{opened.details.map((detail) => <li key={detail}>{detail}</li>)}</ul>
                )}
                {opened.players?.length > 0 && (
                  <div className="inbox-players">
                    <h4>Zawodnicy w tej sprawie</h4>
                    <div>
                      {opened.players.map((player) => (
                        <Link key={player.player_id} to={`/players/${player.player_id}`} className="inbox-player">
                          <PlayerAvatar fullName={player.full_name} size="small" />
                          <span><b>{player.full_name}</b><small>{player.role_name}</small></span>
                        </Link>
                      ))}
                    </div>
                  </div>
                )}
                {opened.link && !opened.link.startsWith("/players/") && (
                  <Link className="button button-primary inbox-go" to={opened.link}>
                    {LINK_LABELS[opened.link] || "Przejdź"} <ArrowRight aria-hidden="true" size={15} />
                  </Link>
                )}
                <p className="data-source">Wiadomość wyliczona z danych klubu (model oceny i dopasowanie do pozycji) – to rekomendacja, nie pewnik.</p>
              </div>
            );
          })()}
        </article>
      </div>
    </div>
  );
}
