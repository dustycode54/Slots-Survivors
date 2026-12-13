import os

import pytest

# Use pygame's "dummy" video driver so tests run without opening a real window
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")   # and no sound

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
    PULL_ACTION,
    QUIT_ACTION,
    RESTART_ACTION,
    RESTART_BUTTON_RECT,
    START_ACTION,
    START_BUTTON_RECT,
    TITLE_QUIT_BUTTON_RECT,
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


def test_empty_chest_shows_continue(ui):
    # Nothing came out of the chest: just a Continue button
    from src.upgrades import UPGRADES
    ui.set_screen(UPGRADE_SCREEN)
    ui.set_chest([], [])
    assert ui.empty_chest_text == "No upgrades left to unlock."
    assert ui.handle_event(click(CONTINUE_BUTTON_RECT.center)) == CONTINUE_ACTION
    assert ui.handle_event(key(pygame.K_RETURN)) == CONTINUE_ACTION
    ui.draw()
    ui.set_chest([], [UPGRADES["insurance"]])   # only insurance was left, and it didn't come up
    assert "empty" in ui.empty_chest_text
    assert ui.clickables() == [(CONTINUE_BUTTON_RECT, CONTINUE_ACTION)]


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
    # SlotGame, slot machine and upgrades, driven only by clicks the UI reports.
    from src.slot_machine import play_spin
    from src.ui import CHEST_RECT, ROULETTE_REVEAL_TIME
    from src.upgrades import UPGRADES, available_upgrades
    now = fake_clock(ui)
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
            if game.State == "Pick Upgrade":
                # Not insurance, so the next missed quota really ends the run
                offers = [UPGRADES["lucky_sevens"], UPGRADES["bell_ringer"], UPGRADES["diamond_mine"]]
                ui.set_chest(offers, available_upgrades(game.OwnedUpgrades))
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
    do(ui.handle_event(click(CHEST_RECT.center)))       # opens the chest...
    now[0] += ROULETTE_REVEAL_TIME * 1000               # ...and once the upgrades are revealed
    do(ui.handle_event(click(ui.offer_cards()[0][1].center)))  # take the first one
    assert ui.current_screen == PLAYING_SCREEN
    assert "lucky_sevens" in game.OwnedUpgrades
    game.PlayerStats["Target Score"] = 10**9
    while ui.current_screen == PLAYING_SCREEN:
        do(ui.handle_event(click(LEVER_RECT.center)))
    assert ui.current_screen == GAME_OVER_SCREEN
    do(ui.handle_event(click(RESTART_BUTTON_RECT.center)))
    assert ui.current_screen == PLAYING_SCREEN
    assert seen == set(SCREENS)
    assert ui.handle_event(key(pygame.K_ESCAPE)) == QUIT_ACTION


# ----- T6.3: reel spin --------------------------------------------------------

from src.ui import RESULT_HOLD_TIME


def fake_clock(ui):
    """Make the UI read the time from a list we control: now[0] is in milliseconds."""
    now = [0]
    ui.get_time = lambda: now[0]
    return now


def test_start_spin_spins_until_the_reels_stop(ui):
    now = fake_clock(ui)
    ui.set_screen(PLAYING_SCREEN)
    ui.start_spin(["seven", "bell", "lemon"])
    assert ui.spin_result == ["seven", "bell", "lemon"]
    assert ui.is_spinning()
    now[0] = ui.reel_spin.duration * 1000 - 1
    assert ui.is_spinning()
    now[0] += 2
    assert not ui.is_spinning()


def test_lever_ignored_while_reels_spin(ui):
    now = fake_clock(ui)
    ui.set_screen(PLAYING_SCREEN)
    ui.start_spin(["seven", "bell", "lemon"])
    assert ui.handle_event(click(LEVER_RECT.center)) is None
    assert ui.handle_event(key(pygame.K_SPACE)) is None
    assert ui.handle_event(key(pygame.K_ESCAPE)) == QUIT_ACTION  # quitting still works
    now[0] = ui.reel_spin.duration * 1000 + 1
    assert ui.handle_event(key(pygame.K_SPACE)) == PULL_ACTION


