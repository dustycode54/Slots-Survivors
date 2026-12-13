import pytest

from src.upgrades import (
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


def test_all_the_upgrades_are_there():
    assert set(UPGRADES) == {
        "extra_pull", "lucky_sevens", "diamond_mine", "cherry_picker",
        "lemonade_stand", "insurance", "wild_card", "bell_ringer", "seventh_heaven", "fruit_salad",
    }


def test_owned_upgrades_are_not_available():
    assert is_available("insurance", set())
    assert not is_available("insurance", {"insurance"})
    assert "insurance" not in [upgrade["id"] for upgrade in available_upgrades({"insurance"})]


def test_first_chest_odds():
    odds = chest_odds(set())
    assert sum(odds.values()) == pytest.approx(1)
    percent = {upgrade_id: round(chance * 100, 6) for upgrade_id, chance in odds.items()}
    assert percent == {
        "cherry_picker": 15, "lemonade_stand": 15, "diamond_mine": 15, "seventh_heaven": 15,
        "lucky_sevens": 9, "bell_ringer": 9, "wild_card": 9,
        "extra_pull": 5, "fruit_salad": 5,
        "insurance": 3,
    }


def test_insurance_never_gets_likelier():
    # The others get likelier as the chest empties, but insurance stays at 3%
    assert chest_odds({"cherry_picker", "lemonade_stand"})["insurance"] == LEGENDARY_CHANCE
    assert chest_odds({"cherry_picker", "lemonade_stand"})["fruit_salad"] > chest_odds(set())["fruit_salad"]
    everything_else = set(UPGRADES) - {"insurance"}
    assert chest_odds(everything_else) == {"insurance": LEGENDARY_CHANCE}


def test_empty_chest_once_everything_is_owned():
    assert roll_chest(set(UPGRADES)) is None
    assert available_upgrades(set(UPGRADES)) == []
