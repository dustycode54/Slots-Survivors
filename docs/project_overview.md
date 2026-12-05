# Slots Survivors: Rogue-Like Survival Game

> A run-based slot machine game where the player tries to hit a rising score quota each round and builds up their machine with upgrades along the way.

---

## Overview

**Slots Survivors** is a single-player rogue-like built around a slot machine. There is no betting and no currency to lose. Each pull of the lever adds points based on the symbols rolled. Each round has a **quota**. If the player meets it, they survive to the next round and pick an upgrade. If they miss it, the run ends.

The game runs locally on the player's machine. No hosting, networking, or accounts are needed.

The project also **shows off core data structures** (sets, lists, dictionaries, and more), and each one is used where it fits a real gameplay system.

---

## Tech Stack

| Layer          | Technology | Purpose                                                    |
| -------------- | ---------- | ---------------------------------------------------------- |
| Language       | Python 3   | All game logic, state, and scoring                         |
| Rendering / UI | pygame     | Window, drawing shapes and text, input handling, game loop |
| Randomness     | `random` (stdlib) | Reel spins, weighted symbol selection, upgrade offers |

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
 Choose an    Game Over
 upgrade      (Restart / Quit)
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
- **Decided:** the quota grows linearly, `100 + 50 × (round − 1)`: 100, 150, 200, … (see `SlotGame.SetTarget`). May be retuned in balancing (T6.1).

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

After each round the player passes, they **choose one upgrade** from a small set of randomly offered options taken from a skill tree.

### Example Upgrades
| Upgrade              | Effect                                       |
| -------------------- | -------------------------------------------- |
| Extra Pull           | +1 roll per round                            |
| Lucky Sevens         | 7s score double                              |
| Diamond Mine         | Diamonds appear more frequently              |
| Cherry Picker        | Cherries are worth +X points                 |
| *(more to come)*     |                                              |

### Skill Tree Structure
- Some upgrades only unlock after the player owns earlier ones (e.g. *Lucky Sevens II* needs *Lucky Sevens*).
- Upgrades the player already owns (or that are maxed out) are left out of future offers.
- **Proposed (Member 2 to confirm):** a pool of upgrades with prerequisites, stored as a directed graph. An upgrade can need more than one earlier upgrade, so it isn't strictly a tree.

---

## Data Structures Showcase

A main goal of the project is to use a range of data structures, each in a place where it makes sense:

| Data Structure | Where It's Used | Why It Fits |
| -------------- | --------------- | ----------- |
| **Set**        | Player's unlocked upgrades | Fast membership checks ("does the player own X?"), no duplicates |
| **List**       | Reel strips, upgrade offers, random selection pools | Ordered, indexable, works well with `random.choice` / `random.choices` |
| **Dictionary** | Player stats (`"Round"`, `"Pulls Left"`, `"Round Points"`), symbol stats (`{"7": {"score": 50, "weight": 2}}`) | Named lookups for values that change during a run |
| **Tree / Graph** *(possible)* | Upgrade skill tree and its prerequisites | Models the parent and child links between upgrades |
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
| How should the quota scale from round to round? | Linear: `100 + 50 × (round − 1)` |
| Exact scoring and payout rules | Every symbol scores; pair × 2, three of a kind × 3, then upgrade multipliers |
| Number of reels and paylines | 3 reels, 1 payline |
| Endless mode or a fixed number of rounds? | Endless, played for a high score |
| How many upgrade choices are offered per round? | **Proposed: 3** (fewer if not enough upgrades are left). Member 2 to confirm |
| Branching tree or pool with prerequisites? | **Proposed:** pool with prerequisites (directed graph). Member 2 to confirm |
