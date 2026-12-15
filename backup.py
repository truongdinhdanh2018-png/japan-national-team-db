"""Saves the whole database to a .sql file. It only reads, never changes anything.

Run: python backup.py
The file goes in the folder above this project, so it can't end up on GitHub.
"""

import datetime
import re
from decimal import Decimal
from pathlib import Path

import mysql.connector

import db


def to_sql(value):
    """Turn a Python value into SQL text."""
    if value is None:
        return "NULL"
    if isinstance(value, (int, float, Decimal)):
        return str(value)
    if isinstance(value, (bytes, bytearray)):
        return f"X'{value.hex()}'"
    text = str(value).replace("\\", "\\\\").replace("'", "''")
    return "'" + text.replace("\n", "\\n").replace("\r", "\\r") + "'"


def without_definer(sql):
    """Remove the creator's account name so the file works on any server."""
    return re.sub(r"\sDEFINER=`[^`]*`@`[^`]*`", "", sql)


def back_up(conn):
    cursor = conn.cursor()

    def rows(sql):
        cursor.execute(sql)
        return cursor.fetchall()

    schema = conn.database
    out = [
        f"-- Backup of {schema}, made {datetime.datetime.now():%Y-%m-%d %H:%M}",
        "-- To restore: select a new, EMPTY database first, then run this file.",
        "SET NAMES utf8mb4;",
        "SET FOREIGN_KEY_CHECKS = 0;",
    ]
    skipped = []

    print("Tables:")
    for (table,) in rows("SELECT table_name FROM information_schema.tables "
                         "WHERE table_schema = DATABASE() AND table_type = 'BASE TABLE' "
                         "ORDER BY table_name"):
        out.append("\n" + rows(f"SHOW CREATE TABLE `{table}`")[0][1] + ";")
        data = rows(f"SELECT * FROM `{table}`")
        columns = ", ".join(f"`{col[0]}`" for col in cursor.description)
        if data:
            values = ",\n".join("(" + ", ".join(map(to_sql, row)) + ")" for row in data)
            out.append(f"INSERT INTO `{table}` ({columns}) VALUES\n{values};")
        print(f"  {table}: {len(data)} rows")

    out.append("\nSET FOREIGN_KEY_CHECKS = 1;")

    def add_code(kind, name, column, wrap):
        """Add a view, trigger or procedure, or note it if we can't read it."""
        try:
            code = rows(f"SHOW CREATE {kind} `{name}`")[0][column]
        except mysql.connector.Error:
            code = None
        if not code:
            skipped.append(f"{kind.lower()} {name}")
            return
        code = without_definer(code)
        out.append(f"\nDELIMITER //\n{code} //\nDELIMITER ;" if wrap else f"\n{code};")
        print(f"{kind.capitalize()}: {name}")

    for (name,) in rows("SELECT table_name FROM information_schema.views "
                        "WHERE table_schema = DATABASE()"):
        # Drop the "schema." prefix so the view works in a database with any name.
        add_code("VIEW", name, 1, wrap=False)
        out[-1] = out[-1].replace(f"`{schema}`.", "")
    for (name,) in rows("SELECT trigger_name FROM information_schema.triggers "
                        "WHERE trigger_schema = DATABASE()"):
        add_code("TRIGGER", name, 2, wrap=True)
    for kind, name in rows("SELECT routine_type, routine_name FROM information_schema.routines "
                           "WHERE routine_schema = DATABASE()"):
        add_code(kind, name, 2, wrap=True)

    cursor.close()
    return "\n".join(out) + "\n", skipped


if __name__ == "__main__":
    connection = db.get_conn()
    try:
        sql, not_saved = back_up(connection)
    finally:
        connection.close()

    folder = Path(__file__).resolve().parent.parent
    path = folder / f"japan_team_backup_{datetime.datetime.now():%Y-%m-%d_%H%M}.sql"
    path.write_text(sql, encoding="utf-8")
    print(f"\nBackup saved to: {path}")
    if not_saved:
        print("Not allowed to read, so not saved:", ", ".join(not_saved))
