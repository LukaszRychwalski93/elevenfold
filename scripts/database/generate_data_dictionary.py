"""Generuje słownik zmiennych i diagram ERD na podstawie schematu bazy.

Źródłem jest backend/app/database/schema.sql: opisy kolumn z komentarzy, a klucze,
typy i relacje z samej bazy (PRAGMA). Dzięki temu dokumentacja zawsze odpowiada bazie.

Wynik:
    docs/data_dictionary/data_dictionary.md – każda tabela i kolumna: typ, klucz, opis, jednostka
    docs/database/erd.md                    – diagram relacji (Mermaid)

Użycie (z folderu głównego projektu):
    backend/.venv/bin/python scripts/database/generate_data_dictionary.py
"""
import re
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))

from app.core.config import DATABASE_SCHEMA_PATH, PROJECT_ROOT  # noqa: E402

COLUMN_START = re.compile(r"^\s+([a-z_0-9]+)\s+(INTEGER|TEXT|REAL)\b")
UNIT = re.compile(r"\[([^\]]+)\]\s*$")


def read_schema_comments(schema_text):
    """Zwraca opisy tabel i kolumn z komentarzy w schema.sql."""
    table_descriptions, column_descriptions = {}, {}
    comment_block, current_table, current_column = [], None, None
    for line in schema_text.splitlines():
        stripped = line.strip()
        table_match = re.match(r"CREATE TABLE (\w+)", stripped)
        if table_match:
            current_table = table_match.group(1)
            table_descriptions[current_table] = " ".join(comment_block)
            comment_block, current_column = [], None
            continue
        if stripped.startswith("--"):
            text = stripped.lstrip("- ").strip()
            if text and not set(text) <= set("=-"):
                comment_block.append(text)
            continue
        if current_table is None:
            continue
        if stripped.startswith(");"):
            current_table, comment_block = None, []
            continue
        column_match = COLUMN_START.match(line)
        if column_match:
            current_column = column_match.group(1)
        if current_column and "--" in line and (current_table, current_column) not in column_descriptions:
            column_descriptions[(current_table, current_column)] = line.split("--", 1)[1].strip()
    return table_descriptions, column_descriptions


def main():
    schema_text = DATABASE_SCHEMA_PATH.read_text(encoding="utf-8")
    table_descriptions, column_descriptions = read_schema_comments(schema_text)

    # Pusta baza w pamięci – z niej odczytujemy typy, klucze i relacje
    connection = sqlite3.connect(":memory:")
    connection.executescript(schema_text)
    tables = [row[0] for row in connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'")]

    dictionary = ["# Słownik zmiennych bazy Elevenfold", "",
                  "Plik generowany automatycznie przez `scripts/database/generate_data_dictionary.py`",
                  "ze schematu `backend/app/database/schema.sql` – **nie edytować ręcznie**",
                  "(zmiany opisów wprowadza się w komentarzach schematu).", "",
                  "Oznaczenia: **PK** – klucz główny, **FK** – klucz obcy (→ tabela.kolumna), "
                  "**wymagane** – kolumna nie może być pusta.", ""]
    erd = ["# Diagram relacji (ERD)", "",
           "Generowany automatycznie ze schematu bazy. Przy tabelach pokazano tylko klucze;",
           "pełna lista kolumn: `docs/data_dictionary/data_dictionary.md`.", "",
           "Oznaczenia: `||--o{` jeden do wielu, `||--o|` jeden do jednego (opcjonalnie).", "",
           "```mermaid", "erDiagram"]
    relations = []
    for table in tables:
        columns = connection.execute(f"PRAGMA table_info({table})").fetchall()
        foreign_keys = {row[3]: f"{row[2]}.{row[4]}" for row in connection.execute(f"PRAGMA foreign_key_list({table})")}
        primary_keys = [column[1] for column in columns if column[5]]
        dictionary += [f"## `{table}`", "", table_descriptions.get(table, ""), "",
                       "| Kolumna | Typ | Klucz | Wymagane | Opis | Jednostka |", "|---|---|---|---|---|---|"]
        erd.append(f"    {table} {{")
        for _, name, column_type, not_null, _, primary_key in columns:
            description = column_descriptions.get((table, name), "")
            unit_match = UNIT.search(description)
            unit = unit_match.group(1) if unit_match else ""
            description = UNIT.sub("", description).strip()
            keys = []
            if primary_key:
                keys.append("PK")
            if name in foreign_keys:
                keys.append(f"FK → {foreign_keys[name]}")
            required = "tak" if (not_null or primary_key) else ""
            dictionary.append(f"| `{name}` | {column_type} | {', '.join(keys)} | {required} | {description} | {unit} |")
            if primary_key or name in foreign_keys:
                key_marker = ", ".join(marker for marker in ["PK" if primary_key else "", "FK" if name in foreign_keys else ""] if marker)
                erd.append(f"        {column_type.lower()} {name} {key_marker}")
        erd.append("    }")
        dictionary.append("")
        for row in connection.execute(f"PRAGMA foreign_key_list({table})"):
            parent, child_column = row[2], row[3]
            if parent == table:
                continue   # relacja roli z samą sobą (rola do porównań) – opisana w tekście
            one_to_one = primary_keys == [child_column]
            relations.append(f"    {parent} ||--{'o|' if one_to_one else 'o{'} {table} : \"{child_column}\"")
    erd += relations + ["```", ""]

    dictionary_path = PROJECT_ROOT / "docs" / "data_dictionary" / "data_dictionary.md"
    erd_path = PROJECT_ROOT / "docs" / "database" / "erd.md"
    dictionary_path.parent.mkdir(parents=True, exist_ok=True)
    erd_path.parent.mkdir(parents=True, exist_ok=True)
    dictionary_path.write_text("\n".join(dictionary), encoding="utf-8")
    erd_path.write_text("\n".join(erd), encoding="utf-8")
    missing = [f"{table}.{column[1]}" for table in tables
               for column in connection.execute(f"PRAGMA table_info({table})")
               if (table, column[1]) not in column_descriptions]
    print(f"Zapisano: {dictionary_path} i {erd_path}")
    print("Kolumny bez opisu:", missing or "brak")


if __name__ == "__main__":
    main()
