# Slots Survivors
# Integration tests (T4.4)
#
# These run the real game state, slot machine and upgrades together, the way
# main.py does, without opening a window. Upgrades are claimed through
# main.claim_upgrade, so these also check the main loop's part (extra_pull).

import random

from main import claim_upgrade
from src.game_state import SlotGame
from src.slot_machine import WILD, play_spin
from src.upgrades import UPGRADES, available_upgrades, roll_chest


class FixedReels:
    """Stands in for `random` so a spin lands on exactly these symbols."""

    def __init__(self, symbols):
        self.symbols = list(symbols)

    def choices(self, population, weights=None, k=1):
        assert all(symbol in population for symbol in self.symbols), "symbol can't appear on these reels"
        return list(self.symbols)


def new_game():
    game = SlotGame()
    game.Reset()
    return game


def survive_round(game):
    """Clear the current round's quota so the player gets to pick an upgrade."""
    while game.State == "In Round":
        game.PullLever(game.PlayerStats["Target Score"])
    assert game.State == "Pick Upgrade"


def miss_round(game):
    """Use every pull without scoring."""
    while game.PlayerStats["Pulls Left"] > 0 and game.State == "In Round":
        game.PullLever(0)


def give(game, *upgrade_ids):
    """Claim each upgrade the way the main loop does, surviving a round before each one."""
    for upgrade_id in upgrade_ids:
        survive_round(game)
        claim_upgrade(game, upgrade_id)


def pull(game, symbols):
    """Pull the lever on a spin that lands on these symbols. Returns the points scored."""
    results, points = play_spin(game.OwnedUpgrades, rng=FixedReels(symbols))
    assert results == list(symbols)
    before = game.PlayerStats["Round Points"]
    game.PullLever(points)
    assert game.PlayerStats["Round Points"] == before + points
    return points


# ---------------------------------------------------------------------------
# Scoring upgrades change the points a real pull adds to the round
# ---------------------------------------------------------------------------

def test_no_upgrades_baseline():
    game = new_game()
    assert pull(game, ["seven", "seven", "seven"]) == 450   # 50 x 3 symbols x3 for three of a kind


def test_lucky_sevens_doubles_sevens():
    game = new_game()
    give(game, "lucky_sevens")
    assert pull(game, ["seven", "seven", "seven"]) == 900
    assert pull(game, ["bell", "bell", "bell"]) == 180     # other symbols unchanged


def test_cherry_picker_adds_to_cherries():
    game = new_game()
    give(game, "cherry_picker")
    assert pull(game, ["cherry", "cherry", "lemon"]) == 50  # cherries (5+5) x2 x2 for a pair + lemon 10


def test_lemonade_stand_raises_lemons():
    game = new_game()
    give(game, "lemonade_stand")
    assert pull(game, ["lemon", "lemon", "lemon"]) == 135   # 15 x 3 x3


def test_bell_ringer_doubles_bells():
    game = new_game()
    give(game, "bell_ringer")
    assert pull(game, ["bell", "bell", "bell"]) == 360


def test_fruit_salad_stacks_with_its_prerequisites():
    game = new_game()
    assert "fruit_salad" not in {u["id"] for u in available_upgrades(game.OwnedUpgrades)}
    give(game, "cherry_picker", "lemonade_stand")
    assert "fruit_salad" in {u["id"] for u in available_upgrades(game.OwnedUpgrades)}
    give(game, "fruit_salad")
    assert pull(game, ["cherry", "lemon", "bell"]) == 70    # cherry 10 x2 + lemon 15 x2 + bell 20


def test_wild_card_scores_as_the_best_symbol():
    game = new_game()
    give(game, "wild_card")
    assert pull(game, [WILD, "seven", "seven"]) == 450      # the Wild completes three sevens


def test_upgrades_carry_over_between_rounds():
    game = new_game()
    give(game, "lucky_sevens")
    survive_round(game)
    claim_upgrade(game, "bell_ringer")
    assert game.PlayerStats["Round"] == 3
    assert pull(game, ["seven", "seven", "seven"]) == 900
    assert pull(game, ["bell", "bell", "bell"]) == 360


