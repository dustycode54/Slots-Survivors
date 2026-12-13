# Slots Survivors: Rogue-Like Survival Game

> A run-based slot machine game where the player tries to hit a rising score quota each round and builds up their machine with upgrades along the way.

---

## Overview

**Slots Survivors** is a single-player rogue-like built around a slot machine. There is no betting and no currency to lose. Each pull of the lever adds points based on the symbols rolled. Each round has a **quota**. If the player meets it, they survive to the next round and open a chest holding a random upgrade. If they miss it, the run ends.

The game runs locally on the player's machine. No hosting, networking, or accounts are needed.

The project also **shows off core data structures** (sets, lists, dictionaries, and more), and each one is used where it fits a real gameplay system.

---

## Tech Stack

| Layer          | Technology | Purpose                                                    |
| -------------- | ---------- | ---------------------------------------------------------- |
| Language       | Python 3   | All game logic, state, and scoring                         |
| Rendering / UI | pygame     | Window, drawing shapes and text, input handling, game loop |
| Randomness     | `random` (stdlib) | Reel spins, weighted symbol selection, the chest's upgrade |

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
 Open the     Game Over
 chest        (Restart / Quit)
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
- **Decided (balanced in T6.1):** the quota jumps by 40 after round 1, and every jump after that is 14% bigger than the one before, rounded to 5s: 100, 140, 185, 240, 295, 365, … (see `SlotGame.SetTarget`).
- This makes every round harder to clear than the one before. Counting every possible spin and chest (with the chest odds below), the chance of clearing a round you've reached is about:

  | Round | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 |
  | ----- | - | - | - | - | - | - | - | - | - | -- | -- | -- | -- | -- | -- |
  | Quota | 100 | 140 | 185 | 240 | 295 | 365 | 440 | 530 | 630 | 745 | 875 | 1020 | 1190 | 1385 | 1605 |
  | Clear chance | 99% | 92% | 82% | 69% | 64% | 57% | 52% | 47% | 41% | 36% | 24% | 15% | 10% | 6% | 4% |

  A run clears about 4 rounds on average. About 19% of runs get past round 6, 5% past round 8 and 0.7% past round 10. From round 14 on, nearly everyone who survives does it with Insurance.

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

After each round the player passes, they **open a chest**. There is no choosing: a strip of upgrade cards spins past a marker and stops on one random upgrade they don't own yet, timed to a case-opening sound.

The more an upgrade helps the player clear a round, the **rarer** it is. Each card's bottom edge shows its rarity: blue common, purple uncommon, pink rare, gold legendary.

### Upgrades
| Upgrade              | Effect                                       | Rarity    | Chance in the first chest |
| -------------------- | -------------------------------------------- | --------- | ------------------------- |
| Cherry Picker        | Cherries are worth +5 points                 | Common    | 15% |
| Lemonade Stand       | Lemons score 15 (was 10)                     | Common    | 15% |
| Diamond Mine         | Diamonds appear more frequently              | Common    | 15% |
| Seventh Heaven       | Sevens appear twice as often                 | Common    | 15% |
| Lucky Sevens         | 7s score double                              | Uncommon  | 9% |
| Bell Ringer          | Bells pay ×2                                 | Uncommon  | 9% |
| Wild Card            | Adds a Wild symbol that matches anything     | Uncommon  | 9% |
| Extra Pull           | +1 roll per round                            | Rare      | 5% |
| Fruit Salad          | Cherries and lemons pay ×2                   | Rare      | 5% |
| Insurance            | Survive one missed quota, then it's used up  | Legendary | 3% |

- As the player collects upgrades, the ones left get likelier, except **Insurance**, which is always 3%. Once it's the only upgrade left, most chests are empty.
- While the player has Insurance, an **Insured** badge shows beside the machine. Once it saves them it's gone, and a later chest can give them another.

### Skill Tree Structure
- Some upgrades only unlock after the player owns earlier ones (e.g. *Lucky Sevens II* needs *Lucky Sevens*).
- Upgrades the player already owns (or that are maxed out) are left out of future chests.
- **Proposed (Member 2 to confirm):** a pool of upgrades with prerequisites, stored as a directed graph. An upgrade can need more than one earlier upgrade, so it isn't strictly a tree.

---

## Data Structures Showcase

A main goal of the project is to use a range of data structures, each in a place where it makes sense:

| Data Structure | Where It's Used | Why It Fits |
| -------------- | --------------- | ----------- |
| **Set**        | Player's unlocked upgrades | Fast membership checks ("does the player own X?"), no duplicates |
| **List**       | Reel strips, chest contents, random selection pools | Ordered, indexable, works well with `random.choice` / `random.choices` |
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
| How should the quota scale from round to round? | Faster each round: each jump is 14% bigger than the last (100, 140, 185, 240, …), so round 15 is nearly impossible |
| Exact scoring and payout rules | Every symbol scores; pair × 2, three of a kind × 3, then upgrade multipliers |
| Number of reels and paylines | 3 reels, 1 payline |
| Endless mode or a fixed number of rounds? | Endless, played for a high score |
| How many upgrade choices are offered per round? | None: each survived round gives a chest with one random upgrade |
| Branching tree or pool with prerequisites? | **Proposed:** pool with prerequisites (directed graph). Member 2 to confirm |
