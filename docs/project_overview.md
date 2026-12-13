# Slots Survivors: Rogue-Like Survival Game

> A run-based slot machine game where the player tries to hit a rising score quota each round and builds up their machine with upgrades along the way.

---

## Overview

**Slots Survivors** is a single-player rogue-like built around a slot machine. There is no betting and no currency to lose. Each pull of the lever adds points based on the symbols rolled. Each round has a **quota**. If the player meets it, they survive to the next round and open a chest holding three random upgrades, and keep one. If they miss it, the run ends.

The game runs locally on the player's machine. No hosting, networking, or accounts are needed.

The project also **shows off core data structures** (sets, lists, dictionaries, and more), and each one is used where it fits a real gameplay system.

---

## Tech Stack

| Layer          | Technology | Purpose                                                    |
| -------------- | ---------- | ---------------------------------------------------------- |
| Language       | Python 3   | All game logic, state, and scoring                         |
| Rendering / UI | pygame     | Window, drawing shapes and text, input handling, game loop |
| Randomness     | `random` (stdlib) | Reel spins, weighted symbol selection, the chest's upgrades |

- **Platform:** Local desktop (macOS / Windows / Linux, wherever Python and pygame run)
- **Dependencies:** `pygame` only. Everything else comes from the Python standard library.
- **Assets:** None at first. All visuals are drawn with pygame primitives (rects, circles, polygons, text).

---

## Core Gameplay Loop

```
Start Run
   │
   ▼
┌───────────────────────────┐
│  Round N begins           │
│  Quota is shown           │
└───────────┬───────────────┘
            ▼
┌───────────────────────────┐
│  Pull lever (3 rolls)     │◄──┐
│  Reels spin and stop      │   │ rolls remaining
│  Score added              │───┘
└───────────┬───────────────┘
            ▼
     Score ≥ Quota?
      │          │
     Yes         No
      │          │
      ▼          ▼
 Open chest,  Game Over
 pick 1 of 3  (Restart / Quit)
      │
      ▼
 Round N+1 (higher quota)
```

### Rounds & Rolls
- The player gets **3 rolls per round** by default. Upgrades can raise this.
- Each roll spins the reels and scores the result right away.
- The round score is the total of all rolls in that round.

