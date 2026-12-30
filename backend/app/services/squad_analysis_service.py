"""Analiza składu klubu dla Gabinetu i News (rozdział 4.4) – liczona w backendzie, nie w interfejsie.

Wszystkie liczby pochodzą z najlepszej XI z własnych zawodników (squad_service.club_squad):
- siła linii – średnie punkty na pozycji (ocena × przydatność) w bramce, obronie, pomocy i ataku,
- głębia kadry – dla każdej roli w formacji: kto gra w XI, kto może go zastąpić (z oceną i bez oceny),
- komentarz – kilka zdań „co aplikacja myśli o ustawieniu”, ułożonych według stałych reguł
  z tych samych liczb (żadnych zgadywanych informacji).
"""
import sqlite3

from app.services import squad_service

LINES = [("GK", "bramka"), ("DEF", "obrona"), ("MID", "pomoc"), ("ATT", "atak")]
LINE_GAP_THRESHOLD = 15.0   # różnica średnich linii [pkt], od której mówimy o „nierównym” składzie


def _points(value: float) -> str:
    return f"{value:.1f}".replace(".", ",")


def role_dictionary(connection: sqlite3.Connection) -> dict:
    """Rola → nazwa po polsku, grupa (GK/DEF/MID/ATT) i rola do porównań."""
    rows = connection.execute("SELECT role_code, role_name_polish, position_group, comparison_role_code FROM roles")
    return {row["role_code"]: dict(row) for row in rows}


def line_strength(lineup: list[dict], roles: dict) -> list[dict]:
    """Średnie punkty na pozycji w każdej linii + zawodnicy tej linii (od najsłabszego)."""
    result = []
    for group, line_name in LINES:
        slots = [slot for slot in lineup if roles[slot["slot_role"]]["position_group"] == group]
        players = sorted(
            ({"player_id": slot["player"]["player_id"], "full_name": slot["player"]["full_name"],
              "slot_label": slot["slot_label"], "slot_role": slot["slot_role"], "score": slot["player"]["score"]}
             for slot in slots if slot["player"]),
            key=lambda player: player["score"])
        average = sum(player["score"] for player in players) / len(slots) if slots else None
        result.append({"line": group, "line_name": line_name, "slots": len(slots),
                       "average_score": None if average is None else round(average, 2), "players": players})
    return result


def squad_depth(squad: dict, roles: dict) -> list[dict]:
    """Dla każdej roli w formacji: zawodnicy w XI, zmiennicy z oceną i bez oceny (poniżej 900 minut)."""
    lineup_ids = {slot["player"]["player_id"] for slot in squad["lineup"] if slot["player"]}
    rated = [player for player in squad["players"] if player["rating"] is not None]
    result = []
    for role in dict.fromkeys(slot["slot_role"] for slot in squad["lineup"]):   # kolejność jak w formacji
        slots = [slot for slot in squad["lineup"] if slot["slot_role"] == role]
        have = [player for player in rated if player["comparison_role_code"] == role]
        starters = [slot["player"]["full_name"] for slot in slots if slot["player"]]
        rated_backups = [player["full_name"] for player in have if player["player_id"] not in lineup_ids]
        unrated_backups = [row["full_name"] for row in squad["players_below_minimum_minutes"]
                           if roles.get(row["role_code"], {}).get("comparison_role_code") == role]
        status = "missing" if not have else "no_backup" if len(have) <= len(slots) else "ok"
        result.append({"role_code": role, "role_name": roles[role]["role_name_polish"], "needed": len(slots),
                       "rated_players": len(have), "starters": starters, "rated_backups": rated_backups,
                       "unrated_backups": unrated_backups, "status": status})
    return result


