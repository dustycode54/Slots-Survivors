# Interfaces

> The data shapes and function names each module shares with the others (ticket T0.2).

Most of this is taken from code that already exists. Items marked **Proposed** are not built yet and need the owner's sign-off. If you change a shape or a function name, update this file in the same commit.

---

## Shared Data Shapes

### Symbol name
A lowercase string. These are all the symbols:

```python
"cherry", "lemon", "bell", "diamond", "seven"
```

Plus `"wild"` (`WILD` in `src/slot_machine.py`), which only appears on the reels once the player owns the Wild Card upgrade. It is not in `symbol_stats`: `stats_for_run` adds it. A Wild matches anything: `score_spin` scores it as whichever symbol earns the most points.

### Spin result
A list with **exactly 3** symbol names, one per reel, left to right. `score_spin` raises `ValueError` for any other length.

```python
["cherry", "seven", "seven"]
```

### Symbol stats
`symbol_stats` in `src/slot_machine.py`. Maps each symbol to its base score and how often it appears (higher weight shows up more often).

```python
symbol_stats = {
    "cherry":  {"score": 5,  "weight": 10},
    "lemon":   {"score": 10, "weight": 8},
    "bell":    {"score": 20, "weight": 5},
    "diamond": {"score": 35, "weight": 3},
    "seven":   {"score": 50, "weight": 2},
}
```

Never change `symbol_stats` directly. `stats_for_run(owned)` returns a modified copy for the current upgrades.

### Multipliers
A dictionary that maps a symbol to a number its points are multiplied by. Symbols that aren't listed are multiplied by 1.

```python
{"seven": 2}   # Lucky Sevens
```

### Player stats
`SlotGame.PlayerStats` in `src/game_state.py`:

```python
{
    "Round": 1,             # current round, starting at 1
    "Pulls Allowed": 3,     # pulls at the start of each round (Extra Pull raises this)
    "Pulls Left": 3,        # pulls remaining this round
    "Round Points": 0,      # points scored this round
    "Total Points": 0,      # points scored across the whole run
    "Target Score": 100,    # this round's quota
}
```

### Owned upgrades
`SlotGame.OwnedUpgrades` is a **set** of upgrade ids, such as `{"extra_pull", "lucky_sevens"}`. It is emptied by `SlotGame.Reset()`.

When Insurance saves the player it is removed from `OwnedUpgrades`, so a later chest can give them another. `SlotGame.HasInsurance()` says whether they have it now.

### Game state
`SlotGame.State` holds one of four strings. The UI shows a matching screen for each:

| `SlotGame.State` | UI screen (`src/ui.py`) | Meaning |
| ---------------- | ----------------------- | ------- |
| `"Main Menu"`    | `"title"`               | Before a run starts |
| `"In Round"`     | `"playing"`             | Player is pulling the lever |
| `"Pick Upgrade"` | `"upgrade"`             | Round passed (or saved by insurance), opening the upgrade chest |
| `"Run Ended"`    | `"game_over"`           | Round failed, Restart / Quit |

### Upgrade
One dictionary per upgrade (all of them are in `UPGRADES` in `src/upgrades.py`):

```python
{
    "id": "fruit_salad",
    "name": "Fruit Salad",
    "description": "Cherries and lemons pay ×2",
    "rarity": "rare",               # "common", "uncommon", "rare" or "legendary": how often chests give it
    "requires": ["cherry_picker", "lemonade_stand"],   # ids that must be owned first ([] for none)
}
```

These ids are used by the code that applies them, so they must not be renamed:

| id | Effect | Rarity (each card, first chest) | Requires | Applied by |
| -- | ------ | -------------------- | -------- | ---------- |
| `cherry_picker`  | Cherries worth +5 points           | common (19%)    | none | `stats_for_run` (score +5) |
| `lemonade_stand` | Lemons score 15 (was 10)           | common (19%)    | none | `stats_for_run` (score 15) |
| `diamond_mine`   | Diamonds appear more often         | common (19%)    | none | `stats_for_run` (weight +2) |
| `seventh_heaven` | Sevens appear twice as often       | common (locked) | `lucky_sevens` | `stats_for_run` (weight ×2) |
| `lucky_sevens`   | 7s score double                    | uncommon (11%)  | none | `stats_for_run` (multiplier ×2) |
| `bell_ringer`    | Bells pay ×2                       | uncommon (11%)  | none | `stats_for_run` (multiplier ×2) |
| `wild_card`      | Adds the Wild symbol, which matches anything | uncommon (11%) | none | `stats_for_run` (adds `"wild"`, weight 2) and `score_spin` |
| `extra_pull`     | +1 pull per round                  | rare (7%)       | none | **main loop**: add 1 to `"Pulls Allowed"` |
| `fruit_salad`    | Cherries and lemons pay ×2         | rare (locked)   | `cherry_picker`, `lemonade_stand` | `stats_for_run` (multipliers ×2) |
| `insurance`      | Survive one missed quota, then it's used up | legendary (always 3%) | none | `SlotGame.CheckSurvival` (removes it from `OwnedUpgrades`, so it can be won again) |