### Quota
- Each round has a target score that the player must reach.
- The quota **goes up each round** so that upgrades become necessary to survive.
- **Decided (balanced in T6.1):** the quota jumps by 55 after round 1, and every jump after that is 10% bigger than the one before, rounded to 5s: 100, 155, 215, 280, 355, 435, … (see `SlotGame.SetTarget`).
- This makes every round harder to clear than the one before. Counting every possible spin and chest (with the chest odds below), for a player who picks well (Insurance whenever it's offered, otherwise the upgrade that helps most with the next quota), the chance of clearing a round they've reached is about:

  | Round | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 |
  | ----- | - | - | - | - | - | - | - | - | - | -- | -- | -- | -- | -- | -- |
  | Quota | 100 | 155 | 215 | 280 | 355 | 435 | 525 | 620 | 730 | 845 | 975 | 1120 | 1275 | 1450 | 1640 |
  | Clear chance | 99% | 93% | 80% | 71% | 62% | 58% | 54% | 48% | 43% | 35% | 22% | 14% | 9% | 6% | 5% |

  A run clears about 4 rounds on average. About 19% of runs get past round 6, 5% past round 8 and 0.75% past round 10. Picking matters: a player who picks at random gets past round 6 in only about 4% of runs. From round 14 on, nearly everyone who survives does it with Insurance.

### Win / Lose Conditions
- **Pass:** round score ≥ quota, so the player moves to the upgrade screen and then the next round.
- **Fail:** round score < quota, so the run ends and the player can **Restart** or **Quit**.
- **Decided:** the run is **endless** and played for the highest round / total points. There is no victory state.

---

## The Slot Machine

### Reels & Symbols
- A row of **3 reels** with a single payline. Each reel lands on one symbol.
- Example symbols: 🍒 Cherry, 🍋 Lemon, 🔔 Bell, 💎 Diamond, 7️⃣ Seven
- Each symbol has its own **base score** and **appearance weight** (how often it shows up).

### Scoring
- Rarer symbols (like 7s and Diamonds) are worth more.
- **Decided:** **every symbol scores** its base value. Matches multiply that symbol's points:
  - no match: each symbol scores its base value
  - pair: the pair's points × 2
  - three of a kind: the three symbols' points × 3
  - upgrade multipliers (e.g. Lucky Sevens) apply on top
- Example: `["seven", "seven", "cherry"]` = (50 + 50) × 2 + 5 = **205**. See `score_spin` in `src/slot_machine.py`.

---

## Upgrades & Skill Tree

After each round the player passes, they **open a chest**. A strip of upgrade cards spins under three yellow markers, timed to a case-opening sound, and stops with **three different random upgrades** they can still get, one under each marker. The player picks one (click it, or press 1, 2 or 3).

The more an upgrade helps the player clear a round, the **rarer** it is. Each card's bottom edge shows its rarity: blue common, purple uncommon, pink rare, gold legendary.

### Upgrades
| Upgrade              | Effect                                       | Rarity    | Needs first | Chance per card in the first chest |
| -------------------- | -------------------------------------------- | --------- | ----------- | ------------------------- |
| Cherry Picker        | Cherries are worth +5 points                 | Common    | none | 19% |
| Lemonade Stand       | Lemons score 15 (was 10)                     | Common    | none | 19% |
| Diamond Mine         | Diamonds appear more frequently              | Common    | none | 19% |
| Seventh Heaven       | Sevens appear twice as often                 | Common    | Lucky Sevens | locked |
| Lucky Sevens         | 7s score double                              | Uncommon  | none | 11% |
| Bell Ringer          | Bells pay ×2                                 | Uncommon  | none | 11% |
| Wild Card            | Adds a Wild symbol that matches anything     | Uncommon  | none | 11% |
| Extra Pull           | +1 roll per round                            | Rare      | none | 7% |
| Fruit Salad          | Cherries and lemons pay ×2                   | Rare      | Cherry Picker and Lemonade Stand | locked |
| Insurance            | Survive one missed quota, then it's used up  | Legendary | none | 3% |

- Each of the three cards is drawn with these chances from the upgrades not already in the chest, so they're always different. Near the end of a run a chest can hold fewer.
- As the player collects upgrades, the ones left get likelier, except **Insurance**, which is always 3% per card (it's in about 1 chest in 12). Once it's the only upgrade left, most chests are empty.
- While the player has Insurance, an **Insured** badge shows beside the machine. Once it saves them it's gone, and a later chest can give them another.

### Skill Tree Structure
- **Decided:** the upgrades form a **directed graph**. Each upgrade's `requires` list holds the upgrades it needs, so every edge runs from a needed upgrade to the one it unlocks:

  ```
  Lucky Sevens  ──► Seventh Heaven
  Cherry Picker ──┐
                  ├──► Fruit Salad
  Lemonade Stand ─┘
  ```

- Fruit Salad needs two earlier upgrades, so the graph isn't strictly a tree. The edges never go in a circle, so every upgrade can be unlocked.
- A chest only holds an upgrade the player doesn't own yet and whose prerequisites they all own (`is_available` in `src/upgrades.py`).

---

## Data Structures Showcase

A main goal of the project is to use a range of data structures, each in a place where it makes sense:

| Data Structure | Where It's Used | Why It Fits |
| -------------- | --------------- | ----------- |
| **Set**        | Player's unlocked upgrades | Fast membership checks ("does the player own X?"), no duplicates |
| **List**       | Reel strips, chest contents, random selection pools | Ordered, indexable, works well with `random.choice` / `random.choices` |
| **Dictionary** | Player stats (`"Round"`, `"Pulls Left"`, `"Round Points"`), symbol stats (`{"7": {"score": 50, "weight": 2}}`) | Named lookups for values that change during a run |
| **Directed graph** | Upgrade prerequisites (`requires` in `UPGRADES`) | Each upgrade points back to the upgrades it needs; one can need several |
| **Queue / Stack** *(possible)* | Roll history, animation events, or an undo log | Ordered processing of events |

### Example Shapes

The full list of shared shapes and function names is in [interfaces.md](interfaces.md).

```python
player_stats = {   # SlotGame.PlayerStats
    "Round": 1,
    "Pulls Allowed": 3,
    "Pulls Left": 3,
    "Round Points": 0,
    "Total Points": 0,
    "Target Score": 100,
}

symbol_stats = {
    "cherry":  {"score": 5,  "weight": 10},
    "lemon":   {"score": 10, "weight": 8},
    "bell":    {"score": 20, "weight": 5},
    "diamond": {"score": 35, "weight": 3},
    "seven":   {"score": 50, "weight": 2},
}

unlocked_upgrades = {"extra_pull", "lucky_sevens"}
```

---

## Visuals & UI

### Initial Scope
- Simple visuals drawn with **pygame shapes and text**:
  - Slot machine body (rectangles)
  - Reels showing symbols as colored shapes or text labels
  - A lever the player clicks (or presses a key) to roll
  - HUD showing the current round, rolls left, round score, and quota
- Screens:
  1. **Title / Start**
  2. **Gameplay** (slot machine)
  3. **Upgrade Selection**
  4. **Game Over** (Restart / Quit)

### Stretch Goals
- Sprite-based symbols and machine art
- Reel spin animation and lever pull animation
- Sound effects and music
- Persistent high-score tracking (saved to a local file)
- Extra content: more symbols, more upgrades, special reel effects

---

## Open Questions

First-pass answers (T0.3). Any of these can change during balancing.

| Question | Answer |
| -------- | ------ |
| How should the quota scale from round to round? | Faster each round: each jump is 10% bigger than the last (100, 155, 215, 280, …), so round 15 is nearly impossible |
| Exact scoring and payout rules | Every symbol scores; pair × 2, three of a kind × 3, then upgrade multipliers |
| Number of reels and paylines | 3 reels, 1 payline |
| Endless mode or a fixed number of rounds? | Endless, played for a high score |
| How many upgrade choices are offered per round? | Three: each survived round gives a chest with three different random upgrades, and the player keeps one |
| Branching tree or pool with prerequisites? | Pool with prerequisites, stored as a directed graph: Seventh Heaven needs Lucky Sevens; Fruit Salad needs Cherry Picker and Lemonade Stand |
