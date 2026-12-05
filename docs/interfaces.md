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

### Game state
`SlotGame.State` holds one of four strings. The UI shows a matching screen for each:

| `SlotGame.State` | UI screen (`src/ui.py`) | Meaning |
| ---------------- | ----------------------- | ------- |
| `"Main Menu"`    | `"title"`               | Before a run starts |
| `"In Round"`     | `"playing"`             | Player is pulling the lever |
| `"Pick Upgrade"` | `"upgrade"`             | Round passed, choosing an upgrade |
| `"Run Ended"`    | `"game_over"`           | Round failed, Restart / Quit |

### Upgrade (Proposed, Member 2)
One dictionary per upgrade:

```python
{
    "id": "lucky_sevens_2",
    "name": "Lucky Sevens II",
    "description": "7s score triple",
    "requires": ["lucky_sevens"],   # ids that must be owned first
}
```

These ids are already used by `stats_for_run` in `src/slot_machine.py`, so they must not be renamed:

| id | Effect | Applied by |
| -- | ------ | ---------- |
| `extra_pull`    | +1 pull per round           | **game state**: add 1 to `"Pulls Allowed"` |
| `lucky_sevens`  | 7s score double             | `stats_for_run` (multiplier) |
| `diamond_mine`  | Diamonds appear more often  | `stats_for_run` (weight +2) |
| `cherry_picker` | Cherries worth +5 points    | `stats_for_run` (score +5) |

---

## Module Functions

### `src/slot_machine.py` (Member 1)

| Function | Takes | Returns |
| -------- | ----- | ------- |
| `spin_reels(num_reels=3, stats=None, rng=None)` | symbol stats to use (default `symbol_stats`) | spin result (list of symbol names) |
| `score_spin(results, multipliers=None, stats=None)` | spin result, multipliers, symbol stats | points (int) |
| `stats_for_run(owned)` | set of owned upgrade ids | `(stats, multipliers)` with upgrades applied |
| `play_spin(owned_upgrades=(), rng=None)` | set of owned upgrade ids | `(results, points)`: **the main loop should call this** |

### `src/game_state.py` (Member 4)

| Method on `SlotGame` | What it does |
| -------------------- | ------------ |
| `SlotGame()` | New game, `State` is `"Main Menu"` |
| `Reset()` | Start a fresh run: default stats, no upgrades, `State` becomes `"In Round"` |
| `PullLever(points)` | Add points and use one pull. After the last pull, `State` becomes `"Pick Upgrade"` or `"Run Ended"` |
| `NextRound()` | From `"Pick Upgrade"`: next round, higher quota, pulls refilled, back to `"In Round"` |

### `src/upgrades.py` (Proposed, Member 2)

| Name | Takes | Returns |
| ---- | ----- | ------- |
| `UPGRADES` | none | dictionary mapping each id to its upgrade dictionary |
| `is_available(upgrade_id, owned)` | id, set of owned ids | `True` if not owned and all its `requires` are owned |
| `get_upgrade_offers(owned, count=3, rng=None)` | set of owned ids | list of up to `count` available upgrade dictionaries (fewer if not enough are left) |

### `src/ui.py` (Member 3)

| Name | What it does |
| ---- | ------------ |
| `create_window()` | Starts pygame and opens the 800×600 window, returns the screen Surface |
| `UI(surface)` | Holds the current screen and draws it |
| `UI.sync_with_game_state(state)` | Shows the screen that matches a `SlotGame.State` value |
| `UI.set_screen(name)` | Shows a screen by name (`"title"`, `"playing"`, `"upgrade"`, `"game_over"`) |
| `UI.set_spin_result(results)` | Shows a spin result (list of 3 symbol names) on the reels |
| `UI.set_player_stats(stats)` | Shows a `SlotGame.PlayerStats` dictionary in the HUD. Raises `ValueError` if a key is missing |
| `LEVER_RECT` | The lever's clickable area (a module constant, not on `UI`) |
| `UI.set_upgrade_offers(offers)` | Shows up to 3 upgrade dictionaries as cards (needs `id`, `name`, `description`). An empty list shows a Continue button |
| `UI.handle_event(event)` | Turns a pygame event into an action (below), or `None` |
| `UI.draw()` | Draws the current screen (call `pygame.display.flip()` afterwards) |

### UI actions
The UI only **reports** what the player did. The main loop decides what happens, and the UI never changes game state itself.

| Action | Screen | Mouse | Keys |
| ------ | ------ | ----- | ---- |
| `"start"` | title | Start button | Enter, Space |
| `"pull"` | playing | the lever | Space |
| `("pick_upgrade", id)` | upgrade | an upgrade card | 1, 2, 3 |
| `"continue"` | upgrade, only when no offers are left | Continue button | Enter |
| `"restart"` | game over | Restart button | Enter, R |
| `"quit"` | any | Quit button, closing the window | Esc |

The names are also constants in `src/ui.py` (`START_ACTION`, `PULL_ACTION`, `PICK_UPGRADE_ACTION`, …).

`python -m src.ui` runs a playable demo that wires these actions to the real `SlotGame` and `play_spin` with fake upgrade offers. It can be used as a starting point for the T5.1 main loop.

---

## How It Fits Together (T5.1 sketch)

```python
game = SlotGame()
offers = []

# player pulls the lever while State == "In Round"
results, points = play_spin(game.OwnedUpgrades)
game.PullLever(points)
ui.set_spin_result(results)

# State became "Pick Upgrade"
offers = get_upgrade_offers(game.OwnedUpgrades)
ui.set_upgrade_offers(offers)
# ...player picks one: ui.handle_event() returns ("pick_upgrade", upgrade_id)...
game.OwnedUpgrades.add(upgrade_id)
if upgrade_id == "extra_pull":
    game.PlayerStats["Pulls Allowed"] += 1
game.NextRound()

# every frame
ui.set_player_stats(game.PlayerStats)
ui.sync_with_game_state(game.State)
ui.draw()
```

---

## Needs Team Sign-Off

- [ ] **Member 2:** upgrade dictionary shape and the `upgrades.py` function names above
- [ ] **Members 2 & 4:** who applies `extra_pull` (suggested: a small `SlotGame` method, e.g. `AddUpgrade(upgrade_id)`)
- [x] **Member 3:** the names the UI reports for clicks (see [UI actions](#ui-actions))
- [ ] **Everyone:** OK with the existing naming styles (`SlotGame.PullLever` vs `play_spin`) staying as they are
