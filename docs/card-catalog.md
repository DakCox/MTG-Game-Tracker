# Card catalog for Flutter

## Build the catalog

Run from the project root. Use either input format. They represent the same dataset.

```powershell
python tools/build_card_catalog.py AllPrintings.sqlite assets/cards.sqlite --replace
```

The SQLite input uses Python's standard library. For JSON input, install `ijson` to read one set at a time and use `AllPrintings.json` as the source argument.

```powershell
python -m pip install ijson
python tools/build_card_catalog.py AllPrintings.json assets/cards.sqlite --replace
```

The importer builds a new catalog before replacing the output. It keeps logical cards, their faces, searchable names, and dated rulings. It uses Oracle IDs to group printings and reports any fallback IDs derived from a card's name and layout. If a future import reports fallbacks, check for collisions or ID changes before shipping that catalog. Keep the original export for individual printing details, legalities, and tokens.

## Query the catalog

Run the read-only query tool from the project root. It uses Python's standard library and opens the generated catalog automatically.

```powershell
python tools/query_cards.py
python tools/query_cards.py --sql "SELECT name, mana_value FROM cards WHERE name = 'Goblin Guide'"
```

In interactive mode, use `.tables` to list tables, end SQL statements with a semicolon, and enter `.quit` to exit.

To run a whole query at once, copy the SQL to your clipboard and run this in PowerShell. Keep the line breaks and omit the Markdown code fences. The final semicolon is optional.

```powershell
Get-Clipboard -Raw | python -X utf8 tools/query_cards.py --stdin
```

If your SQL includes characters such as accented card names, set PowerShell's pipe encoding to UTF-8 first with `$OutputEncoding = [System.Text.UTF8Encoding]::new($false)`.

Schema version 3 stores whole-card mana value and color identity in `cards`. The `card_faces` table stores mana cost, face mana value, colors, color indicator, produced mana, type line, supertypes, subtypes, keywords, rules text, power, toughness, loyalty, defense, hand and life modifiers, and available Commander and deck-building metadata. Use `card_face_types` to match individual types by equality. Joining on both card ID and side ensures color and type match the same face.

For example, this query finds cards with mana value 1 and a mono-red creature face.

```sql
SELECT DISTINCT c.name
FROM cards AS c
JOIN card_faces AS f ON f.card_id = c.id
JOIN card_face_types AS t ON t.card_id = f.card_id AND t.side = f.side
WHERE c.mana_value = 1
  AND f.colors = 'R'
  AND t.type = 'Creature'
ORDER BY c.name;
```

Use `c.color_identity = 'R'` in place of `f.colors = 'R'` to filter by Commander color identity.

To show rulings on a card's detail screen, bind the selected card ID. An identical date and text appears once per logical card, even if the source lists it for multiple printings.

```sql
SELECT ruling_date, ruling_text
FROM card_rulings
WHERE card_id = ?
ORDER BY ruling_date DESC, ruling_text;
```

## Bundle it with Flutter

Add the generated file to the Flutter project's asset list. The app can then look up cards offline. [Flutter asset documentation](https://docs.flutter.dev/ui/assets/assets-and-images)

```yaml
flutter:
  assets:
    - assets/cards.sqlite
```

1. On native platforms, load `assets/cards.sqlite` with `rootBundle.load` on first use and copy its bytes to the app's support directory. Write to a temporary file and rename it when the copy finishes. Use a release-specific file name so a new app release can install a fresh catalog. Open the copied catalog read-only.
2. Keep player profiles, decks and games in a separate writable `tracker.sqlite` in the app's support directory. Create it on first launch and migrate it as the tracker schema changes. Store catalog IDs for commander and elimination references.
3. Use `sqflite` on Android, iOS and macOS, with `sqflite_common_ffi` on Windows and Linux. Smoke-test the packaged build offline on each target platform. Flutter Web would need its own browser SQLite adapter and initialization. [SQLite platform support](https://pub.dev/documentation/sqflite/latest/)

## Autocomplete

After the user enters two characters, wait about 150 ms after their last keystroke, normalize the text with `trim().toLowerCase()`, and query the name index. Escape backslash, percent and underscore in the typed portion before appending the `%` wildcard. Bind the resulting pattern as a SQL parameter. For example, typing `light` binds `light%`.

```sql
SELECT c.id, c.name
FROM cards AS c
JOIN (
    SELECT card_id, MIN(search_name) AS first_match
    FROM card_names
    WHERE search_name LIKE ? ESCAPE '\'
    GROUP BY card_id
    ORDER BY first_match COLLATE NOCASE, card_id
    LIMIT 12
) AS matches ON matches.card_id = c.id
ORDER BY matches.first_match COLLATE NOCASE, c.id;
```

Searching for `Ice` can return `Fire // Ice` because face names share the same index. Show the card's display name, then save its ID when the user picks it. Ignore results from earlier queries if the input changed before they returned.
