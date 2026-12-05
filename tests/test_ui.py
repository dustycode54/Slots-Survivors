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


# ----- T3.4: input ---------------------------------------------------------

from src.ui import (
    CONTINUE_ACTION,
    CONTINUE_BUTTON_RECT,
    GAME_OVER_QUIT_BUTTON_RECT,
    MAX_UPGRADE_CARDS,
    PICK_UPGRADE_ACTION,
    PLACEHOLDER_UPGRADE_OFFERS,
    PULL_ACTION,
    QUIT_ACTION,
    RESTART_ACTION,
    RESTART_BUTTON_RECT,
    START_ACTION,
    START_BUTTON_RECT,
    TITLE_QUIT_BUTTON_RECT,
    upgrade_card_rects,
    wrap_text,
)


def click(pos, button=1):
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=pos, button=button)


def key(k):
    return pygame.event.Event(pygame.KEYDOWN, key=k)


def test_closing_window_reports_quit(ui):
    for screen in SCREENS:
        ui.set_screen(screen)
        assert ui.handle_event(pygame.event.Event(pygame.QUIT)) == QUIT_ACTION
        assert ui.handle_event(key(pygame.K_ESCAPE)) == QUIT_ACTION


def test_title_screen_input(ui):
    ui.set_screen(TITLE_SCREEN)
    assert ui.handle_event(click(START_BUTTON_RECT.center)) == START_ACTION
    assert ui.handle_event(click(TITLE_QUIT_BUTTON_RECT.center)) == QUIT_ACTION
    assert ui.handle_event(key(pygame.K_RETURN)) == START_ACTION
    assert ui.handle_event(click((5, 5))) is None  # empty space


def test_lever_click_and_space_pull(ui):
    ui.set_screen(PLAYING_SCREEN)
    assert ui.handle_event(click(LEVER_RECT.center)) == PULL_ACTION
    assert ui.handle_event(key(pygame.K_SPACE)) == PULL_ACTION
    assert ui.handle_event(click(reel_rects()[0].center)) is None  # reels aren't buttons


def test_only_left_click_counts(ui):
    ui.set_screen(PLAYING_SCREEN)
    assert ui.handle_event(click(LEVER_RECT.center, button=3)) is None


def test_buttons_only_work_on_their_own_screen(ui):
    ui.set_screen(PLAYING_SCREEN)
    assert ui.handle_event(click(START_BUTTON_RECT.center)) is None
    assert ui.handle_event(key(pygame.K_RETURN)) is None
    ui.set_screen(TITLE_SCREEN)
    assert ui.handle_event(click(LEVER_RECT.center)) is None


def test_upgrade_cards_click_and_number_keys(ui):
    ui.set_screen(UPGRADE_SCREEN)
    ui.set_upgrade_offers(PLACEHOLDER_UPGRADE_OFFERS)
    rects = upgrade_card_rects(len(PLACEHOLDER_UPGRADE_OFFERS))
    number_keys = (pygame.K_1, pygame.K_2, pygame.K_3)
    for offer, rect, number_key in zip(PLACEHOLDER_UPGRADE_OFFERS, rects, number_keys):
        expected = (PICK_UPGRADE_ACTION, offer["id"])
        assert ui.handle_event(click(rect.center)) == expected
        assert ui.handle_event(key(number_key)) == expected


def test_fewer_offers_than_cards(ui):
    ui.set_screen(UPGRADE_SCREEN)
    ui.set_upgrade_offers(PLACEHOLDER_UPGRADE_OFFERS[:1])
    assert ui.handle_event(key(pygame.K_1)) == (PICK_UPGRADE_ACTION, PLACEHOLDER_UPGRADE_OFFERS[0]["id"])
    assert ui.handle_event(key(pygame.K_2)) is None
    ui.draw()


def test_no_offers_shows_continue(ui):
    ui.set_screen(UPGRADE_SCREEN)
    ui.set_upgrade_offers([])
    assert ui.handle_event(click(CONTINUE_BUTTON_RECT.center)) == CONTINUE_ACTION
    assert ui.handle_event(key(pygame.K_RETURN)) == CONTINUE_ACTION
    assert ui.handle_event(key(pygame.K_1)) is None
    ui.draw()


