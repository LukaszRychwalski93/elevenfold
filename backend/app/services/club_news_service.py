"""News – codzienne informacje klubu, liczone wyłącznie z danych (rozdział 4.4 / 4.5).

Każda wiadomość wynika z tych samych liczb co reszta aplikacji: ocena zawodnika (percentyle w roli
z korektą ligi i formy), punkty na pozycji (ocena × przydatność) i najlepsza XI z własnych zawodników
(metoda dokładna). Niczego nie wymyślamy: jeśli dane czegoś nie mówią (np. kontuzje, kontrakty,
cele zarządu), takiej wiadomości nie ma.

Rodzaje wiadomości (tone = jak pilne):
- alert   – najsłabszy punkt XI, pozycja bez żadnego zawodnika,
- warning – pozycja bez zmiennika, gra poza nominalną pozycją, wyraźny spadek formy,
- good    – wyraźna zwyżka formy,
- info    – zawodnicy 30+ w XI, zawodnicy bez oceny (poniżej 900 minut).
"""
import sqlite3

from app.services import rating_service, squad_analysis_service, squad_service

FORM_CHANGE_THRESHOLD = 5.0   # zmiana oceny sezon do sezonu [pkt], od której mówimy o „formie”
OLDER_AGE = 30                # wiek, od którego zawodnik jest „30+” (jak limit wieku w Optymalizacji)
TONE_ORDER = {"alert": 0, "warning": 1, "good": 2, "info": 3}


def _person(player: dict, role_names: dict) -> dict:
    """Krótki opis zawodnika do wiadomości (link do profilu w interfejsie)."""
    return {"player_id": player["player_id"], "full_name": player["full_name"],
            "role_code": player["role_code"], "role_name": role_names.get(player["role_code"], player["role_code"])}


def _format_points(value: float) -> str:
    return f"{value:.1f}".replace(".", ",")


def _format_money(value: int) -> str:
    if value >= 1_000_000:
        return f"{value / 1_000_000:.1f}".replace(".", ",").replace(",0", "") + " mln €"
    return f"{value // 1000} tys. €"


