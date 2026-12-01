import json
import math
import os
import random
import sys
import time
import pygame

pygame.init()
try:
    pygame.mixer.init()
except pygame.error:
    pass

# ==============================================================================
# DISPLAY & CONSTANTS
# ==============================================================================
WIDTH, HEIGHT = 1500, 800
FPS = 60
TILE_SIZE = 50
LEVELS_FILE = "levels_data.json"
LEADERBOARD_FILE = "leaderboard.json"

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Level Devil — Troll Platformer")
clock = pygame.time.Clock()

FONT_SM = pygame.font.SysFont("consolas", 16)
FONT_MD = pygame.font.SysFont("consolas", 22, bold=True)
FONT_LG = pygame.font.SysFont("consolas", 36, bold=True)


# ==============================================================================
# SAFE ASSET LOADER (USES YOUR EXACT FILENAMES + GRACEFUL FALLBACKS)
# ==============================================================================
def load_image_safe(path, size=None, alpha=True, fallback_color=(180, 70, 70)):
    try:
        img = pygame.image.load(path)
        img = img.convert_alpha() if alpha else img.convert()
        if size is not None:
            img = pygame.transform.smoothscale(img, (int(size[0]), int(size[1])))
        return img
    except Exception:
        w = int(size[0]) if size else TILE_SIZE
        h = int(size[1]) if size else TILE_SIZE
        surf = pygame.Surface((max(1, w), max(1, h)), pygame.SRCALPHA if alpha else 0)
        surf.fill(fallback_color)
        pygame.draw.rect(surf, (255, 255, 255), surf.get_rect(), 2)
        return surf


def load_sound_safe(path):
    try:
        if pygame.mixer.get_init() and os.path.exists(path):
            return pygame.mixer.Sound(path)
    except Exception:
        pass
    return None


def play_sound(snd, loops=0, volume=0.6):
    if snd is not None:
        try:
            snd.set_volume(volume)
            snd.play(loops=loops)
        except Exception:
            pass


# Home & HUD buttons from existing main.py
h_bg = load_image_safe("home_bg.jpeg", (WIDTH, HEIGHT), alpha=False, fallback_color=(28, 32, 48))

btn1_w = WIDTH / 4
btn1_h = HEIGHT / 6.67
btn1_w_pos = (WIDTH / 2) - (btn1_w / 2)

btn4_w = WIDTH * 0.055
btn4_h = HEIGHT * 0.063
btn4_w_pos = WIDTH - btn4_w

btn5_w = WIDTH * 0.10
btn5_h = HEIGHT * 0.063
btn5_w_pos = WIDTH - (btn4_w * 0.02) - btn5_w - btn4_w

btn1 = load_image_safe("single_btn.jpg", (btn1_w, btn1_h), alpha=False, fallback_color=(50, 120, 220))
btn2 = load_image_safe("double_btn.jpg", (btn1_w, btn1_h), alpha=False, fallback_color=(180, 60, 140))
btn3 = load_image_safe("quit_btn.jpg", (btn1_w, btn1_h), alpha=False, fallback_color=(190, 55, 55))
btn4 = load_image_safe("close_btn.jpg", (btn4_w, btn4_h), alpha=False, fallback_color=(160, 40, 40))
btn5 = load_image_safe("home_btn.jpg", (btn5_w, btn5_h), alpha=False, fallback_color=(60, 150, 90))

btn1_rect = btn1.get_rect(topleft=(btn1_w_pos, HEIGHT * 0.50))
btn2_rect = btn2.get_rect(topleft=(btn1_w_pos, HEIGHT * 0.67))
btn3_rect = btn3.get_rect(topleft=(btn1_w_pos, HEIGHT * 0.84))
btn4_rect = btn4.get_rect(topleft=(btn4_w_pos, 0))
btn5_rect = btn5.get_rect(topleft=(btn5_w_pos, 0))

# Player, Door, Spike, and Block Sprites
# Note: tile1 in run is standing; tile2..tile7 are run frames; tile1..tile5 in jump are jump frames.
blue_player_standing = load_image_safe("sprites/blue-run/tile1.png", (42, 48), True, (40, 140, 255))
red_player_standing = load_image_safe("sprites/red-run/tile1.png", (42, 48), True, (240, 65, 65))
game_door_image = load_image_safe("door.png", (TILE_SIZE, TILE_SIZE * 1.4), True, (245, 195, 40))
spike_image = load_image_safe("spike.png", (TILE_SIZE, TILE_SIZE), True, (220, 45, 75))

blue_run_frames = [
    load_image_safe(f"sprites/blue-run/tile{i}.png", (42, 48), True, (40, 140, 255))
    for i in range(2, 8)
]
red_run_frames = [
    load_image_safe(f"sprites/red-run/tile{i}.png", (42, 48), True, (240, 65, 65))
    for i in range(2, 8)
]
blue_jump_frames = [
    load_image_safe(f"sprites/blue-jump/tile{i}.png", (42, 48), True, (80, 180, 255))
    for i in range(1, 6)
]
red_jump_frames = [
    load_image_safe(f"sprites/red-jump/tile{i}.png", (42, 48), True, (255, 110, 110))
    for i in range(1, 6)
]
different_blocks = [
    load_image_safe(f"sprites/blocks/tile{i}.png", (TILE_SIZE, TILE_SIZE), True, c)
    for i, c in enumerate(
        [
            (95, 105, 125),
            (120, 95, 75),
            (75, 130, 105),
            (130, 85, 130),
            (140, 120, 70),
        ],
        start=1,
    )
]

# Audio assets
SFX_BG_MUSIC = load_sound_safe("homepage_bg_music.wav")
SFX_JUMP = load_sound_safe("jump.mp3")
SFX_EXPLOSION = load_sound_safe("explosion.wav")
SFX_ENTERED_DOOR = load_sound_safe("entered_door.wav")
SFX_FOOTSTEP = load_sound_safe("footstep.mp3")