def test_set_upgrade_offers_validation(ui):
    with pytest.raises(ValueError):
        ui.set_upgrade_offers(PLACEHOLDER_UPGRADE_OFFERS * 2)  # too many to fit
    with pytest.raises(ValueError, match="description"):
        ui.set_upgrade_offers([{"id": "x", "name": "X"}])


def test_upgrade_cards_fit_on_screen():
    window = pygame.Rect(0, 0, WINDOW_WIDTH, WINDOW_HEIGHT)
    for count in range(1, MAX_UPGRADE_CARDS + 1):
        rects = upgrade_card_rects(count)
        for rect in rects:
            assert window.contains(rect)
        for left, right in zip(rects, rects[1:]):
            assert left.right < right.left


def test_game_over_input(ui):
    ui.set_screen(GAME_OVER_SCREEN)
    assert ui.handle_event(click(RESTART_BUTTON_RECT.center)) == RESTART_ACTION
    assert ui.handle_event(click(GAME_OVER_QUIT_BUTTON_RECT.center)) == QUIT_ACTION
    assert ui.handle_event(key(pygame.K_r)) == RESTART_ACTION
    assert ui.handle_event(key(pygame.K_RETURN)) == RESTART_ACTION


def test_buttons_on_a_screen_dont_overlap(ui):
    for screen in SCREENS:
        ui.set_screen(screen)
        rects = [rect for rect, _ in ui.clickables()]
        for i, a in enumerate(rects):
            for b in rects[i + 1:]:
                assert not a.colliderect(b), screen


def test_hover_highlights_button(ui):
    ui.set_screen(TITLE_SCREEN)
    ui.draw()
    before = pygame.image.tobytes(ui.surface.subsurface(START_BUTTON_RECT), "RGB")
    ui.handle_event(pygame.event.Event(pygame.MOUSEMOTION, pos=START_BUTTON_RECT.center, rel=(0, 0), buttons=(0, 0, 0)))
    ui.draw()
    after = pygame.image.tobytes(ui.surface.subsurface(START_BUTTON_RECT), "RGB")
    assert before != after


def test_wrap_text(ui):
    font = ui.body_font
    lines = wrap_text("7s score triple instead of double, and appear slightly more often", font, 150)
    assert len(lines) > 1
    assert all(font.size(line)[0] <= 150 for line in lines)
    assert " ".join(lines) == "7s score triple instead of double, and appear slightly more often"
    assert wrap_text("", font, 150) == []


def test_click_through_a_whole_run(ui):
    # "Done when: you can click through every screen" - using the real
    # SlotGame and slot machine, driven only by clicks the UI reports.
    from src.slot_machine import play_spin
    game = SlotGame()
    seen = set()

    def sync():
        ui.set_player_stats(game.PlayerStats)
        ui.sync_with_game_state(game.State)
        ui.draw()
        seen.add(ui.current_screen)

    def do(action):
        if action in (START_ACTION, RESTART_ACTION):
            game.Reset()
        elif action == PULL_ACTION:
            results, points = play_spin(game.OwnedUpgrades)
            game.PullLever(points)
            ui.set_spin_result(results)
        elif isinstance(action, tuple):
            game.OwnedUpgrades.add(action[1])
            game.NextRound()
        sync()

    sync()
    do(ui.handle_event(click(START_BUTTON_RECT.center)))
    # Round 1: rig the score so we pass, then make sure the next round fails
    game.PlayerStats["Round Points"] = 1000
    while ui.current_screen == PLAYING_SCREEN:
        do(ui.handle_event(click(LEVER_RECT.center)))
    assert ui.current_screen == UPGRADE_SCREEN
    do(ui.handle_event(click(upgrade_card_rects(3)[0].center)))
    assert ui.current_screen == PLAYING_SCREEN
    game.PlayerStats["Target Score"] = 10**9
    while ui.current_screen == PLAYING_SCREEN:
        do(ui.handle_event(click(LEVER_RECT.center)))
    assert ui.current_screen == GAME_OVER_SCREEN
    do(ui.handle_event(click(RESTART_BUTTON_RECT.center)))
    assert ui.current_screen == PLAYING_SCREEN
    assert seen == set(SCREENS)
    assert ui.handle_event(key(pygame.K_ESCAPE)) == QUIT_ACTION
