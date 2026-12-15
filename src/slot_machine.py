# Slots Survivors
# Aurora - Slot Machine and Scoring System

import itertools
import random

from src.upgrades import UPGRADES

# Dictionary storing the score and weight of each symbol
# Higher weight means the symbol appears more often

symbol_stats = {
    "cherry": {"score": 5, "weight": 10},
    "lemon": {"score": 10, "weight": 8},
    "bell": {"score": 20, "weight": 5},
    "diamond": {"score": 35, "weight": 3},
    "seven": {"score": 50, "weight": 2}
}

# The Wild symbol only appears once the player owns the Wild Card upgrade.
# It matches anything: it scores as whichever symbol earns the most points.
WILD = "wild"
WILD_WEIGHT = 2
# Randomly select symbols for each reel
def spin_reels(num_reels=3, stats=None, rng=None):

    if stats is None:
        stats = symbol_stats

    if rng is None:
        rng = random

    symbols = list(stats)
    weights = []

    # Store the weight of each symbol in a list
    for name in symbols:
        weights.append(stats[name]["weight"])

    # Select random symbols based on their weights
    results = rng.choices(symbols, weights=weights, k=num_reels)

    return results


# Calculate the score of each spin
def score_spin(results, multipliers=None, stats=None):

    if len(results) != 3:
        raise ValueError("A spin must have three symbols.")

    if stats is None:
        stats = symbol_stats

    if multipliers is None:
        multipliers = {}

    # A Wild matches anything: try it as every symbol and keep the best score
    if WILD in results:
        others = [symbol for symbol in results if symbol != WILD]
        symbols = [name for name in stats if name != WILD]
        best = 0
        for stand_ins in itertools.product(symbols, repeat=len(results) - len(others)):
            best = max(best, score_spin(others + list(stand_ins), multipliers, stats))
        return best

    # Dictionary to count matching symbols
    counts = {}

    for symbol in results:
        if symbol not in counts:
            counts[symbol] = 0

        counts[symbol] += 1

    total = 0

    # Calculate points for each symbol
    for symbol in counts:

        count = counts[symbol]
        points = stats[symbol]["score"] * count

        # Two matching symbols get double points
        if count == 2:
            points *= 2

        # Three matching symbols get triple points
        elif count == 3:
            points *= 3

        # Apply upgrade multipliers
        if symbol in multipliers:
            points *= multipliers[symbol]

        total += points

    return total


# Apply upgrades owned by the player
def stats_for_run(owned, cherry_bonus=5, diamond_bonus=2):

    stats, multipliers, _ = upgrade_effects(owned, cherry_bonus, diamond_bonus)
    return stats, multipliers


# Apply upgrades owned by the player, and note which upgrade changed what.
# Returns (stats, multipliers, notes). notes maps a symbol to
# {"score": [upgrade names that changed its points],
#  "multipliers": [(upgrade name, amount), ...]}
def upgrade_effects(owned, cherry_bonus=5, diamond_bonus=2):

    stats = {}
    multipliers = {}
    notes = {}

    # Copy the original values for each new game
    for name in symbol_stats:
        stats[name] = symbol_stats[name].copy()

    def note(symbol, kind, entry):
        notes.setdefault(symbol, {"score": [], "multipliers": []})[kind].append(entry)

    # Multiply a symbol's points, on top of any other multiplier it already has
    def multiply(symbol, amount, upgrade_id):
        multipliers[symbol] = multipliers.get(symbol, 1) * amount
        note(symbol, "multipliers", (UPGRADES[upgrade_id]["name"], amount))

    # Double the score of sevens
    if "lucky_sevens" in owned:
        multiply("seven", 2, "lucky_sevens")

    # Increase the chance of getting diamonds
    if "diamond_mine" in owned:
        stats["diamond"]["weight"] += diamond_bonus

    # Increase the score of cherries
    if "cherry_picker" in owned:
        stats["cherry"]["score"] += cherry_bonus
        note("cherry", "score", UPGRADES["cherry_picker"]["name"])

    # Lemons are worth 15 instead of 10
    if "lemonade_stand" in owned:
        stats["lemon"]["score"] = 15
        note("lemon", "score", UPGRADES["lemonade_stand"]["name"])

    # Double the score of bells
    if "bell_ringer" in owned:
        multiply("bell", 2, "bell_ringer")

    # Sevens appear twice as often
    if "seventh_heaven" in owned:
        stats["seven"]["weight"] *= 2

    # Double the score of cherries and lemons
    if "fruit_salad" in owned:
        multiply("cherry", 2, "fruit_salad")
        multiply("lemon", 2, "fruit_salad")

    # Add the Wild symbol to the reels
    if "wild_card" in owned:
        stats[WILD] = {"score": 0, "weight": WILD_WEIGHT}

    return stats, multipliers, notes


