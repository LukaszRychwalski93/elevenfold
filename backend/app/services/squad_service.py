"""Skład klubu w sezonie: ocenieni zawodnicy i najlepsza jedenastka z własnych zawodników."""
import sqlite3

from app.algorithms.optimization.construction import Lineup
from app.algorithms.optimization.integer_programming import solve_integer_programming
from app.algorithms.optimization.squad_problem import SquadProblem, evaluate_assignment
from app.core.market_prices import price_range
from app.repositories import formation_repository
from app.services import rating_service
from app.services.squad_problem_service import build_squad_problem


def lineup_rows(problem, assignment: list) -> list[dict]:
    """Skład do wyświetlenia: pozycja (numer, rola, opis) + zawodnik z oceną, przydatnością i kosztem."""
    rows = []
    for slot_index, (slot, player_index) in enumerate(zip(problem.slots, assignment)):
        row = {"slot_number": slot.slot_number, "slot_role": slot.role_code, "slot_label": slot.label, "player": None}
        if player_index is not None:
            candidate = problem.candidates[player_index]
            score = problem.score[slot_index][player_index]
            row["player"] = {
                "player_id": candidate.player_id, "full_name": candidate.full_name, "role_code": candidate.role_code,
                "club_name": candidate.club_name, "age": candidate.age, "rating": round(candidate.rating, 2),
                "suitability": round(score / candidate.rating, 2) if candidate.rating else 0.0,
                "score": round(score, 2), "is_signing": not candidate.is_own_player, "cost_eur": candidate.cost_eur,
                "valuation_eur": candidate.valuation_eur,
            }
            if not candidate.is_own_player and candidate.valuation_eur:
                # realna cena: kwartyle prawdziwych transakcji przy takiej wycenie (core/market_prices.py)
                low, typical, high = price_range(candidate.valuation_eur)
                row["player"]["price_range_eur"] = {"low": low, "typical": typical, "high": high}
        rows.append(row)
    return rows


def best_own_lineup(problem) -> list:
    """Najlepsza jedenastka z samych własnych zawodników.

    Gdy klub ma kogo wystawić na każdej pozycji – metoda dokładna (solver) na zadaniu z samymi
    zawodnikami klubu (bez budżetu, ułamek sekundy). Gdy na jakiejś pozycji nie ma nikogo –
    obsadzamy zachłannie to, co się da, a resztę zostawiamy pustą.
    Zawodnicy własni są na początku listy kandydatów, więc ich indeksy są takie same w obu zadaniach.
    """
    own = [candidate for candidate in problem.candidates if candidate.is_own_player]
    try:
        own_problem = SquadProblem(problem.slots, own, budget_eur=0, max_signings=0)
        solution = solve_integer_programming(own_problem)
        if solution.is_feasible:
            return solution.assignment
    except ValueError:
        pass  # brak zawodnika na którejś pozycji – niżej obsadzamy, co się da
    lineup = Lineup(problem)
    own_pairs = [(slot_index, player_index) for slot_index, players in enumerate(problem.eligible)
                 for player_index in players if problem.candidates[player_index].is_own_player]
    own_pairs.sort(key=lambda pair: -problem.score[pair[0]][pair[1]])
    for slot_index, player_index in own_pairs:
        if lineup.assignment[slot_index] is None and player_index not in lineup.used:
            lineup.place(slot_index, player_index)
    return lineup.assignment


def club_squad(connection: sqlite3.Connection, club_id: int, season_id: int, formation_name: str) -> dict:
    rated = rating_service.rated_season(connection, season_id)
    problem = build_squad_problem(connection, club_id, season_id, formation_name, budget_eur=0, max_signings=0,
                                  rated_players=rated[rated["rating"].notna()])
    assignment = best_own_lineup(problem)
    evaluation = evaluate_assignment(problem, assignment)
    club_rows = rated[rated["club_id"] == club_id].sort_values("rating", ascending=False)
    unrated = connection.execute("""
        SELECT player_id, full_name, role_code, minutes FROM view_player_season_overview
        WHERE club_id = ? AND season_id = ? AND minutes < 900 ORDER BY minutes DESC""", (club_id, season_id)).fetchall()
    return {
        "club_id": club_id, "club_name": club_rows["club_name"].iloc[0] if not club_rows.empty else None,
        "season_id": season_id, "formation_name": formation_name,
        "lineup": lineup_rows(problem, assignment),
        "objective": evaluation.objective,
        "empty_slots": int(evaluation.violations.get("empty_slots", 0)),
        "players": [{"player_id": int(row.player_id), "full_name": row.full_name, "role_code": row.role_code,
                     "comparison_role_code": row.comparison_role_code, "age": None if row.age != row.age else int(row.age),
                     "minutes": int(row.minutes),
                     "rating": None if row.rating != row.rating else round(float(row.rating), 2),
                     "market_value_eur": None if row.market_value_eur != row.market_value_eur else int(row.market_value_eur)}
                    for row in club_rows.itertuples()],
        "players_below_minimum_minutes": [dict(row) for row in unrated],
    }


def formations_with_slots(connection: sqlite3.Connection) -> list[dict]:
    result = []
    for formation in formation_repository.get_formations(connection):
        slots = formation_repository.get_formation_slots(connection, formation["formation_name"])
        result.append({**dict(formation), "slots": [dict(slot) for slot in slots]})
    return result


def slot_upgrades(connection: sqlite3.Connection, club_id: int, season_id: int, formation_name: str,
                  slot_number: int, budget_eur: int, limit: int = 5) -> dict:
    """Najlepsi kandydaci z rynku na jedną pozycję, na których stać klub (cena ≤ budżet).

    Kolejność: punkty na tej pozycji (ocena × przydatność). To podpowiedź do „przymierzania”
    na tablicy taktycznej – pełny wybór transferów z budżetem i limitem robi moduł Optymalizacja.
    """
    rated = rating_service.rated_season(connection, season_id)
    problem = build_squad_problem(connection, club_id, season_id, formation_name, budget_eur=budget_eur, max_signings=1,
                                  rated_players=rated[rated["rating"].notna()])
    slot_index = next((index for index, slot in enumerate(problem.slots) if slot.slot_number == slot_number), None)
    if slot_index is None:
        raise ValueError(f"Formacja {formation_name} nie ma pozycji nr {slot_number}.")
    market = [player_index for player_index in problem.eligible[slot_index]
              if not problem.candidates[player_index].is_own_player
              and problem.candidates[player_index].cost_eur <= budget_eur]
    market.sort(key=lambda player_index: -problem.score[slot_index][player_index])
    rows = lineup_rows(problem, [None] * len(problem.slots))[slot_index]
    candidates = []
    for player_index in market[:limit]:
        assignment = [None] * len(problem.slots)
        assignment[slot_index] = player_index
        candidates.append(lineup_rows(problem, assignment)[slot_index]["player"])
    return {"slot_number": slot_number, "slot_role": rows["slot_role"], "slot_label": rows["slot_label"],
            "budget_eur": budget_eur, "candidates": candidates}
