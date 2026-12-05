import os

import pytest

# Use pygame's "dummy" video driver so tests run without opening a real window
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

pygame = pytest.importorskip("pygame")

from src.game_state import SlotGame
from src.slot_machine import symbol_stats
from src.ui import (
    BACKGROUND_COLOR,
    GAME_OVER_SCREEN,
    GAME_STATE_TO_SCREEN,
    HUD_STAT_KEYS,
    LEVER_RECT,
    MACHINE_RECT,
    NUM_REELS,
    PLACEHOLDER_PLAYER_STATS,
    PLACEHOLDER_SPIN_RESULT,
    QUOTA_BAR_RECT,
    SUCCESS_COLOR,
    PLAYING_SCREEN,
    REEL_FACE_COLOR,
    REEL_WINDOW_RECT,
    SCREENS,
    SYMBOL_STYLE,
    TITLE_SCREEN,
    UPGRADE_SCREEN,
    UI,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
    create_window,
    hud_box_rects,
    quota_progress,
    reel_rects,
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


# ----- T3.2: slot machine -------------------------------------------------

def colors_in(surface, rect):
    """Every color used inside a Rect of the surface."""
    return {tuple(surface.get_at((x, y)))[:3]
            for x in range(rect.left, rect.right)
            for y in range(rect.top, rect.bottom)}


def test_every_symbol_has_a_style():
    # If Member 1 adds a symbol, this reminds us to give it a look
    assert set(symbol_stats) <= set(SYMBOL_STYLE)


def test_reels_fit_inside_reel_window():
    rects = reel_rects()
    assert len(rects) == NUM_REELS
    for rect in rects:
        assert REEL_WINDOW_RECT.contains(rect)
    # Left to right, no overlaps
    for left, right in zip(rects, rects[1:]):
        assert left.right < right.left


def test_lever_is_on_screen_and_beside_the_reels():
    window = pygame.Rect(0, 0, WINDOW_WIDTH, WINDOW_HEIGHT)
    assert window.contains(LEVER_RECT)
    assert LEVER_RECT.left >= MACHINE_RECT.right
    for rect in reel_rects():
        assert not LEVER_RECT.colliderect(rect)


def test_machine_leaves_room_for_hud():
    assert MACHINE_RECT.top >= 120


def test_starts_with_placeholder_spin(ui):
    assert ui.spin_result == PLACEHOLDER_SPIN_RESULT


def test_set_spin_result(ui):
    spin = ["lemon", "bell", "diamond"]
    ui.set_spin_result(spin)
    assert ui.spin_result == spin
    spin[0] = "seven"  # changing the caller's list doesn't change the UI's copy
    assert ui.spin_result[0] == "lemon"


def test_set_spin_result_rejects_wrong_length(ui):
    with pytest.raises(ValueError):
        ui.set_spin_result(["seven", "seven"])
    assert ui.spin_result == PLACEHOLDER_SPIN_RESULT


def test_each_symbol_draws_on_its_reel(ui):
    ui.set_screen(PLAYING_SCREEN)
    for symbol in SYMBOL_STYLE:
        ui.set_spin_result([symbol] * NUM_REELS)
        ui.draw()
        for rect in reel_rects():
            # The middle of the reel (label cropped off) isn't blank: the symbol was drawn
            assert colors_in(ui.surface, rect.inflate(-20, -40)) - {REEL_FACE_COLOR}, symbol


def test_different_symbols_look_different(ui):
    ui.set_screen(PLAYING_SCREEN)
    reel = reel_rects()[0]
    looks = []
    for symbol in SYMBOL_STYLE:
        ui.set_spin_result([symbol] * NUM_REELS)
        ui.draw()
        looks.append(pygame.image.tobytes(ui.surface.subsurface(reel), "RGB"))
    assert len(set(looks)) == len(SYMBOL_STYLE)


def test_unknown_symbol_does_not_crash(ui):
    ui.set_screen(PLAYING_SCREEN)
    ui.set_spin_result(["seven", "banana", "cherry"])
    ui.draw()


def test_draws_a_real_spin(ui):
    from src.slot_machine import spin_reels
    ui.set_screen(PLAYING_SCREEN)
    for _ in range(20):
        ui.set_spin_result(spin_reels())
        ui.draw()


# ----- T3.3: HUD -----------------------------------------------------------

def test_hud_reads_real_player_stats(ui):
    # The HUD must understand Member 4's PlayerStats as-is
    game = SlotGame()
    game.Reset()
    assert set(HUD_STAT_KEYS) <= set(game.PlayerStats)
    ui.set_player_stats(game.PlayerStats)
    assert ui.player_stats == game.PlayerStats


def test_set_player_stats_keeps_a_copy(ui):
    stats = dict(PLACEHOLDER_PLAYER_STATS)
    ui.set_player_stats(stats)
    stats["Round"] = 99
    assert ui.player_stats["Round"] == PLACEHOLDER_PLAYER_STATS["Round"]


def test_set_player_stats_rejects_missing_keys(ui):
    stats = dict(PLACEHOLDER_PLAYER_STATS)
    del stats["Pulls Left"]
    with pytest.raises(ValueError, match="Pulls Left"):
        ui.set_player_stats(stats)


def test_hud_boxes_fit_above_the_machine():
    window = pygame.Rect(0, 0, WINDOW_WIDTH, WINDOW_HEIGHT)
    rects = hud_box_rects()
    assert len(rects) == 4
    for rect in rects:
        assert window.contains(rect)
        assert rect.bottom < MACHINE_RECT.top
    for left, right in zip(rects, rects[1:]):
        assert left.right < right.left


def test_quota_progress():
    assert quota_progress(0, 100) == 0.0
    assert quota_progress(50, 100) == 0.5
    assert quota_progress(100, 100) == 1.0
    assert quota_progress(250, 100) == 1.0  # never overfills
    assert quota_progress(10, 0) == 1.0     # no divide-by-zero


def test_quota_bar_turns_green_when_quota_met(ui):
    ui.set_screen(PLAYING_SCREEN)
    probe = (QUOTA_BAR_RECT.left + 6, QUOTA_BAR_RECT.centery)  # left end, clear of the text

    ui.set_player_stats(dict(PLACEHOLDER_PLAYER_STATS, **{"Round Points": 50, "Target Score": 150}))
    ui.draw()
    assert tuple(ui.surface.get_at(probe))[:3] != SUCCESS_COLOR

    ui.set_player_stats(dict(PLACEHOLDER_PLAYER_STATS, **{"Round Points": 150, "Target Score": 150}))
    ui.draw()
    assert tuple(ui.surface.get_at(probe))[:3] == SUCCESS_COLOR


def test_hud_changes_when_stats_change(ui):
    ui.set_screen(PLAYING_SCREEN)
    ui.draw()
    before = pygame.image.tobytes(ui.surface, "RGB")
    ui.set_player_stats(dict(PLACEHOLDER_PLAYER_STATS, Round=7))
    ui.draw()
    assert pygame.image.tobytes(ui.surface, "RGB") != before


def test_hud_draws_through_a_real_run(ui):
    # Every state a real round passes through draws without crashing
    from src.slot_machine import play_spin
    game = SlotGame()
    game.Reset()
    while game.State == "In Round":
        results, points = play_spin(game.OwnedUpgrades)
        game.PullLever(points)
        ui.set_spin_result(results)
        ui.set_player_stats(game.PlayerStats)
        ui.sync_with_game_state(game.State)
        ui.draw()
    assert ui.current_screen in (UPGRADE_SCREEN, GAME_OVER_SCREEN)
