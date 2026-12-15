# Slots Survivors
# Member 3 - Pygame Graphics & UI
#
# The UI keeps track of which screen is showing (title, gameplay, upgrade,
# game over), draws it, and reports what the player clicked or pressed.
# It does not run any game logic itself:
#
#   - The main loop tells it what to show: sync_with_game_state(),
#     set_spin_result(), set_player_stats() and set_chest().
#   - start_spin(results) spins the reels onto a new result, with a sound.
#     Until they stop, the HUD and screen changes wait, so the reels don't
#     give the result away.
#   - handle_event(event) turns a pygame event into an action such as "pull"
#     or ("claim_upgrade", "extra_pull"), and the main loop decides what to do.
#
# main.py runs the game loop that drives it:  python main.py

import math
import random
from pathlib import Path

import pygame

from src.upgrades import odds_among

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

MACHINE_COLOR = (150, 30, 45)
MACHINE_TRIM_COLOR = ACCENT_COLOR
REEL_WINDOW_COLOR = (10, 10, 15)
REEL_FACE_COLOR = (245, 240, 230)
REEL_FRAME_COLOR = (200, 200, 210)
SYMBOL_LABEL_COLOR = (90, 90, 100)
TRAY_COLOR = (90, 15, 25)
LEVER_METAL_COLOR = (170, 170, 180)
LEVER_KNOB_COLOR = (220, 30, 40)

HUD_BOX_COLOR = (35, 35, 50)
HUD_BORDER_COLOR = (70, 70, 90)
SUCCESS_COLOR = (80, 200, 110)
PROGRESS_BACK_COLOR = (40, 8, 14)

BUTTON_COLOR = (45, 45, 65)
BUTTON_HOVER_COLOR = (70, 70, 100)
CARD_COLOR = HUD_BOX_COLOR
CARD_HOVER_COLOR = (50, 50, 72)
LEVER_KNOB_HOVER_COLOR = (255, 70, 80)

# ---------------------------------------------------------------------------
# Slot machine layout (T3.2)
#
# The top of the gameplay screen (above MACHINE_RECT) is left free for the HUD.
# ---------------------------------------------------------------------------

NUM_REELS = 3
REEL_SIZE = 120
REEL_GAP = 20

MACHINE_RECT = pygame.Rect(120, 140, 500, 380)
MARQUEE_RECT = pygame.Rect(150, 160, 440, 50)
REEL_WINDOW_RECT = pygame.Rect(150, 230, 440, 180)
TRAY_RECT = pygame.Rect(170, 440, 400, 50)

# Lever parts, attached to the right side of the machine
LEVER_MOUNT_RECT = pygame.Rect(620, 305, 30, 60)
LEVER_PIVOT = (650, 335)
LEVER_TOP = (650, 200)
LEVER_KNOB_RADIUS = 20

# The clickable area of the lever (knob, stick and mount). Used by T3.4.
LEVER_RECT = pygame.Rect(620, 165, 60, 210)

# Shown on the reels until the game passes in a real spin result
PLACEHOLDER_SPIN_RESULT = ["seven", "seven", "cherry"]

# ---------------------------------------------------------------------------
# HUD layout (T3.3)
# ---------------------------------------------------------------------------

HUD_BOX_WIDTH = 170
HUD_BOX_HEIGHT = 90
HUD_BOX_GAP = 20
HUD_TOP = 25

# Progress toward the quota is drawn inside the machine's payout tray
QUOTA_BAR_RECT = TRAY_RECT.inflate(-20, -16)

# While the player has insurance, a badge shows it to the left of the machine.
# It pops in when they win it and swells and fades away when it saves them.
INSURANCE_BADGE_RECT = pygame.Rect(18, 264, 84, 112)
INSURANCE_POP_TIME = 0.35    # seconds
INSURANCE_LOST_TIME = 0.6

# The PlayerStats keys the HUD reads (from SlotGame in src/game_state.py)
HUD_STAT_KEYS = ("Round", "Pulls Allowed", "Pulls Left", "Round Points", "Total Points", "Target Score")

# Shown until the game passes in real stats: partway through round 2
PLACEHOLDER_PLAYER_STATS = {
    "Round": 2,
    "Pulls Allowed": 3,
    "Pulls Left": 2,
    "Round Points": 85,
    "Total Points": 235,
    "Target Score": 150,
}


def hud_box_rects(num_boxes=4, window_width=WINDOW_WIDTH):
    """Return the Rects for the HUD stat boxes, centered across the top."""
    total_width = num_boxes * HUD_BOX_WIDTH + (num_boxes - 1) * HUD_BOX_GAP
    start_x = (window_width - total_width) // 2
    return [
        pygame.Rect(start_x + i * (HUD_BOX_WIDTH + HUD_BOX_GAP), HUD_TOP, HUD_BOX_WIDTH, HUD_BOX_HEIGHT)
        for i in range(num_boxes)
    ]


def quota_progress(round_points, target_score):
    """How full the quota bar is, from 0.0 (nothing) to 1.0 (quota met)."""
    if target_score <= 0:
        return 1.0
    return max(0.0, min(1.0, round_points / target_score))


# ---------------------------------------------------------------------------
# Input: actions and buttons (T3.4)
# ---------------------------------------------------------------------------

# What handle_event() can report. Taking one of the upgrades in the chest is
# reported as a tuple: (CLAIM_UPGRADE_ACTION, upgrade_id)
START_ACTION = "start"
PULL_ACTION = "pull"
RESTART_ACTION = "restart"
QUIT_ACTION = "quit"
CONTINUE_ACTION = "continue"   # leave the upgrade screen when no upgrades are left
CLAIM_UPGRADE_ACTION = "claim_upgrade"
OPEN_CHEST_ACTION = "open_chest"   # handled inside the UI; never reported to the main loop


def centered_rect(width, height, center):
    rect = pygame.Rect(0, 0, width, height)
    rect.center = center
    return rect


BUTTON_WIDTH = 220
BUTTON_HEIGHT = 60