# ==============================================================================
# 8 TEXT-FORMAT LEVELS (ASCII TILE MAPS + TROLL TRAP DEFINITIONS)
# Legend:
#   '#' = Solid block (different_blocks[0])
#   'B' = Brick/alt block (different_blocks[1])
#   'S' = Spawn point
#   'D' = Goal door
#   '.' = Empty air
# ==============================================================================
DEFAULT_LEVELS = [
    {
        "name": "1. Innocent Steps",
        "map": [
            "########################################################",
            "#......................................................#",
            "#......................................................#",
            "#......................................................#",
            "#......................................................#",
            "#....................................................D.#",
            "#....................................................###",
            "#......................................................#",
            "#......................................................#",
            "#......................................................#",
            "#..S...................................................#",
            "############.......#########.......#########.......#####",
            "########################################################",
        ],
        "traps": [
            # Falling floor right under an inviting bridge
            {"type": "falling_floor", "gx": 14, "gy": 11, "trigger_dist": 95, "delay": 0.12},
            {"type": "falling_floor", "gx": 15, "gy": 11, "trigger_dist": 95, "delay": 0.16},
            # Hidden spike slides out before the door
            {"type": "hidden_spike", "gx": 34, "gy": 10, "trigger_dist": 130, "slide_dy": -42},
            # Door nudges slightly right when approached once
            {"type": "runaway_door", "gx": 52, "gy": 4, "trigger_dist": 120, "dx": 36, "dy": 0, "max_triggers": 1},
        ],
    },
    {
        "name": "2. Trust No Checkpoint",
        "map": [
            "########################################################",
            "#......................................................#",
            "#......................................................#",
            "#......................................................#",
            "#......................................................#",
            "#....................................................D.#",
            "#....................................................###",
            "#......................................................#",
            "#......................................................#",
            "#......................................................#",
            "#..S...................................................#",
            "###############............#############.......#########",
            "########################################################",
        ],
        "traps": [
            {"type": "fake_checkpoint", "gx": 12, "gy": 10, "trigger_dist": 70},
            {"type": "moving_platform", "gx": 18, "gy": 11, "move_dx": 110, "move_dy": 0, "speed": 2.2, "vanish_after": 1.4},
            {"type": "crusher", "gx": 33, "gy": 5, "trigger_dist": 140, "drop_dist": 230, "speed": 11},
            {"type": "invisible_block", "gx": 44, "gy": 9, "reveal_dist": 90},
        ],
    },
    {
        "name": "3. Gravity & Flip",
        "map": [
            "########################################################",
            "#......................................................#",
            "#......................................................#",
            "#......................................................#",
            "#......................................................#",
            "#....................................................D.#",
            "#....................................................###",
            "#......................................................#",
            "#......................................................#",
            "#......................................................#",
            "#..S...................................................#",
            "##########.........##########.........##########.....###",
            "########################################################",
        ],
        "traps": [
            {"type": "reverse_gravity", "gx": 13, "gy": 10, "trigger_dist": 90, "duration": 2.2},
            {"type": "screen_flip", "gx": 25, "gy": 10, "trigger_dist": 100, "duration": 2.5},
            {"type": "falling_floor", "gx": 36, "gy": 11, "trigger_dist": 100, "delay": 0.1},
            {"type": "hidden_spike", "gx": 42, "gy": 10, "trigger_dist": 110, "slide_dy": -45},
        ],
    },
    {
        "name": "4. Door With Legs",
        "map": [
            "########################################################",
            "#......................................................#",
            "#......................................................#",
            "#......................................................#",
            "#......................................................#",
            "#..................................................D...#",
            "#..................................................#####",
            "#......................................................#",
            "#......................................................#",
            "#......................................................#",
            "#..S...................................................#",
            "###########....########....########....########....#####",
            "########################################################",
        ],
        "traps": [
            {"type": "runaway_door", "gx": 50, "gy": 4, "trigger_dist": 145, "dx": -90, "dy": -45, "max_triggers": 2},
            {"type": "crusher", "gx": 18, "gy": 4, "trigger_dist": 130, "drop_dist": 260, "speed": 12},
            {"type": "moving_platform", "gx": 28, "gy": 11, "move_dx": 0, "move_dy": -95, "speed": 2.0, "vanish_after": 0.0},
            {"type": "fake_checkpoint", "gx": 39, "gy": 10, "trigger_dist": 75},
        ],
    },
    {
        "name": "5. Phantom Stepping Stones",
        "map": [
            "########################################################",
            "#......................................................#",
            "#......................................................#",
            "#......................................................#",
            "#......................................................#",
            "#....................................................D.#",
            "#....................................................###",
            "#......................................................#",
            "#......................................................#",
            "#......................................................#",
            "#..S...................................................#",
            "#########..........................................#####",
            "########################################################",
        ],
        "traps": [
            {"type": "invisible_block", "gx": 13, "gy": 10, "reveal_dist": 85},
            {"type": "invisible_block", "gx": 18, "gy": 9, "reveal_dist": 85},
            {"type": "moving_platform", "gx": 23, "gy": 10, "move_dx": 130, "move_dy": 0, "speed": 2.6, "vanish_after": 1.6},
            {"type": "hidden_spike", "gx": 39, "gy": 11, "trigger_dist": 120, "slide_dy": -45},
            {"type": "reverse_gravity", "gx": 45, "gy": 11, "trigger_dist": 95, "duration": 2.0},
        ],
    },
    {
        "name": "6. Ceiling Drop Zone",
        "map": [
            "########################################################",
            "#......................................................#",
            "#......................................................#",
            "#......................................................#",
            "#......................................................#",
            "#....................................................D.#",
            "#....................................................###",
            "#......................................................#",
            "#......................................................#",
            "#......................................................#",
            "#..S...................................................#",
            "##############.....##############.....##############.###",
            "########################################################",
        ],
        "traps": [
            {"type": "crusher", "gx": 16, "gy": 3, "trigger_dist": 140, "drop_dist": 310, "speed": 13},
            {"type": "crusher", "gx": 28, "gy": 3, "trigger_dist": 140, "drop_dist": 310, "speed": 13},
            {"type": "falling_floor", "gx": 21, "gy": 11, "trigger_dist": 105, "delay": 0.08},
            {"type": "falling_floor", "gx": 22, "gy": 11, "trigger_dist": 105, "delay": 0.12},
            {"type": "screen_flip", "gx": 36, "gy": 10, "trigger_dist": 100, "duration": 2.4},
        ],
    },
    {
        "name": "7. Mirror World Chaos",
        "map": [
            "########################################################",
            "#......................................................#",
            "#......................................................#",
            "#......................................................#",
            "#......................................................#",
            "#....................................................D.#",
            "#....................................................###",
            "#......................................................#",
            "#......................................................#",
            "#......................................................#",
            "#..S...................................................#",
            "##########.......##########.......##########.......#####",
            "########################################################",
        ],
        "traps": [
            {"type": "screen_flip", "gx": 12, "gy": 10, "trigger_dist": 100, "duration": 3.0},
            {"type": "reverse_gravity", "gx": 22, "gy": 10, "trigger_dist": 95, "duration": 2.2},
            {"type": "hidden_spike", "gx": 24, "gy": 10, "trigger_dist": 115, "slide_dy": -45},
            {"type": "fake_checkpoint", "gx": 32, "gy": 10, "trigger_dist": 70},
            {"type": "runaway_door", "gx": 52, "gy": 4, "trigger_dist": 130, "dx": -55, "dy": 55, "max_triggers": 2},
        ],
    },
    {
        "name": "8. Devil's Finale",
        "map": [
            "########################################################",
            "#......................................................#",
            "#......................................................#",
            "#......................................................#",
            "#......................................................#",
            "#....................................................D.#",
            "#....................................................###",
            "#......................................................#",
            "#......................................................#",
            "#......................................................#",
            "#..S...................................................#",
            "########......########......########......########.###",
            "########################################################",
        ],
        "traps": [
            {"type": "falling_floor", "gx": 10, "gy": 11, "trigger_dist": 95, "delay": 0.08},
            {"type": "invisible_block", "gx": 16, "gy": 10, "reveal_dist": 85},
            {"type": "crusher", "gx": 24, "gy": 3, "trigger_dist": 140, "drop_dist": 310, "speed": 14},
            {"type": "reverse_gravity", "gx": 34, "gy": 10, "trigger_dist": 95, "duration": 2.0},
            {"type": "screen_flip", "gx": 40, "gy": 10, "trigger_dist": 100, "duration": 2.5},
            {"type": "hidden_spike", "gx": 45, "gy": 10, "trigger_dist": 115, "slide_dy": -45},
            {"type": "runaway_door", "gx": 52, "gy": 4, "trigger_dist": 135, "dx": -70, "dy": -35, "max_triggers": 2},
        ],
    },
]


