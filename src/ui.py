# Slots Survivors
# Member 3 - Pygame Graphics & UI
#
# The UI keeps track of which screen is showing (title, gameplay, upgrade,
# game over), draws it, and reports what the player clicked or pressed.
# It does not run any game logic itself:
#
#   - The main loop tells it what to show: sync_with_game_state(),
#     set_spin_result(), set_player_stats() and set_upgrade_offers().
#   - handle_event(event) turns a pygame event into an action such as "pull"
#     or ("pick_upgrade", "extra_pull"), and the main loop decides what to do.
#
# Try it on its own with:  python -m src.ui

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
# Input: actions, buttons and upgrade cards (T3.4)
# ---------------------------------------------------------------------------

# What handle_event() can report. Picking an upgrade is reported as a tuple:
# (PICK_UPGRADE_ACTION, upgrade_id)
START_ACTION = "start"
PULL_ACTION = "pull"
RESTART_ACTION = "restart"
QUIT_ACTION = "quit"
CONTINUE_ACTION = "continue"   # leave the upgrade screen when no upgrades are left
PICK_UPGRADE_ACTION = "pick_upgrade"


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

MAX_UPGRADE_CARDS = 3
UPGRADE_CARD_WIDTH = 220
UPGRADE_CARD_HEIGHT = 270
UPGRADE_CARD_GAP = 30
UPGRADE_CARD_TOP = 165

# The keys an upgrade dictionary needs for the UI to draw it (see docs/interfaces.md)
UPGRADE_KEYS = ("id", "name", "description")

# Shown until the game passes in real offers from src/upgrades.py
PLACEHOLDER_UPGRADE_OFFERS = [
    {"id": "extra_pull", "name": "Extra Pull", "description": "+1 pull every round", "requires": []},
    {"id": "lucky_sevens", "name": "Lucky Sevens", "description": "7s score double", "requires": []},
    {"id": "diamond_mine", "name": "Diamond Mine", "description": "Diamonds appear more often", "requires": []},
]


