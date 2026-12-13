# Class and storage design

[Product requirements](../README.md)

## Domain classes

```mermaid
classDiagram
    direction LR
    class Player {
        +id
        +displayName
    }
    class Deck {
        +id
        +ownerPlayerId
        +name
        +commanderCardId
    }
    class Card {
        +id
        +name
        +colorIdentity
        +colors
        +typeLine
        +rulesText
    }
    class Game {
        +id
        +startedAt
        +elapsedSeconds
        +turnCount
        +activeSeatId
        +status
        +outcome
        +winnerSeatId
    }
    class GameSeat {
        +id
        +gameId
        +playerId
        +deckId
        +seatOrder
        +life
    }
    class Elimination {
        +eliminatedSeatId
        +turnNumber
        +elapsedSeconds
        +priorLife
        +sourceSeatId
        +sourceCardId
    }

    Player "1" -- "0..*" Deck : owns
    Deck "0..*" --> "1" Card : commander
    Game "1" *-- "2..*" GameSeat : contains
    Game "0..1" --> "0..1" GameSeat : winner
    Game "0..1" --> "0..1" GameSeat : active seat
    GameSeat "0..*" --> "1" Player : pilot
    GameSeat "0..*" --> "1" Deck : uses
    GameSeat "1" *-- "0..1" Elimination : receives
    Elimination "0..*" --> "0..1" GameSeat : source seat
    Elimination "0..*" --> "0..1" Card : source card
```

`GameSeat` records which player piloted which deck in a specific game. The winner, active seat, and elimination source must reference seats from that same game. Only a game finished with a winner has a winner seat. An elimination may have a card, a source seat, both, or neither. A seat with an elimination record is eliminated. A deck's commander defines its identity for statistics, so changing commanders creates a new deck record.

## Application classes

```mermaid
classDiagram
    direction LR
    class GameService {
        +startGame(selections)
        +adjustLife(seatId, delta)
        +advanceTurn(gameId)
        +eliminate(seatId)
        +attributeElimination(seatId, sourceSeatId, cardId)
        +undoElimination(seatId)
        +finishGame(gameId, outcome, winnerSeatId)
    }
    class StatsService {
        +getPlayerStats(playerId)
        +getDeckStats(deckId)
    }
    class TrackerRepository {
        +loadGame(gameId)
        +saveGame(game)
        +savePlayer(player)
        +saveDeck(deck)
        +readCompletedGames()
    }
    class CardCatalog {
        +searchByName(query)
        +findById(cardId)
    }

    GameService --> TrackerRepository
    GameService --> CardCatalog
    StatsService --> TrackerRepository
```

The game service owns state transitions. A life change that eliminates a seat saves the new life total and the elimination together before the picker opens. Saving attribution updates the existing elimination. Dismissing the picker requires no further write. Persist the prior life total for undo and restore it in the same transaction that removes the elimination. If the active seat is eliminated, the user can still advance from that seat to the next remaining seat. Finishing a game saves its final timing and outcome together.

Use a monotonic clock for live elapsed time and persist elapsed time periodically and on state changes. Resume from the last saved duration so time while the app is closed is excluded. A sudden shutdown can lose time since the most recent checkpoint.

## SQLite storage

Use a writable tracker database for players, decks, games, seats, and eliminations. Use a separate, read-only SQLite catalog for card lookups. Index tracker records by player, deck, game, and elimination source as needed by the statistics queries. Use foreign keys for tracker records and validate catalog IDs at the application boundary. Calculate statistics from completed games so that saved results remain the source of truth.

The workspace has `AllPrintings.sqlite` at about 727 MB and `AllPrintings.json` at about 689 MB. The supplied SQLite file was verified to contain `cards` and `cardIdentifiers`, joined by `uuid`. The fields needed for the initial catalog are present, including `name`, `colorIdentity`, `colors`, `type`, `text`, and `scryfallOracleId`. SQLite is the better starting point for lookup because it supports selecting fields and indexed search without loading and parsing the entire JSON export.

The downloadable build can use the [generated SQLite catalog](card-catalog.md). It groups printings by Oracle ID, preserves card face gameplay data and dated rulings, and indexes names and face names for the picker. The supplied SQLite export produced 35,585 logical cards and 80,884 deduplicated rulings in a 44.5 MiB catalog. All cards have Oracle IDs. When updating the catalog, preserve existing IDs or provide an alias for any changed ID so historical references continue to resolve.
