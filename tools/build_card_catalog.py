"""Build the offline Flutter card catalog from one MTGJSON AllPrintings export."""

import argparse
import json
import os
import sqlite3
import tempfile
from collections import defaultdict
from contextlib import closing
from pathlib import Path


SCHEMA = """
PRAGMA user_version = 3;
CREATE TABLE cards (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    color_identity TEXT NOT NULL,
    layout TEXT NOT NULL,
    mana_value REAL
) WITHOUT ROWID;
CREATE TABLE card_faces (
    card_id TEXT NOT NULL REFERENCES cards(id),
    side TEXT NOT NULL,
    name TEXT NOT NULL,
    colors TEXT NOT NULL,
    type_line TEXT NOT NULL,
    rules_text TEXT NOT NULL,
    mana_cost TEXT,
    face_mana_value REAL,
    color_indicator TEXT NOT NULL,
    produced_mana TEXT NOT NULL,
    supertypes TEXT NOT NULL,
    subtypes TEXT NOT NULL,
    keywords TEXT NOT NULL,
    power TEXT,
    toughness TEXT,
    loyalty TEXT,
    defense TEXT,
    hand_modifier TEXT,
    life_modifier TEXT,
    leadership_skills TEXT,
    has_alternative_deck_limit INTEGER,
    is_game_changer INTEGER,
    PRIMARY KEY (card_id, side)
) WITHOUT ROWID;
CREATE TABLE card_face_types (
    card_id TEXT NOT NULL,
    side TEXT NOT NULL,
    type TEXT NOT NULL,
    PRIMARY KEY (type, card_id, side),
    FOREIGN KEY (card_id, side) REFERENCES card_faces(card_id, side)
) WITHOUT ROWID;
CREATE INDEX cards_by_mana_value ON cards(mana_value);
CREATE INDEX card_faces_by_colors ON card_faces(colors);
CREATE TABLE card_names (
    search_name TEXT COLLATE NOCASE NOT NULL,
    card_id TEXT NOT NULL REFERENCES cards(id),
    PRIMARY KEY (search_name, card_id)
) WITHOUT ROWID;
CREATE TABLE card_rulings (
    card_id TEXT NOT NULL REFERENCES cards(id),
    ruling_date TEXT NOT NULL,
    ruling_text TEXT NOT NULL,
    PRIMARY KEY (card_id, ruling_date, ruling_text)
) WITHOUT ROWID;
"""


def read_cards(source):
    if source.suffix.lower() == ".json":
        try:
            import ijson
        except ImportError:
            raise ValueError("JSON input requires ijson. Run python -m pip install ijson.") from None
        with source.open("rb") as stream:
            for _, card_set in ijson.kvitems(stream, "data"):
                for card in card_set.get("cards", ()):
                    for key in ("manaValue", "faceManaValue"):
                        if card.get(key) is not None:
                            card[key] = float(card[key])
                    yield card
        return

    with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as database:
        database.row_factory = sqlite3.Row
        rulings_by_printing = defaultdict(list)
        for uuid, date, text in database.execute("SELECT uuid, date, text FROM cardRulings"):
            rulings_by_printing[uuid].append({"date": date, "text": text})
        rows = database.execute("""
            SELECT c.uuid, c.name, c.faceName, c.side, c.colorIdentity, c.colors,
                   c.type, c.text, c.layout, c.language, i.scryfallOracleId,
                   c.manaValue, c.manaCost, c.faceManaValue, c.colorIndicator,
                   c.producedMana, c.supertypes, c.types, c.subtypes, c.keywords,
                   c.power, c.toughness, c.loyalty, c.defense, c.hand, c.life,
                   c.leadershipSkills, c.hasAlternativeDeckLimit, c.isGameChanger
            FROM cards c LEFT JOIN cardIdentifiers i ON i.uuid = c.uuid
        """)
        for row in rows:
            card = dict(row)
            card["rulings"] = rulings_by_printing.get(card["uuid"], ())
            yield card


def color_codes(value):
    codes = value if isinstance(value, list) else (value or "").split(",")
    return "".join(code.strip() for code in codes)


def list_text(value):
    return ", ".join(value) if isinstance(value, list) else (value or "")


def json_text(value):
    if isinstance(value, dict):
        return json.dumps(value, sort_keys=True, separators=(",", ":"))
    return value


