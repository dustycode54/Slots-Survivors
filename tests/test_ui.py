import os

import pytest

# Use pygame's "dummy" video driver so tests run without opening a real window
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

pygame = pytest.importorskip("pygame")

from src.game_state import SlotGame
from src.ui import (
    BACKGROUND_COLOR,
    GAME_OVER_SCREEN,
    GAME_STATE_TO_SCREEN,
    PLAYING_SCREEN,
    SCREENS,
    TITLE_SCREEN,
    UPGRADE_SCREEN,
    UI,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
    create_window,
    screen_for_game_state,
)


@pytest.fixture
def ui():
    pygame.init()
    surface = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
    yield UI(surface)
    pygame.quit()


def test_create_window_size():
    window = create_window()
    assert window.get_size() == (WINDOW_WIDTH, WINDOW_HEIGHT)
    pygame.quit()


def test_starts_on_title_screen(ui):
    assert ui.current_screen == TITLE_SCREEN


def test_set_screen_switches(ui):
    for screen in SCREENS:
        ui.set_screen(screen)
        assert ui.current_screen == screen


def test_set_screen_rejects_unknown_name(ui):
    with pytest.raises(ValueError):
        ui.set_screen("casino_lobby")
    assert ui.current_screen == TITLE_SCREEN  # unchanged


def test_every_screen_draws_something(ui):
    for screen in SCREENS:
        ui.set_screen(screen)
        ui.draw()
        # Text was drawn, so the surface is not just the background color
        assert ui.surface.get_at((0, 0))[:3] == BACKGROUND_COLOR
        colors = {tuple(ui.surface.get_at((x, y)))[:3]
                  for x in range(0, WINDOW_WIDTH, 4)
                  for y in range(0, WINDOW_HEIGHT, 4)}
        assert len(colors) > 1, f"{screen} screen drew nothing"


def test_screen_for_game_state():
    assert screen_for_game_state("Main Menu") == TITLE_SCREEN
    assert screen_for_game_state("In Round") == PLAYING_SCREEN
    assert screen_for_game_state("Pick Upgrade") == UPGRADE_SCREEN
    assert screen_for_game_state("Run Ended") == GAME_OVER_SCREEN
    with pytest.raises(ValueError):
        screen_for_game_state("Paused")


def test_every_screen_has_a_game_state():
    assert set(GAME_STATE_TO_SCREEN.values()) == set(SCREENS)


def test_follows_a_real_game_run(ui):
    # Walk SlotGame through a whole run and check the UI follows along
    game = SlotGame()
    ui.sync_with_game_state(game.State)
    assert ui.current_screen == TITLE_SCREEN

    game.Reset()
    ui.sync_with_game_state(game.State)
    assert ui.current_screen == PLAYING_SCREEN

    for _ in range(3):
        game.PullLever(50)  # 150 points beats the 100 target
    ui.sync_with_game_state(game.State)
    assert ui.current_screen == UPGRADE_SCREEN

    game.NextRound()
    for _ in range(3):
        game.PullLever(0)  # miss the quota
    ui.sync_with_game_state(game.State)
    assert ui.current_screen == GAME_OVER_SCREEN