# How much matching symbols multiply their points: a pair x2, three of a kind x3
MATCH_MULTIPLIERS = {1: 1, 2: 2, 3: 3}


# Explain how a spin scored, so the player can see where the points came from.
# Returns {"total": points, "groups": [...]}, with one group per different
# symbol (Wilds count as the symbol they stand in for), in reel order:
#   {"symbol": "seven", "reels": [0, 1, 2], "wild_reels": [0],
#    "count": 3, "score": 50, "score_upgrades": [],   # points per symbol, and who changed them
#    "match": 3,                                      # x2 for a pair, x3 for three of a kind
#    "multipliers": [("Lucky Sevens", 2)],
#    "points": 900}
# The total is always the same as score_spin gives for this spin.
def explain_spin(results, owned_upgrades=()):

    stats, multipliers, notes = upgrade_effects(owned_upgrades)

    # A Wild stands in for whichever symbol scores best, just like in score_spin
    played = list(results)
    wild_reels = [i for i, symbol in enumerate(results) if symbol == WILD]
    if wild_reels:
        others = [symbol for symbol in results if symbol != WILD]
        symbols = [name for name in stats if name != WILD]
        best = None
        for stand_ins in itertools.product(symbols, repeat=len(wild_reels)):
            points = score_spin(others + list(stand_ins), multipliers, stats)
            if best is None or points > best[0]:
                best = (points, stand_ins)
        for reel, symbol in zip(wild_reels, best[1]):
            played[reel] = symbol

    groups = []
    for reel, symbol in enumerate(played):
        group = next((g for g in groups if g["symbol"] == symbol), None)
        if group is None:
            group = {"symbol": symbol, "reels": [], "wild_reels": []}
            groups.append(group)
        group["reels"].append(reel)
        if reel in wild_reels:
            group["wild_reels"].append(reel)

    for group in groups:
        symbol = group["symbol"]
        symbol_notes = notes.get(symbol, {"score": [], "multipliers": []})
        group["count"] = len(group["reels"])
        group["score"] = stats[symbol]["score"]
        group["score_upgrades"] = list(symbol_notes["score"])
        group["match"] = MATCH_MULTIPLIERS[group["count"]]
        group["multipliers"] = list(symbol_notes["multipliers"])
        group["points"] = group["score"] * group["count"] * group["match"] * multipliers.get(symbol, 1)

    return {"total": sum(group["points"] for group in groups), "groups": groups}


# Perform one complete spin
def play_spin(owned_upgrades=(), rng=None):

    stats, bonuses = stats_for_run(owned_upgrades)

    results = spin_reels(stats=stats, rng=rng)

    points = score_spin(results, bonuses, stats)

    return results, points


# Alternative names for team integration
SpinReels = spin_reels
ScoreSpin = score_spin
SymbolStats = symbol_stats
PlaySpin = play_spin
score_roll = score_spin


# Test the slot machine independently
if __name__ == "__main__":

    total = 0

    for roll in range(1, 4):

        symbols, points = play_spin()

        total += points

        print("Roll:", roll)
        print("Symbols:", symbols)
        print("Points:", points)
        print("----------------")

    print("Round Score:", total)
