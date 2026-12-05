# Slots Survivors
# Member 3 - Pygame Graphics & UI
#
# T3.1: Window & screen switching.
#
# The UI keeps track of which screen is showing (title, gameplay, upgrade,
# game over) and draws it. It does not run any game logic itself. The main
# loop tells it which screen to show, either directly with set_screen() or by
# passing along SlotGame.State with sync_with_game_state().
#
# Try it on its own with:  python -m src.ui
# (keys 1-4 switch screens, Esc or closing the window quits)

import pygame

# ---------------------------------------------------------------------------
# Window settings
# ---------------------------------------------------------------------------

WINDOW_WIDTH = 800
WINDOW_HEIGHT = 600
WINDOW_TITLE = "Slots Survivors"
FPS = 60

# ---------------------------------------------------------------------------
# Colors (R, G, B)
# ---------------------------------------------------------------------------

BACKGROUND_COLOR = (20, 20, 30)
TEXT_COLOR = (240, 240, 240)
HINT_COLOR = (150, 150, 170)
ACCENT_COLOR = (255, 215, 0)
DANGER_COLOR = (220, 60, 60)

# ---------------------------------------------------------------------------
# Screens
# ---------------------------------------------------------------------------

TITLE_SCREEN = "title"
PLAYING_SCREEN = "playing"
UPGRADE_SCREEN = "upgrade"
GAME_OVER_SCREEN = "game_over"

# Every screen the UI knows how to draw, in the order a run goes through them
SCREENS = (TITLE_SCREEN, PLAYING_SCREEN, UPGRADE_SCREEN, GAME_OVER_SCREEN)

# Maps Member 4's SlotGame.State values (src/game_state.py) to our screens
GAME_STATE_TO_SCREEN = {
    "Main Menu": TITLE_SCREEN,
    "In Round": PLAYING_SCREEN,
    "Pick Upgrade": UPGRADE_SCREEN,
    "Run Ended": GAME_OVER_SCREEN,
}


def screen_for_game_state(game_state):
    """Return the screen name to show for a SlotGame.State value."""
    if game_state not in GAME_STATE_TO_SCREEN:
        raise ValueError(f"Unknown game state: {game_state!r}")
    return GAME_STATE_TO_SCREEN[game_state]


def create_window(width=WINDOW_WIDTH, height=WINDOW_HEIGHT, title=WINDOW_TITLE):
    """Start pygame and open the game window. Returns the display Surface."""
    pygame.init()
    window = pygame.display.set_mode((width, height))
    pygame.display.set_caption(title)
    return window


class UI:
    """Draws whichever screen is currently active onto a Surface."""

    def __init__(self, surface, start_screen=TITLE_SCREEN):
        self.surface = surface
        self.current_screen = None
        self.set_screen(start_screen)

        # pygame.font must be ready before we make fonts (pygame.init() does this)
        if not pygame.font.get_init():
            pygame.font.init()
        self.title_font = pygame.font.Font(None, 72)
        self.heading_font = pygame.font.Font(None, 48)
        self.body_font = pygame.font.Font(None, 28)

        # Each screen name maps to the method that draws it
        self.draw_functions = {
            TITLE_SCREEN: self.draw_title,
            PLAYING_SCREEN: self.draw_playing,
            UPGRADE_SCREEN: self.draw_upgrade,
            GAME_OVER_SCREEN: self.draw_game_over,
        }

    # ----- screen switching -------------------------------------------------

    def set_screen(self, screen_name):
        """Switch to another screen. Raises ValueError for an unknown name."""
        if screen_name not in SCREENS:
            raise ValueError(f"Unknown screen: {screen_name!r}")
        self.current_screen = screen_name

    def sync_with_game_state(self, game_state):
        """Show the screen that matches a SlotGame.State value."""
        self.set_screen(screen_for_game_state(game_state))

    # ----- drawing ----------------------------------------------------------

    def draw(self):
        """Clear the surface and draw the current screen."""
        self.surface.fill(BACKGROUND_COLOR)
        self.draw_functions[self.current_screen]()

    def draw_text(self, text, font, color, center):
        """Render text and blit it centered on the given (x, y) point."""
        label = font.render(text, True, color)
        self.surface.blit(label, label.get_rect(center=center))

    # Placeholder screens. T3.2 - T3.4 fill these in with the machine, the
    # HUD, buttons and upgrade cards.

    def draw_title(self):
        center_x = self.surface.get_width() // 2
        self.draw_text("SLOTS SURVIVORS", self.title_font, ACCENT_COLOR, (center_x, 220))
        self.draw_text("Hit the quota. Survive the round.", self.body_font, TEXT_COLOR, (center_x, 290))
        self.draw_text("Start", self.body_font, HINT_COLOR, (center_x, 400))

    def draw_playing(self):
        center_x = self.surface.get_width() // 2
        self.draw_text("Gameplay", self.heading_font, TEXT_COLOR, (center_x, 60))
        self.draw_text("(slot machine goes here)", self.body_font, HINT_COLOR, (center_x, 300))

    def draw_upgrade(self):
        center_x = self.surface.get_width() // 2
        self.draw_text("Round Survived!", self.heading_font, ACCENT_COLOR, (center_x, 80))
        self.draw_text("Pick an upgrade", self.body_font, TEXT_COLOR, (center_x, 130))
        self.draw_text("(upgrade cards go here)", self.body_font, HINT_COLOR, (center_x, 300))

    def draw_game_over(self):
        center_x = self.surface.get_width() // 2
        self.draw_text("GAME OVER", self.title_font, DANGER_COLOR, (center_x, 220))
        self.draw_text("You missed the quota.", self.body_font, TEXT_COLOR, (center_x, 290))
        self.draw_text("Restart   /   Quit", self.body_font, HINT_COLOR, (center_x, 400))


# Number keys used by the demo below to jump between screens
DEBUG_SCREEN_KEYS = {
    pygame.K_1: TITLE_SCREEN,
    pygame.K_2: PLAYING_SCREEN,
    pygame.K_3: UPGRADE_SCREEN,
    pygame.K_4: GAME_OVER_SCREEN,
}


def run_demo():
    """Open the window and flip between screens with keys 1-4."""
    window = create_window()
    ui = UI(window)
    clock = pygame.time.Clock()
    running = True

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key in DEBUG_SCREEN_KEYS:
                    ui.set_screen(DEBUG_SCREEN_KEYS[event.key])

        ui.draw()
        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()


if __name__ == "__main__":
    run_demo()
