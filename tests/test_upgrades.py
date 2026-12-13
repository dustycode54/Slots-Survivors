import random

import pytest

from src.upgrades import (
    CHEST_SIZE,
    LEGENDARY_CHANCE,
    RARITY_WEIGHTS,
    UPGRADES,
    available_upgrades,
    chest_odds,
    is_available,
    roll_chest,
)


def test_every_upgrade_has_the_shared_shape():
    for upgrade_id, upgrade in UPGRADES.items():
        assert upgrade["id"] == upgrade_id
        assert set(upgrade) == {"id", "name", "description", "rarity", "requires"}
        assert upgrade["rarity"] in RARITY_WEIGHTS or upgrade["rarity"] == "legendary"
        for needed in upgrade["requires"]:
            assert needed in UPGRADES
    # The prerequisites never go in a circle, so every upgrade can be unlocked
    owned = set()
    while available_upgrades(owned):
        owned |= {upgrade["id"] for upgrade in available_upgrades(owned)}
    assert owned == set(UPGRADES)


def test_all_the_upgrades_are_there():
    assert set(UPGRADES) == {
        "extra_pull", "lucky_sevens", "diamond_mine", "cherry_picker",
        "lemonade_stand", "insurance", "wild_card", "bell_ringer", "seventh_heaven", "fruit_salad",
    }


def test_owned_and_locked_upgrades_are_not_available():
    assert is_available("insurance", set())
    assert not is_available("insurance", {"insurance"})
    assert "insurance" not in [upgrade["id"] for upgrade in available_upgrades({"insurance"})]
    # Seventh Heaven needs Lucky Sevens; Fruit Salad needs Cherry Picker and Lemonade Stand
    assert not is_available("seventh_heaven", set())
    assert is_available("seventh_heaven", {"lucky_sevens"})
    assert not is_available("fruit_salad", {"cherry_picker"})
    assert is_available("fruit_salad", {"cherry_picker", "lemonade_stand"})


def test_first_chest_odds():
    odds = chest_odds(set())
    assert sum(odds.values()) == pytest.approx(1)
    percent = {upgrade_id: round(chance * 100, 6) for upgrade_id, chance in odds.items()}
    # Seventh Heaven and Fruit Salad are still locked
    assert percent == {
        "cherry_picker": 19, "lemonade_stand": 19, "diamond_mine": 19,
        "lucky_sevens": 11, "bell_ringer": 11, "wild_card": 11,
        "extra_pull": 7,
        "insurance": 3,
    }


def test_insurance_never_gets_likelier():
    # The others get likelier as the chest empties, but insurance stays at 3%
    assert chest_odds({"cherry_picker", "lemonade_stand"})["insurance"] == LEGENDARY_CHANCE
    assert chest_odds({"cherry_picker", "lemonade_stand"})["extra_pull"] > chest_odds(set())["extra_pull"]
    everything_else = set(UPGRADES) - {"insurance"}
    assert chest_odds(everything_else) == {"insurance": LEGENDARY_CHANCE}


def test_chest_holds_three_different_upgrades_to_pick_from():
    rng = random.Random(462)
    for _ in range(100):
        offers = [upgrade["id"] for upgrade in roll_chest(set(), rng)]
        assert len(set(offers)) == len(offers) == CHEST_SIZE == 3
        assert all(is_available(upgrade_id, set()) for upgrade_id in offers)
    # Fewer near the end of a run, and none once everything is owned
    assert roll_chest(set(UPGRADES) - {"fruit_salad"}) == [UPGRADES["fruit_salad"]]
    assert roll_chest(set(UPGRADES)) == []
    assert available_upgrades(set(UPGRADES)) == []