def upgrade_card_rects(num_cards):
    """Return one Rect per upgrade card, centered across the screen."""
    total_width = num_cards * UPGRADE_CARD_WIDTH + (num_cards - 1) * UPGRADE_CARD_GAP
    start_x = (WINDOW_WIDTH - total_width) // 2
    return [
        pygame.Rect(start_x + i * (UPGRADE_CARD_WIDTH + UPGRADE_CARD_GAP), UPGRADE_CARD_TOP,
                    UPGRADE_CARD_WIDTH, UPGRADE_CARD_HEIGHT)
        for i in range(num_cards)
    ]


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
}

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

        # The upgrades offered on the upgrade screen
        self.upgrade_offers = [dict(offer) for offer in PLACEHOLDER_UPGRADE_OFFERS]

        # Last known mouse position, used to highlight what's under the cursor
        self.mouse_pos = (-1, -1)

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

    # ----- slot machine data ------------------------------------------------

    def set_spin_result(self, results):
        """Show a spin result (a list of NUM_REELS symbol names) on the reels."""
        if len(results) != NUM_REELS:
            raise ValueError(f"A spin result needs {NUM_REELS} symbols, got {len(results)}")
        self.spin_result = list(results)

    def set_player_stats(self, player_stats):
        """Show a SlotGame.PlayerStats dictionary in the HUD."""
        missing = [key for key in HUD_STAT_KEYS if key not in player_stats]
        if missing:
            raise ValueError(f"player_stats is missing: {', '.join(missing)}")
        self.player_stats = dict(player_stats)

    def set_upgrade_offers(self, offers):
        """Show a list of upgrade dictionaries (at most MAX_UPGRADE_CARDS) as cards.

        An empty list is allowed: the screen then shows a Continue button.
        """
        if len(offers) > MAX_UPGRADE_CARDS:
            raise ValueError(f"At most {MAX_UPGRADE_CARDS} upgrade offers fit, got {len(offers)}")
        for offer in offers:
            missing = [key for key in UPGRADE_KEYS if key not in offer]
            if missing:
                raise ValueError(f"Upgrade offer is missing: {', '.join(missing)}")
        self.upgrade_offers = [dict(offer) for offer in offers]

    # ----- input (T3.4) -----------------------------------------------------

    def clickables(self):
        """Return (Rect, action) pairs for everything clickable on the current screen."""
        if self.current_screen == TITLE_SCREEN:
            return [(START_BUTTON_RECT, START_ACTION), (TITLE_QUIT_BUTTON_RECT, QUIT_ACTION)]
        if self.current_screen == PLAYING_SCREEN:
            return [(LEVER_RECT, PULL_ACTION)]
        if self.current_screen == UPGRADE_SCREEN:
            if not self.upgrade_offers:
                return [(CONTINUE_BUTTON_RECT, CONTINUE_ACTION)]
            return [
                (rect, (PICK_UPGRADE_ACTION, offer["id"]))
                for offer, rect in zip(self.upgrade_offers, upgrade_card_rects(len(self.upgrade_offers)))
            ]
        if self.current_screen == GAME_OVER_SCREEN:
            return [(RESTART_BUTTON_RECT, RESTART_ACTION), (GAME_OVER_QUIT_BUTTON_RECT, QUIT_ACTION)]
        return []

    def handle_event(self, event):
        """Turn a pygame event into an action for the main loop, or None.

        Mouse: left-click a button, card or the lever.
        Keys:  Space pulls the lever, Enter starts / restarts / continues,
               1-3 pick an upgrade card, R restarts, Esc quits.
        Closing the window also reports QUIT_ACTION.
        """
        if event.type == pygame.QUIT:
            return QUIT_ACTION

        if event.type == pygame.MOUSEMOTION:
            self.mouse_pos = event.pos
            return None

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.mouse_pos = event.pos
            for rect, action in self.clickables():
                if rect.collidepoint(event.pos):
                    return action
            return None

        if event.type == pygame.KEYDOWN:
            return self.action_for_key(event.key)

        return None

    def action_for_key(self, key):
        enter_keys = (pygame.K_RETURN, pygame.K_KP_ENTER)

        if key == pygame.K_ESCAPE:
            return QUIT_ACTION

        if self.current_screen == TITLE_SCREEN and key in enter_keys + (pygame.K_SPACE,):
            return START_ACTION

        if self.current_screen == PLAYING_SCREEN and key == pygame.K_SPACE:
            return PULL_ACTION

        if self.current_screen == UPGRADE_SCREEN:
            if not self.upgrade_offers and key in enter_keys:
                return CONTINUE_ACTION
            number_keys = (pygame.K_1, pygame.K_2, pygame.K_3)
            if key in number_keys:
                index = number_keys.index(key)
                if index < len(self.upgrade_offers):
                    return (PICK_UPGRADE_ACTION, self.upgrade_offers[index]["id"])

        if self.current_screen == GAME_OVER_SCREEN and key in enter_keys + (pygame.K_r,):
            return RESTART_ACTION

        return None

    def is_hovered(self, rect):
        return rect.collidepoint(self.mouse_pos)

    # ----- drawing ----------------------------------------------------------

    def draw(self):
        """Clear the surface and draw the current screen."""
        self.surface.fill(BACKGROUND_COLOR)
        self.draw_functions[self.current_screen]()

    def draw_text(self, text, font, color, center):
        """Render text and blit it centered on the given (x, y) point."""
        label = font.render(text, True, color)
        self.surface.blit(label, label.get_rect(center=center))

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
        if self.player_stats["Pulls Left"] > 0:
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
        for symbol, rect in zip(self.spin_result, reel_rects(len(self.spin_result))):
            pygame.draw.rect(self.surface, REEL_FRAME_COLOR, rect.inflate(10, 10), border_radius=12)
            pygame.draw.rect(self.surface, REEL_FACE_COLOR, rect, border_radius=10)
            self.draw_symbol(symbol, rect)

    def draw_symbol(self, symbol, rect):
        """Draw one symbol inside a reel Rect: its shape, with a label underneath."""
        style = SYMBOL_STYLE.get(symbol)
        draw_shape = style["draw"] if style else draw_unknown_symbol
        label = style["label"] if style else str(symbol).upper()

        # The shape uses the top part of the reel, the label sits at the bottom
        shape_rect = pygame.Rect(rect.x, rect.y + 4, rect.width, rect.height - 26)
        draw_shape(self.surface, shape_rect, self.symbol_font)
        self.draw_text(label, self.label_font, SYMBOL_LABEL_COLOR, (rect.centerx, rect.bottom - 12))

    def draw_lever(self):
        pygame.draw.rect(self.surface, LEVER_METAL_COLOR, LEVER_MOUNT_RECT, border_radius=6)
        pygame.draw.line(self.surface, LEVER_METAL_COLOR, LEVER_PIVOT, LEVER_TOP, 10)
        pygame.draw.circle(self.surface, (120, 120, 130), LEVER_PIVOT, 14)
        knob_center = (LEVER_TOP[0], LEVER_TOP[1] - 10)
        knob_color = LEVER_KNOB_HOVER_COLOR if self.is_hovered(LEVER_RECT) else LEVER_KNOB_COLOR
        pygame.draw.circle(self.surface, knob_color, knob_center, LEVER_KNOB_RADIUS)
        # Small highlight so the knob looks round
        pygame.draw.circle(self.surface, (255, 120, 120), (knob_center[0] - 6, knob_center[1] - 6), 5)

    def draw_upgrade(self):
        center_x = self.surface.get_width() // 2
        stats = self.player_stats
        self.draw_text(f"Round {stats['Round']} Survived!", self.heading_font, ACCENT_COLOR, (center_x, 70))
        self.draw_text(f"You scored {stats['Round Points']} (quota {stats['Target Score']})",
                       self.body_font, TEXT_COLOR, (center_x, 120))

        if not self.upgrade_offers:
            self.draw_text("No upgrades left to unlock.", self.body_font, HINT_COLOR, (center_x, 290))
            self.draw_buttons()
            return

        for number, (offer, rect) in enumerate(
                zip(self.upgrade_offers, upgrade_card_rects(len(self.upgrade_offers))), start=1):
            self.draw_upgrade_card(offer, rect, number)
        self.draw_text(f"Click a card or press 1-{len(self.upgrade_offers)} to pick an upgrade",
                       self.label_font, HINT_COLOR, (center_x, 480))

    def draw_upgrade_card(self, offer, rect, number):
        hovered = self.is_hovered(rect)
        pygame.draw.rect(self.surface, CARD_HOVER_COLOR if hovered else CARD_COLOR, rect, border_radius=14)
        pygame.draw.rect(self.surface, ACCENT_COLOR if hovered else HUD_BORDER_COLOR, rect, 3, border_radius=14)

        # Key number badge in the top-left corner
        badge = (rect.left + 26, rect.top + 26)
        pygame.draw.circle(self.surface, ACCENT_COLOR, badge, 15)
        self.draw_text(str(number), self.hud_label_font, REEL_WINDOW_COLOR, badge)

        text_width = rect.width - 30
        y = rect.top + 75
        for line in wrap_text(offer["name"], self.card_title_font, text_width):
            self.draw_text(line, self.card_title_font, ACCENT_COLOR, (rect.centerx, y))
            y += self.card_title_font.get_linesize()
        y += 20
        for line in wrap_text(offer["description"], self.body_font, text_width):
            self.draw_text(line, self.body_font, TEXT_COLOR, (rect.centerx, y))
            y += self.body_font.get_linesize()

    def draw_game_over(self):
        center_x = self.surface.get_width() // 2
        self.draw_text("GAME OVER", self.title_font, DANGER_COLOR, (center_x, 200))
        self.draw_text("You missed the quota.", self.body_font, TEXT_COLOR, (center_x, 270))
        stats = self.player_stats
        self.draw_text(f"Reached round {stats['Round']} with {stats['Total Points']} total points",
                       self.body_font, HINT_COLOR, (center_x, 305))
        self.draw_buttons()
        self.draw_text("Press Enter to restart or Esc to quit", self.label_font, HINT_COLOR, (center_x, 550))


