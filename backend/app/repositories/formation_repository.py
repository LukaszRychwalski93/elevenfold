"""Zapytania SQL o formacje i pozycje w formacji."""
import sqlite3


def get_formations(connection: sqlite3.Connection) -> list[sqlite3.Row]:
    return connection.execute("SELECT * FROM formations ORDER BY formation_name").fetchall()


def get_formation_slots(connection: sqlite3.Connection, formation_name: str) -> list[sqlite3.Row]:
    """Pozycje formacji z rolą do porównań (np. LM w 4-4-2 -> LW)."""
    return connection.execute("""
        SELECT formation_slots.slot_number, formation_slots.slot_label, formation_slots.role_code,
               roles.comparison_role_code
        FROM formation_slots
        JOIN formations USING (formation_id)
        JOIN roles USING (role_code)
        WHERE formations.formation_name = ?
        ORDER BY formation_slots.slot_number""", (formation_name,)).fetchall()