def formation_commentary(lines: list[dict], depth: list[dict], lineup: list[dict]) -> list[dict]:
    """Zdania „co aplikacja myśli o ustawieniu” – reguły na liczbach z analizy (tone jak w News)."""
    sentences = []
    outfield = [line for line in lines if line["line"] != "GK" and line["average_score"] is not None]
    if outfield:
        strongest = max(outfield, key=lambda line: line["average_score"])
        weakest = min(outfield, key=lambda line: line["average_score"])
        gap = strongest["average_score"] - weakest["average_score"]
        sentences.append({"tone": "good", "text": (f"Najmocniejsza linia to {strongest['line_name']} "
                                                   f"({_points(strongest['average_score'])} pkt na pozycję).")})
        if gap >= LINE_GAP_THRESHOLD:
            sentences.append({"tone": "alert", "text": (
                f"Najsłabsza jest {weakest['line_name']} ({_points(weakest['average_score'])} pkt) – różnica "
                f"{_points(gap)} pkt, więc tu transfer da najwięcej.")})
        else:
            sentences.append({"tone": "info", "text": (
                f"Linie są dość wyrównane (różnica {_points(gap)} pkt); najsłabsza jest {weakest['line_name']} "
                f"({_points(weakest['average_score'])} pkt).")})
        if weakest["players"]:
            player = weakest["players"][0]
            sentences.append({"tone": "warning", "text": (
                f"W tej linii najmniej daje {player['full_name']} ({player['slot_label']}, "
                f"{_points(player['score'])} pkt).")})
    goalkeeper = next((line for line in lines if line["line"] == "GK"), None)
    if goalkeeper and goalkeeper["players"] and outfield:
        keeper = goalkeeper["players"][0]
        if keeper["score"] < min(line["average_score"] for line in outfield):
            sentences.append({"tone": "warning", "text": (
                f"Bramkarz {keeper['full_name']} ({_points(keeper['score'])} pkt) jest słabszy niż każda linia z pola.")})
    no_backup = [item for item in depth if item["status"] != "ok"]
    if no_backup:
        names = [name for item in no_backup for name in item["starters"]]
        shown = ", ".join(names[:4]) + (f" i {len(names) - 4} innych" if len(names) > 4 else "")
        sentences.append({"tone": "warning", "text": (
            f"Bez zmiennika z oceną: {shown} – kontuzja na tych pozycjach osłabi skład.")})
    misplaced = [slot["player"]["full_name"] for slot in lineup if slot["player"] and slot["player"]["suitability"] < 1]
    if misplaced:
        sentences.append({"tone": "warning", "text": (
            f"Poza nominalną pozycją gra: {', '.join(misplaced)} – traci przez to część punktów.")})
    return sentences


def weakest_slot_with_upgrade(connection: sqlite3.Connection, squad: dict, budget_eur: int) -> dict | None:
    """Najsłabszy zawodnik XI i najlepszy kandydat z rynku na jego pozycję (cena ≤ budżet)."""
    filled = [slot for slot in squad["lineup"] if slot["player"]]
    if not filled:
        return None
    weakest = min(filled, key=lambda slot: slot["player"]["score"])
    candidates = squad_service.slot_upgrades(connection, squad["club_id"], squad["season_id"], squad["formation_name"],
                                             weakest["slot_number"], budget_eur, limit=1)["candidates"]
    upgrade = candidates[0] if candidates and candidates[0]["score"] > weakest["player"]["score"] else None
    return {"slot": weakest, "upgrade": upgrade, "budget_eur": budget_eur,
            "gain": round(upgrade["score"] - weakest["player"]["score"], 2) if upgrade else None}


def club_overview(connection: sqlite3.Connection, club_id: int, season_id: int, formation_name: str,
                  budget_eur: int = 50_000_000) -> dict:
    """Wszystko, czego potrzebuje Gabinet: skład + podsumowanie + linie + głębia + komentarz + najsłabszy punkt."""
    squad = squad_service.club_squad(connection, club_id, season_id, formation_name)
    roles = role_dictionary(connection)
    rated = [player for player in squad["players"] if player["rating"] is not None]
    ages = [player["age"] for player in rated if player["age"] is not None]
    lines = line_strength(squad["lineup"], roles)
    depth = squad_depth(squad, roles)
    return {**squad,
            "summary": {"average_age": round(sum(ages) / len(ages), 1) if ages else None,
                        "squad_value_eur": sum(player["market_value_eur"] or 0 for player in squad["players"]),
                        "rated_players": len(rated)},
            "lines": lines, "depth": depth,
            "commentary": formation_commentary(lines, depth, squad["lineup"]),
            "weakest": weakest_slot_with_upgrade(connection, squad, budget_eur)}