def load_levels():
    if os.path.exists(LEVELS_FILE):
        try:
            with open(LEVELS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list) and len(data) >= 8:
                    return data
        except Exception:
            pass
    return json.loads(json.dumps(DEFAULT_LEVELS))


def save_levels(levels):
    with open(LEVELS_FILE, "w", encoding="utf-8") as f:
        json.dump(levels, f, indent=2)


def load_leaderboard():
    if os.path.exists(LEADERBOARD_FILE):
        try:
            with open(LEADERBOARD_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return []


def record_run(mode, elapsed_sec, deaths):
    board = load_leaderboard()
    board.append(
        {
            "mode": mode,
            "time_sec": round(elapsed_sec, 2),
            "deaths": deaths,
            "timestamp": time.strftime("%Y-%m-%d %H:%M"),
        }
    )
    board.sort(key=lambda r: (r["deaths"], r["time_sec"]))
    board = board[:8]
    with open(LEADERBOARD_FILE, "w", encoding="utf-8") as f:
        json.dump(board, f, indent=2)


# ==============================================================================
# CUSTOM CAMERA (WORLD <-> SCREEN TRANSFORM, DEAD-ZONE, SMOOTHING, ZOOM, CULLING)
# ==============================================================================
class Camera:
    """
    Camera Math Overview:
    - World coordinates (wx, wy) live in continuous level space (pixels).
    - Viewport rectangle (vx, vy, vw, vh) defines the screen region allocated to
      this camera (full screen in 1P, left/right half in 2P).
    - Camera center (cam_x, cam_y) tracks the target with a dead-zone so minor
      jitter doesn't cause constant micro-panning, then smoothly interpolates
      (lerp) toward the desired center:
          cam_x += (desired_x - cam_x) * smooth_factor
    - World-to-screen mapping with zoom z:
          screen_x = vx + vw * 0.5 + (world_x - cam_x) * z
          screen_y = vy + vh * 0.5 + (world_y - cam_y) * z
      When the camera moves right (cam_x increases), world tiles shift left on
      screen (opposite direction), giving natural relative motion.
    - Screen-to-world inverse mapping:
          world_x = cam_x + (screen_x - (vx + vw * 0.5)) / z
          world_y = cam_y + (screen_y - (vy + vh * 0.5)) / z
    """

    def __init__(self, viewport_rect, zoom=1.0, deadzone_w=110, deadzone_h=70, smoothing=0.12):
        self.viewport = pygame.Rect(viewport_rect)
        self.cam_x = 0.0
        self.cam_y = 0.0
        self.zoom = zoom
        self.deadzone_w = deadzone_w
        self.deadzone_h = deadzone_h
        self.smoothing = smoothing
        self.last_drawn_tiles = 0
        self.last_total_tiles = 0

    def set_viewport(self, rect):
        self.viewport = pygame.Rect(rect)

    def snap_to(self, wx, wy):
        self.cam_x = float(wx)
        self.cam_y = float(wy)

    def update(self, target_wx, target_wy, world_w, world_h):
        dx = target_wx - self.cam_x
        dy = target_wy - self.cam_y

        half_dz_w = self.deadzone_w * 0.5
        half_dz_h = self.deadzone_h * 0.5

        desired_x = self.cam_x
        desired_y = self.cam_y

        if dx > half_dz_w:
            desired_x = target_wx - half_dz_w
        elif dx < -half_dz_w:
            desired_x = target_wx + half_dz_w

        if dy > half_dz_h:
            desired_y = target_wy - half_dz_h
        elif dy < -half_dz_h:
            desired_y = target_wy + half_dz_h

        self.cam_x += (desired_x - self.cam_x) * self.smoothing
        self.cam_y += (desired_y - self.cam_y) * self.smoothing

        # Clamp camera within world bounds when world exceeds zoomed viewport
        visible_w = self.viewport.width / self.zoom
        visible_h = self.viewport.height / self.zoom
        if world_w > visible_w:
            min_cx = visible_w * 0.5
            max_cx = world_w - visible_w * 0.5
            self.cam_x = max(min_cx, min(max_cx, self.cam_x))
        else:
            self.cam_x = world_w * 0.5

        if world_h > visible_h:
            min_cy = visible_h * 0.5
            max_cy = world_h - visible_h * 0.5
            self.cam_y = max(min_cy, min(max_cy, self.cam_y))
        else:
            self.cam_y = world_h * 0.5

    def world_to_screen(self, wx, wy):
        sx = self.viewport.centerx + (wx - self.cam_x) * self.zoom
        sy = self.viewport.centery + (wy - self.cam_y) * self.zoom
        return sx, sy

    def screen_to_world(self, sx, sy):
        wx = self.cam_x + (sx - self.viewport.centerx) / self.zoom
        wy = self.cam_y + (sy - self.viewport.centery) / self.zoom
        return wx, wy

    def world_rect_to_screen(self, rect):
        sx, sy = self.world_to_screen(rect.x, rect.y)
        sw = max(1, int(round(rect.width * self.zoom)))
        sh = max(1, int(round(rect.height * self.zoom)))
        return pygame.Rect(int(round(sx)), int(round(sy)), sw, sh)


# ==============================================================================
# PLAYER ENTITY (BLUE = WASD / P1, RED = ARROWS / P2, STRICT STANDING OVERRIDE)
# ==============================================================================
class Player:
    GRAVITY = 0.62
    MOVE_SPEED = 5.4
    JUMP_VEL = -12.8
    COYOTE_MAX = 0.11  # seconds

    def __init__(self, name, color_tag, controls, spawn_pos):
        self.name = name
        self.color_tag = color_tag  # "blue" or "red"
        self.controls = controls    # dict with left, right, up
        self.spawn_x, self.spawn_y = spawn_pos
        self.rect = pygame.Rect(self.spawn_x, self.spawn_y, 38, 46)
        self.vx = 0.0
        self.vy = 0.0
        self.facing_left = False
        self.on_ground = False
        self.coyote_timer = 0.0
        self.jump_held = False
        self.anim_timer = 0.0
        self.anim_index = 0
        self.footstep_timer = 0.0
        self.alive = True
        self.reached_door = False
        self.gravity_inverted = False
        self.gravity_timer = 0.0
        self.screen_flip_timer = 0.0

    def reset(self, spawn_pos=None):
        if spawn_pos is not None:
            self.spawn_x, self.spawn_y = spawn_pos
        self.rect.topleft = (int(self.spawn_x), int(self.spawn_y))
        self.vx = 0.0
        self.vy = 0.0
        self.facing_left = False
        self.on_ground = False
        self.coyote_timer = 0.0
        self.jump_held = False
        self.anim_timer = 0.0
        self.anim_index = 0
        self.alive = True
        self.reached_door = False
        self.gravity_inverted = False
        self.gravity_timer = 0.0
        self.screen_flip_timer = 0.0

    def update(self, dt, keys, solid_rects):
        if not self.alive or self.reached_door:
            return

        if self.gravity_timer > 0:
            self.gravity_timer -= dt
            if self.gravity_timer <= 0:
                self.gravity_inverted = False

        if self.screen_flip_timer > 0:
            self.screen_flip_timer -= dt

        move_left = keys[self.controls["left"]]
        move_right = keys[self.controls["right"]]
        jump_pressed = keys[self.controls["up"]]

        # Horizontal input & mirror direction
        self.vx = 0.0
        if move_left and not move_right:
            self.vx = -self.MOVE_SPEED
            self.facing_left = True
        elif move_right and not move_left:
            self.vx = self.MOVE_SPEED
            self.facing_left = False

        # Coyote time tracking
        if self.on_ground:
            self.coyote_timer = self.COYOTE_MAX
        else:
            self.coyote_timer = max(0.0, self.coyote_timer - dt)

        grav_dir = -1.0 if self.gravity_inverted else 1.0

        # Jump initiation
        if jump_pressed and not self.jump_held and self.coyote_timer > 0:
            self.vy = self.JUMP_VEL * grav_dir
            self.on_ground = False
            self.coyote_timer = 0.0
            play_sound(SFX_JUMP, volume=0.45)

        # Variable-height jump: cutting jump button early reduces upward velocity
        if not jump_pressed and self.jump_held:
            if not self.gravity_inverted and self.vy < -4.0:
                self.vy *= 0.55
            elif self.gravity_inverted and self.vy > 4.0:
                self.vy *= 0.55

        self.jump_held = jump_pressed

        # Apply gravity
        self.vy += self.GRAVITY * grav_dir
        self.vy = max(-16.0, min(16.0, self.vy))

        # Move & collide X
        self.rect.x += int(round(self.vx))
        for s in solid_rects:
            if self.rect.colliderect(s):
                if self.vx > 0:
                    self.rect.right = s.left
                elif self.vx < 0:
                    self.rect.left = s.right

        # Move & collide Y
        self.rect.y += int(round(self.vy))
        was_on_ground = self.on_ground
        self.on_ground = False
        for s in solid_rects:
            if self.rect.colliderect(s):
                if not self.gravity_inverted:
                    if self.vy >= 0:
                        self.rect.bottom = s.top
                        self.vy = 0.0
                        self.on_ground = True
                    elif self.vy < 0:
                        self.rect.top = s.bottom
                        self.vy = 0.0
                else:
                    if self.vy <= 0:
                        self.rect.top = s.bottom
                        self.vy = 0.0
                        self.on_ground = True
                    elif self.vy > 0:
                        self.rect.bottom = s.top
                        self.vy = 0.0

        # Change #2: Standing state logic
        # Whenever there is no movement input (no left/right/up), grounded, and idle,
        # standing frame strictly overrides run and jump frames.
        no_movement_input = (not move_left) and (not move_right) and (not jump_pressed)
        is_idle_standing = no_movement_input and self.on_ground and abs(self.vx) < 0.01

        if is_idle_standing:
            self.anim_index = 0
            self.anim_timer = 0.0
            self.footstep_timer = 0.0
        elif not self.on_ground:
            self.anim_timer += dt * 9.0
            jump_len = len(blue_jump_frames if self.color_tag == "blue" else red_jump_frames)
            self.anim_index = int(self.anim_timer) % max(1, jump_len)
        else:
            self.anim_timer += dt * 13.0
            run_len = len(blue_run_frames if self.color_tag == "blue" else red_run_frames)
            self.anim_index = int(self.anim_timer) % max(1, run_len)
            self.footstep_timer += dt
            if self.footstep_timer >= 0.26:
                self.footstep_timer = 0.0
                play_sound(SFX_FOOTSTEP, volume=0.22)

    def get_sprite(self, keys):
        move_left = keys[self.controls["left"]]
        move_right = keys[self.controls["right"]]
        jump_pressed = keys[self.controls["up"]]
        no_movement_input = (not move_left) and (not move_right) and (not jump_pressed)

        if self.color_tag == "blue":
            standing_img = blue_player_standing
            run_frames = blue_run_frames
            jump_frames = blue_jump_frames
        else:
            standing_img = red_player_standing
            run_frames = red_run_frames
            jump_frames = red_jump_frames

        # Strict standing override when grounded with no movement input
        if no_movement_input and self.on_ground and abs(self.vx) < 0.01:
            chosen = standing_img
        elif not self.on_ground:
            chosen = jump_frames[self.anim_index % len(jump_frames)]
        else:
            chosen = run_frames[self.anim_index % len(run_frames)]

        # Backwards movement uses mirror/flip principle
        flip_x = self.facing_left
        flip_y = self.gravity_inverted
        if flip_x or flip_y:
            return pygame.transform.flip(chosen, flip_x, flip_y)
        return chosen


# ==============================================================================
# TROLL TRAPS (8 TYPES: FALLING FLOOR, HIDDEN SPIKE, RUNAWAY DOOR, MOVING/VANISH,
#                 CRUSHER, REVERSE GRAVITY, SCREEN FLIP, INVISIBLE BLOCK)
# ==============================================================================
class TrollTrap:
    def __init__(self, cfg):
        self.cfg = dict(cfg)
        self.type = cfg["type"]
        self.gx = int(cfg.get("gx", 10))
        self.gy = int(cfg.get("gy", 10))
        self.base_x = self.gx * TILE_SIZE
        self.base_y = self.gy * TILE_SIZE
        self.rect = pygame.Rect(self.base_x, self.base_y, TILE_SIZE, TILE_SIZE)
        self.reset()

    def reset(self):
        self.rect = pygame.Rect(self.base_x, self.base_y, TILE_SIZE, TILE_SIZE)
        self.triggered = False
        self.trigger_count = 0
        self.timer = 0.0
        self.active_timer = 0.0
        self.gone = False
        self.revealed = False
        self.phase = 0.0
        self.spike_offset_y = 0.0

    @staticmethod
    def _dist_to_players(center_x, center_y, players):
        best = 999999.0
        for p in players:
            if not p.alive:
                continue
            d = math.hypot(p.rect.centerx - center_x, p.rect.centery - center_y)
            if d < best:
                best = d
        return best

    def update(self, dt, players, door_rect):
        if self.gone:
            return
        self.phase += dt
        dist = self._dist_to_players(self.rect.centerx, self.rect.centery, players)

        if self.type == "falling_floor":
            trig_dist = self.cfg.get("trigger_dist", 95)
            delay = self.cfg.get("delay", 0.12)
            if not self.triggered and dist <= trig_dist:
                self.triggered = True
                self.timer = delay
            elif self.triggered:
                if self.timer > 0:
                    self.timer -= dt
                else:
                    self.active_timer += dt
                    self.rect.y += int(round(360 * dt))
                    if self.active_timer > 1.8:
                        self.gone = True

        elif self.type == "hidden_spike":
            trig_dist = self.cfg.get("trigger_dist", 120)
            slide_dy = self.cfg.get("slide_dy", -44)
            if not self.triggered and dist <= trig_dist:
                self.triggered = True
            if self.triggered:
                target_y = self.base_y + slide_dy
                if self.rect.y > target_y:
                    self.rect.y = max(target_y, self.rect.y - int(round(320 * dt)))

        elif self.type == "runaway_door":
            trig_dist = self.cfg.get("trigger_dist", 130)
            max_trigs = self.cfg.get("max_triggers", 2)
            dx = self.cfg.get("dx", -60)
            dy = self.cfg.get("dy", -25)
            d_door = self._dist_to_players(door_rect.centerx, door_rect.centery, players)
            if self.trigger_count < max_trigs and d_door <= trig_dist:
                self.trigger_count += 1
                door_rect.x += dx
                door_rect.y += dy
                self.rect.topleft = door_rect.topleft

        elif self.type == "moving_platform":
            move_dx = self.cfg.get("move_dx", 110)
            move_dy = self.cfg.get("move_dy", 0)
            speed = self.cfg.get("speed", 2.2)
            vanish_after = self.cfg.get("vanish_after", 0.0)
            t = 0.5 - 0.5 * math.cos(self.phase * speed)
            self.rect.x = int(round(self.base_x + move_dx * t))
            self.rect.y = int(round(self.base_y + move_dy * t))
            if dist <= 65:
                self.triggered = True
            if vanish_after > 0 and self.triggered:
                self.active_timer += dt
                if self.active_timer >= vanish_after:
                    self.gone = True

        elif self.type == "crusher":
            trig_dist = self.cfg.get("trigger_dist", 135)
            drop_dist = self.cfg.get("drop_dist", 260)
            speed = self.cfg.get("speed", 12)
            if not self.triggered and dist <= trig_dist:
                self.triggered = True
            if self.triggered:
                target_y = self.base_y + drop_dist
                if self.rect.y < target_y:
                    self.rect.y = min(target_y, self.rect.y + speed)
                    if self.rect.y >= target_y:
                        play_sound(SFX_EXPLOSION, volume=0.35)

        elif self.type == "reverse_gravity":
            trig_dist = self.cfg.get("trigger_dist", 95)
            dur = self.cfg.get("duration", 2.2)
            if dist <= trig_dist:
                for p in players:
                    if p.alive and p.rect.colliderect(self.rect.inflate(40, 40)):
                        p.gravity_inverted = True
                        p.gravity_timer = dur

        elif self.type == "screen_flip":
            trig_dist = self.cfg.get("trigger_dist", 100)
            dur = self.cfg.get("duration", 2.5)
            if dist <= trig_dist:
                for p in players:
                    if p.alive and p.rect.colliderect(self.rect.inflate(45, 45)):
                        p.screen_flip_timer = dur

        elif self.type == "invisible_block":
            rev_dist = self.cfg.get("reveal_dist", 85)
            if dist <= rev_dist:
                self.revealed = True

    def get_solid_rect(self):
        if self.gone:
            return None
        if self.type in ("falling_floor", "moving_platform", "invisible_block", "crusher"):
            return self.rect
        return None

    def check_lethal(self, player):
        if self.gone or not player.alive:
            return False
        if self.type == "hidden_spike" and self.triggered:
            hitbox = self.rect.inflate(-12, -10)
            return player.rect.colliderect(hitbox)
        if self.type == "crusher" and self.triggered:
            return player.rect.colliderect(self.rect.inflate(-4, -4))
        return False

    def draw(self, surface, camera, editor_mode=False):
        if self.gone and not editor_mode:
            return
        srect = camera.world_rect_to_screen(self.rect)
        if not srect.colliderect(camera.viewport):
            return

        if self.type == "falling_floor":
            surf = pygame.transform.scale(different_blocks[1], srect.size)
            if self.triggered:
                pygame.draw.rect(surf, (255, 190, 50), surf.get_rect(), 2)
            surface.blit(surf, srect)

        elif self.type == "hidden_spike":
            if self.triggered or editor_mode:
                surf = pygame.transform.scale(spike_image, srect.size)
                if not self.triggered and editor_mode:
                    surf.set_alpha(110)
                surface.blit(surf, srect)

        elif self.type == "moving_platform":
            surf = pygame.transform.scale(different_blocks[2], srect.size)
            pygame.draw.rect(surf, (90, 230, 180), surf.get_rect(), 2)
            surface.blit(surf, srect)

        elif self.type == "crusher":
            surf = pygame.transform.scale(different_blocks[3], srect.size)
            pygame.draw.rect(surf, (240, 65, 65), surf.get_rect(), 3)
            surface.blit(surf, srect)

        elif self.type == "invisible_block":
            if self.revealed:
                surf = pygame.transform.scale(different_blocks[4], srect.size)
                surface.blit(surf, srect)
            elif editor_mode:
                pygame.draw.rect(surface, (180, 180, 255), srect, 1)

        elif self.type in ("fake_checkpoint", "reverse_gravity", "screen_flip"):
            color_map = {
                "fake_checkpoint": (255, 215, 70),
                "reverse_gravity": (150, 110, 255),
                "screen_flip": (255, 95, 185),
            }
            col = color_map[self.type]
            if editor_mode or self.type == "fake_checkpoint":
                pygame.draw.rect(surface, col, srect, 2)
                lbl = FONT_SM.render(self.type[:3].upper(), True, col)
                surface.blit(lbl, (srect.x + 4, srect.y + 4))


# ==============================================================================
# LEVEL CONTAINER & PARALLAX / CULLING RENDERER
# ==============================================================================
class LevelInstance:
    def __init__(self, level_dict):
        self.load_from_dict(level_dict)

    def load_from_dict(self, level_dict):
        self.name = level_dict.get("name", "Custom Level")
        self.grid = [list(row) for row in level_dict["map"]]
        self.rows = len(self.grid)
        self.cols = max((len(r) for r in self.grid), default=1)
        self.world_w = self.cols * TILE_SIZE
        self.world_h = self.rows * TILE_SIZE

        self.static_tiles = []  # (pygame.Rect, block_idx)
        self.spawn_pos = (100, 300)
        self.door_rect = pygame.Rect(self.world_w - 150, 200, TILE_SIZE, int(TILE_SIZE * 1.4))

        for r, row in enumerate(self.grid):
            for c, ch in enumerate(row):
                x = c * TILE_SIZE
                y = r * TILE_SIZE
                if ch == "#":
                    self.static_tiles.append((pygame.Rect(x, y, TILE_SIZE, TILE_SIZE), 0))
                elif ch == "B":
                    self.static_tiles.append((pygame.Rect(x, y, TILE_SIZE, TILE_SIZE), 1))
                elif ch == "S":
                    self.spawn_pos = (x, y)
                elif ch == "D":
                    self.door_rect = pygame.Rect(x, y - int(TILE_SIZE * 0.4), TILE_SIZE, int(TILE_SIZE * 1.4))

        self.traps = [TrollTrap(t) for t in level_dict.get("traps", [])]

    def reset_traps(self):
        for t in self.traps:
            t.reset()

    def get_all_solids(self):
        solids = [rect for rect, _ in self.static_tiles]
        for t in self.traps:
            sr = t.get_solid_rect()
            if sr is not None:
                solids.append(sr)
        return solids

    def draw_parallax_bg(self, surface, camera):
        # Multi-layer parallax scrolling slower than foreground camera movement
        vp = camera.viewport
        surface.fill((22, 26, 42), vp)

        layers = [
            (0.15, (34, 40, 64), 180, 120),
            (0.35, (46, 54, 84), 120, 80),
        ]
        for factor, col, spacing, h in layers:
            offset_x = int(-(camera.cam_x * factor)) % spacing
            y_base = vp.bottom - h
            for x in range(vp.left - spacing + offset_x, vp.right + spacing, spacing):
                bar = pygame.Rect(x, y_base, spacing - 14, h)
                clipped = bar.clip(vp)
                if clipped.width > 0 and clipped.height > 0:
                    pygame.draw.rect(surface, col, clipped)

    def draw_world(self, surface, camera, players, keys, editor_mode=False, flip_screen=False):
        vp = camera.viewport
        prev_clip = surface.get_clip()
        surface.set_clip(vp)

        # Optional temporary render surface when screen_flip trap is active
        target_surf = surface
        if flip_screen:
            target_surf = pygame.Surface(vp.size, pygame.SRCALPHA)

        def dest_rect(r):
            sr = camera.world_rect_to_screen(r)
            if flip_screen:
                return sr.move(-vp.x, -vp.y)
            return sr

        def dest_point(pt):
            if flip_screen:
                return (pt[0] - vp.x, pt[1] - vp.y)
            return pt

        # Parallax background
        if flip_screen:
            temp_cam = Camera((0, 0, vp.width, vp.height), zoom=camera.zoom)
            temp_cam.snap_to(camera.cam_x, camera.cam_y)
            self.draw_parallax_bg(target_surf, temp_cam)
        else:
            self.draw_parallax_bg(target_surf, camera)

        # Frustum culling over static tiles
        drawn = 0
        total = len(self.static_tiles)
        for rect, b_idx in self.static_tiles:
            srect = camera.world_rect_to_screen(rect)
            if srect.colliderect(vp):
                drawn += 1
                img = pygame.transform.scale(different_blocks[b_idx % len(different_blocks)], srect.size)
                target_surf.blit(img, dest_point(srect.topleft))

        camera.last_drawn_tiles = drawn
        camera.last_total_tiles = total

        # Draw door
        d_srect = camera.world_rect_to_screen(self.door_rect)
        if d_srect.colliderect(vp):
            d_img = pygame.transform.scale(game_door_image, d_srect.size)
            target_surf.blit(d_img, dest_point(d_srect.topleft))

        # Draw traps
        for trap in self.traps:
            if flip_screen:
                local_cam = Camera((0, 0, vp.width, vp.height), zoom=camera.zoom)
                local_cam.snap_to(camera.cam_x, camera.cam_y)
                trap.draw(target_surf, local_cam, editor_mode=editor_mode)
            else:
                trap.draw(target_surf, camera, editor_mode=editor_mode)

        # Draw players
        for p in players:
            if not p.alive:
                continue
            p_srect = camera.world_rect_to_screen(p.rect)
            if p_srect.colliderect(vp):
                sprite = p.get_sprite(keys)
                scaled_sprite = pygame.transform.smoothscale(sprite, p_srect.size)
                target_surf.blit(scaled_sprite, dest_point(p_srect.topleft))

        if flip_screen:
            flipped = pygame.transform.flip(target_surf, True, True)
            surface.blit(flipped, vp.topleft)

        pygame.draw.rect(surface, (85, 95, 130), vp, 2)
        surface.set_clip(prev_clip)


# ==============================================================================
# MINIMAP RENDERER (THIRD VIEWPORT BETWEEN SPLIT SCREENS NEAR BOTTOM)
# ==============================================================================
def draw_minimap(surface, minimap_rect, level, players):
    pygame.draw.rect(surface, (15, 18, 28), minimap_rect)
    pygame.draw.rect(surface, (235, 195, 65), minimap_rect, 2)

    pad = 6
    inner_w = max(1, minimap_rect.width - pad * 2)
    inner_h = max(1, minimap_rect.height - pad * 2)
    scale_x = inner_w / max(1, level.world_w)
    scale_y = inner_h / max(1, level.world_h)
    scale = min(scale_x, scale_y)

    ox = minimap_rect.x + pad + (inner_w - level.world_w * scale) * 0.5
    oy = minimap_rect.y + pad + (inner_h - level.world_h * scale) * 0.5

    for rect, _ in level.static_tiles:
        mr = pygame.Rect(
            int(ox + rect.x * scale),
            int(oy + rect.y * scale),
            max(2, int(rect.width * scale)),
            max(2, int(rect.height * scale)),
        )
        pygame.draw.rect(surface, (125, 135, 165), mr)

    dr = pygame.Rect(
        int(ox + level.door_rect.x * scale),
        int(oy + level.door_rect.y * scale),
        max(3, int(level.door_rect.width * scale)),
        max(3, int(level.door_rect.height * scale)),
    )
    pygame.draw.rect(surface, (250, 210, 50), dr)

    for p in players:
        if not p.alive:
            continue
        col = (50, 150, 255) if p.color_tag == "blue" else (245, 70, 70)
        pr = pygame.Rect(
            int(ox + p.rect.x * scale),
            int(oy + p.rect.y * scale),
            max(4, int(p.rect.width * scale)),
            max(4, int(p.rect.height * scale)),
        )
        pygame.draw.rect(surface, col, pr)


# ==============================================================================
# MAIN APPLICATION LOOP
# ==============================================================================
levels_data = load_levels()
current_level_idx = 0
level = LevelInstance(levels_data[current_level_idx])

p1_controls = {"left": pygame.K_a, "right": pygame.K_d, "up": pygame.K_w}
p2_controls = {"left": pygame.K_LEFT, "right": pygame.K_RIGHT, "up": pygame.K_UP}

player_blue = Player("P1 (Blue)", "blue", p1_controls, level.spawn_pos)
player_red = Player("P2 (Red)", "red", p2_controls, (level.spawn_pos[0] + 44, level.spawn_pos[1]))

cam_single = Camera((0, 0, WIDTH, HEIGHT), zoom=1.05)
cam_left = Camera((0, 46, WIDTH // 2 - 4, HEIGHT - 46), zoom=1.0)
cam_right = Camera((WIDTH // 2 + 4, 46, WIDTH // 2 - 4, HEIGHT - 46), zoom=1.0)
minimap_rect = pygame.Rect(WIDTH // 2 - 140, HEIGHT - 155, 280, 140)

game_state = "home_page"   # "home_page" | "game_page" | "victory_page"
game_mode = "none"         # "none" | "player1" | "player2"
editor_mode = False
editor_brush = "#"         # "#", "B", ".", "S", "D", or trap type string
editor_palette = [
    "#",
    "B",
    ".",
    "S",
    "D",
    "falling_floor",
    "hidden_spike",
    "runaway_door",
    "moving_platform",
    "crusher",
    "reverse_gravity",
    "screen_flip",
    "invisible_block",
]

home_btn_click = False
game_btn_click = False
bg_music_started = False

deaths = 0
run_elapsed = 0.0
status_banner = ""
status_timer = 0.0


def set_banner(msg, duration=2.2):
    global status_banner, status_timer
    status_banner = msg
    status_timer = duration


def start_mode(mode):
    global game_state, game_mode, current_level_idx, level, deaths, run_elapsed, editor_mode
    game_mode = mode
    game_state = "game_page"
    editor_mode = False
    current_level_idx = 0
    deaths = 0
    run_elapsed = 0.0
    level = LevelInstance(levels_data[current_level_idx])
    player_blue.reset(level.spawn_pos)
    player_red.reset((level.spawn_pos[0] + 44, level.spawn_pos[1]))
    cam_single.snap_to(player_blue.rect.centerx, player_blue.rect.centery)
    cam_left.snap_to(player_blue.rect.centerx, player_blue.rect.centery)
    cam_right.snap_to(player_red.rect.centerx, player_red.rect.centery)
    set_banner(f"{level.name} — Reach the door!", 2.5)


def load_level_index(idx):
    global current_level_idx, level
    current_level_idx = idx % len(levels_data)
    level = LevelInstance(levels_data[current_level_idx])
    player_blue.reset(level.spawn_pos)
    player_red.reset((level.spawn_pos[0] + 44, level.spawn_pos[1]))
    cam_single.snap_to(player_blue.rect.centerx, player_blue.rect.centery)
    cam_left.snap_to(player_blue.rect.centerx, player_blue.rect.centery)
    cam_right.snap_to(player_red.rect.centerx, player_red.rect.centery)
    set_banner(f"{level.name}", 2.0)


def kill_and_respawn(players_list):
    global deaths
    deaths += 1
    play_sound(SFX_EXPLOSION, volume=0.6)
    level.reset_traps()
    for i, p in enumerate(players_list):
        offset = i * 44
        p.reset((level.spawn_pos[0] + offset, level.spawn_pos[1]))
    set_banner(f"Trolled! Deaths: {deaths}", 1.5)


def handle_editor_click(sx, sy, button):
    global editor_brush
    active_cam = cam_single if game_mode == "player1" else (cam_left if sx < WIDTH // 2 else cam_right)
    if not active_cam.viewport.collidepoint((sx, sy)):
        return
    wx, wy = active_cam.screen_to_world(sx, sy)
    gx = int(wx // TILE_SIZE)
    gy = int(wy // TILE_SIZE)
    if not (0 <= gy < level.rows and 0 <= gx < level.cols):
        return

    lvl_dict = levels_data[current_level_idx]
    if button == 1:
        if editor_brush in ("#", "B", ".", "S", "D"):
            lvl_dict["map"][gy] = lvl_dict["map"][gy][:gx] + editor_brush + lvl_dict["map"][gy][gx + 1 :]
        else:
            lvl_dict.setdefault("traps", []).append({"type": editor_brush, "gx": gx, "gy": gy})
        save_levels(levels_data)
        level.load_from_dict(lvl_dict)
        set_banner(f"Edited ({gx}, {gy}) -> {editor_brush}", 1.2)
    elif button == 3:
        lvl_dict["map"][gy] = lvl_dict["map"][gy][:gx] + "." + lvl_dict["map"][gy][gx + 1 :]
        lvl_dict["traps"] = [
            t for t in lvl_dict.get("traps", []) if not (int(t.get("gx", -1)) == gx and int(t.get("gy", -1)) == gy)
        ]
        save_levels(levels_data)
        level.load_from_dict(lvl_dict)
        set_banner(f"Cleared ({gx}, {gy})", 1.2)


running = True
while running:
    dt = clock.tick(FPS) / 1000.0
    dt = min(dt, 0.05)

    if status_timer > 0:
        status_timer -= dt
        if status_timer <= 0:
            status_banner = ""

    if not bg_music_started and SFX_BG_MUSIC is not None:
        play_sound(SFX_BG_MUSIC, loops=-1, volume=0.25)
        bg_music_started = True

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        elif event.type == pygame.KEYDOWN:
            if game_state == "game_page":
                if event.key == pygame.K_e:
                    editor_mode = not editor_mode
                    set_banner("Editor ON (E toggle, Q brush, 1-8 level)" if editor_mode else "Editor OFF", 2.0)
                elif editor_mode and event.key == pygame.K_q:
                    idx = (editor_palette.index(editor_brush) + 1) % len(editor_palette)
                    editor_brush = editor_palette[idx]
                    set_banner(f"Brush: {editor_brush}", 1.3)
                elif pygame.K_1 <= event.key <= pygame.K_8:
                    load_level_index(event.key - pygame.K_1)
                elif event.key == pygame.K_r:
                    load_level_index(current_level_idx)
                elif event.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                    cam_single.zoom = max(0.65, round(cam_single.zoom - 0.1, 2))
                    cam_left.zoom = max(0.65, round(cam_left.zoom - 0.1, 2))
                    cam_right.zoom = max(0.65, round(cam_right.zoom - 0.1, 2))
                elif event.key in (pygame.K_EQUALS, pygame.K_PLUS, pygame.K_KP_PLUS):
                    cam_single.zoom = min(1.65, round(cam_single.zoom + 0.1, 2))
                    cam_left.zoom = min(1.65, round(cam_left.zoom + 0.1, 2))
                    cam_right.zoom = min(1.65, round(cam_right.zoom + 0.1, 2))

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if game_state == "home_page":
                if (
                    btn1_rect.collidepoint(event.pos)
                    or btn2_rect.collidepoint(event.pos)
                    or btn3_rect.collidepoint(event.pos)
                    or btn4_rect.collidepoint(event.pos)
                ):
                    home_btn_click = True
            elif game_state == "game_page":
                if btn4_rect.collidepoint(event.pos) or btn5_rect.collidepoint(event.pos):
                    game_btn_click = True
                elif editor_mode:
                    handle_editor_click(event.pos[0], event.pos[1], 1)

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 3:
            if game_state == "game_page" and editor_mode:
                handle_editor_click(event.pos[0], event.pos[1], 3)

        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if game_state == "home_page":
                if home_btn_click and btn1_rect.collidepoint(event.pos):
                    home_btn_click = False
                    start_mode("player1")
                elif home_btn_click and btn2_rect.collidepoint(event.pos):
                    home_btn_click = False
                    start_mode("player2")
                elif home_btn_click and btn3_rect.collidepoint(event.pos):
                    home_btn_click = False
                    running = False
                elif home_btn_click and btn4_rect.collidepoint(event.pos):
                    home_btn_click = False
                    running = False
                home_btn_click = False
            elif game_state == "game_page":
                if game_btn_click and btn4_rect.collidepoint(event.pos):
                    game_btn_click = False
                    running = False
                elif game_btn_click and btn5_rect.collidepoint(event.pos):
                    game_btn_click = False
                    game_state = "home_page"
                    game_mode = "none"
                    editor_mode = False
                game_btn_click = False

    # ==========================================================================
    # HOME PAGE
    # ==========================================================================
    if game_state == "home_page":
        screen.blit(h_bg, (0, 0))
        screen.blit(btn1, btn1_rect)
        screen.blit(btn2, btn2_rect)
        screen.blit(btn3, btn3_rect)
        screen.blit(btn4, btn4_rect)

        board = load_leaderboard()
        lb_box = pygame.Rect(28, 30, 330, 220)
        pygame.draw.rect(screen, (15, 18, 32), lb_box)
        pygame.draw.rect(screen, (95, 115, 175), lb_box, 2)
        screen.blit(FONT_MD.render("TOP RUNS (Deaths / Time)", True, (250, 215, 80)), (lb_box.x + 12, lb_box.y + 10))
        if not board:
            screen.blit(FONT_SM.render("No completed runs yet.", True, (190, 200, 220)), (lb_box.x + 12, lb_box.y + 46))
        else:
            for idx, entry in enumerate(board[:6]):
                line = f"#{idx+1} [{entry['mode'][:2]}] {entry['deaths']}d  {entry['time_sec']}s"
                screen.blit(FONT_SM.render(line, True, (220, 230, 245)), (lb_box.x + 12, lb_box.y + 44 + idx * 26))

        pygame.display.flip()

    # ==========================================================================
    # GAME PAGE (SINGLE-PLAYER OR TWO-PLAYER SPLIT + MINIMAP)
    # ==========================================================================
    elif game_state == "game_page":
        keys = pygame.key.get_pressed()
        active_players = [player_blue] if game_mode == "player1" else [player_blue, player_red]

        if not editor_mode:
            run_elapsed += dt
            solids = level.get_all_solids()

            for p in active_players:
                p.update(dt, keys, solids)

            for trap in level.traps:
                trap.update(dt, active_players, level.door_rect)

            # Check hazard collisions or falling out of world
            died = False
            for p in active_players:
                if p.rect.top > level.world_h + 60 or p.rect.bottom < -60:
                    died = True
                    break
                for trap in level.traps:
                    if trap.check_lethal(p):
                        died = True
                        break
                if died:
                    break

            if died:
                kill_and_respawn(active_players)
            else:
                # Check door progression
                for p in active_players:
                    if p.rect.colliderect(level.door_rect):
                        p.reached_door = True

                level_cleared = (
                    player_blue.reached_door
                    if game_mode == "player1"
                    else (player_blue.reached_door and player_red.reached_door)
                )
                if level_cleared:
                    play_sound(SFX_ENTERED_DOOR, volume=0.6)
                    if current_level_idx + 1 < len(levels_data):
                        load_level_index(current_level_idx + 1)
                    else:
                        record_run(game_mode, run_elapsed, deaths)
                        game_state = "victory_page"

        screen.fill((18, 22, 34))

        if game_mode == "player1":
            cam_single.set_viewport((0, 46, WIDTH, HEIGHT - 46))
            cam_single.update(player_blue.rect.centerx, player_blue.rect.centery, level.world_w, level.world_h)
            level.draw_world(
                screen,
                cam_single,
                [player_blue],
                keys,
                editor_mode=editor_mode,
                flip_screen=(player_blue.screen_flip_timer > 0),
            )
            cull_info = f"Tiles: {cam_single.last_drawn_tiles}/{cam_single.last_total_tiles} | Zoom: {cam_single.zoom:.2f}x"
        else:
            cam_left.set_viewport((0, 46, WIDTH // 2 - 4, HEIGHT - 46))
            cam_right.set_viewport((WIDTH // 2 + 4, 46, WIDTH // 2 - 4, HEIGHT - 46))
            cam_left.update(player_blue.rect.centerx, player_blue.rect.centery, level.world_w, level.world_h)
            cam_right.update(player_red.rect.centerx, player_red.rect.centery, level.world_w, level.world_h)

            level.draw_world(
                screen,
                cam_left,
                [player_blue, player_red],
                keys,
                editor_mode=editor_mode,
                flip_screen=(player_blue.screen_flip_timer > 0),
            )
            level.draw_world(
                screen,
                cam_right,
                [player_blue, player_red],
                keys,
                editor_mode=editor_mode,
                flip_screen=(player_red.screen_flip_timer > 0),
            )
            draw_minimap(screen, minimap_rect, level, [player_blue, player_red])
            total_d = cam_left.last_drawn_tiles + cam_right.last_drawn_tiles
            total_t = cam_left.last_total_tiles + cam_right.last_total_tiles
            cull_info = f"Tiles: {total_d}/{total_t} | Zoom: {cam_left.zoom:.2f}x"

        # Top HUD bar
        pygame.draw.rect(screen, (14, 17, 28), (0, 0, WIDTH, 46))
        hud_text = (
            f"{level.name}  |  Time: {run_elapsed:.1f}s  |  Deaths: {deaths}  |  {cull_info}  |  "
            f"[E] Editor  [1-8] Level  [R] Reset  [+/-] Zoom"
        )
        screen.blit(FONT_SM.render(hud_text, True, (230, 238, 250)), (14, 14))

        if editor_mode:
            ed_txt = FONT_MD.render(f"EDITOR ON — Brush: {editor_brush} (LMB place, RMB clear, Q cycle)", True, (255, 210, 70))
            screen.blit(ed_txt, (14, 56))

        if status_banner:
            banner_surf = FONT_MD.render(status_banner, True, (255, 240, 140))
            bx = WIDTH // 2 - banner_surf.get_width() // 2
            pygame.draw.rect(screen, (20, 24, 38), (bx - 12, 54, banner_surf.get_width() + 24, 32))
            screen.blit(banner_surf, (bx, 58))

        screen.blit(btn5, btn5_rect)
        screen.blit(btn4, btn4_rect)
        pygame.display.flip()

    # ==========================================================================
    # VICTORY / RUN SUMMARY PAGE
    # ==========================================================================
    elif game_state == "victory_page":
        screen.fill((20, 26, 42))
        title = FONT_LG.render("ALL 8 LEVELS CLEARED!", True, (250, 215, 70))
        stats = FONT_MD.render(f"Mode: {game_mode}   |   Total Time: {run_elapsed:.2f}s   |   Deaths: {deaths}", True, (235, 242, 255))
        hint = FONT_MD.render("Click HOME to return to menu or CLOSE to exit.", True, (170, 220, 180))
        screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 230))
        screen.blit(stats, (WIDTH // 2 - stats.get_width() // 2, 300))
        screen.blit(hint, (WIDTH // 2 - hint.get_width() // 2, 360))
        screen.blit(btn5, btn5_rect)
        screen.blit(btn4, btn4_rect)
        pygame.display.flip()

pygame.quit()
sys.exit()