# ---------------------------------------------------------------------------
# Odds upgrades change which symbols the real reels land on
# ---------------------------------------------------------------------------

def count_symbol(owned, symbol, spins=6000, seed=7):
    rng = random.Random(seed)
    return sum(play_spin(owned, rng=rng)[0].count(symbol) for _ in range(spins))


def test_diamond_mine_shows_more_diamonds():
    assert count_symbol({"diamond_mine"}, "diamond") > count_symbol(set(), "diamond") * 1.3


def test_seventh_heaven_shows_more_sevens():
    assert count_symbol({"lucky_sevens", "seventh_heaven"}, "seven") > count_symbol({"lucky_sevens"}, "seven") * 1.5


def test_wild_only_appears_with_wild_card():
    assert count_symbol(set(), WILD) == 0
    assert count_symbol({"wild_card"}, WILD) > 0


# ---------------------------------------------------------------------------
# Extra Pull and Insurance change the round itself
# ---------------------------------------------------------------------------

def test_extra_pull_gives_another_pull_every_round():
    game = new_game()
    give(game, "extra_pull")
    assert game.PlayerStats["Pulls Allowed"] == 4
    assert game.PlayerStats["Pulls Left"] == 4
    survive_round(game)
    claim_upgrade(game, "bell_ringer")
    assert game.PlayerStats["Pulls Left"] == 4


def test_insurance_saves_one_missed_quota_then_is_used_up():
    game = new_game()
    give(game, "insurance")
    assert game.HasInsurance()

    miss_round(game)
    assert game.State == "Pick Upgrade"     # saved
    assert not game.HasInsurance()
    claim_upgrade(game, "bell_ringer")

    miss_round(game)
    assert game.State == "Run Ended"        # no second save


def test_restart_clears_upgrades_and_extra_pulls():
    game = new_game()
    give(game, "extra_pull", "lucky_sevens")
    miss_round(game)
    assert game.State == "Run Ended"

    game.Reset()
    assert game.State == "In Round"
    assert game.OwnedUpgrades == set()
    assert game.PlayerStats["Pulls Allowed"] == 3
    assert game.PlayerStats["Round"] == 1
    assert pull(game, ["seven", "seven", "seven"]) == 450   # Lucky Sevens is gone


# ---------------------------------------------------------------------------
# Whole runs with real random spins and chests, like main.py plays them
# ---------------------------------------------------------------------------

def play_run(seed, max_rounds=60):
    """Play one run the way main.py does: always take the first upgrade offered."""
    rng = random.Random(seed)
    game = new_game()
    total = 0
    while game.State != "Run Ended":
        assert game.PlayerStats["Round"] <= max_rounds, "run never ended"
        _, points = play_spin(game.OwnedUpgrades, rng=rng)
        game.PullLever(points)
        total += points
        if game.State == "Pick Upgrade":
            target = game.PlayerStats["Target Score"]
            offers = roll_chest(game.OwnedUpgrades, rng=rng)
            ids = [offer["id"] for offer in offers]
            assert len(ids) == len(set(ids)), "chest offered the same upgrade twice"
            for upgrade_id in ids:
                assert upgrade_id not in game.OwnedUpgrades
                assert all(needed in game.OwnedUpgrades for needed in UPGRADES[upgrade_id]["requires"])
            if offers:
                claim_upgrade(game, ids[0])
            else:
                game.NextRound()   # the Continue button
            assert game.State == "In Round"
            assert game.PlayerStats["Target Score"] > target
            assert game.PlayerStats["Round Points"] == 0
    assert game.PlayerStats["Total Points"] == total
    return game


def test_full_runs_end_and_keep_stats_consistent():
    for seed in range(25):
        game = play_run(seed)
        assert game.PlayerStats["Pulls Left"] == 0
        assert game.PlayerStats["Round Points"] < game.PlayerStats["Target Score"]
        assert set(game.OwnedUpgrades) <= set(UPGRADES)
