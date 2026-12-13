# MTG Stat Tracker

A downloadable Commander life tracker that saves game history and shows how players, decks, and matchups perform over time. LifeTap is the reference for quick tabletop life entry. The tracker will have its own interface.

## First release

- **Profiles and decks.** Create local player profiles with display names. Each player can own multiple decks. A deck has a label and one commander selected from the card catalog. A player can pilot another player's deck by selecting it during game setup.
- **Game setup.** Select at least two distinct player profiles and one deck per seat. Each seat starts at 40 life. Record the starting player and start the turn count at 1.
- **Live play.** Show each seat's life and life controls, the active player, the turn count, and elapsed time. Advance one turn at a time in seat order, skipping eliminated players. Save changes locally so an interrupted session can resume.
- **Eliminations.** When life crosses from above zero to zero or below, mark the seat eliminated and open a card picker. The user can select a card, or skip or dismiss the picker to leave card attribution blank. The picker can also record the responsible seat when known. Support manual elimination for cases such as concession or alternate loss conditions. Allow a mistaken elimination to be undone, restoring the prior seat state. Provide a manual finish control for outcomes that leave multiple seats active.
- **Game history.** Save participants, piloted decks, the final turn count and elapsed time, each elimination's turn and elapsed time, any selected attribution, and the outcome. Suggest the last active player as the winner and let the user confirm the result. A game can end with a winner, a draw, or as abandoned.
- **Statistics.** Show player and deck win rates with games played, and show each player's most frequent eliminating opponent and card once each has enough recorded evidence.

## Statistics rules

| Stat | Proposed rule |
| --- | --- |
| Player win rate | Wins divided by completed games in which the player participated. Count draws in games played and exclude abandoned and in-progress games. Show an empty state before the first completed game. |
| Deck win rate | Winning appearances divided by completed appearances of that deck, regardless of pilot. If multiple seats use the same deck, each seat counts as one appearance. A borrowed-deck win counts for the pilot and the deck. |
| Player nemesis | Among completed games, count eliminations explicitly attributed to each opposing player. Show the leader after the tracked player has at least five completed games and the leading opponent has at least three attributed eliminations. |
| Card nemesis | Apply the same thresholds to eliminations attributed to each distinct card. Different printings of the same card count together. |

Calculate the two nemeses independently. Missing attribution contributes to neither count for the missing field. Show all tied leaders with their elimination counts. The thresholds are proposed defaults.

## Release boundaries

The first release assumes a shared device and local profiles. Full decklists, online accounts, cross-device synchronization, and automated enforcement of Commander rules are outside the first release scope. Flutter is the chosen framework for native mobile and desktop builds. The first platform and installer format remain open.

[Class diagrams and storage design](docs/class-design.md)

[Build and bundle the card database](docs/card-catalog.md)

[Flutter project structure](docs/project-structure.md)
