#Testing the Slot Machine

import random
import unittest
from src.slot_machine import WILD, play_spin, spin_reels, score_spin, stats_for_run, symbol_stats


class TestSlotMachine(unittest.TestCase):

    # Check if each spin returns 3 symbols
    def test_spin_reels(self):
        results = spin_reels()
        self.assertEqual(len(results), 3)

    # Check if all symbols are valid
    def test_symbols(self):
        results = spin_reels()

        for symbol in results:
            self.assertIn(symbol, symbol_stats)

    # Test three different symbols
    def test_no_match(self):
        results = ["cherry", "lemon", "bell"]
        self.assertEqual(score_spin(results), 35)

    # Test two matching symbols
    def test_two_matches(self):
        results = ["cherry", "cherry", "bell"]
        self.assertEqual(score_spin(results), 40)

    # Test three matching symbols
    def test_three_matches(self):
        results = ["bell", "bell", "bell"]
        self.assertEqual(score_spin(results), 180)

    # Test three sevens
    def test_sevens(self):
        results = ["seven", "seven", "seven"]
        self.assertEqual(score_spin(results), 450)

    # Test upgrade multiplier
    def test_multiplier(self):
        results = ["seven", "cherry", "lemon"]
        multipliers = {"seven": 2}

        self.assertEqual(score_spin(results, multipliers), 115)

    # Lemonade Stand: lemons score 15 instead of 10
    def test_lemonade_stand(self):
        stats, multipliers = stats_for_run({"lemonade_stand"})
        self.assertEqual(stats["lemon"]["score"], 15)
        self.assertEqual(score_spin(["lemon", "cherry", "bell"], multipliers, stats), 40)
        self.assertEqual(symbol_stats["lemon"]["score"], 10)  # the original is untouched

    # Bell Ringer: bells pay double
    def test_bell_ringer(self):
        stats, multipliers = stats_for_run({"bell_ringer"})
        self.assertEqual(score_spin(["bell", "bell", "bell"], multipliers, stats), 360)

    # Seventh Heaven: sevens appear twice as often
    def test_seventh_heaven(self):
        stats, _ = stats_for_run({"seventh_heaven"})
        self.assertEqual(stats["seven"]["weight"], 4)
        self.assertEqual(symbol_stats["seven"]["weight"], 2)

    # Fruit Salad: cherries and lemons pay double
    def test_fruit_salad(self):
        stats, multipliers = stats_for_run({"fruit_salad"})
        self.assertEqual(score_spin(["cherry", "lemon", "bell"], multipliers, stats), 50)

    # Upgrades on the same symbol stack: Cherry Picker + Fruit Salad
    def test_upgrades_stack(self):
        stats, multipliers = stats_for_run({"cherry_picker", "fruit_salad"})
        self.assertEqual(score_spin(["cherry", "bell", "diamond"], multipliers, stats), 75)

    # The Wild symbol only shows up with the Wild Card upgrade
    def test_wild_only_with_wild_card(self):
        self.assertNotIn(WILD, stats_for_run(set())[0])
        stats, _ = stats_for_run({"wild_card"})
        self.assertGreater(stats[WILD]["weight"], 0)
        rng = random.Random(3)
        seen = set()
        for _ in range(300):
            results, points = play_spin({"wild_card"}, rng)
            seen.update(results)
            self.assertGreater(points, 0)
        self.assertIn(WILD, seen)

    # A Wild matches anything, so it completes the best match it can
    def test_wild_matches_anything(self):
        stats, multipliers = stats_for_run({"wild_card"})
        self.assertEqual(score_spin(["seven", "seven", WILD], multipliers, stats), 450)
        self.assertEqual(score_spin([WILD, "bell", "bell"], multipliers, stats), 180)
        self.assertEqual(score_spin([WILD, WILD, WILD], multipliers, stats), 450)

    # With nothing to match, a Wild counts as the best symbol on its own
    def test_wild_with_nothing_to_match(self):
        stats, multipliers = stats_for_run({"wild_card"})
        self.assertEqual(score_spin(["cherry", "lemon", WILD], multipliers, stats), 65)

    # A Wild uses the player's other upgrades too
    def test_wild_with_multipliers(self):
        stats, multipliers = stats_for_run({"wild_card", "lucky_sevens"})
        self.assertEqual(score_spin(["seven", "seven", WILD], multipliers, stats), 900)


if __name__ == "__main__":
    unittest.main()


# Explaining a spin's score (shown to the player under the machine)

import itertools as _itertools

from src.slot_machine import explain_spin
from src.upgrades import UPGRADES


def _owned_sets():
    ids = sorted(UPGRADES)
    yield set()
    for upgrade_id in ids:
        yield {upgrade_id}
    yield set(ids)
    yield {"cherry_picker", "lemonade_stand", "fruit_salad", "wild_card"}


def test_explain_spin_total_matches_real_score():
    for owned in _owned_sets():
        stats, multipliers = stats_for_run(owned)
        for results in _itertools.product(list(stats), repeat=3):
            explained = explain_spin(list(results), owned)
            assert explained["total"] == score_spin(list(results), multipliers, stats), (results, owned)
            assert sorted(r for g in explained["groups"] for r in g["reels"]) == [0, 1, 2]


def test_explain_spin_names_the_upgrades():
    explained = explain_spin(["cherry", "cherry", "lemon"], {"cherry_picker", "lemonade_stand", "fruit_salad"})
    cherry, lemon = explained["groups"]
    assert cherry["symbol"] == "cherry" and cherry["reels"] == [0, 1]
    assert cherry["score"] == 10 and cherry["score_upgrades"] == ["Cherry Picker"]
    assert cherry["match"] == 2 and cherry["multipliers"] == [("Fruit Salad", 2)]
    assert cherry["points"] == 80
    assert lemon["score_upgrades"] == ["Lemonade Stand"] and lemon["points"] == 30
    assert explained["total"] == 110


def test_explain_spin_shows_what_a_wild_became():
    explained = explain_spin([WILD, "seven", "seven"], {"wild_card", "lucky_sevens"})
    (group,) = explained["groups"]
    assert group["symbol"] == "seven" and group["wild_reels"] == [0]
    assert group["count"] == 3 and group["match"] == 3
    assert explained["total"] == 900