def test_hud_and_screen_wait_for_the_reels(ui):
    now = fake_clock(ui)
    ui.set_screen(PLAYING_SCREEN)
    before = dict(PLACEHOLDER_PLAYER_STATS)
    after = dict(PLACEHOLDER_PLAYER_STATS, **{"Pulls Left": 0, "Round Points": 300})
    ui.set_player_stats(before)

    # The main loop pulls the last lever of the round and reports the outcome right away
    ui.start_spin(["seven", "seven", "seven"])
    duration_ms = ui.reel_spin.duration * 1000
    ui.set_player_stats(after)
    ui.sync_with_game_state("Pick Upgrade")
    for ms in (0, 200, duration_ms / 2):   # the lever swinging, then the reels mid-spin
        now[0] = ms
        ui.draw()
    assert ui.player_stats == before          # the score isn't given away mid-spin
    assert ui.current_screen == PLAYING_SCREEN

    now[0] = duration_ms + 1                  # reels stopped: the HUD catches up
    ui.draw()
    assert ui.player_stats == after
    assert ui.current_screen == PLAYING_SCREEN  # the result stays on screen for a moment

    now[0] = duration_ms + RESULT_HOLD_TIME * 1000 + 1
    ui.draw()
    assert ui.current_screen == UPGRADE_SCREEN
    assert not ui.is_spinning()


def test_set_spin_result_ends_a_spin_at_once(ui):
    fake_clock(ui)
    ui.set_screen(PLAYING_SCREEN)
    ui.start_spin(["seven", "bell", "lemon"])
    stats = dict(PLACEHOLDER_PLAYER_STATS, Round=5)
    ui.set_player_stats(stats)
    ui.set_spin_result(["cherry", "cherry", "cherry"])
    assert not ui.is_spinning()
    assert ui.spin_result == ["cherry", "cherry", "cherry"]
    assert ui.player_stats == stats


def test_insurance_badge_waits_for_the_reels(ui):
    # On the last pull insurance gets used up, but the badge stays until the reels stop
    now = fake_clock(ui)
    ui.set_screen(PLAYING_SCREEN)
    ui.set_insurance(True)
    ui.start_spin(["seven", "bell", "lemon"])
    ui.set_insurance(False)
    now[0] = 500
    ui.draw()
    assert ui.insurance
    now[0] = ui.reel_spin.duration * 1000
    ui.draw()   # fading away
    assert not ui.insurance


# ----- Upgrade chest -----------------------------------------------------------

from src.ui import (
    CHEST_RECT,
    CLAIM_UPGRADE_ACTION,
    ROULETTE_REVEAL_TIME,
    ROULETTE_START_TIME,
)
from src.upgrades import UPGRADES, available_upgrades


def test_set_chest_validation(ui):
    contents = available_upgrades(set())
    with pytest.raises(ValueError, match="description"):
        ui.set_chest([{"id": "x", "name": "X"}], contents)
    with pytest.raises(ValueError, match="contents"):
        ui.set_chest([UPGRADES["insurance"]], [UPGRADES["bell_ringer"]])
    with pytest.raises(ValueError, match="different"):
        ui.set_chest([UPGRADES["bell_ringer"], UPGRADES["bell_ringer"]], contents)
    with pytest.raises(ValueError, match="At most"):
        ui.set_chest(contents[:4], contents)