Multipliers on the same symbol stack: Lucky Sevens on a Wild standing in for a seven doubles it too.

---

## Module Functions

### `src/slot_machine.py` (Member 1)

| Function | Takes | Returns |
| -------- | ----- | ------- |
| `spin_reels(num_reels=3, stats=None, rng=None)` | symbol stats to use (default `symbol_stats`) | spin result (list of symbol names) |
| `score_spin(results, multipliers=None, stats=None)` | spin result, multipliers, symbol stats | points (int) |
| `stats_for_run(owned)` | set of owned upgrade ids | `(stats, multipliers)` with upgrades applied |
| `play_spin(owned_upgrades=(), rng=None)` | set of owned upgrade ids | `(results, points)`: **the main loop should call this** |
| `explain_spin(results, owned_upgrades=())` | spin result, set of owned upgrade ids | `{"total": points, "groups": [...]}`: one group per symbol (Wilds join the symbol they stand in for) with its reels, points per symbol, pair/triple bonus and the upgrades that changed it. `total` always equals the spin's real score. The UI shows it under the machine |

### `src/game_state.py` (Member 4)

| Method on `SlotGame` | What it does |
| -------------------- | ------------ |
| `SlotGame()` | New game, `State` is `"Main Menu"` |
| `Reset()` | Start a fresh run: default stats, no upgrades, `State` becomes `"In Round"` |
| `PullLever(points)` | Add points and use one pull. After the last pull, `State` becomes `"Pick Upgrade"` (quota met, or missed with insurance, which is then used up) or `"Run Ended"` |
| `HasInsurance()` | `True` while the player has insurance to save them (the UI shows a badge for it) |
| `NextRound()` | From `"Pick Upgrade"`: next round, higher quota, pulls refilled, back to `"In Round"` |

### `src/upgrades.py` (Member 2)

After each round they survive, the player opens a chest holding up to `CHEST_SIZE` (3) different random upgrades they don't own yet and whose `requires` they all own, and takes one of them. Each card is drawn with the `chest_odds` of the upgrades not already in the chest. The more an upgrade helps clear a round, the rarer it is. Insurance is always a 3% chance per card and never gets likelier, so once it's the only upgrade left, most chests are empty.

| Name | Takes | Returns |
| ---- | ----- | ------- |
| `UPGRADES` | none | dictionary mapping each id to its upgrade dictionary |
| `CHEST_SIZE` | none | how many different upgrades a chest offers (3) |
| `RARITY_WEIGHTS`, `LEGENDARY_CHANCE` | none | how often each rarity comes out of a chest |
| `is_available(upgrade_id, owned)` | id, set of owned ids | `True` if not owned and all its `requires` are owned |
| `available_upgrades(owned)` | set of owned ids | list of every upgrade dictionary the player could still get |
| `chest_odds(owned)` | set of owned ids | `{id: chance}` for a card in this round's chest (adds up to less than 1 when the chest might be empty) |
| `odds_among(upgrades)` | list of upgrade dictionaries | the same odds for any list of upgrades |
| `roll_chest(owned, rng=None)` | set of owned ids | list of up to `CHEST_SIZE` different upgrade dictionaries for the player to pick from: fewer near the end of a run, `[]` for an empty chest |

### `src/ui.py` (Member 3)

