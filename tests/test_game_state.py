
from src.game_state import SlotGame
from src.upgrades import LEGENDARY_CHANCE, chest_odds


def testPlayerStats(): #Test all statistics are properly initialized at beginning of game. 
    Game = SlotGame()
    Game.Reset()

    assert Game.PlayerStats["Round"] == 1
    assert Game.PlayerStats["Pulls Allowed"] == 3
    assert Game.PlayerStats["Pulls Left"] == 3
    assert Game.PlayerStats["Round Points"] == 0
    assert Game.PlayerStats["Total Points"] == 0
    assert Game.PlayerStats["Target Score"] == 100
    assert Game.State == "In Round"


def testPullLever(): #Test if it deducts a pull and updates score
    Game = SlotGame()
    Game.Reset()

    Game.PullLever(40)

    assert Game.PlayerStats["Round Points"] == 40
    assert Game.PlayerStats["Total Points"] == 40
    assert Game.PlayerStats["Pulls Left"] == 2
    assert Game.State == "In Round"


def testSurvivedRound(): #Test if player survives a round after reaching target score. 
    Game = SlotGame()
    Game.Reset()

    Game.PullLever(40)
    Game.PullLever(30)
    Game.PullLever(30)

    assert Game.PlayerStats["Round Points"] == 100
    assert Game.PlayerStats["Pulls Left"] == 0
    assert Game.State == "Pick Upgrade"


def testFailedRound(): #Test if game ends when player uses all available pulls. 
    Game = SlotGame()
    Game.Reset()

    Game.PullLever(10)
    Game.PullLever(20)
    Game.PullLever(30)

    assert Game.PlayerStats["Round Points"] == 60
    assert Game.PlayerStats["Pulls Left"] == 0
    assert Game.State == "Run Ended"


def testNextRound(): #Test if advancing to next round increases difficulty while preserving accumulated score.
    Game = SlotGame()
    Game.Reset()

    Game.PullLever(50)
    Game.PullLever(50)
    Game.PullLever(50)

    Game.NextRound()

    assert Game.PlayerStats["Round"] == 2
    assert Game.PlayerStats["Target Score"] == 140
    assert Game.PlayerStats["Round Points"] == 0
    assert Game.PlayerStats["Total Points"] == 150
    assert Game.PlayerStats["Pulls Left"] == 3
    assert Game.State == "In Round"


def testExtraPull(): #Test if acquiring extra pull increases the number of available pulls
    Game = SlotGame()
    Game.Reset()

    Game.PullLever(50)
    Game.PullLever(50)
    Game.PullLever(50)

    Game.OwnedUpgrades.add("Extra Pull")
    Game.PlayerStats["Pulls Allowed"] += 1

    Game.NextRound()

    assert Game.PlayerStats["Pulls Allowed"] == 4
    assert Game.PlayerStats["Pulls Left"] == 4
    assert "Extra Pull" in Game.OwnedUpgrades


def testGameProgression(): #Test over5all progression
    Game = SlotGame()
    Game.Reset()

    Game.PullLever(50)
    Game.PullLever(50)
    Game.PullLever(50)

    assert Game.State == "Pick Upgrade"

    Game.NextRound()

    Game.PullLever(20)
    Game.PullLever(20)
    Game.PullLever(20)

    assert Game.PlayerStats["Round"] == 2
    assert Game.PlayerStats["Total Points"] == 210
    assert Game.State == "Run Ended"


def testInsuranceSavesOneMissedQuota(): #Test that insurance survives one missed quota and is then used up
    Game = SlotGame()
    Game.Reset()
    Game.OwnedUpgrades.add("insurance")

    Game.PullLever(10)
    Game.PullLever(10)
    Game.PullLever(10)

    assert Game.State == "Pick Upgrade"
    assert not Game.HasInsurance()
    assert "insurance" not in Game.OwnedUpgrades

    Game.NextRound()
    Game.PullLever(10)
    Game.PullLever(10)
    Game.PullLever(10)

    assert Game.State == "Run Ended"


def testInsuranceKeptWhenQuotaMet(): #Test that insurance isn't used up on a round the player passes
    Game = SlotGame()
    Game.Reset()
    Game.OwnedUpgrades.add("insurance")

    Game.PullLever(50)
    Game.PullLever(50)
    Game.PullLever(50)

    assert Game.State == "Pick Upgrade"
    assert Game.HasInsurance()


def testInsuranceCanBeWonAgain(): #Test that used insurance can come out of a later chest and save the player again
    Game = SlotGame()
    Game.Reset()
    Game.OwnedUpgrades.add("insurance")
    assert Game.HasInsurance()
    assert "insurance" not in chest_odds(Game.OwnedUpgrades) #Not while the player still has it

    Game.PullLever(0)
    Game.PullLever(0)
    Game.PullLever(0)
    assert chest_odds(Game.OwnedUpgrades)["insurance"] == LEGENDARY_CHANCE #Used up, so it can be won again

    Game.OwnedUpgrades.add("insurance") #Won it again
    Game.NextRound()
    Game.PullLever(0)
    Game.PullLever(0)
    Game.PullLever(0)
    assert Game.State == "Pick Upgrade"


def testTargetRisesFasterEachRound(): #Test that every round's quota jumps up by at least as much as the last one did
    Game = SlotGame()
    Targets = []
    for Round in range(1, 16):
        Game.PlayerStats["Round"] = Round
        Game.SetTarget()
        Targets.append(Game.PlayerStats["Target Score"])

    assert Targets[:6] == [100, 140, 185, 240, 295, 365]
    assert all(Target % 5 == 0 for Target in Targets) #Scores always come in 5s
    Increases = [b - a for a, b in zip(Targets, Targets[1:])]
    assert all(b >= a for a, b in zip(Increases, Increases[1:]))
    assert Increases[-1] > 4 * Increases[0]


def testReset(): #Test whether restarting a game restores all original stats and removes upgrades.
    Game = SlotGame()
    Game.Reset()

    Game.PullLever(50)
    Game.OwnedUpgrades.add("Extra Pull")
    Game.PlayerStats["Pulls Allowed"] += 1

    Game.Reset()

    assert Game.PlayerStats["Round"] == 1
    assert Game.PlayerStats["Round Points"] == 0
    assert Game.PlayerStats["Total Points"] == 0
    assert Game.PlayerStats["Pulls Allowed"] == 3
    assert Game.PlayerStats["Pulls Left"] == 3
    assert Game.PlayerStats["Target Score"] == 100
    assert Game.OwnedUpgrades == set()
    assert not Game.HasInsurance()
    assert Game.State == "In Round"
