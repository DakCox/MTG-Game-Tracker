"""Run SQL against the local card catalog."""

import argparse
import sqlite3
import sys
from contextlib import closing
from pathlib import Path


CATALOG = Path(__file__).resolve().parents[1] / "assets" / "cards.sqlite"


def show_results(database, sql):
    cursor = database.execute(sql)
    if cursor.description is None:
        return

    print(" | ".join(column[0] for column in cursor.description))
    count = 0
    for row in cursor:
        print(" | ".join("NULL" if value is None else str(value) for value in row))
        count += 1
    print(f"({count} {'row' if count == 1 else 'rows'})")


def interactive(database):
    print("Enter one SQL statement at a time, ending with a semicolon.")
    print("Type .tables to list tables or .quit to exit.")
    lines = []
    while True:
        try:
            line = input("...> " if lines else "sql> ")
        except (EOFError, KeyboardInterrupt):
            print()
            return

        if line.strip() == ".quit" and not lines:
            return
        if line.strip() == ".tables" and not lines:
            show_results(database, "SELECT name FROM sqlite_schema WHERE type = 'table' ORDER BY name")
            continue
        if not line.strip() and not lines:
            continue

        lines.append(line)
        statement = "\n".join(lines)
        if sqlite3.complete_statement(statement):
            try:
                show_results(database, statement)
            except sqlite3.Error as error:
                print(f"SQL error: {error}", file=sys.stderr)
            lines.clear()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    input_mode = parser.add_mutually_exclusive_group()
    input_mode.add_argument("--sql", help="Run one SQL statement and exit")
    input_mode.add_argument("--stdin", action="store_true", help="Read one SQL statement from standard input")
    args = parser.parse_args()

    sql = sys.stdin.read() if args.stdin else args.sql
    if sql is not None and not sql.strip():
        parser.error("provide a SQL statement")

    try:
        with closing(sqlite3.connect(CATALOG.as_uri() + "?mode=ro", uri=True)) as database:
            if sql is None:
                interactive(database)
            else:
                show_results(database, sql)
    except sqlite3.Error as error:
        parser.exit(1, f"SQL error: {error}\n")


if __name__ == "__main__":
    main()
