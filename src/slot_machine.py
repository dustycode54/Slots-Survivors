# Slots Survivors
# Aurora - Slot Machine and Scoring System

import itertools
import random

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

    stats = {}
    multipliers = {}

    # Copy the original values for each new game
    for name in symbol_stats:
        stats[name] = symbol_stats[name].copy()

    # Multiply a symbol's points, on top of any other multiplier it already has
    def multiply(symbol, amount):
        multipliers[symbol] = multipliers.get(symbol, 1) * amount

    # Double the score of sevens
    if "lucky_sevens" in owned:
        multiply("seven", 2)

    # Increase the chance of getting diamonds
    if "diamond_mine" in owned:
        stats["diamond"]["weight"] += diamond_bonus

    # Increase the score of cherries
    if "cherry_picker" in owned:
        stats["cherry"]["score"] += cherry_bonus

    # Lemons are worth 15 instead of 10
    if "lemonade_stand" in owned:
        stats["lemon"]["score"] = 15

    # Double the score of bells
    if "bell_ringer" in owned:
        multiply("bell", 2)

    # Sevens appear twice as often
    if "seventh_heaven" in owned:
        stats["seven"]["weight"] *= 2

    # Double the score of cherries and lemons
    if "fruit_salad" in owned:
        multiply("cherry", 2)
        multiply("lemon", 2)

    # Add the Wild symbol to the reels
    if "wild_card" in owned:
        stats[WILD] = {"score": 0, "weight": WILD_WEIGHT}

    return stats, multipliers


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
