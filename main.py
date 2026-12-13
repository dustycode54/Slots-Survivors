# Slots Survivors
# Starts the game. Run from the project root with:  python main.py
#
# The main loop (T5.1): the UI reports what the player clicked or pressed,
# and this loop passes it on to the game state, slot machine and upgrades,
# then tells the UI what to show.

import pygame

from src.game_state import SlotGame
from src.slot_machine import explain_spin, play_spin
from src.ui import (
    CLAIM_UPGRADE_ACTION,
    CONTINUE_ACTION,
    FPS,
    PLACEHOLDER_SPIN_RESULT,
    PULL_ACTION,
    QUIT_ACTION,
    RESTART_ACTION,
    START_ACTION,
    UI,
    create_window,
)
from src.upgrades import available_upgrades, roll_chest


def claim_upgrade(game, upgrade_id):
    """Give the player the upgrade they picked from the chest and start the next round."""
    game.OwnedUpgrades.add(upgrade_id)
    if upgrade_id == "extra_pull":
        game.PlayerStats["Pulls Allowed"] += 1
    game.NextRound()


def handle_action(game, ui, action):
    """Apply one UI action to the game. Returns False when the player quits."""
    if action == QUIT_ACTION:
        return False

    if action in (START_ACTION, RESTART_ACTION):
        game.Reset()
        ui.set_spin_result(PLACEHOLDER_SPIN_RESULT)

    elif action == PULL_ACTION and game.State == "In Round":
        results, points = play_spin(game.OwnedUpgrades)
        breakdown = explain_spin(results, game.OwnedUpgrades)   # before PullLever, which can use up insurance
        game.PullLever(points)
        # The HUD and screen catch up when the reels stop, then the breakdown explains the score
        ui.start_spin(results, breakdown)
        if game.State == "Pick Upgrade":
            # Round survived: fill the chest the player will open and pick from
            ui.set_chest(roll_chest(game.OwnedUpgrades), available_upgrades(game.OwnedUpgrades))

    elif isinstance(action, tuple) and action[0] == CLAIM_UPGRADE_ACTION:
        claim_upgrade(game, action[1])

    elif action == CONTINUE_ACTION:
        game.NextRound()

    return True


def main():
    window = create_window()
    ui = UI(window)
    clock = pygame.time.Clock()
    game = SlotGame()
    running = True

    while running:
        # 1. Handle events
        for event in pygame.event.get():
            if not handle_action(game, ui, ui.handle_event(event)):
                running = False

        # 2. Tell the UI what to show
        ui.set_player_stats(game.PlayerStats)
        ui.set_insurance(game.HasInsurance())
        ui.sync_with_game_state(game.State)

        # 3. Draw the current screen and show it
        ui.draw()
        pygame.display.flip()

        # 4. Limit to FPS frames per second
        clock.tick(FPS)

    pygame.quit()


if __name__ == "__main__":
    main()