def club_news(connection: sqlite3.Connection, club_id: int, season_id: int, formation_name: str,
              budget_eur: int = 50_000_000) -> dict:
    squad = squad_service.club_squad(connection, club_id, season_id, formation_name)
    role_names = {code: role["role_name_polish"] for code, role in squad_analysis_service.role_dictionary(connection).items()}
    lineup = squad["lineup"]
    items = []

    # 1. Najsłabszy punkt XI + najlepszy kandydat z rynku w budżecie
    filled = [slot for slot in lineup if slot["player"]]
    if filled:
        weakest = min(filled, key=lambda slot: slot["player"]["score"])
        player = weakest["player"]
        upgrade = squad_service.slot_upgrades(connection, club_id, season_id, formation_name,
                                              weakest["slot_number"], budget_eur, limit=1)["candidates"]
        text = (f"Pozycja: {weakest['slot_label']}. Daje {_format_points(player['score'])} pkt – najmniej w XI.")
        people = [_person(player, role_names)]
        if upgrade and upgrade[0]["score"] > player["score"]:
            candidate = upgrade[0]
            text += (f" Najwięcej zyska transfer: {candidate['full_name']} ({candidate['club_name']}) – "
                     f"{_format_points(candidate['score'])} pkt za {_format_money(candidate['cost_eur'])} "
                     f"(+{_format_points(candidate['score'] - player['score'])} pkt).")
            people.append(_person(candidate, role_names))
        else:
            text += f" Na rynku do {_format_money(budget_eur)} nie ma lepszego kandydata."
        items.append({"kind": "weakest_slot", "tone": "alert", "title": f"Najsłabszy punkt: {player['full_name']}",
                      "text": text, "players": people, "link": "/squad"})

    # 2. Głębia kadry: pozycje bez zawodnika i bez zmiennika (ta sama analiza co w Gabinecie)
    without_backup = []   # (rola, zawodnicy z XI na tej roli, rezerwowi bez oceny)
    for role in squad_analysis_service.squad_depth(squad, squad_analysis_service.role_dictionary(connection)):
        starters = [slot["player"] for slot in lineup if slot["slot_role"] == role["role_code"] and slot["player"]]
        if role["status"] == "missing":
            items.append({"kind": "missing_role", "tone": "alert", "title": f"Brak zawodnika: {role['role_name']}",
                          "text": (f"W kadrze nie ma zawodnika z oceną na tę pozycję – w XI gra ktoś z innej roli "
                                   f"albo miejsce jest puste."),
                          "players": [_person(player, role_names) for player in starters],
                          "link": "/optimization"})
        elif role["status"] == "no_backup":
            without_backup.append((role["role_name"], starters, role["unrated_backups"]))
    if without_backup:
        details = [f"{role_name}: {', '.join(player['full_name'] for player in starters)}"
                   + (f" – w kadrze także {', '.join(backups)} (bez oceny, poniżej 900 min)" if backups else "")
                   for role_name, starters, backups in without_backup]
        items.append({"kind": "no_backup", "tone": "warning",
                      "title": f"Bez zmiennika: {len(without_backup)} {'pozycja' if len(without_backup) == 1 else 'pozycje' if len(without_backup) < 5 else 'pozycji'}",
                      "text": ("Na tych pozycjach nie ma drugiego zawodnika z oceną (900+ minut). Kontuzja albo kartka "
                               "oznacza grę zawodnikiem z innej roli albo bez sprawdzonej formy."),
                      "details": details,
                      "players": [_person(player, role_names) for _, starters, _ in without_backup for player in starters],
                      "link": "/players"})

    # 3. Gra poza nominalną pozycją (przydatność < 100%) – jedna wiadomość dla wszystkich takich zawodników
    misplaced = [slot for slot in filled if slot["player"]["suitability"] < 1]
    if misplaced:
        details = [f"{slot['player']['full_name']} – gra jako {slot['slot_label']}, nominalnie "
                   f"{role_names.get(slot['player']['role_code'], slot['player']['role_code'])} "
                   f"(×{str(slot['player']['suitability']).replace('.', ',')}: {_format_points(slot['player']['score'])} "
                   f"zamiast {_format_points(slot['player']['rating'])} pkt)"
                   for slot in misplaced]
        title = (f"Poza pozycją: {misplaced[0]['player']['full_name']}" if len(misplaced) == 1
                 else f"Poza pozycją: {len(misplaced)} zawodników")
        items.append({"kind": "out_of_position", "tone": "warning", "title": title,
                      "text": "Na nominalnej pozycji daliby więcej punktów (przydatność na pozycji poniżej 100%).",
                      "details": details,
                      "players": [_person(slot["player"], role_names) for slot in misplaced], "link": "/squad"})

    # 4. Forma: zmiana oceny sezon do sezonu (ta sama rola, obie oceny z korektą ligi)
    rated = rating_service.rated_season(connection, season_id)
    club_rows = rated[(rated["club_id"] == club_id) & rated["rating_previous_season"].notna()
                      & rated["rating_league_adjusted"].notna()]
    changes = []
    for row in club_rows.itertuples():
        changes.append((float(row.rating_league_adjusted) - float(row.rating_previous_season), row))
    changes.sort(key=lambda pair: pair[0])
    extremes = [changes[0], changes[-1]] if len(changes) > 1 else changes   # największy spadek i największa zwyżka
    for change, row in extremes:
        if abs(change) < FORM_CHANGE_THRESHOLD or (change > 0) != (row is extremes[-1][1]):
            continue
        person = {"player_id": int(row.player_id), "full_name": row.full_name, "role_code": row.role_code,
                  "role_name": role_names.get(row.role_code, row.role_code)}
        falling = change < 0
        items.append({"kind": "form_drop" if falling else "form_rise", "tone": "warning" if falling else "good",
                      "title": f"{'Spadek' if falling else 'Zwyżka'} formy: {row.full_name}",
                      "text": (f"Ocena w tym sezonie {_format_points(row.rating_league_adjusted)} pkt, "
                               f"w poprzednim {_format_points(row.rating_previous_season)} pkt "
                               f"({'' if falling else '+'}{_format_points(change)}). Największa zmiana w kadrze."),
                      "players": [person], "link": f"/players/{int(row.player_id)}"})

    # 5. Zawodnicy 30+ w XI
    older = [slot["player"] for slot in filled if (slot["player"]["age"] or 0) >= OLDER_AGE]
    if older:
        names = ", ".join(f"{player['full_name']} ({player['age']})" for player in sorted(older, key=lambda p: -p["age"]))
        items.append({"kind": "older_players", "tone": "info", "title": f"Zawodnicy 30+ w XI: {len(older)}",
                      "text": f"{names}. Warto planować następców – w Optymalizacji jest limit wieku.",
                      "players": [_person(player, role_names) for player in older], "link": "/optimization"})

    # 6. Zawodnicy bez oceny (poniżej 900 minut)
    unrated = squad["players_below_minimum_minutes"]
    if unrated:
        top = ", ".join(f"{row['full_name']} ({row['minutes']} min)" for row in unrated[:3])
        items.append({"kind": "unrated_players", "tone": "info", "title": f"Bez oceny: {len(unrated)} zawodników",
                      "text": (f"Zagrali mniej niż 900 minut, więc model ich nie ocenia (za mało danych). "
                               f"Najwięcej minut: {top}."),
                      "players": [], "link": None})

    items.sort(key=lambda item: TONE_ORDER[item["tone"]])
    return {"club_id": club_id, "club_name": squad["club_name"], "season_id": season_id,
            "formation_name": formation_name, "budget_eur": budget_eur,
            "items": [{"details": [], **item} for item in items]}   # details – lista punktów (opcjonalna)