def build_catalog(source, output):
    cards, faces, names = {}, {}, set()
    rulings = set()
    for row in read_cards(source):
        name = row["name"]
        layout = row.get("layout") or ""
        oracle_id = row.get("scryfallOracleId") or row.get("identifiers", {}).get("scryfallOracleId")
        card_id = oracle_id or f"fallback:{name.lower()}:{layout}"
        side = row.get("side") or ""
        face_name = row.get("faceName") or name
        # Prefer English and use the printing UUID to break ties consistently.
        rank = (row.get("language") != "English", side, row["uuid"])
        if card_id not in cards or rank < cards[card_id][0]:
            cards[card_id] = (
                rank, name, color_codes(row.get("colorIdentity")), layout, row.get("manaValue"),
            )
        face_key = (card_id, side)
        if face_key not in faces or rank < faces[face_key][0]:
            faces[face_key] = (
                rank, face_name, color_codes(row.get("colors")),
                row.get("type") or "", row.get("text") or "",
                row.get("manaCost"), row.get("faceManaValue"),
                color_codes(row.get("colorIndicator")), color_codes(row.get("producedMana")),
                list_text(row.get("supertypes")), list_text(row.get("subtypes")),
                list_text(row.get("keywords")), row.get("power"), row.get("toughness"),
                row.get("loyalty"), row.get("defense"), row.get("hand"), row.get("life"),
                json_text(row.get("leadershipSkills")), row.get("hasAlternativeDeckLimit"),
                row.get("isGameChanger"), list_text(row.get("types")),
            )
        names.add((name.strip().lower(), card_id))
        names.add((face_name.strip().lower(), card_id))
        for ruling in row.get("rulings") or ():
            if ruling.get("date") and ruling.get("text"):
                rulings.add((card_id, ruling["date"], ruling["text"]))

    if not cards:
        raise ValueError("The source contains no cards.")

    with closing(sqlite3.connect(output)) as database, database:
        database.execute("PRAGMA foreign_keys = ON")
        database.executescript(SCHEMA)
        database.executemany(
            "INSERT INTO cards VALUES (?, ?, ?, ?, ?)",
            ((card_id, *card[1:]) for card_id, card in sorted(cards.items())),
        )
        database.executemany(
            """INSERT INTO card_faces VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
            )""",
            ((*key, *face[1:-1]) for key, face in sorted(faces.items())),
        )
        database.executemany(
            "INSERT INTO card_face_types VALUES (?, ?, ?)",
            ((*key, card_type) for key, face in sorted(faces.items())
             for card_type in sorted(set(face[-1].split(", "))) if card_type),
        )
        database.executemany("INSERT INTO card_names VALUES (?, ?)", sorted(names))
        database.executemany("INSERT INTO card_rulings VALUES (?, ?, ?)", sorted(rulings))

    return len(cards), len(faces), len(rulings), sum(
        card_id.startswith("fallback:") for card_id in cards
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="AllPrintings.sqlite or AllPrintings.json")
    parser.add_argument("output", type=Path, help="Path for the compact catalog SQLite file")
    parser.add_argument("--replace", action="store_true", help="Replace an existing output file")
    args = parser.parse_args()
    source, output = args.source.resolve(), args.output.resolve()
    if not source.is_file() or source.suffix.lower() not in {".sqlite", ".json"}:
        parser.error("source must be an existing .sqlite or .json export")
    if output == source or output.suffix.lower() != ".sqlite":
        parser.error("output must be a separate .sqlite file")
    if output.exists() and not args.replace:
        parser.error("output already exists. Use --replace to rebuild it.")

    try:
        output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=output.parent) as directory:
            staging = Path(directory) / "catalog.sqlite"
            card_count, face_count, ruling_count, fallback_count = build_catalog(source, staging)
            if args.replace:
                os.replace(staging, output)
            elif os.name == "nt":
                staging.rename(output)
            else:
                os.link(staging, output)
    except (OSError, ValueError, sqlite3.Error) as error:
        parser.exit(1, f"Card catalog build failed: {error}\n")

    print(f"{output}: {card_count:,} cards, {face_count:,} faces, {ruling_count:,} rulings, "
          f"{fallback_count:,} fallback IDs, {output.stat().st_size / 1024**2:.1f} MiB")


if __name__ == "__main__":
    main()