| Name | What it does |
| ---- | ------------ |
| `create_window()` | Starts pygame and opens the 800×600 window, returns the screen Surface |
| `UI(surface)` | Holds the current screen and draws it |
| `UI.sync_with_game_state(state)` | Shows the screen that matches a `SlotGame.State` value |
| `UI.set_screen(name)` | Shows a screen by name (`"title"`, `"playing"`, `"upgrade"`, `"game_over"`) |
| `UI.set_spin_result(results)` | Shows a spin result (list of 3 symbol names) on the reels right away |
| `UI.start_spin(results, breakdown=None)` | Animates the lever being pulled, then spins the reels (with a payout jingle that starts as they do) and lands them on a spin result. **Call this when the lever is pulled.** Until the reels stop, pulls are ignored and `set_player_stats` / `sync_with_game_state` are held back so the result isn't given away; on a round's last pull the screen changes a moment after the reels stop. With a `breakdown` from `explain_spin`, the score is explained line by line under the machine once the reels stop (the reels flash as their line appears, and the total pops up over the quota bar), and the last pull of a round waits until it's been read |
| `UI.is_spinning()` | `True` from `start_spin` until the reels stop (and the result has been shown) |
| `UI.set_player_stats(stats)` | Shows a `SlotGame.PlayerStats` dictionary in the HUD. Raises `ValueError` if a key is missing |
| `LEVER_RECT` | The lever's clickable area (a module constant, not on `UI`) |
| `UI.set_chest(offers, contents)` | Puts a chest on the upgrade screen holding `offers` (a list of up to 3 different upgrade dictionaries; each needs `id`, `name`, `description`, and `rarity` for its color). `contents` are all the upgrades it could have held, offers included: they fill the spinning strip, rare ones as rarely as the chest gives them. The player opens it, a strip of cards spins under one yellow marker per offer in time with the chest sound and stops with an offer under each marker, and the player picks one. An empty list shows an empty chest (or "no upgrades left" if `contents` is empty too) and a Continue button |
| `UI.set_insurance(has_insurance)` | Shows an "Insured" badge beside the machine while `True`. Like the HUD, a change waits until the reels stop |
| `UI.handle_event(event)` | Turns a pygame event into an action (below), or `None` |
| `UI.draw()` | Draws the current screen (call `pygame.display.flip()` afterwards) |

### UI actions
The UI only **reports** what the player did. The main loop decides what happens, and the UI never changes game state itself.

| Action | Screen | Mouse | Keys |
| ------ | ------ | ----- | ---- |
| `"start"` | title | Start button | Enter, Space |
| `"pull"` | playing | the lever | Space |
| `("claim_upgrade", id)` | upgrade, once the chest's upgrades are revealed | that upgrade's card | 1, 2, 3 (left to right); Enter or Space if there's only one |
| `"continue"` | upgrade, only when the chest is empty | Continue button | Enter, Space |
| `"restart"` | game over | Restart button | Enter, R |
| `"quit"` | any | Quit button, closing the window | Esc |

Opening the chest (clicking it, or Enter / Space) is handled inside the UI and not reported: the main loop only hears about the upgrade the player picks.

The names are also constants in `src/ui.py` (`START_ACTION`, `PULL_ACTION`, `CLAIM_UPGRADE_ACTION`, …).

`main.py` wires these actions to the real `SlotGame`, `play_spin` and upgrades (T5.1). Start the game with `python main.py`.

---

## How It Fits Together (T5.1, see `main.py`)

```python
game = SlotGame()

# player pulls the lever while State == "In Round"
results, points = play_spin(game.OwnedUpgrades)
breakdown = explain_spin(results, game.OwnedUpgrades)
game.PullLever(points)
ui.start_spin(results, breakdown)   # HUD and screen catch up when the reels stop, then the score is explained

# State became "Pick Upgrade": fill the chest
ui.set_chest(roll_chest(game.OwnedUpgrades), available_upgrades(game.OwnedUpgrades))
# ...the player opens it and, once they pick one of the upgrades,
# ui.handle_event() returns ("claim_upgrade", upgrade_id)...
game.OwnedUpgrades.add(upgrade_id)
if upgrade_id == "extra_pull":
    game.PlayerStats["Pulls Allowed"] += 1
game.NextRound()

# every frame
ui.set_player_stats(game.PlayerStats)
ui.set_insurance(game.HasInsurance())
ui.sync_with_game_state(game.State)
ui.draw()
```

---

## Needs Team Sign-Off

- [ ] **Member 2:** upgrade dictionary shape and the `upgrades.py` function names above
- [ ] **Members 2 & 4:** who applies `extra_pull` (suggested: a small `SlotGame` method, e.g. `AddUpgrade(upgrade_id)`)
- [x] **Member 3:** the names the UI reports for clicks (see [UI actions](#ui-actions))
- [ ] **Everyone:** OK with the existing naming styles (`SlotGame.PullLever` vs `play_spin`) staying as they are
