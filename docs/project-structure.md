# Flutter project structure

The repository root is the planned Flutter project root. The folder layout keeps the existing catalog at `assets/cards.sqlite` and gives the app three places to put code as features are built.

| Folder | Responsibility |
| --- | --- |
| `lib/src/presentation/` | Flutter screens, widgets, and UI state for game setup, the life tracker, the card picker, and statistics. |
| `lib/src/domain/` | Player, deck, card, and game models. Owns gameplay and statistics rules, including elimination and win-rate calculations. |
| `lib/src/data/` | SQLite connections, queries, schema migrations, and repositories. Opens the bundled catalog read-only and owns persistence for the writable tracker database. |
| `assets/` | Files bundled with Flutter. The generated card catalog is here already. |
| `tools/` | Python tools for building and querying the catalog during development. |
| `test/` | Flutter and Dart tests. Start with game rules and the data queries they rely on. |
| `docs/` | Requirements, class diagrams, and catalog setup. |

Keep the domain layer in plain Dart. The life tracker UI calls domain operations such as adjusting life or recording a winner. The data layer implements persistence through repository interfaces as the domain needs them. When the Flutter app is scaffolded, its entry point can wire those implementations together. This structure supports offline use on a shared device with a local data layer.

This is the folder layout for the app. The Flutter scaffold, including `pubspec.yaml`, the entry point, and platform build folders, is pending.
