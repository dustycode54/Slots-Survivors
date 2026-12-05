# Slots Survivors
# Starts the game. Run from the project root with:  python main.py
#
# For now this just opens the window on the title screen. The full game loop
# (wiring the UI to the slot machine, upgrades and game state) is T5.1.

import pygame

from src.ui import FPS, UI, create_window


def main():
    window = create_window()
    ui = UI(window)
    clock = pygame.time.Clock()
    running = True

    while running:
        # 1. Handle events
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        # 2. Update game state (T5.1)

        # 3. Draw the current screen and show it
        ui.draw()
        pygame.display.flip()

        # 4. Limit to FPS frames per second
        clock.tick(FPS)

    pygame.quit()


if __name__ == "__main__":
    main()