def run_demo():
    """Click through every screen using the real game state and slot machine.

    Upgrade offers are fake until src/upgrades.py exists. This also shows
    how the main loop (T5.1) can use the UI.
    """
    from src.game_state import SlotGame
    from src.slot_machine import play_spin

    window = create_window()
    ui = UI(window)
    clock = pygame.time.Clock()
    game = SlotGame()
    running = True

    while running:
        for event in pygame.event.get():
            action = ui.handle_event(event)

            if action == QUIT_ACTION:
                running = False

            elif action in (START_ACTION, RESTART_ACTION):
                game.Reset()
                ui.set_spin_result(PLACEHOLDER_SPIN_RESULT)

            elif action == PULL_ACTION and game.State == "In Round":
                results, points = play_spin(game.OwnedUpgrades)
                game.PullLever(points)
                ui.set_spin_result(results)
                if game.State == "Pick Upgrade":
                    # Fake offers: the placeholder upgrades the player doesn't own yet
                    offers = [o for o in PLACEHOLDER_UPGRADE_OFFERS if o["id"] not in game.OwnedUpgrades]
                    ui.set_upgrade_offers(offers)

            elif isinstance(action, tuple) and action[0] == PICK_UPGRADE_ACTION:
                upgrade_id = action[1]
                game.OwnedUpgrades.add(upgrade_id)
                if upgrade_id == "extra_pull":
                    game.PlayerStats["Pulls Allowed"] += 1
                game.NextRound()

            elif action == CONTINUE_ACTION:
                game.NextRound()

        ui.set_player_stats(game.PlayerStats)
        ui.sync_with_game_state(game.State)
        ui.draw()
        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()


if __name__ == "__main__":
    run_demo()