START_BUTTON_RECT = centered_rect(BUTTON_WIDTH, BUTTON_HEIGHT, (WINDOW_WIDTH // 2, 390))
TITLE_QUIT_BUTTON_RECT = centered_rect(BUTTON_WIDTH, BUTTON_HEIGHT, (WINDOW_WIDTH // 2, 470))
RESTART_BUTTON_RECT = centered_rect(BUTTON_WIDTH, BUTTON_HEIGHT, (WINDOW_WIDTH // 2 - 130, 420))
GAME_OVER_QUIT_BUTTON_RECT = centered_rect(BUTTON_WIDTH, BUTTON_HEIGHT, (WINDOW_WIDTH // 2 + 130, 420))
CONTINUE_BUTTON_RECT = centered_rect(BUTTON_WIDTH, BUTTON_HEIGHT, (WINDOW_WIDTH // 2, 380))

BUTTON_LABELS = {
    START_ACTION: "START",
    RESTART_ACTION: "RESTART",
    QUIT_ACTION: "QUIT",
    CONTINUE_ACTION: "CONTINUE",
}

# The keys an upgrade dictionary needs for the UI to draw it (see docs/interfaces.md)
UPGRADE_KEYS = ("id", "name", "description")


def wrap_text(text, font, max_width):
    """Split text into lines that each fit within max_width pixels."""
    lines = []
    current = ""
    for word in text.split():
        candidate = f"{current} {word}" if current else word
        if current and font.size(candidate)[0] > max_width:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return lines


def reel_rects(num_reels=NUM_REELS):
    """Return one Rect per reel, centered in the reel window, left to right."""
    total_width = num_reels * REEL_SIZE + (num_reels - 1) * REEL_GAP
    start_x = REEL_WINDOW_RECT.centerx - total_width // 2
    y = REEL_WINDOW_RECT.centery - REEL_SIZE // 2
    return [
        pygame.Rect(start_x + i * (REEL_SIZE + REEL_GAP), y, REEL_SIZE, REEL_SIZE)
        for i in range(num_reels)
    ]


# ---------------------------------------------------------------------------
# Symbols
#
# Each symbol is drawn with simple shapes plus a small text label. Every shape
# function takes the surface, a Rect to draw inside, and a font.
# ---------------------------------------------------------------------------

def draw_cherry(surface, rect, font):
    s = rect.height
    cx, cy = rect.center
    left = (int(cx - s * 0.17), int(cy + s * 0.12))
    right = (int(cx + s * 0.17), int(cy + s * 0.17))
    stem_top = (int(cx + s * 0.05), int(cy - s * 0.3))
    pygame.draw.line(surface, (40, 140, 50), left, stem_top, 4)
    pygame.draw.line(surface, (40, 140, 50), right, stem_top, 4)
    pygame.draw.circle(surface, (220, 30, 60), left, int(s * 0.16))
    pygame.draw.circle(surface, (220, 30, 60), right, int(s * 0.16))


def draw_lemon(surface, rect, font):
    s = rect.height
    lemon = pygame.Rect(0, 0, int(s * 0.7), int(s * 0.48))
    lemon.center = rect.center
    pygame.draw.ellipse(surface, (250, 220, 50), lemon)
    pygame.draw.ellipse(surface, (200, 160, 20), lemon, 3)


def draw_bell(surface, rect, font):
    s = rect.height
    cx, cy = rect.center
    gold, dark_gold = (240, 180, 40), (170, 120, 20)
    pygame.draw.circle(surface, dark_gold, (cx, int(cy - s * 0.32)), int(s * 0.06))
    pygame.draw.circle(surface, gold, (cx, int(cy - s * 0.08)), int(s * 0.22))
    pygame.draw.polygon(surface, gold, [
        (cx - s * 0.22, cy - s * 0.08),
        (cx + s * 0.22, cy - s * 0.08),
        (cx + s * 0.32, cy + s * 0.22),
        (cx - s * 0.32, cy + s * 0.22),
    ])
    pygame.draw.circle(surface, dark_gold, (cx, int(cy + s * 0.27)), int(s * 0.07))


def draw_diamond(surface, rect, font):
    s = rect.height
    cx, cy = rect.center
    points = [
        (cx - s * 0.2, cy - s * 0.25),
        (cx + s * 0.2, cy - s * 0.25),
        (cx + s * 0.34, cy - s * 0.08),
        (cx, cy + s * 0.32),
        (cx - s * 0.34, cy - s * 0.08),
    ]
    pygame.draw.polygon(surface, (80, 200, 255), points)
    pygame.draw.polygon(surface, (30, 120, 190), points, 3)
    pygame.draw.line(surface, (30, 120, 190), points[4], points[2], 2)


def draw_seven(surface, rect, font):
    shadow = font.render("7", True, (120, 20, 20))
    seven = font.render("7", True, (230, 40, 40))
    surface.blit(shadow, shadow.get_rect(center=(rect.centerx + 3, rect.centery + 3)))
    surface.blit(seven, seven.get_rect(center=rect.center))


def star_points(center, outer, inner, points=5):
    """Corners of a star centered on center, with its first point straight up."""
    cx, cy = center
    corners = []
    for i in range(points * 2):
        radius = outer if i % 2 == 0 else inner
        angle = math.pi * i / points - math.pi / 2
        corners.append((cx + radius * math.cos(angle), cy + radius * math.sin(angle)))
    return corners


def draw_wild(surface, rect, font):
    s = rect.height
    star = star_points(rect.center, s * 0.38, s * 0.17)
    pygame.draw.polygon(surface, (170, 70, 230), star)
    pygame.draw.polygon(surface, (255, 215, 0), star, 3)
    # A small shine so it reads as a gem-like star
    pygame.draw.circle(surface, (225, 180, 255), (int(rect.centerx - s * 0.06), int(rect.centery - s * 0.06)), max(2, int(s * 0.05)))


def draw_unknown_symbol(surface, rect, font):
    # Used for any symbol without a style, so a new symbol never crashes the UI
    mark = font.render("?", True, (150, 150, 150))
    surface.blit(mark, mark.get_rect(center=rect.center))


# Maps each symbol name to how it's drawn and the label shown under it
SYMBOL_STYLE = {
    "cherry":  {"draw": draw_cherry,  "label": "CHERRY"},
    "lemon":   {"draw": draw_lemon,   "label": "LEMON"},
    "bell":    {"draw": draw_bell,    "label": "BELL"},
    "diamond": {"draw": draw_diamond, "label": "DIAMOND"},
    "seven":   {"draw": draw_seven,   "label": "SEVEN"},
    "wild":    {"draw": draw_wild,    "label": "WILD"},
}

# Only on the reels with the Wild Card upgrade (same name as slot_machine.WILD)
WILD_SYMBOL = "wild"

# ---------------------------------------------------------------------------
# Lever pull animation (T6.3)
#
# Seen from the front, the lever swings towards the player and down past its
# pivot: the stick looks shorter while it points at us, and the knob looks
# bigger as it comes closer. It hits the bottom (which sets the reels going),
# rests there a moment, then a spring snaps it back up, a little past upright.
#
# Times are in seconds. An angle of 0 is upright, 90 points at the player.
# ---------------------------------------------------------------------------

LEVER_PULL_ANGLE = 140     # degrees the lever swings down when pulled
LEVER_PULL_TIME = 0.15     # yanking it down; the reels start as it hits the bottom
LEVER_HOLD_TIME = 0.08     # resting at the bottom
LEVER_RETURN_TIME = 0.45   # springing back up
LEVER_BOUNCE = 1.2         # how far the spring throws it past upright (0 = no bounce)
LEVER_NEAR_SCALE = 0.3     # how much bigger the knob looks pointing straight at the player
LEVER_STICK_WIDTH = 10
LEVER_KNOB_REACH = 10      # how far the knob's center sits beyond the end of the stick


def lever_angle(t):
    """How far down the lever is (in degrees) t seconds after the pull."""
    if t <= 0:
        return 0.0
    if t < LEVER_PULL_TIME:
        u = t / LEVER_PULL_TIME
        return LEVER_PULL_ANGLE * u * u          # speeding up as it's yanked down
    t -= LEVER_PULL_TIME
    if t < LEVER_HOLD_TIME:
        return float(LEVER_PULL_ANGLE)
    t -= LEVER_HOLD_TIME
    if t < LEVER_RETURN_TIME:
        # Fast at first, swinging a little past upright before settling back
        u = t / LEVER_RETURN_TIME - 1             # -1 at the bottom, 0 when back upright
        return LEVER_PULL_ANGLE * -((LEVER_BOUNCE + 1) * u ** 3 + LEVER_BOUNCE * u ** 2)
    return 0.0


def lever_geometry(angle):
    """Where to draw the lever when it's pulled down by angle degrees, seen from the front.

    Returns (stick_end, knob_center, knob_radius, stick_width). At 0 degrees
    this is the lever standing upright, exactly as LEVER_TOP describes it.
    """
    radians = math.radians(angle)
    upright = math.cos(radians)    # 1 pointing up, -1 pointing down
    nearness = math.sin(radians)   # 1 pointing straight at the player, below 0 tipped away
    stick_length = LEVER_PIVOT[1] - LEVER_TOP[1]
    pivot_x, pivot_y = LEVER_PIVOT

    stick_end = (pivot_x, round(pivot_y - stick_length * upright))
    knob_center = (pivot_x, round(pivot_y - (stick_length + LEVER_KNOB_REACH) * upright))
    knob_radius = round(LEVER_KNOB_RADIUS * (1 + LEVER_NEAR_SCALE * nearness))
    # The stick's middle is only half as close as the knob
    stick_width = round(LEVER_STICK_WIDTH * (1 + LEVER_NEAR_SCALE * nearness / 2))
    return stick_end, knob_center, knob_radius, stick_width


# ---------------------------------------------------------------------------
# Reel spin animation (T6.3)
#
# Each reel acts like a drum turning towards the player: symbols scroll down
# past the payline, blur at full speed, and squash and darken as they curve
# away at the top and bottom of the window. When the lever hits the bottom it
# jolts each reel back a little and sets it spinning, a moment after the one
# on its left; they stop one at a time from left to right. Each one slides
# just past its symbol and springs back onto it, like a mechanical reel
# catching on its brake.
#
# Reel positions are counted in symbols: 1.0 means one symbol has scrolled by.
# Times are in seconds.
# ---------------------------------------------------------------------------

SPIN_TOP_SPEED = 18.0      # symbols per second at full speed
SPIN_KICK = 0.15           # how far the reels jolt back when the lever hits the bottom
SPIN_KICK_TIME = 0.15
SPIN_START_GAP = 0.06      # each reel starts this much later than the one on its left
SPIN_SPEEDUP_TIME = 0.3    # from standing still to full speed
SPIN_FIRST_BRAKE = 0.65    # when the left reel starts to brake, after the reels start
SPIN_BRAKE_GAP = 0.3       # each reel brakes this much later than the one on its left
SPIN_BRAKE_TIME = 0.35     # from full speed to stopped
SPIN_OVERSHOOT = 0.15      # how far a reel slides past its symbol before springing back
SPIN_SETTLE_TIME = 0.18    # time to spring back onto the symbol
RESULT_HOLD_TIME = 0.9     # on a round's last pull, show the result this long before changing screens

# A payout jingle plays while the reels roll. It starts when the lever hits the
# bottom, together with the reels: it beeps while they spin at full speed and
# fades out as they brake, ending (1.71 s later) just as the last reel stops sliding.
SPIN_SOUND_PATH = Path(__file__).resolve().parent.parent / "docs" / "Sound effects" / "arcade-game-fruit-machine-payout-collect.mp3"

REEL_DRUM_RADIUS = 80      # pixels: a smaller drum curves more
REEL_SHADE = 0.55          # how dark the top and bottom of a spinning reel get (0 to 1)
MOTION_BLUR_TIME = 1 / 100 # how much movement is smeared into one frame

# ---------------------------------------------------------------------------
# Score breakdown
#
# Once the reels stop, the lines under the machine explain the score, one
# line per different symbol (see slot_machine.explain_spin), e.g.
#   [7][7][7]  50 x 3  x3 triple  x2 Lucky Sevens  = 900
# Each line slides in after the one above it and flashes the reels it's
# about, then the total pops up over the quota bar.
# ---------------------------------------------------------------------------

BREAKDOWN_TOP = MACHINE_RECT.bottom + 8
BREAKDOWN_LINE_HEIGHT = 22
BREAKDOWN_ICON_SIZE = 22
BREAKDOWN_FIRST_LINE = 0.1    # seconds after the reels stop
BREAKDOWN_LINE_GAP = 0.35     # between one line and the next
BREAKDOWN_SLIDE_TIME = 0.2    # each line slides and fades in this long
BREAKDOWN_FLASH_TIME = 0.45   # how long a line's reels flash
BREAKDOWN_READ_TIME = 1.0     # on a round's last pull, time to read the total before the screen changes
TOTAL_POP_TIME = 1.4          # the "+points" over the quota bar rises and fades this long
MATCH_NAMES = {2: "pair", 3: "triple"}

# What each part of a breakdown line is colored by
BREAKDOWN_COLORS = {
    "base": TEXT_COLOR,
    "match": SUCCESS_COLOR,
    "upgrade": ACCENT_COLOR,
    "total": TEXT_COLOR,
    "note": HINT_COLOR,
}


def breakdown_line_parts(group):
    """The text of one breakdown line, as (text, kind) pieces; kind picks the color.

    group is one of the groups from slot_machine.explain_spin.
    """
    parts = [(str(group["score"]), "base")]
    if group["score_upgrades"]:
        parts.append((f" ({', '.join(group['score_upgrades'])})", "upgrade"))
    if group["count"] > 1:
        parts.append((f" \u00d7 {group['count']}", "base"))
    if group["match"] > 1:
        parts.append((f"  \u00d7{group['match']} {MATCH_NAMES.get(group['count'], 'match')}", "match"))
    for name, amount in group["multipliers"]:
        parts.append((f"  \u00d7{amount} {name}", "upgrade"))
    if len(parts) > 1:
        parts.append((f"  = {group['points']}", "total"))   # a lone symbol's points need no sum
    if group["wild_reels"]:
        label = SYMBOL_STYLE.get(group["symbol"], {}).get("label", str(group["symbol"]).upper()).title()
        parts.append((f"  (Wild = {label})", "note"))
    return parts


def breakdown_line_times(num_lines):
    """When each breakdown line appears, in seconds after the reels stop."""
    return [BREAKDOWN_FIRST_LINE + i * BREAKDOWN_LINE_GAP for i in range(num_lines)]


def breakdown_total_time(num_lines):
    """When the total pops up, in seconds after the reels stop."""
    return BREAKDOWN_FIRST_LINE + num_lines * BREAKDOWN_LINE_GAP


def reel_brake_plan(reel_index):
    """Return (start_at, distance, brake_at) for one reel.

    start_at and brake_at are when it starts moving and starts braking, in
    seconds after the pull: each reel a little later than the one on its left.
    distance is the whole number of symbols the reel scrolls, so it lands
    exactly on a symbol.
    """
    speed = SPIN_TOP_SPEED
    # The reels start once the lever hits the bottom
    start_at = LEVER_PULL_TIME + reel_index * SPIN_START_GAP
    full_speed_at = start_at + SPIN_KICK_TIME + SPIN_SPEEDUP_TIME
    speedup_distance = speed * SPIN_SPEEDUP_TIME / 2
    brake_distance = speed * SPIN_BRAKE_TIME / 2

    wanted_brake_at = LEVER_PULL_TIME + SPIN_FIRST_BRAKE + reel_index * SPIN_BRAKE_GAP
    distance = round(speedup_distance + speed * (wanted_brake_at - full_speed_at)
                     + brake_distance - SPIN_OVERSHOOT)
    # Shift the brake slightly so the reel overshoots its symbol by exactly SPIN_OVERSHOOT
    brake_at = full_speed_at + (distance + SPIN_OVERSHOOT - brake_distance - speedup_distance) / speed
    return start_at, distance, brake_at


def reel_stop_time(brake_at):
    """When a reel that starts braking at brake_at has fully settled."""
    return brake_at + SPIN_BRAKE_TIME + SPIN_SETTLE_TIME


def reel_motion(t, start_at, distance, brake_at):
    """Return (position, speed) of a reel t seconds after the pull.

    Takes the reel's plan from reel_brake_plan(). The reel jolts back, speeds
    up, spins at full speed, brakes to a stop just past `distance`, then
    springs back to land exactly on it.
    """
    # Count time from when this reel starts moving
    t -= start_at
    brake_at -= start_at
    speed = SPIN_TOP_SPEED
    full_speed_at = SPIN_KICK_TIME + SPIN_SPEEDUP_TIME
    brake_end = brake_at + SPIN_BRAKE_TIME

    if t <= 0:
        return 0.0, 0.0
    if t < SPIN_KICK_TIME:
        # A quick jolt backwards and forwards again
        u = t / SPIN_KICK_TIME
        return (-SPIN_KICK * math.sin(math.pi * u) ** 2,
                -SPIN_KICK * math.pi / SPIN_KICK_TIME * math.sin(2 * math.pi * u))
    if t < full_speed_at:
        # Speeding up at a steady rate
        u = t - SPIN_KICK_TIME
        return speed * u * u / (2 * SPIN_SPEEDUP_TIME), speed * u / SPIN_SPEEDUP_TIME
    brake_position = speed * SPIN_SPEEDUP_TIME / 2 + speed * (brake_at - full_speed_at)
    if t < brake_at:
        # Full speed
        return speed * SPIN_SPEEDUP_TIME / 2 + speed * (t - full_speed_at), speed
    if t < brake_end:
        # Braking at a steady rate, sliding past the symbol
        u = t - brake_at
        return (brake_position + speed * u - speed * u * u / (2 * SPIN_BRAKE_TIME),
                speed * (1 - u / SPIN_BRAKE_TIME))
    if t < brake_end + SPIN_SETTLE_TIME:
        # Springing back onto the symbol (a smooth S-curve)
        u = (t - brake_end) / SPIN_SETTLE_TIME
        return (distance + SPIN_OVERSHOOT - SPIN_OVERSHOOT * (3 * u * u - 2 * u ** 3),
                -SPIN_OVERSHOOT * 6 * u * (1 - u) / SPIN_SETTLE_TIME)
    return float(distance), 0.0


def random_symbol(avoid=()):
    """A random symbol for the parts of a reel that scroll past, not one in avoid.

    Never the Wild symbol: it only shows up if the player owns the Wild Card.
    """
    return random.choice([symbol for symbol in SYMBOL_STYLE if symbol not in avoid and symbol != WILD_SYMBOL])


class ReelSpin:
    """The animation for one pull: every reel scrolls from its old symbol to its new one."""

    def __init__(self, old_symbols, new_symbols, start_ms):
        self.start_ms = start_ms
        # Per reel: (start_at, distance, brake_at) from reel_brake_plan()
        self.plans = [reel_brake_plan(reel) for reel in range(len(new_symbols))]
        # Per reel: the symbols on the drum, bottom to top. strip[1] is the old
        # symbol and strip[distance + 1] the new one; the extra symbol at each
        # end shows when the reel jolts back or slides past.
        self.strips = []
        for (_, distance, _), old, new in zip(self.plans, old_symbols, new_symbols):
            strip = [random_symbol(avoid=[old]), old]
            for _ in range(distance - 2):
                strip.append(random_symbol(avoid=[strip[-1]]))  # never the same symbol twice in a row
            strip.append(random_symbol(avoid=[strip[-1], new]))
            strip += [new, random_symbol(avoid=[new])]
            self.strips.append(strip)
        self.duration = max(reel_stop_time(brake_at) for _, _, brake_at in self.plans)
        self.sound_started = False   # the spin sound waits for the lever to hit the bottom

    def elapsed(self, now_ms):
        """Seconds since the lever was pulled."""
        return (now_ms - self.start_ms) / 1000

    def reel_is_moving(self, reel, t):
        return t < reel_stop_time(self.plans[reel][2])

    def reel_motion(self, reel, t):
        return reel_motion(t, *self.plans[reel])


# ---------------------------------------------------------------------------
# Upgrade chest
#
# After surviving a round the player opens a chest. Its lock rattles, the lid
# flies open, and a strip of upgrade cards races sideways under three markers
# (one for each upgrade in the chest), slows down and stops with one of the
# chest's upgrades under each marker. The player takes one of them.
#
# It's all timed to the chest sound. These times (seconds after the chest is
# opened) were measured from CHEST_SOUND_PATH, so if you swap the sound,
# measure them again. The markers are a card apart, so cards pass all of them
# at once: one card per tick of the sound.
# ---------------------------------------------------------------------------

CHEST_SOUND_PATH = Path(__file__).resolve().parent.parent / "docs" / "Sound effects" / "csgo-case-open.mp3"

CHEST_RATTLE_TIMES = (0.37, 0.425, 0.84, 0.95)  # the lock clicking
CHEST_OPEN_TIME = 1.35          # the loud clunk: the lid flies open
CHEST_LID_TIME = 0.12           # how long the lid takes to swing open
ROULETTE_START_TIME = 1.64      # the ticking starts, and the strip shoots off at full speed
ROULETTE_LAST_TICK = 6.75       # the last tick: the upgrades on offer reach the markers
ROULETTE_REVEAL_TIME = 7.92     # the closing fanfare: the upgrades on offer light up
ROULETTE_SLOWDOWN = 1.2         # how the strip loses speed (fitted to the ticks in the sound)
ROULETTE_CARDS = 34             # cards that pass each marker before the one it stops on: one per tick
ROULETTE_LANDING = (0.12, 0.66) # how far into its card each marker can stop (0 to 1)
ROULETTE_START_CARD = 3         # the card under the leftmost marker before the strip moves
ROULETTE_SETTLE_TIME = 0.3      # after the reveal, the strip slides so each marker points at the middle of its card
MAX_CHEST_OFFERS = 3            # how many upgrades fit side by side (CHEST_SIZE in src/upgrades.py)

ROULETTE_RECT = pygame.Rect(40, 135, 720, 190)
CHEST_CARD_WIDTH = 130
CHEST_CARD_HEIGHT = 160
CHEST_CARD_GAP = 15
CHEST_CARD_PITCH = CHEST_CARD_WIDTH + CHEST_CARD_GAP
CHEST_RECT = centered_rect(170, 120, (WINDOW_WIDTH // 2, 445))

CHEST_WOOD_COLOR = (140, 84, 42)
CHEST_WOOD_DARK_COLOR = (98, 56, 27)
CHEST_INSIDE_COLOR = (40, 22, 10)
CHEST_GOLD_DARK_COLOR = (185, 140, 20)
CHEST_LIGHT_COLOR = (255, 230, 150)


def roulette_plan(landing):
    """Return (distance, duration) for a strip that stops `landing` of the way into its last card.

    distance is how many cards the strip moves; duration is how long it takes,
    worked out so that card reaches the marker exactly on ROULETTE_LAST_TICK.
    """
    distance = ROULETTE_CARDS - 0.5 + landing   # it starts with each marker mid-card
    power = ROULETTE_SLOWDOWN + 1
    last_tick = ROULETTE_LAST_TICK - ROULETTE_START_TIME
    duration = last_tick / (1 - (landing / distance) ** (1 / power))
    return distance, duration


def roulette_position(t, distance, duration):
    """How many cards the strip has moved, t seconds after the chest was opened.

    It starts at full speed and slows down like a wheel left to spin out.
    """
    u = (t - ROULETTE_START_TIME) / duration
    if u <= 0:
        return 0.0
    if u >= 1:
        return float(distance)
    return distance * (1 - (1 - u) ** (ROULETTE_SLOWDOWN + 1))


def chest_rattle(t):
    """How far (in pixels) the chest is jolted sideways t seconds after opening, as the lock clicks."""
    offset = 0.0
    for click in CHEST_RATTLE_TIMES:
        since = t - click
        if 0 <= since < 0.25:
            offset += 6 * math.exp(-since / 0.05) * math.sin(2 * math.pi * 22 * since)
    return offset


def strip_weights(contents):
    """How often each upgrade in contents shows up on the strip: as often as it comes out of a chest.

    Upgrades without a known rarity all show up equally often.
    """
    if not all(upgrade.get("rarity") in RARITY_STYLE for upgrade in contents):
        return [1] * len(contents)
    odds = odds_among(contents)
    return [odds[upgrade["id"]] for upgrade in contents]


class Chest:
    """This round's chest: the upgrades on offer, and the strip of cards that spins under the markers."""

    def __init__(self, offers, contents, rng=random):
        self.offers = offers
        self.landing = rng.uniform(*ROULETTE_LANDING)
        self.distance, self.duration = roulette_plan(self.landing)
        # The offers sit side by side on the strip, and it stops with one
        # under each marker: the first offer under the leftmost marker.
        self.first_offer = ROULETTE_START_CARD + ROULETTE_CARDS
        placed = {self.first_offer + number: offer for number, offer in enumerate(offers)}
        # Left to right. The other cards are random picks from what the chest
        # could have held, never the same as the card beside them. Rare
        # upgrades show up on the strip as rarely as they come out of a chest.
        weights = strip_weights(contents)
        self.cards = []
        for index in range(self.first_offer + len(offers) + 3):
            if index in placed:
                self.cards.append(placed[index])
                continue
            neighbors = [self.cards[-1]["id"]] if self.cards else []
            if index + 1 in placed:
                neighbors.append(placed[index + 1]["id"])
            options = [(card, weight) for card, weight in zip(contents, weights)
                       if card["id"] not in neighbors] or list(zip(contents, weights))
            cards, card_weights = zip(*options)
            self.cards.append(rng.choices(cards, weights=card_weights)[0])
        self.opened_ms = None   # when the player opened it (get_time() milliseconds)

    def offer_indices(self):
        """Where the upgrades on offer are on the strip (card numbers, left to right)."""
        return range(self.first_offer, self.first_offer + len(self.offers))

    def marker_offsets(self):
        """Where the markers are, in cards from the middle of the strip: one for each offer, a card apart."""
        return [number - (len(self.offers) - 1) / 2 for number in range(len(self.offers))]

    def position(self, t):
        """Which card is in the middle of the strip t seconds after opening: 3.5 means the middle of card 3.

        The leftmost marker starts in the middle of card ROULETTE_START_CARD
        and stops on the first offer. Once the offers are revealed, the strip
        slides a little so each marker points at the middle of its card.
        """
        leftmost = ROULETTE_START_CARD + 0.5 + roulette_position(t, self.distance, self.duration)
        stopped = leftmost - self.marker_offsets()[0]
        if t <= ROULETTE_REVEAL_TIME:
            return stopped
        centered = self.first_offer + len(self.offers) / 2
        settle = min(1.0, (t - ROULETTE_REVEAL_TIME) / ROULETTE_SETTLE_TIME)
        return stopped + (centered - stopped) * (1 - (1 - settle) ** 3)


# ----- upgrade card icons ---------------------------------------------------

def draw_lever_icon(surface, rect, font):
    # Extra Pull: a little lever with "+1"
    s = rect.height
    pivot = (int(rect.centerx + s * 0.12), int(rect.centery + s * 0.28))
    top = (pivot[0], int(rect.centery - s * 0.22))
    pygame.draw.line(surface, LEVER_METAL_COLOR, pivot, top, max(3, int(s * 0.07)))
    pygame.draw.circle(surface, (120, 120, 130), pivot, int(s * 0.09))
    pygame.draw.circle(surface, LEVER_KNOB_COLOR, (top[0], top[1] - int(s * 0.05)), int(s * 0.13))
    plus = font.render("+1", True, (120, 200, 255))
    scale = s * 0.45 / plus.get_height()
    plus = pygame.transform.smoothscale(plus, (round(plus.get_width() * scale), round(plus.get_height() * scale)))
    surface.blit(plus, plus.get_rect(center=(int(rect.centerx - s * 0.2), rect.centery)))


def draw_shield(surface, rect, font):
    # Insurance: a shield with a tick on it
    s = rect.height
    cx, cy = rect.center
    shield = [
        (cx - s * 0.3, cy - s * 0.3), (cx, cy - s * 0.38), (cx + s * 0.3, cy - s * 0.3),
        (cx + s * 0.27, cy + s * 0.05), (cx, cy + s * 0.38), (cx - s * 0.27, cy + s * 0.05),
    ]
    pygame.draw.polygon(surface, (110, 130, 230), shield)
    pygame.draw.polygon(surface, (200, 210, 255), shield, 3)
    tick = [(cx - s * 0.13, cy), (cx - s * 0.03, cy + s * 0.11), (cx + s * 0.15, cy - s * 0.12)]
    pygame.draw.lines(surface, (255, 255, 255), False, tick, max(3, int(s * 0.06)))


def draw_seven_halo(surface, rect, font):
    # Seventh Heaven: a seven with a halo above it
    s = rect.height
    halo = pygame.Rect(0, 0, int(s * 0.42), int(s * 0.12))
    halo.center = (rect.centerx, int(rect.top + s * 0.1))
    pygame.draw.ellipse(surface, (255, 230, 120), halo, 3)
    draw_seven(surface, rect.move(0, int(s * 0.08)), font)


def draw_fruit_salad(surface, rect, font):
    # Fruit Salad: a cherry and a lemon side by side
    s = rect.height
    small = pygame.Rect(0, 0, int(s * 0.75), int(s * 0.75))
    small.center = (int(rect.centerx - s * 0.22), rect.centery)
    draw_cherry(surface, small, font)
    small.center = (int(rect.centerx + s * 0.24), rect.centery)
    draw_lemon(surface, small, font)


# The icon on each upgrade's card
UPGRADE_STYLE = {
    "extra_pull":     {"icon": draw_lever_icon},
    "lucky_sevens":   {"icon": draw_seven},
    "diamond_mine":   {"icon": draw_diamond},
    "cherry_picker":  {"icon": draw_cherry},
    "lemonade_stand": {"icon": draw_lemon},
    "insurance":      {"icon": draw_shield},
    "wild_card":      {"icon": draw_wild},
    "bell_ringer":    {"icon": draw_bell},
    "seventh_heaven": {"icon": draw_seven_halo},
    "fruit_salad":    {"icon": draw_fruit_salad},
}
# Any upgrade without a style above, so a new upgrade never crashes the UI
DEFAULT_UPGRADE_STYLE = {"icon": draw_unknown_symbol}

# Each card's bottom edge shows how rare the upgrade is (see RARITY_WEIGHTS in src/upgrades.py)
RARITY_STYLE = {
    "common":    {"name": "Common",    "color": (75, 105, 255)},
    "uncommon":  {"name": "Uncommon",  "color": (136, 71, 255)},
    "rare":      {"name": "Rare",      "color": (211, 44, 230)},
    "legendary": {"name": "Legendary", "color": ACCENT_COLOR},
}
DEFAULT_RARITY_STYLE = {"name": "", "color": HUD_BORDER_COLOR}


def rarity_style(upgrade):
    return RARITY_STYLE.get(upgrade.get("rarity"), DEFAULT_RARITY_STYLE)


def draw_chest(surface, rect, lid_open=0.0, glow=0.0):
    """Draw a treasure chest in rect.

    lid_open is 0 for shut and 1 for thrown open; glow (0 to 1) is how bright
    the light pouring out of it is.
    """
    x, y, w, h = rect
    lid_height = round(h * 0.42)
    body = pygame.Rect(x, y + lid_height, w, h - lid_height)
    band_width = max(8, w // 14)
    band_xs = (x + w // 8, x + w - w // 8 - band_width)

    if lid_open > 0:
        # Light pouring out of the chest
        if glow > 0:
            light = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
            cx = rect.centerx
            for spread, reach, alpha in ((0.55, 1.6, 70), (0.35, 1.9, 90), (0.15, 2.1, 110)):
                pygame.draw.polygon(light, (*CHEST_LIGHT_COLOR, int(alpha * glow)), [
                    (cx - w * 0.42, body.top), (cx + w * 0.42, body.top),
                    (cx + w * spread * 1.6, body.top - h * reach), (cx - w * spread * 1.6, body.top - h * reach),
                ])
            surface.blit(light, (0, 0))
        # The underside of the lid, tipped back behind the chest
        back = round(lid_height * 0.8 * lid_open)
        lid_back = [(x, body.top), (x + w, body.top), (x + w - 10, body.top - back), (x + 10, body.top - back)]
        pygame.draw.polygon(surface, CHEST_WOOD_DARK_COLOR, lid_back)
        pygame.draw.polygon(surface, CHEST_GOLD_DARK_COLOR, lid_back, 3)
        # The dark inside of the chest
        pygame.draw.rect(surface, CHEST_INSIDE_COLOR, (x + 6, body.top - 5, w - 12, 12), border_radius=4)

    # The body: planks with gold bands
    pygame.draw.rect(surface, CHEST_WOOD_COLOR, body, border_bottom_left_radius=10, border_bottom_right_radius=10)
    for plank_y in (body.top + body.height // 3, body.top + 2 * body.height // 3):
        pygame.draw.line(surface, CHEST_WOOD_DARK_COLOR, (x + 4, plank_y), (x + w - 5, plank_y), 2)
    for band_x in band_xs:
        pygame.draw.rect(surface, ACCENT_COLOR, (band_x, body.top, band_width, body.height))
    pygame.draw.rect(surface, CHEST_GOLD_DARK_COLOR, body, 3, border_bottom_left_radius=10, border_bottom_right_radius=10)

    if lid_open < 1:
        # The front of the lid, getting shorter as it tips back
        front = round(lid_height * (1 - lid_open))
        if front > 0:
            lid = pygame.Rect(x, body.top - front, w, front)
            radius = min(front, 26)
            pygame.draw.rect(surface, CHEST_WOOD_COLOR, lid, border_top_left_radius=radius, border_top_right_radius=radius)
            pygame.draw.line(surface, CHEST_WOOD_DARK_COLOR, (x + 6, lid.centery), (x + w - 7, lid.centery), 2)
            for band_x in band_xs:
                pygame.draw.rect(surface, ACCENT_COLOR, (band_x, lid.top + min(6, front // 3), band_width, front))
            pygame.draw.rect(surface, CHEST_GOLD_DARK_COLOR, lid, 3, border_top_left_radius=radius, border_top_right_radius=radius)
            pygame.draw.rect(surface, ACCENT_COLOR, (x, lid.bottom - 4, w, 6))

    # The lock, on the front edge
    lock = pygame.Rect(0, 0, w // 6, h // 4)
    lock.center = (rect.centerx, body.top + 6)
    pygame.draw.rect(surface, ACCENT_COLOR, lock, border_radius=4)
    pygame.draw.rect(surface, CHEST_GOLD_DARK_COLOR, lock, 2, border_radius=4)
    pygame.draw.circle(surface, CHEST_INSIDE_COLOR, (lock.centerx, lock.centery - 2), max(2, w // 40))
    pygame.draw.rect(surface, CHEST_INSIDE_COLOR, (lock.centerx - 1, lock.centery, 3, lock.height // 4))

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
        self.marquee_font = pygame.font.Font(None, 40)
        self.symbol_font = pygame.font.Font(None, 110)
        self.label_font = pygame.font.Font(None, 20)
        self.hud_label_font = pygame.font.Font(None, 22)
        self.hud_value_font = pygame.font.Font(None, 46)
        self.button_font = pygame.font.Font(None, 36)
        self.card_title_font = pygame.font.Font(None, 34)

        # The symbols currently showing on the reels
        self.spin_result = list(PLACEHOLDER_SPIN_RESULT)

        # The stats the HUD shows (same shape as SlotGame.PlayerStats)
        self.player_stats = dict(PLACEHOLDER_PLAYER_STATS)

        # The chest on the upgrade screen (a Chest), or None when it's empty
        self.chest = None
        self.empty_chest_text = "No upgrades left to unlock."
        self.card_name_font = pygame.font.Font(None, 24)
        self.icon_font = pygame.font.Font(None, 90)

        # Laid over the strip: its ends fade into the dark, and its corners are rounded
        fade_width = 110
        self.roulette_fades = []
        for flip in (False, True):
            fade = pygame.Surface((fade_width, ROULETTE_RECT.height), pygame.SRCALPHA)
            for x in range(fade_width):
                alpha = round(255 * (1 - x / fade_width) ** 1.5)
                pygame.draw.line(fade, (*REEL_WINDOW_COLOR, alpha), (x, 0), (x, ROULETTE_RECT.height))
            self.roulette_fades.append(pygame.transform.flip(fade, True, False) if flip else fade)
        self.roulette_corner_mask = pygame.Surface(ROULETTE_RECT.size, pygame.SRCALPHA)
        self.roulette_corner_mask.fill(BACKGROUND_COLOR)
        pygame.draw.rect(self.roulette_corner_mask, (0, 0, 0, 0), self.roulette_corner_mask.get_rect(), border_radius=12)
        self.roulette_shade = pygame.Surface(ROULETTE_RECT.size, pygame.SRCALPHA)

        # Sound effects by file path, loaded the first time they're needed (see load_sound)
        self.sounds = {}

        # Last known mouse position, used to highlight what's under the cursor
        self.mouse_pos = (-1, -1)

        # The spin animation running right now (a ReelSpin), or None. While it
        # runs, new stats and screen changes wait here until the reels stop.
        self.reel_spin = None
        self.pending_player_stats = None
        self.pending_screen = None
        self.pending_insurance = None
        self.get_time = pygame.time.get_ticks

        # How the last spin scored (from slot_machine.explain_spin), shown under
        # the machine once the reels stop at breakdown_ms; None when there's nothing to explain
        self.score_breakdown = None
        self.breakdown_ms = None
        self.breakdown_font = pygame.font.Font(None, 22)
        self.breakdown_symbol_font = pygame.font.Font(None, 26)
        self.total_pop_font = pygame.font.Font(None, 40)   # milliseconds; tests swap in a fake clock

        # Whether the player has insurance (the badge beside the machine), and when that last changed
        self.insurance = False
        self.insurance_changed_ms = None

        # Laid over a moving reel to give it the same rounded corners as a still one
        self.reel_corner_mask = pygame.Surface((REEL_SIZE, REEL_SIZE), pygame.SRCALPHA)
        self.reel_corner_mask.fill(REEL_FRAME_COLOR)
        pygame.draw.rect(self.reel_corner_mask, (0, 0, 0, 0), self.reel_corner_mask.get_rect(), border_radius=10)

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
        if screen_name != self.current_screen:
            self.score_breakdown = None   # a new round starts without the last spin's explanation
        self.current_screen = screen_name

    def sync_with_game_state(self, game_state):
        """Show the screen that matches a SlotGame.State value.

        While the reels are spinning, the change waits until they stop.
        """
        screen = screen_for_game_state(game_state)
        if self.is_spinning():
            self.pending_screen = screen
        else:
            self.set_screen(screen)

    # ----- slot machine data ------------------------------------------------

    def set_spin_result(self, results):
        """Show a spin result (a list of NUM_REELS symbol names) on the reels right away.

        Stops any spin that is still running.
        """
        if len(results) != NUM_REELS:
            raise ValueError(f"A spin result needs {NUM_REELS} symbols, got {len(results)}")
        self.finish_spin()
        self.spin_result = list(results)
        self.score_breakdown = None

    def start_spin(self, results, breakdown=None):
        """Spin the reels and land them on a spin result (a list of NUM_REELS symbol names).

        Call this when the lever is pulled. Until the reels stop, pulls are
        ignored and set_player_stats() / sync_with_game_state() are held back.
        breakdown (from slot_machine.explain_spin) explains the score once
        the reels stop; without one, no explanation is shown.
        """
        if len(results) != NUM_REELS:
            raise ValueError(f"A spin result needs {NUM_REELS} symbols, got {len(results)}")
        self.finish_spin()
        self.reel_spin = ReelSpin(self.spin_result, results, self.get_time())
        self.spin_result = list(results)
        self.score_breakdown = breakdown
        self.breakdown_ms = self.reel_spin.start_ms + self.reel_spin.duration * 1000

    def result_hold_time(self):
        """How long the result stays up after the last pull of a round, so the player can read it."""
        if not self.score_breakdown:
            return RESULT_HOLD_TIME
        lines = len(self.score_breakdown["groups"])
        return max(RESULT_HOLD_TIME, breakdown_total_time(lines) + BREAKDOWN_READ_TIME)

    def is_spinning(self):
        """True from start_spin() until the reels stop.

        On the last pull of a round it stays True for RESULT_HOLD_TIME longer,
        so the player sees where the reels landed before the screen changes.
        """
        if self.reel_spin is None:
            return False
        t = self.reel_spin.elapsed(self.get_time())
        if t < self.reel_spin.duration:
            return True

        # The reels have stopped: the HUD can show the new score now
        if self.pending_player_stats is not None:
            self.player_stats = self.pending_player_stats
            self.pending_player_stats = None
        if self.pending_insurance is not None:
            self.show_insurance(self.pending_insurance)
            self.pending_insurance = None
        changing_screen = self.pending_screen not in (None, self.current_screen)
        if changing_screen and t < self.reel_spin.duration + self.result_hold_time():
            return True
        self.finish_spin()
        return False

    def play_spin_sound_when_due(self):
        """Start the spin sound once the reels start rolling, when the lever hits the bottom.

        draw() calls this every frame.
        """
        spin = self.reel_spin
        if spin is None or spin.sound_started:
            return
        if LEVER_PULL_TIME <= spin.elapsed(self.get_time()) < spin.duration:
            spin.sound_started = True
            sound = self.load_sound(SPIN_SOUND_PATH)
            if sound is not None:
                sound.play()

    def finish_spin(self):
        """End the spin now and apply anything that was waiting for it."""
        spin = self.reel_spin
        if spin is not None and spin.sound_started and spin.elapsed(self.get_time()) < spin.duration:
            # The reels were stopped early, so their sound stops too
            sound = self.sounds.get(SPIN_SOUND_PATH)
            if sound is not None:
                sound.fadeout(100)
        if self.pending_player_stats is not None:
            self.player_stats = self.pending_player_stats
        if self.pending_insurance is not None:
            self.show_insurance(self.pending_insurance)
        if self.pending_screen is not None:
            self.set_screen(self.pending_screen)
        self.reel_spin = None
        self.pending_player_stats = None
        self.pending_insurance = None
        self.pending_screen = None

    def set_player_stats(self, player_stats):
        """Show a SlotGame.PlayerStats dictionary in the HUD.

        While the reels are spinning, the new stats wait until they stop.
        """
        missing = [key for key in HUD_STAT_KEYS if key not in player_stats]
        if missing:
            raise ValueError(f"player_stats is missing: {', '.join(missing)}")
        if self.is_spinning():
            self.pending_player_stats = dict(player_stats)
        else:
            self.player_stats = dict(player_stats)

    def set_insurance(self, has_insurance):
        """Show the insurance badge beside the machine while has_insurance is True.

        While the reels are spinning, the change waits until they stop, so
        insurance being used up doesn't give away a missed quota early.
        """
        if self.is_spinning():
            self.pending_insurance = bool(has_insurance)
        else:
            self.show_insurance(has_insurance)

    def show_insurance(self, has_insurance):
        if bool(has_insurance) != self.insurance:
            self.insurance = bool(has_insurance)
            self.insurance_changed_ms = self.get_time()   # starts the badge popping in or fading away

    # ----- upgrade chest ----------------------------------------------------

    def set_chest(self, offers, contents):
        """Put a chest on the upgrade screen holding offers: a list of different upgrade dictionaries.

        Once it's open, the player takes one of them (at most MAX_CHEST_OFFERS
        fit). contents are all the upgrades it could have held, offers
        included; they fill the spinning strip, rare ones less often. With no
        offers the chest is empty: the screen says so (or that no upgrades are
        left, if contents is empty too) and shows a Continue button instead.
        """
        if not offers:
            self.chest = None
            self.empty_chest_text = "This chest is empty. Better luck next round!" if contents else "No upgrades left to unlock."
            return
        if len(offers) > MAX_CHEST_OFFERS:
            raise ValueError(f"At most {MAX_CHEST_OFFERS} upgrades fit in a chest, got {len(offers)}")
        for upgrade in [*offers, *contents]:
            missing = [key for key in UPGRADE_KEYS if key not in upgrade]
            if missing:
                raise ValueError(f"Upgrade is missing: {', '.join(missing)}")
        offer_ids = [offer["id"] for offer in offers]
        if len(set(offer_ids)) != len(offer_ids):
            raise ValueError("The upgrades in a chest must all be different")
        content_ids = {upgrade["id"] for upgrade in contents}
        for upgrade_id in offer_ids:
            if upgrade_id not in content_ids:
                raise ValueError(f"The offer {upgrade_id!r} must be one of the chest's contents")
        self.chest = Chest([dict(offer) for offer in offers], [dict(upgrade) for upgrade in contents])

    def open_chest(self):
        """Start opening the chest, with its sound. Does nothing if it's empty or already open."""
        if self.chest is None or self.chest.opened_ms is not None:
            return
        sound = self.load_sound(CHEST_SOUND_PATH)
        if sound is not None:
            sound.play()
        self.chest.opened_ms = self.get_time()

    def chest_time(self):
        """Seconds since the chest was opened, or None if it's still shut (or there isn't one)."""
        if self.chest is None or self.chest.opened_ms is None:
            return None
        return (self.get_time() - self.chest.opened_ms) / 1000

    def chest_revealed(self):
        """True once the strip has stopped and the upgrades on offer have been revealed."""
        t = self.chest_time()
        return t is not None and t >= ROULETTE_REVEAL_TIME

    def chest_markers(self):
        """The x of each marker over the strip: one for each upgrade on offer, a card apart."""
        return [ROULETTE_RECT.centerx + round(offset * CHEST_CARD_PITCH) for offset in self.chest.marker_offsets()]

    def offer_cards(self):
        """(upgrade, Rect) for each upgrade on offer, where its card is on the strip right now."""
        position = self.chest.position(self.chest_time() or 0)
        return [(offer, self.chest_card_rect(index, position))
                for offer, index in zip(self.chest.offers, self.chest.offer_indices())]

    # ----- sound ------------------------------------------------------------

    def load_sound(self, path):
        """The sound in a file, loaded the first time it's needed. None without audio or the file."""
        if path not in self.sounds:
            self.sounds[path] = None
            if pygame.mixer.get_init():
                try:
                    self.sounds[path] = pygame.mixer.Sound(str(path))
                except (pygame.error, OSError):
                    pass   # no sound, but the game still works
        return self.sounds[path]

    # ----- input (T3.4) -----------------------------------------------------

    def clickables(self):
        """Return (Rect, action) pairs for everything clickable on the current screen."""
        if self.current_screen == TITLE_SCREEN:
            return [(START_BUTTON_RECT, START_ACTION), (TITLE_QUIT_BUTTON_RECT, QUIT_ACTION)]
        if self.current_screen == PLAYING_SCREEN:
            # The lever can't be pulled again until the reels stop
            return [] if self.is_spinning() else [(LEVER_RECT, PULL_ACTION)]
        if self.current_screen == UPGRADE_SCREEN:
            if self.chest is None:
                return [(CONTINUE_BUTTON_RECT, CONTINUE_ACTION)]
            if self.chest_time() is None:
                return [(CHEST_RECT, OPEN_CHEST_ACTION)]
            if self.chest_revealed():
                # Take one of the upgrades on offer by clicking its card
                return [(rect, (CLAIM_UPGRADE_ACTION, offer["id"])) for offer, rect in self.offer_cards()]
            return []   # the strip is still spinning
        if self.current_screen == GAME_OVER_SCREEN:
            return [(RESTART_BUTTON_RECT, RESTART_ACTION), (GAME_OVER_QUIT_BUTTON_RECT, QUIT_ACTION)]
        return []

    def handle_event(self, event):
        """Turn a pygame event into an action for the main loop, or None.

        Mouse: left-click a button, the chest, an upgrade card or the lever.
        Keys:  Space pulls the lever, Enter (or Space) starts / opens the
               chest / continues / restarts, 1-3 take an upgrade from the
               open chest, R restarts, Esc quits.
        Closing the window also reports QUIT_ACTION.

        Opening the chest is handled here and not reported: the main loop only
        hears about the upgrade the player takes.
        """
        if event.type == pygame.QUIT:
            return QUIT_ACTION

        if event.type == pygame.MOUSEMOTION:
            self.mouse_pos = event.pos
            return None

        action = None
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.mouse_pos = event.pos
            for rect, clicked in self.clickables():
                if rect.collidepoint(event.pos):
                    action = clicked
                    break
        elif event.type == pygame.KEYDOWN:
            action = self.action_for_key(event.key)

        if action == OPEN_CHEST_ACTION:
            self.open_chest()
            return None
        chest_sound = self.sounds.get(CHEST_SOUND_PATH)
        if isinstance(action, tuple) and action[0] == CLAIM_UPGRADE_ACTION and chest_sound is not None:
            chest_sound.fadeout(400)   # let the fanfare trail off as the next round starts
        return action

    def action_for_key(self, key):
        enter_keys = (pygame.K_RETURN, pygame.K_KP_ENTER)

        if key == pygame.K_ESCAPE:
            return QUIT_ACTION

        if self.current_screen == TITLE_SCREEN and key in enter_keys + (pygame.K_SPACE,):
            return START_ACTION

        if self.current_screen == PLAYING_SCREEN and key == pygame.K_SPACE and not self.is_spinning():
            return PULL_ACTION

        if self.current_screen == UPGRADE_SCREEN:
            actions = [action for _, action in self.clickables()]
            number_keys = (pygame.K_1, pygame.K_2, pygame.K_3)
            if self.chest_revealed() and key in number_keys:
                # Take the upgrade with that number, counting from the left
                number = number_keys.index(key)
                return actions[number] if number < len(actions) else None
            if key in enter_keys + (pygame.K_SPACE,) and len(actions) == 1:
                # Whatever the one thing to do on the screen is: open the chest,
                # carry on, or take the only upgrade on offer
                return actions[0]

        if self.current_screen == GAME_OVER_SCREEN and key in enter_keys + (pygame.K_r,):
            return RESTART_ACTION

        return None

    def is_hovered(self, rect):
        return rect.collidepoint(self.mouse_pos)

    # ----- drawing ----------------------------------------------------------

    def draw(self):
        """Clear the surface and draw the current screen."""
        self.is_spinning()  # once the reels stop, this applies the stats and screen they held back
        self.play_spin_sound_when_due()
        self.surface.fill(BACKGROUND_COLOR)
        self.draw_functions[self.current_screen]()

    def draw_text(self, text, font, color, center, surface=None):
        """Render text and blit it centered on the given (x, y) point (on the screen unless surface is given)."""
        label = font.render(text, True, color)
        (self.surface if surface is None else surface).blit(label, label.get_rect(center=center))

    def draw_button(self, rect, action):
        hovered = self.is_hovered(rect)
        pygame.draw.rect(self.surface, BUTTON_HOVER_COLOR if hovered else BUTTON_COLOR, rect, border_radius=12)
        pygame.draw.rect(self.surface, ACCENT_COLOR if hovered else HUD_BORDER_COLOR, rect, 3, border_radius=12)
        self.draw_text(BUTTON_LABELS[action], self.button_font, TEXT_COLOR, rect.center)

    def draw_buttons(self):
        for rect, action in self.clickables():
            self.draw_button(rect, action)

    def draw_title(self):
        center_x = self.surface.get_width() // 2
        self.draw_text("SLOTS SURVIVORS", self.title_font, ACCENT_COLOR, (center_x, 200))
        self.draw_text("Hit the quota. Survive the round.", self.body_font, TEXT_COLOR, (center_x, 270))
        self.draw_buttons()
        self.draw_text("Press Enter to start", self.label_font, HINT_COLOR, (center_x, 550))

    def draw_playing(self):
        self.draw_machine()
        self.draw_hud()
        self.draw_insurance_badge()
        self.draw_score_breakdown()
        if self.player_stats["Pulls Left"] > 0 and not self.is_spinning() and not self.score_breakdown:
            center_x = self.surface.get_width() // 2
            self.draw_text("Click the lever or press SPACE to pull", self.label_font, HINT_COLOR, (center_x, 560))

    # ----- HUD (T3.3) -------------------------------------------------------

    def draw_hud(self):
        """Draw the round, pulls left, score and quota, plus the quota bar."""
        stats = self.player_stats
        quota_met = stats["Round Points"] >= stats["Target Score"]
        last_pull = stats["Pulls Left"] <= 1

        boxes = [
            ("ROUND", str(stats["Round"]), TEXT_COLOR),
            ("PULLS LEFT", f"{stats['Pulls Left']} / {stats['Pulls Allowed']}",
             DANGER_COLOR if last_pull and not quota_met else TEXT_COLOR),
            ("SCORE", str(stats["Round Points"]), SUCCESS_COLOR if quota_met else TEXT_COLOR),
            ("QUOTA", str(stats["Target Score"]), ACCENT_COLOR),
        ]
        for (label, value, value_color), rect in zip(boxes, hud_box_rects(len(boxes))):
            self.draw_stat_box(rect, label, value, value_color)

        self.draw_quota_bar(stats["Round Points"], stats["Target Score"])

    def draw_insurance_badge(self):
        """The badge beside the machine while the player has insurance."""
        since = None if self.insurance_changed_ms is None else (self.get_time() - self.insurance_changed_ms) / 1000
        if self.insurance:
            scale, alpha = 1.0, 255
            if since is not None and since < INSURANCE_POP_TIME:
                # Pops in, overshooting a little before it settles
                u = since / INSURANCE_POP_TIME - 1
                scale = 0.5 + 0.5 * (1 + 2.70158 * u ** 3 + 1.70158 * u ** 2)
        else:
            if since is None or since >= INSURANCE_LOST_TIME:
                return
            # Just used up: it swells and fades away
            u = since / INSURANCE_LOST_TIME
            scale, alpha = 1 + 0.3 * u, round(255 * (1 - u))

        badge = pygame.Surface(INSURANCE_BADGE_RECT.size, pygame.SRCALPHA)
        rect = badge.get_rect()
        pygame.draw.rect(badge, HUD_BOX_COLOR, rect, border_radius=12)
        pygame.draw.rect(badge, RARITY_STYLE["legendary"]["color"], rect, 2, border_radius=12)
        draw_shield(badge, pygame.Rect(0, 6, rect.width, 74), self.icon_font)
        self.draw_text("INSURED", self.hud_label_font, ACCENT_COLOR, (rect.centerx, rect.bottom - 20), surface=badge)
        if scale != 1:
            badge = pygame.transform.smoothscale(badge, (round(rect.width * scale), round(rect.height * scale)))
        badge.set_alpha(alpha)
        self.surface.blit(badge, badge.get_rect(center=INSURANCE_BADGE_RECT.center))

    def draw_stat_box(self, rect, label, value, value_color):
        pygame.draw.rect(self.surface, HUD_BOX_COLOR, rect, border_radius=12)
        pygame.draw.rect(self.surface, HUD_BORDER_COLOR, rect, 2, border_radius=12)
        self.draw_text(label, self.hud_label_font, HINT_COLOR, (rect.centerx, rect.top + 22))
        self.draw_text(value, self.hud_value_font, value_color, (rect.centerx, rect.top + 58))

    def draw_quota_bar(self, round_points, target_score):
        """Fill a bar in the payout tray showing how close the score is to the quota."""
        progress = quota_progress(round_points, target_score)
        pygame.draw.rect(self.surface, PROGRESS_BACK_COLOR, QUOTA_BAR_RECT, border_radius=8)
        if progress > 0:
            filled = QUOTA_BAR_RECT.copy()
            filled.width = max(16, int(QUOTA_BAR_RECT.width * progress))
            color = SUCCESS_COLOR if progress >= 1 else ACCENT_COLOR
            pygame.draw.rect(self.surface, color, filled, border_radius=8)
        pygame.draw.rect(self.surface, MACHINE_TRIM_COLOR, QUOTA_BAR_RECT, 2, border_radius=8)

        text = f"{round_points} / {target_score}"
        # Dark outline behind the text so it reads on both the empty and filled bar
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            self.draw_text(text, self.body_font, REEL_WINDOW_COLOR,
                           (QUOTA_BAR_RECT.centerx + dx, QUOTA_BAR_RECT.centery + dy))
        self.draw_text(text, self.body_font, TEXT_COLOR, QUOTA_BAR_RECT.center)

    # ----- score breakdown --------------------------------------------------

    def breakdown_time(self):
        """Seconds since the reels stopped on the explained spin, or None before that."""
        if not self.score_breakdown or self.breakdown_ms is None:
            return None
        t = (self.get_time() - self.breakdown_ms) / 1000
        return t if t >= 0 else None

    def draw_score_breakdown(self):
        """Explain the last spin's score under the machine, one line at a time, then pop up the total."""
        t = self.breakdown_time()
        if t is None:
            return
        groups = self.score_breakdown["groups"]
        center_x = self.surface.get_width() // 2
        for i, (group, shown_at) in enumerate(zip(groups, breakdown_line_times(len(groups)))):
            since = t - shown_at
            if since < 0:
                break
            u = min(1.0, since / BREAKDOWN_SLIDE_TIME)
            ease = 1 - (1 - u) ** 3
            line = self.render_breakdown_line(group)
            line.set_alpha(round(255 * ease))
            y = BREAKDOWN_TOP + i * BREAKDOWN_LINE_HEIGHT + BREAKDOWN_LINE_HEIGHT // 2
            self.surface.blit(line, line.get_rect(center=(center_x - round(16 * (1 - ease)), y)))

        # The total rises out of the quota bar and fades
        since = t - breakdown_total_time(len(groups))
        if 0 <= since < TOTAL_POP_TIME:
            u = since / TOTAL_POP_TIME
            scale = 1 + 0.35 * math.exp(-since / 0.08) if since < 0.25 else 1.0
            label = self.total_pop_font.render(f"+{self.score_breakdown['total']}", True, ACCENT_COLOR)
            outline = self.total_pop_font.render(f"+{self.score_breakdown['total']}", True, REEL_WINDOW_COLOR)
            pop = pygame.Surface((label.get_width() + 4, label.get_height() + 4), pygame.SRCALPHA)
            for dx, dy in ((0, 2), (2, 0), (4, 2), (2, 4)):
                pop.blit(outline, (dx, dy))
            pop.blit(label, (2, 2))
            if scale != 1:
                pop = pygame.transform.smoothscale(pop, (round(pop.get_width() * scale), round(pop.get_height() * scale)))
            pop.set_alpha(round(255 * min(1.0, 3 * (1 - u))))
            y = QUOTA_BAR_RECT.top - 14 - round(24 * (1 - (1 - u) ** 2))
            self.surface.blit(pop, pop.get_rect(center=(QUOTA_BAR_RECT.centerx, y)))

    def render_breakdown_line(self, group):
        """One breakdown line on its own surface: the group's symbols, then its colored math."""
        icon = BREAKDOWN_ICON_SIZE
        pieces = [self.breakdown_font.render(text, True, BREAKDOWN_COLORS[kind]) for text, kind in breakdown_line_parts(group)]
        icons_width = group["count"] * (icon + 2) + 8
        width = icons_width + sum(piece.get_width() for piece in pieces)
        line = pygame.Surface((width, BREAKDOWN_LINE_HEIGHT), pygame.SRCALPHA)
        for n, reel in enumerate(group["reels"]):
            symbol = WILD_SYMBOL if reel in group["wild_reels"] else group["symbol"]
            style = SYMBOL_STYLE.get(symbol)
            draw_shape = style["draw"] if style else draw_unknown_symbol
            draw_shape(line, pygame.Rect(n * (icon + 2), (BREAKDOWN_LINE_HEIGHT - icon) // 2, icon, icon),
                       self.breakdown_symbol_font)
        x = icons_width
        for piece in pieces:
            line.blit(piece, (x, (BREAKDOWN_LINE_HEIGHT - piece.get_height()) // 2 + 1))
            x += piece.get_width()
        return line

    def draw_reel_flashes(self):
        """As each breakdown line appears, flash a frame around the reels it's about."""
        t = self.breakdown_time()
        if t is None:
            return
        groups = self.score_breakdown["groups"]
        rects = reel_rects(len(self.spin_result))
        for group, shown_at in zip(groups, breakdown_line_times(len(groups))):
            since = t - shown_at
            if not 0 <= since < BREAKDOWN_FLASH_TIME:
                continue
            fade = 1 - since / BREAKDOWN_FLASH_TIME
            color = SUCCESS_COLOR if group["count"] > 1 else ACCENT_COLOR
            for reel in group["reels"]:
                frame = rects[reel].inflate(14, 14)
                glow = pygame.Surface(frame.size, pygame.SRCALPHA)
                pygame.draw.rect(glow, (*color, round(255 * fade)), glow.get_rect(), 4, border_radius=14)
                self.surface.blit(glow, frame)

    # ----- slot machine (T3.2) ----------------------------------------------

    def draw_machine(self):
        """Draw the whole slot machine: body, reels with symbols, and lever."""
        self.draw_machine_body()
        self.draw_reels()
        self.draw_lever()

    def draw_machine_body(self):
        pygame.draw.rect(self.surface, MACHINE_COLOR, MACHINE_RECT, border_radius=24)
        pygame.draw.rect(self.surface, MACHINE_TRIM_COLOR, MACHINE_RECT, 4, border_radius=24)

        # Sign across the top
        pygame.draw.rect(self.surface, REEL_WINDOW_COLOR, MARQUEE_RECT, border_radius=10)
        pygame.draw.rect(self.surface, MACHINE_TRIM_COLOR, MARQUEE_RECT, 2, border_radius=10)
        self.draw_text("SLOTS SURVIVORS", self.marquee_font, ACCENT_COLOR, MARQUEE_RECT.center)

        # Dark window the reels sit in
        pygame.draw.rect(self.surface, REEL_WINDOW_COLOR, REEL_WINDOW_RECT, border_radius=12)

        # Payline markers: small gold arrows pointing at the reels
        left_x, right_x = REEL_WINDOW_RECT.left, REEL_WINDOW_RECT.right
        y = REEL_WINDOW_RECT.centery
        pygame.draw.polygon(self.surface, ACCENT_COLOR, [(left_x + 4, y - 10), (left_x + 4, y + 10), (left_x + 16, y)])
        pygame.draw.polygon(self.surface, ACCENT_COLOR, [(right_x - 4, y - 10), (right_x - 4, y + 10), (right_x - 16, y)])

        # Payout tray at the bottom
        pygame.draw.rect(self.surface, TRAY_COLOR, TRAY_RECT, border_radius=10)

    def draw_reels(self):
        spin = self.reel_spin
        t = spin.elapsed(self.get_time()) if spin else 0
        for reel, (symbol, rect) in enumerate(zip(self.spin_result, reel_rects(len(self.spin_result)))):
            pygame.draw.rect(self.surface, REEL_FRAME_COLOR, rect.inflate(10, 10), border_radius=12)
            if spin and spin.reel_is_moving(reel, t):
                position, speed = spin.reel_motion(reel, t)
                self.draw_spinning_reel(rect, spin.strips[reel], position, speed)
            else:
                pygame.draw.rect(self.surface, REEL_FACE_COLOR, rect, border_radius=10)
                self.draw_symbol(symbol, rect)
        self.draw_reel_flashes()

    def draw_spinning_reel(self, rect, strip, position, speed):
        """Draw a reel in motion: its symbols blurred by speed and curved like a drum.

        position and speed come from reel_motion(). strip[1] is the symbol the
        reel started on, so strip[position + 1] is the one on the payline.
        """
        width, height = rect.size
        half = height / 2
        # Full drum effect at speed, fading out as the reel comes to rest, so a
        # stopped reel looks exactly like a still one
        effect = min(1.0, abs(speed) / (SPIN_TOP_SPEED / 2))
        blur = abs(speed) * REEL_SIZE * MOTION_BLUR_TIME
        blur_pad = math.ceil(blur / 2) if blur >= 2 else 0

        # 1. Paint the symbols near the payline onto a flat band, centered on it.
        #    It's taller than the reel: curving shows a little more of the drum.
        curve_reach = math.ceil(REEL_DRUM_RADIUS * math.asin(half / REEL_DRUM_RADIUS)) + 1
        reach = curve_reach + blur_pad
        band = pygame.Surface((width, 2 * reach))
        band.fill(REEL_FACE_COLOR)
        on_payline = position + 1
        lowest = math.floor(on_payline) - 1
        for index in range(lowest, lowest + 4):
            if 0 <= index < len(strip):
                below_payline = (on_payline - index) * REEL_SIZE
                cell = pygame.Rect(0, round(reach + below_payline - REEL_SIZE / 2), width, REEL_SIZE)
                self.draw_symbol(strip[index], cell, band)

        # 2. Motion blur: average copies of the band shifted along the direction it moves
        if blur_pad:
            copies = min(16, blur_pad + 1)
            visible_height = 2 * curve_reach
            band = pygame.transform.average_surfaces([
                band.subsurface((0, round(2 * blur_pad * i / (copies - 1)), width, visible_height))
                for i in range(copies)
            ])
        center_row = curve_reach

        # 3. Copy the band into the reel one row at a time. Rows near the top and
        #    bottom take from further along the band (the drum curving away) and
        #    are darkened, as if less light reaches them.
        for row in range(height):
            y = row + 0.5 - half          # this row's distance from the payline
            curved = REEL_DRUM_RADIUS * math.asin(y / REEL_DRUM_RADIUS)
            source = math.floor(center_row + y + effect * (curved - y))
            source = max(0, min(band.get_height() - 1, source))
            self.surface.blit(band, (rect.x, rect.y + row), (0, source, width, 1))

            shade = 1 - effect * REEL_SHADE * (y / half) ** 2
            if shade < 1:
                level = round(255 * shade)
                self.surface.fill((level, level, level), (rect.x, rect.y + row, width, 1),
                                  special_flags=pygame.BLEND_MULT)

        # 4. Round the corners to match a still reel
        self.surface.blit(self.reel_corner_mask, rect.topleft)

    def draw_symbol(self, symbol, rect, surface=None):
        """Draw one symbol inside a reel Rect: its shape, with a label underneath.

        Draws on the screen unless another surface is given.
        """
        if surface is None:
            surface = self.surface
        style = SYMBOL_STYLE.get(symbol)
        draw_shape = style["draw"] if style else draw_unknown_symbol
        label = style["label"] if style else str(symbol).upper()

        # The shape uses the top part of the reel, the label sits at the bottom
        shape_rect = pygame.Rect(rect.x, rect.y + 4, rect.width, rect.height - 26)
        draw_shape(surface, shape_rect, self.symbol_font)
        self.draw_text(label, self.label_font, SYMBOL_LABEL_COLOR, (rect.centerx, rect.bottom - 12), surface)

    def draw_lever(self):
        # Pulled down while a spin starts, upright the rest of the time
        angle = lever_angle(self.reel_spin.elapsed(self.get_time())) if self.reel_spin else 0.0
        stick_end, knob_center, knob_radius, stick_width = lever_geometry(angle)
        scale = knob_radius / LEVER_KNOB_RADIUS

        pygame.draw.rect(self.surface, LEVER_METAL_COLOR, LEVER_MOUNT_RECT, border_radius=6)
        # Once the stick tips towards the player it's in front of the round hub it turns on
        stick_in_front = math.sin(math.radians(angle)) > 0.5
        if stick_in_front:
            pygame.draw.circle(self.surface, (120, 120, 130), LEVER_PIVOT, 14)
        pygame.draw.line(self.surface, LEVER_METAL_COLOR, LEVER_PIVOT, stick_end, stick_width)
        if not stick_in_front:
            pygame.draw.circle(self.surface, (120, 120, 130), LEVER_PIVOT, 14)

        # Highlight the knob under the mouse only while the lever can be pulled
        hovered = self.is_hovered(LEVER_RECT) and not self.is_spinning()
        knob_color = LEVER_KNOB_HOVER_COLOR if hovered else LEVER_KNOB_COLOR
        pygame.draw.circle(self.surface, knob_color, knob_center, knob_radius)
        # Small highlight so the knob looks round
        highlight = (knob_center[0] - round(6 * scale), knob_center[1] - round(6 * scale))
        pygame.draw.circle(self.surface, (255, 120, 120), highlight, round(5 * scale))

    def draw_upgrade(self):
        center_x = self.surface.get_width() // 2
        stats = self.player_stats
        if stats["Round Points"] < stats["Target Score"]:
            # Only insurance gets a player here without making the quota
            self.draw_text("Insurance saved you!", self.heading_font, ACCENT_COLOR, (center_x, 60))
            self.draw_text(f"You scored {stats['Round Points']} (quota {stats['Target Score']}). "
                           "Your insurance is used up.", self.body_font, TEXT_COLOR, (center_x, 102))
        else:
            self.draw_text(f"Round {stats['Round']} Survived!", self.heading_font, ACCENT_COLOR, (center_x, 60))
            self.draw_text(f"You scored {stats['Round Points']} (quota {stats['Target Score']})",
                           self.body_font, TEXT_COLOR, (center_x, 102))

        if self.chest is None:
            self.draw_text(self.empty_chest_text, self.body_font, HINT_COLOR, (center_x, 290))
            self.draw_buttons()
            return

        t = self.chest_time()   # None until the chest is opened
        self.draw_chest_scene(t)   # first, so its light shines up from behind the strip
        self.draw_roulette(t)
        if t is None:
            self.draw_text("Click the chest or press Enter to open it", self.label_font, HINT_COLOR, (center_x, 560))
        elif t >= ROULETTE_REVEAL_TIME:
            # Under each card: its rarity and what it does
            for offer, rect in self.offer_cards():
                rarity = rarity_style(offer)
                self.draw_text(rarity["name"].upper(), self.hud_label_font, rarity["color"], (rect.centerx, 350))
                y = 376
                for line in wrap_text(offer["description"], self.card_name_font, CHEST_CARD_PITCH - 10):
                    self.draw_text(line, self.card_name_font, TEXT_COLOR, (rect.centerx, y))
                    y += self.card_name_font.get_linesize()
            count = len(self.chest.offers)
            hint = "Click it or press Enter to take it" if count == 1 else f"Click an upgrade or press 1-{count} to take it"
            self.draw_text("Pick an upgrade", self.heading_font, ACCENT_COLOR, (center_x, 505))
            self.draw_text(hint, self.label_font, HINT_COLOR, (center_x, 560))

    def draw_roulette(self, t):
        """Draw the strip of upgrade cards, t seconds after the chest was opened (None: still shut)."""
        chest = self.chest
        window = ROULETTE_RECT
        pygame.draw.rect(self.surface, REEL_WINDOW_COLOR, window)
        position = chest.position(t or 0)

        # The cards, sliding left as the strip moves
        self.surface.set_clip(window)
        half_view = window.width / 2 / CHEST_CARD_PITCH + 1
        for index in range(math.floor(position - half_view), math.ceil(position + half_view) + 1):
            if 0 <= index < len(chest.cards):
                self.draw_chest_card(chest.cards[index], self.chest_card_rect(index, position))
        self.surface.blit(self.roulette_fades[0], window.topleft)
        self.surface.blit(self.roulette_fades[1], (window.right - self.roulette_fades[1].get_width(), window.top))

        # Shut, the cards are dimmed: a peek at what's inside. They light up as the lid opens.
        if t is None or t < ROULETTE_START_TIME:
            opening = 0 if t is None or t < CHEST_OPEN_TIME else (t - CHEST_OPEN_TIME) / (ROULETTE_START_TIME - CHEST_OPEN_TIME)
            self.shade_roulette((0, 0, 0, round(170 * (1 - opening))))

        # Revealed: everything but the offers goes dark, and they light up with a flash
        revealed = t is not None and t >= ROULETTE_REVEAL_TIME
        if revealed:
            self.shade_roulette((0, 0, 0, 160))
            for x in self.chest_markers():
                self.draw_marker(x, line=False)   # just the pointers, peeking out around the cards
            for number, (offer, rect) in enumerate(self.offer_cards(), start=1):
                self.draw_offer_card(offer, rect, number)
            flash = 1 - (t - ROULETTE_REVEAL_TIME) / 0.35
            if flash > 0:
                self.shade_roulette((255, 255, 255, round(200 * flash)))
        self.surface.set_clip(None)

        self.surface.blit(self.roulette_corner_mask, window.topleft)
        pygame.draw.rect(self.surface, HUD_BORDER_COLOR, window, 2, border_radius=12)
        if revealed:
            return

        # The markers: the strip stops with an upgrade on offer under each one
        for x in self.chest_markers():
            self.draw_marker(x)

    def draw_marker(self, x, line=True):
        """A yellow marker across the strip at x: pointers at the top and bottom, joined by a line."""
        window = ROULETTE_RECT
        if line:
            pygame.draw.line(self.surface, ACCENT_COLOR, (x, window.top + 4), (x, window.bottom - 5), 3)
        pygame.draw.polygon(self.surface, ACCENT_COLOR, [(x - 11, window.top), (x + 11, window.top), (x, window.top + 14)])
        pygame.draw.polygon(self.surface, ACCENT_COLOR, [(x - 11, window.bottom), (x + 11, window.bottom), (x, window.bottom - 14)])

    def shade_roulette(self, rgba):
        """Lay a see-through color over the whole strip."""
        self.roulette_shade.fill(rgba)
        self.surface.blit(self.roulette_shade, ROULETTE_RECT.topleft)

    def chest_card_rect(self, index, position):
        """Where card number index is drawn when the strip is at position (see Chest.position)."""
        left = ROULETTE_RECT.centerx + (index - position) * CHEST_CARD_PITCH + CHEST_CARD_GAP / 2
        return pygame.Rect(round(left), ROULETTE_RECT.centery - CHEST_CARD_HEIGHT // 2,
                           CHEST_CARD_WIDTH, CHEST_CARD_HEIGHT)

    def draw_offer_card(self, upgrade, rect, number):
        """A card the player can take: outlined in its rarity's color, with its key number. It lifts under the mouse."""
        hovered = self.is_hovered(rect)
        if hovered:
            rect = rect.move(0, -6)
        outline = ACCENT_COLOR if hovered else rarity_style(upgrade)["color"]
        pygame.draw.rect(self.surface, outline, rect.inflate(10, 10), 4, border_radius=13)
        self.draw_chest_card(upgrade, rect, CARD_HOVER_COLOR if hovered else CARD_COLOR)
        badge = (rect.left + 17, rect.top + 17)
        pygame.draw.circle(self.surface, ACCENT_COLOR, badge, 12)
        self.draw_text(str(number), self.hud_label_font, REEL_WINDOW_COLOR, badge)

    def draw_chest_card(self, upgrade, rect, fill=CARD_COLOR):
        """One upgrade on the strip: its icon and name, with its rarity's color along the bottom."""
        style = UPGRADE_STYLE.get(upgrade["id"], DEFAULT_UPGRADE_STYLE)
        pygame.draw.rect(self.surface, fill, rect, border_radius=10)
        style["icon"](self.surface, pygame.Rect(rect.x, rect.y + 6, rect.width, 92), self.icon_font)

        lines = wrap_text(upgrade["name"], self.card_name_font, rect.width - 12)
        line_height = self.card_name_font.get_linesize()
        y = rect.y + 122 - (len(lines) - 1) * line_height / 2
        for line in lines:
            self.draw_text(line, self.card_name_font, TEXT_COLOR, (rect.centerx, round(y)))
            y += line_height

        edge = pygame.Rect(rect.x, rect.bottom - 8, rect.width, 8)
        pygame.draw.rect(self.surface, rarity_style(upgrade)["color"], edge,
                         border_bottom_left_radius=10, border_bottom_right_radius=10)
        pygame.draw.rect(self.surface, HUD_BORDER_COLOR, rect, 2, border_radius=10)

    def draw_chest_scene(self, t):
        """Draw the chest under the strip, t seconds after it was opened (None: still shut)."""
        rect = CHEST_RECT.copy()
        lid_open = glow = 0.0
        alpha = 255
        if t is None:
            # Waiting to be opened: bobbing gently, lifting when the mouse is over it
            rect.y += round(3 * math.sin(self.get_time() / 1000 * 2.5))
            if self.is_hovered(CHEST_RECT):
                rect.y -= 6
        else:
            rect.x += round(chest_rattle(t))
            if t >= CHEST_OPEN_TIME:
                since_open = t - CHEST_OPEN_TIME
                lid_open = min(1.0, since_open / CHEST_LID_TIME)
                rect.y -= round(10 * max(0.0, 1 - since_open / 0.15))       # the chest hops as the lid bursts open
                glow = 0.55 + 0.45 * math.exp(-since_open / 0.4)              # a burst of light that settles to a glow
            if t >= ROULETTE_REVEAL_TIME:
                alpha = round(255 * max(0.0, 1 - (t - ROULETTE_REVEAL_TIME) / 0.25))   # gives way to the upgrades on offer
        if alpha == 0:
            return

        # Shadow on the floor
        shadow = pygame.Rect(0, 0, CHEST_RECT.width + 20, 16)
        shadow.center = (CHEST_RECT.centerx, CHEST_RECT.bottom + 4)
        pygame.draw.ellipse(self.surface, (10, 10, 16), shadow)

        # Drawn on its own layer so it can fade out, with room above for the light
        margin_x, margin_top = 60, 170
        layer = pygame.Surface((rect.width + 2 * margin_x, rect.height + margin_top + 4), pygame.SRCALPHA)
        draw_chest(layer, pygame.Rect(margin_x, margin_top, rect.width, rect.height), lid_open, glow)
        if t is None and self.is_hovered(CHEST_RECT):
            pygame.draw.rect(layer, ACCENT_COLOR, pygame.Rect(margin_x, margin_top, rect.width, rect.height).inflate(10, 10),
                             2, border_radius=14)
        layer.set_alpha(alpha)
        self.surface.blit(layer, (rect.x - margin_x, rect.y - margin_top))

    def draw_game_over(self):
        center_x = self.surface.get_width() // 2
        self.draw_text("GAME OVER", self.title_font, DANGER_COLOR, (center_x, 200))
        self.draw_text("You missed the quota.", self.body_font, TEXT_COLOR, (center_x, 270))
        stats = self.player_stats
        self.draw_text(f"Reached round {stats['Round']} with {stats['Total Points']} total points",
                       self.body_font, HINT_COLOR, (center_x, 305))
        self.draw_buttons()
        self.draw_text("Press Enter to restart or Esc to quit", self.label_font, HINT_COLOR, (center_x, 550))
