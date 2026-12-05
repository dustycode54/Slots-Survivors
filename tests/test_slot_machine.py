#Testing the Slot Machine

import unittest
from src.slot_machine import spin_reels, score_spin, symbol_stats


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


if __name__ == "__main__":
    unittest.main()