def test_opening_the_chest_then_picking_an_upgrade(ui):
    now = fake_clock(ui)
    ui.set_screen(UPGRADE_SCREEN)
    offers = [UPGRADES["bell_ringer"], UPGRADES["insurance"], UPGRADES["wild_card"]]
    ui.set_chest(offers, available_upgrades(set()))
    ui.draw()
    assert ui.handle_event(click(CHEST_RECT.center)) is None   # opening isn't reported
    assert ui.chest_time() == 0

    # Nothing to do while the strip spins
    for ms in (500, ROULETTE_START_TIME * 1000 + 500):   # the lock rattling, then the strip racing past
        now[0] = ms
        ui.draw()
    assert ui.handle_event(key(pygame.K_RETURN)) is None
    assert ui.handle_event(key(pygame.K_2)) is None
    assert ui.handle_event(click(CHEST_RECT.center)) is None
    assert ui.chest.opened_ms == 0   # clicking it again doesn't start it over

    now[0] = (ROULETTE_REVEAL_TIME - 0.05) * 1000   # the strip has stopped: an offer under each marker
    for x, (_, rect) in zip(ui.chest_markers(), ui.offer_cards(), strict=True):
        assert rect.left < x < rect.right

    now[0] = ROULETTE_REVEAL_TIME * 1000
    ui.draw()
    cards = ui.offer_cards()
    assert [offer["id"] for offer, _ in cards] == ["bell_ringer", "insurance", "wild_card"]
    assert ui.handle_event(click(cards[0][1].center)) == (CLAIM_UPGRADE_ACTION, "bell_ringer")
    assert ui.handle_event(key(pygame.K_2)) == (CLAIM_UPGRADE_ACTION, "insurance")
    assert ui.handle_event(key(pygame.K_RETURN)) is None   # Enter can't choose between three

    now[0] += 1000   # the strip has slid over to center the three cards
    ui.draw()
    left, middle, right = [rect for _, rect in ui.offer_cards()]
    assert middle.centerx == WINDOW_WIDTH // 2
    assert ui.handle_event(click(right.center)) == (CLAIM_UPGRADE_ACTION, "wild_card")

    # With only one upgrade left, Enter takes it
    ui.set_chest([UPGRADES["fruit_salad"]], [UPGRADES["fruit_salad"]])
    ui.open_chest()
    now[0] += ROULETTE_REVEAL_TIME * 1000
    ui.draw()
    assert ui.handle_event(key(pygame.K_RETURN)) == (CLAIM_UPGRADE_ACTION, "fruit_salad")


# Score breakdown under the machine

from src.slot_machine import explain_spin
from src.ui import breakdown_line_parts, breakdown_total_time


def test_breakdown_line_parts_read_like_the_math():
    group = explain_spin(["seven", "seven", "seven"], {"lucky_sevens"})["groups"][0]
    text = "".join(part for part, _ in breakdown_line_parts(group))
    assert text == "50 × 3  ×3 triple  ×2 Lucky Sevens  = 900"
    kinds = [kind for _, kind in breakdown_line_parts(group)]
    assert "match" in kinds and "upgrade" in kinds


def test_breakdown_line_for_a_lone_symbol_is_just_its_points():
    groups = explain_spin(["bell", "diamond", "lemon"])["groups"]
    assert [breakdown_line_parts(g) for g in groups] == [[("20", "base")], [("35", "base")], [("10", "base")]]


def test_breakdown_line_mentions_a_wild():
    group = explain_spin(["wild", "bell", "bell"], {"wild_card"})["groups"][0]
    assert breakdown_line_parts(group)[-1] == ("  (Wild = Bell)", "note")


def test_breakdown_shows_after_reels_stop_and_draws(ui):
    now = fake_clock(ui)
    ui.set_screen(PLAYING_SCREEN)
    breakdown = explain_spin(["cherry", "cherry", "lemon"], {"cherry_picker"})
    ui.start_spin(["cherry", "cherry", "lemon"], breakdown)
    duration_ms = ui.reel_spin.duration * 1000
    now[0] = duration_ms / 2
    assert ui.breakdown_time() is None          # nothing to explain mid-spin
    for extra in (0, 150, 500, 1000, 3000):     # lines appearing, reels flashing, total popping
        now[0] = duration_ms + extra
        ui.draw()
    assert ui.breakdown_time() > 0


def test_last_pull_holds_long_enough_to_read_the_breakdown(ui):
    now = fake_clock(ui)
    ui.set_screen(PLAYING_SCREEN)
    breakdown = explain_spin(["bell", "diamond", "lemon"])
    ui.start_spin(["bell", "diamond", "lemon"], breakdown)
    ui.sync_with_game_state("Pick Upgrade")
    duration_ms = ui.reel_spin.duration * 1000
    hold = ui.result_hold_time()
    assert hold > breakdown_total_time(3) >= RESULT_HOLD_TIME

    now[0] = duration_ms + RESULT_HOLD_TIME * 1000 + 1
    ui.draw()
    assert ui.current_screen == PLAYING_SCREEN  # still reading
    now[0] = duration_ms + hold * 1000 + 1
    ui.draw()
    assert ui.current_screen == UPGRADE_SCREEN
    assert ui.score_breakdown is None           # the next round starts clean


def test_spin_without_breakdown_explains_nothing(ui):
    fake_clock(ui)
    ui.set_screen(PLAYING_SCREEN)
    ui.start_spin(["seven", "bell", "lemon"])
    assert ui.score_breakdown is None
    assert ui.result_hold_time() == RESULT_HOLD_TIME
