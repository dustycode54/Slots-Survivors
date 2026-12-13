# Slots Survivors
# Upgrades
#
# Every upgrade the player can win, and which ones they can still get.
# After each round they survive, the player opens a chest that holds one
# random upgrade they don't own yet (roll_chest). There is no choosing.
# The more an upgrade helps the player clear a round, the rarer it is.
#
# What each upgrade does is applied elsewhere:
#   - slot_machine.stats_for_run() for the scoring and symbol changes
#   - SlotGame.CheckSurvival() for insurance
#   - the main loop adds 1 to "Pulls Allowed" for extra_pull

import random

# How often each rarity comes out of a chest, compared with the others. In
# the first chest that's 15% for each common upgrade, 9% uncommon and 5% rare
# (with Insurance's 3%, that's 100%). As the player collects upgrades, the
# ones left get likelier.
RARITY_WEIGHTS = {"common": 15, "uncommon": 9, "rare": 5}

# A legendary upgrade (Insurance) is always exactly this likely to be in a
# chest, if the player doesn't have it. Unlike the others it never gets
# likelier: Insurance can be won again after it's used, and otherwise a player
# who owned everything else would get it back from every chest. So once
# Insurance is all that's left, most chests are empty.
LEGENDARY_CHANCE = 0.03

# Each upgrade is a dictionary (see docs/interfaces.md). "requires" lists the
# upgrade ids the player must own before this one can come out of a chest.
# The rarities follow how much each one raises the chance of clearing a round:
#   common:    small point boosts (about +3 to +10% a round)
#   uncommon:  doubled scores and the Wild (about +15%)
#   rare:      an extra pull, or doubled cherries and lemons (about +25 to +30%)
#   legendary: Insurance, a second life
UPGRADES = {
    upgrade["id"]: upgrade
    for upgrade in [
        {"id": "extra_pull", "name": "Extra Pull", "rarity": "rare",
         "description": "+1 pull every round", "requires": []},
        {"id": "lucky_sevens", "name": "Lucky Sevens", "rarity": "uncommon",
         "description": "7s score double", "requires": []},
        {"id": "diamond_mine", "name": "Diamond Mine", "rarity": "common",
         "description": "Diamonds appear more often", "requires": []},
        {"id": "cherry_picker", "name": "Cherry Picker", "rarity": "common",
         "description": "Cherries worth +5 points", "requires": []},
        {"id": "lemonade_stand", "name": "Lemonade Stand", "rarity": "common",
         "description": "Lemons score 15 (was 10)", "requires": []},
        {"id": "insurance", "name": "Insurance", "rarity": "legendary",
         "description": "Survive one missed quota. Used up after one save", "requires": []},
        {"id": "wild_card", "name": "Wild Card", "rarity": "uncommon",
         "description": "Adds a Wild symbol that matches anything", "requires": []},
        {"id": "bell_ringer", "name": "Bell Ringer", "rarity": "uncommon",
         "description": "Bells pay ×2", "requires": []},
        {"id": "seventh_heaven", "name": "Seventh Heaven", "rarity": "common",
         "description": "Sevens appear twice as often", "requires": []},
        {"id": "fruit_salad", "name": "Fruit Salad", "rarity": "rare",
         "description": "Cherries and lemons pay ×2", "requires": []},
    ]
}


def is_available(upgrade_id, owned):
    """True if the player doesn't own the upgrade yet and owns everything it requires."""
    upgrade = UPGRADES[upgrade_id]
    return upgrade_id not in owned and all(needed in owned for needed in upgrade["requires"])


def available_upgrades(owned):
    """Every upgrade the player could still get from a chest, as upgrade dictionaries."""
    return [dict(upgrade) for upgrade_id, upgrade in UPGRADES.items() if is_available(upgrade_id, owned)]


def odds_among(upgrades):
    """The chance of each of these upgrade dictionaries being the one in a chest, as {id: chance}.

    Legendary upgrades get LEGENDARY_CHANCE each and the rest share what's
    left by RARITY_WEIGHTS. The chances add up to 1, or to less than 1 when
    only legendary upgrades are left: the rest is the chance of an empty chest.
    """
    odds = {upgrade["id"]: LEGENDARY_CHANCE for upgrade in upgrades if upgrade["rarity"] == "legendary"}
    others = [upgrade for upgrade in upgrades if upgrade["rarity"] != "legendary"]
    left = 1 - sum(odds.values())
    total = sum(RARITY_WEIGHTS[upgrade["rarity"]] for upgrade in others)
    for upgrade in others:
        odds[upgrade["id"]] = left * RARITY_WEIGHTS[upgrade["rarity"]] / total
    return odds


def chest_odds(owned):
    """The chance of each upgrade the player can still get being in this round's chest, as {id: chance}."""
    return odds_among(available_upgrades(owned))


def roll_chest(owned, rng=None):
    """The upgrade inside this round's chest: a random one the player can still get.

    Rarer upgrades come out less often (see chest_odds). Returns None for an
    empty chest: always once the player has every upgrade, and usually once
    Insurance is all that's left.
    """
    if rng is None:
        rng = random
    odds = chest_odds(owned)
    empty = max(0.0, 1 - sum(odds.values()))
    upgrade_id = rng.choices([*odds, None], weights=[*odds.values(), empty])[0]
    return None if upgrade_id is None else dict(UPGRADES[upgrade_id])
