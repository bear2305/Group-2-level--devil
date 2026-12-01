import math
import os
import random
import time
import pygame

pygame.init()
try:
    pygame.mixer.init()
    AUDIO_READY = True
except pygame.error:
    AUDIO_READY = False

width, height = 1500, 800
screen = pygame.display.set_mode((width, height))
pygame.display.set_caption("level devil")
clock = pygame.time.Clock()
FPS = 60

FONT_SM = pygame.font.SysFont("arial", 16, bold=True)
FONT_MD = pygame.font.SysFont("arial", 22, bold=True)
FONT_LG = pygame.font.SysFont("arial", 34, bold=True)

TILE_SIZE = 48

# ---------------------------------------------------------------------------
# SOUND EFFECTS (gracefully falls back if a file or audio device is absent)
# ---------------------------------------------------------------------------
def load_sound(path, volume=0.5):
    if not AUDIO_READY or not os.path.exists(path):
        return None
    try:
        snd = pygame.mixer.Sound(path)
        snd.set_volume(volume)
        return snd
    except pygame.error:
        return None

if AUDIO_READY and os.path.exists("homepage_bg_music.wav"):
    try:
        pygame.mixer.music.load("homepage_bg_music.wav")
        pygame.mixer.music.set_volume(0.35)
        pygame.mixer.music.play(-1)
    except pygame.error:
        pass

SND_JUMP = load_sound("jump.mp3", 0.45)
SND_EXPLOSION = load_sound("explosion.wav", 0.6)
SND_DOOR = load_sound("entered_door.wav", 0.6)
SND_FOOTSTEP = load_sound("footstep.mp3", 0.25)

# ---------------------------------------------------------------------------
# HOME PAGE & UI BUTTONS (preserved from starter foundation)
# ---------------------------------------------------------------------------
h_bg = pygame.image.load("home_bg.jpeg").convert()
h_bg = pygame.transform.smoothscale(h_bg, (width, height))
home_btn_click = False
game_btn_click = False
game_mode = "none"

btn1_w = width / 4
btn1_h = height / 6.67
btn1_w_pos = (width / 2) - (btn1_w / 2)

btn4_w = width * 0.055
btn4_h = height * 0.063
btn4_w_pos = width - btn4_w

btn5_w = width * 0.10
btn5_h = height * 0.063
btn5_w_pos = width - (btn4_w * 0.02) - btn5_w - btn4_w

btn1 = pygame.image.load("single_btn.jpg").convert()
btn1 = pygame.transform.smoothscale(btn1, (int(btn1_w), int(btn1_h)))

btn2 = pygame.image.load("double_btn.jpg").convert()
btn2 = pygame.transform.smoothscale(btn2, (int(btn1_w), int(btn1_h)))

btn3 = pygame.image.load("quit_btn.jpg").convert()
btn3 = pygame.transform.smoothscale(btn3, (int(btn1_w), int(btn1_h)))

btn4 = pygame.image.load("close_btn.jpg").convert()
btn4 = pygame.transform.smoothscale(btn4, (int(btn4_w), int(btn4_h)))

btn5 = pygame.image.load("home_btn.jpg").convert()
btn5 = pygame.transform.smoothscale(btn5, (int(btn5_w), int(btn5_h)))

btn1_rect = btn1.get_rect(topleft=(btn1_w_pos, height * 0.5))
btn2_rect = btn2.get_rect(topleft=(btn1_w_pos, height * 0.67))
btn3_rect = btn3.get_rect(topleft=(btn1_w_pos, height * 0.84))
btn4_rect = btn4.get_rect(topleft=(btn4_w_pos, 0))
btn5_rect = btn5.get_rect(topleft=(btn5_w_pos, 0))

# ---------------------------------------------------------------------------
# GAME SPRITES
# ---------------------------------------------------------------------------
blue_player_standing = pygame.image.load("sprites/blue-run/tile1.png").convert_alpha()
red_player_standing = pygame.image.load("sprites/red-run/tile1.png").convert_alpha()
game_door_image = pygame.image.load("door.png").convert_alpha()
spike_image = pygame.image.load("spike.png").convert_alpha()

blue_run_frames = [
    pygame.image.load("sprites/blue-run/tile2.png").convert_alpha(),
    pygame.image.load("sprites/blue-run/tile3.png").convert_alpha(),
    pygame.image.load("sprites/blue-run/tile4.png").convert_alpha(),
    pygame.image.load("sprites/blue-run/tile5.png").convert_alpha(),
    pygame.image.load("sprites/blue-run/tile6.png").convert_alpha(),
    pygame.image.load("sprites/blue-run/tile7.png").convert_alpha(),
]

red_run_frames = [
    pygame.image.load("sprites/red-run/tile2.png").convert_alpha(),
    pygame.image.load("sprites/red-run/tile3.png").convert_alpha(),
    pygame.image.load("sprites/red-run/tile4.png").convert_alpha(),
    pygame.image.load("sprites/red-run/tile5.png").convert_alpha(),
    pygame.image.load("sprites/red-run/tile6.png").convert_alpha(),
    pygame.image.load("sprites/red-run/tile7.png").convert_alpha(),
]

blue_jump_frames = [
    pygame.image.load("sprites/blue-jump/tile1.png").convert_alpha(),
    pygame.image.load("sprites/blue-jump/tile2.png").convert_alpha(),
    pygame.image.load("sprites/blue-jump/tile3.png").convert_alpha(),
    pygame.image.load("sprites/blue-jump/tile4.png").convert_alpha(),
    pygame.image.load("sprites/blue-jump/tile5.png").convert_alpha(),
]

red_jump_frames = [
    pygame.image.load("sprites/red-jump/tile1.png").convert_alpha(),
    pygame.image.load("sprites/red-jump/tile2.png").convert_alpha(),
    pygame.image.load("sprites/red-jump/tile3.png").convert_alpha(),
    pygame.image.load("sprites/red-jump/tile4.png").convert_alpha(),
    pygame.image.load("sprites/red-jump/tile5.png").convert_alpha(),
]

different_blocks = [
    pygame.image.load("sprites/blocks/tile1.png").convert_alpha(),
    pygame.image.load("sprites/blocks/tile2.png").convert_alpha(),
    pygame.image.load("sprites/blocks/tile3.png").convert_alpha(),
    pygame.image.load("sprites/blocks/tile4.png").convert_alpha(),
    pygame.image.load("sprites/blocks/tile5.png").convert_alpha(),
]

# Pre-scaled tile/prop caches
SCALED_BLOCKS = [pygame.transform.smoothscale(b, (TILE_SIZE, TILE_SIZE)) for b in different_blocks]
SCALED_DOOR = pygame.transform.smoothscale(game_door_image, (TILE_SIZE, int(TILE_SIZE * 1.35)))
SCALED_SPIKE = pygame.transform.smoothscale(spike_image, (TILE_SIZE, TILE_SIZE // 2))

# ---------------------------------------------------------------------------
# 8 PLAIN-TEXT LEVELS (1 character per tile; NO JSON)
# Legend:
#   # = solid block (tile1)      B = alt solid block (tile2)
#   P = spawn point             D = runaway door
#   F = falling floor trap      S = hidden sliding spike trap
#   M = moving platform trap    V = vanishing platform trap
#   C = crusher trap            G = reverse gravity zone
#   X = screen flip trap        I = invisible block trap
#   K = fake checkpoint trap    . = empty air
# ---------------------------------------------------------------------------
LEVELS = [
    # Level 1: Falling Floor & Runaway Door
    [
        "########################################",
        "#......................................#",
        "#......................................#",
        "#.................................D....#",
        "#..........................#####.......#",
        "#...................####...............#",
        "#.............####.....................#",
        "#........####..........................#",
        "#..P..####.......FF......S......K......#",
        "########################################",
    ],
    # Level 2: Hidden Spikes & Fake Checkpoint
    [
        "########################################",
        "#......................................#",
        "#......................................#",
        "#..................................D...#",
        "#...........................####.......#",
        "#....................K.................#",
        "#..............####....................#",
        "#........####..........................#",
        "#..P..###......S.......S.......S.......#",
        "########################################",
    ],
    # Level 3: Moving & Vanishing Platforms
    [
        "########################################",
        "#......................................#",
        "#......................................#",
        "#...................................D..#",
        "#...........................###........#",
        "#.....................V................#",
        "#...............M......................#",
        "#.........V............................#",
        "#..P..###..............................#",
        "########################################",
    ],
    # Level 4: Crushers & Tight Jumps
    [
        "########################################",
        "#...........C...........C..............#",
        "#......................................#",
        "#..................................D...#",
        "#...........................####.......#",
        "#...................###................#",
        "#.............###......................#",
        "#.......###............................#",
        "#..P..###.......FF........S............#",
        "########################################",
    ],
    # Level 5: Reverse Gravity Flip
    [
        "########################################",
        "#..................................D...#",
        "#...........................####.......#",
        "#...................####...............#",
        "#.............G........................#",
        "#.........G............................#",
        "#......................................#",
        "#......................................#",
        "#..P..####.............................#",
        "########################################",
    ],
    # Level 6: Screen Flip & Invisible Blocks
    [
        "########################################",
        "#......................................#",
        "#...................................D..#",
        "#...........................###........#",
        "#....................I..I..............#",
        "#..............X.......................#",
        "#........I..I..........................#",
        "#......................................#",
        "#..P..###.......FF........S............#",
        "########################################",
    ],
    # Level 7: Gauntlet of Traps
    [
        "########################################",
        "#............C.........................#",
        "#.................................D....#",
        "#..........................###.........#",
        "#....................K.................#",
        "#..............M.......V...............#",
        "#........X.............................#",
        "#......................................#",
        "#..P..###.......FF........S.......G...#",
        "########################################",
    ],
    # Level 8: Troll Finale
    [
        "########################################",
        "#........C.............C...............#",
        "#...................................D..#",
        "#...........................###........#",
        "#....................K.................#",
        "#..............X.......M...............#",
        "#........I..V..........................#",
        "#......................................#",
        "#..P..###.......FF........S.......G...#",
        "########################################",
    ],
]

CUSTOM_LEVEL_PATH = "custom_level_1.txt"

def save_level_to_txt(rows, path=CUSTOM_LEVEL_PATH):
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(r + "\n")

def load_level_from_txt(path=CUSTOM_LEVEL_PATH):
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        lines = [line.rstrip("\r\n") for line in f if line.strip("\r\n")]
    if not lines:
        return None
    max_w = max(len(line) for line in lines)
    return [line.ljust(max_w, ".") for line in lines]

# ---------------------------------------------------------------------------
# CUSTOM CAMERA CLASS
# Camera Math Explained:
# 1. World-to-screen transform:
#    A world coordinate (wx, wy) sits relative to the camera center (cx, cy).
#    With viewport size (vw, vh) and zoom z:
#      screen_x = vx + (vw * 0.5) + (wx - cx) * z
#      screen_y = vy + (vh * 0.5) + (wy - cy) * z
#    Moving the camera right (+cx) shifts world objects left (-screen_x) —
#    scrolling tiles in the opposite direction of camera travel.
# 2. Dead-zone:
#    If |target_x - cx| <= dead_w * 0.5, desired_cx stays unchanged so tiny
#    movements don't constantly pan the camera. Outside the dead-zone,
#    desired_cx pulls just enough to keep target_x on the dead-zone edge.
# 3. Smoothing & sub-pixel snap:
#    cx += (desired_cx - cx) * (1 - exp(-smooth * dt)) (or lerp factor).
#    If |desired_cx - cx| < 0.35 px, snap directly to desired_cx to prevent
#    oscillation / micro-jitter.
# 4. Bounds clamping:
#    Visible world width is vw / z. If world_w > vw / z, clamp cx to
#    [vw / (2*z), world_w - vw / (2*z)]; otherwise center at world_w * 0.5.
# ---------------------------------------------------------------------------
class Camera:
    def __init__(self, vw, vh, zoom=1.0, dead_w=120.0, dead_h=80.0, smooth=0.14):
        self.vw = vw
        self.vh = vh
        self.zoom = zoom
        self.dead_w = dead_w
        self.dead_h = dead_h
        self.smooth = smooth
        self.cx = vw * 0.5
        self.cy = vh * 0.5
        self.snap_threshold = 0.35

    def set_viewport(self, vw, vh):
        self.vw = vw
        self.vh = vh

    def update(self, target_x, target_y, world_w, world_h):
        desired_x = self.cx
        desired_y = self.cy

        half_dw = self.dead_w * 0.5
        half_dh = self.dead_h * 0.5

        if target_x - self.cx > half_dw:
            desired_x = target_x - half_dw
        elif target_x - self.cx < -half_dw:
            desired_x = target_x + half_dw

        if target_y - self.cy > half_dh:
            desired_y = target_y - half_dh
        elif target_y - self.cy < -half_dh:
            desired_y = target_y + half_dh

        vis_w = self.vw / self.zoom
        vis_h = self.vh / self.zoom

        if world_w > vis_w:
            min_cx = vis_w * 0.5
            max_cx = world_w - vis_w * 0.5
            desired_x = max(min_cx, min(max_cx, desired_x))
        else:
            desired_x = world_w * 0.5

        if world_h > vis_h:
            min_cy = vis_h * 0.5
            max_cy = world_h - vis_h * 0.5
            desired_y = max(min_cy, min(max_cy, desired_y))
        else:
            desired_y = world_h * 0.5

        dx = desired_x - self.cx
        dy = desired_y - self.cy

        # Snap tiny sub-pixel deltas (< 0.35 px) to prevent oscillation
        if abs(dx) < self.snap_threshold:
            self.cx = desired_x
        else:
            self.cx += dx * self.smooth

        if abs(dy) < self.snap_threshold:
            self.cy = desired_y
        else:
            self.cy += dy * self.smooth

    def world_to_screen(self, wx, wy, vp_rect):
        sx = vp_rect.x + (vp_rect.w * 0.5) + (wx - self.cx) * self.zoom
        sy = vp_rect.y + (vp_rect.h * 0.5) + (wy - self.cy) * self.zoom
        return sx, sy

    def rect_to_screen(self, world_rect, vp_rect):
        sx, sy = self.world_to_screen(world_rect.x, world_rect.y, vp_rect)
        sw = max(1, int(round(world_rect.w * self.zoom)))
        sh = max(1, int(round(world_rect.h * self.zoom)))
        return pygame.Rect(int(round(sx)), int(round(sy)), sw, sh)

# ---------------------------------------------------------------------------
# PLAYER CLASS (standing when idle, zero standing jitter, coyote & var-jump)
# ---------------------------------------------------------------------------
class Player:
    def __init__(self, name, x, y, controls, stand_img, run_frames, jump_frames):
        self.name = name
        self.spawn_x = float(x)
        self.spawn_y = float(y)
        self.rect = pygame.Rect(int(x), int(y), 32, 42)
        self.fx = float(self.rect.x)
        self.fy = float(self.rect.y)
        self.vx = 0.0
        self.vy = 0.0
        self.controls = controls
        self.stand_img = stand_img
        self.run_frames = run_frames
        self.jump_frames = jump_frames

        self.on_ground = False
        self.coyote_timer = 0.0
        self.coyote_max = 0.10
        self.facing_left = False
        self.anim_timer = 0.0
        self.anim_idx = 0
        self.step_timer = 0.0
        self.finished = False

    def respawn(self):
        self.fx = self.spawn_x
        self.fy = self.spawn_y
        self.rect.topleft = (int(self.fx), int(self.fy))
        self.vx = 0.0
        self.vy = 0.0
        self.on_ground = False
        self.coyote_timer = 0.0
        self.finished = False

    def probe_ground(self, solid_rects, grav_dir=1):
        """Probe directly underneath (or above when gravity is reversed) so standing stays seated."""
        if grav_dir == 1:
            probe = pygame.Rect(self.rect.x + 3, self.rect.bottom, self.rect.w - 6, 2)
        else:
            probe = pygame.Rect(self.rect.x + 3, self.rect.top - 2, self.rect.w - 6, 2)
        for s in solid_rects:
            if probe.colliderect(s):
                return True
        return False

    def update(self, dt, keys, jump_just_pressed, jump_released, solid_rects, grav_dir=1):
        if self.finished:
            self.vx = 0.0
            self.vy = 0.0
            return

        move_speed = 270.0
        gravity = 1480.0 * grav_dir
        jump_vel = -560.0 * grav_dir

        left_pressed = keys[self.controls["left"]]
        right_pressed = keys[self.controls["right"]]

        moving_input = False
        if left_pressed and not right_pressed:
            self.vx = -move_speed
            self.facing_left = True
            moving_input = True
        elif right_pressed and not left_pressed:
            self.vx = move_speed
            self.facing_left = False
            moving_input = True
        else:
            # No horizontal movement input: zero horizontal velocity immediately
            self.vx = 0.0

        # Ground state & coyote time
        grounded_now = self.probe_ground(solid_rects, grav_dir)
        if grounded_now:
            self.on_ground = True
            self.coyote_timer = self.coyote_max
            self.vy = 0.0  # Keep vertical velocity at 0 while grounded (anti-shake)
        else:
            self.on_ground = False
            self.coyote_timer = max(0.0, self.coyote_timer - dt)

        # Jump with coyote time
        if jump_just_pressed and (self.on_ground or self.coyote_timer > 0.0):
            self.vy = jump_vel
            self.on_ground = False
            self.coyote_timer = 0.0
            if SND_JUMP:
                SND_JUMP.play()

        # Variable-height jump cut when button released early
        if jump_released:
            if grav_dir == 1 and self.vy < -180.0:
                self.vy *= 0.5
            elif grav_dir == -1 and self.vy > 180.0:
                self.vy *= 0.5

        # Only integrate gravity when airborne (anti-shake / rock-steady standing rule)
        if not self.on_ground:
            self.vy += gravity * dt
            self.vy = max(-950.0, min(950.0, self.vy))

        # Horizontal move & collision
        self.fx += self.vx * dt
        self.rect.x = int(round(self.fx))
        for s in solid_rects:
            if self.rect.colliderect(s):
                if self.vx > 0:
                    self.rect.right = s.left
                elif self.vx < 0:
                    self.rect.left = s.right
                self.fx = float(self.rect.x)

        # Vertical move & collision (only when airborne)
        if not self.on_ground:
            self.fy += self.vy * dt
            self.rect.y = int(round(self.fy))
            landed = False
            for s in solid_rects:
                if self.rect.colliderect(s):
                    if self.vy > 0:
                        self.rect.bottom = s.top
                        self.vy = 0.0
                        landed = True
                    elif self.vy < 0:
                        self.rect.top = s.bottom
                        self.vy = 0.0
                        if grav_dir == -1:
                            landed = True
            self.fy = float(self.rect.y)
            if landed:
                self.on_ground = True
                self.coyote_timer = self.coyote_max

        # Footstep sound when running on ground
        if self.on_ground and moving_input:
            self.step_timer += dt
            if self.step_timer >= 0.28:
                self.step_timer = 0.0
                if SND_FOOTSTEP:
                    SND_FOOTSTEP.play()
        else:
            self.step_timer = 0.0

        # Animation state: standing frame ALWAYS overrides when idle & grounded
        if self.on_ground and not moving_input:
            self.anim_timer = 0.0
            self.anim_idx = 0
        elif not self.on_ground:
            self.anim_timer += dt * 10.0
            self.anim_idx = int(self.anim_timer) % len(self.jump_frames)
        else:
            self.anim_timer += dt * 12.0
            self.anim_idx = int(self.anim_timer) % len(self.run_frames)

    def get_current_sprite(self, moving_input):
        if self.on_ground and not moving_input:
            sprite = self.stand_img
        elif not self.on_ground:
            sprite = self.jump_frames[self.anim_idx]
        else:
            sprite = self.run_frames[self.anim_idx]
        if self.facing_left:
            return pygame.transform.flip(sprite, True, False)
        return sprite

# ---------------------------------------------------------------------------
# LEVEL & TROLL TRAPS ENGINE (8 trap types triggered by position or time)
# ---------------------------------------------------------------------------
class LevelWorld:
    def __init__(self, rows):
        self.rows = [list(r) for r in rows]
        self.h_tiles = len(self.rows)
        self.w_tiles = len(self.rows[0]) if self.h_tiles else 0
        self.world_w = self.w_tiles * TILE_SIZE
        self.world_h = self.h_tiles * TILE_SIZE
        self.elapsed = 0.0
        self.screen_flipped = False
        self.grav_dir = 1
        self.build_entities()

    def build_entities(self):
        self.static_solids = []
        self.alt_solids = []
        self.spawns = []
        self.door_rect = pygame.Rect(self.world_w - TILE_SIZE * 3, TILE_SIZE * 2, TILE_SIZE, int(TILE_SIZE * 1.35))
        self.door_base_x = float(self.door_rect.x)
        self.door_fled = False

        # Trap collections
        self.falling_floors = []     # {'rect', 'fy', 'vy', 'triggered', 'fallen'}
        self.hidden_spikes = []      # {'base_rect', 'rect', 'offset', 'extended'}
        self.moving_plats = []       # {'rect', 'fx', 'fy', 'origin_x', 'origin_y', 'amp', 'speed'}
        self.vanishing_plats = []    # {'rect', 'period', 'active'}
        self.crushers = []           # {'rect', 'fy', 'top_y', 'bot_y', 'dir', 'speed'}
        self.grav_zones = []         # {'rect'}
        self.flip_zones = []         # {'rect', 'used'}
        self.invisible_blocks = []   # {'rect', 'revealed'}
        self.fake_checkpoints = []   # {'rect', 'triggered'}

        for r_idx, row in enumerate(self.rows):
            for c_idx, ch in enumerate(row):
                x = c_idx * TILE_SIZE
                y = r_idx * TILE_SIZE
                if ch == "#":
                    self.static_solids.append(pygame.Rect(x, y, TILE_SIZE, TILE_SIZE))
                elif ch == "B":
                    self.alt_solids.append(pygame.Rect(x, y, TILE_SIZE, TILE_SIZE))
                elif ch == "P":
                    self.spawns.append((x + 6, y - 44))
                elif ch == "D":
                    self.door_rect = pygame.Rect(x, y - (SCALED_DOOR.get_height() - TILE_SIZE), SCALED_DOOR.get_width(), SCALED_DOOR.get_height())
                    self.door_base_x = float(self.door_rect.x)
                elif ch == "F":
                    self.falling_floors.append({
                        "rect": pygame.Rect(x, y, TILE_SIZE, TILE_SIZE),
                        "fy": float(y),
                        "vy": 0.0,
                        "triggered": False,
                        "fallen": False,
                    })
                elif ch == "S":
                    base = pygame.Rect(x, y + TILE_SIZE // 2, TILE_SIZE, TILE_SIZE // 2)
                    self.hidden_spikes.append({
                        "base": base,
                        "rect": base.copy(),
                        "extended": False,
                        "progress": 0.0,
                    })
                elif ch == "M":
                    self.moving_plats.append({
                        "rect": pygame.Rect(x, y, TILE_SIZE * 2, TILE_SIZE // 2),
                        "fx": float(x),
                        "fy": float(y),
                        "origin_x": float(x),
                        "origin_y": float(y),
                        "amp": 95.0,
                        "speed": 2.2,
                    })
                elif ch == "V":
                    self.vanishing_plats.append({
                        "rect": pygame.Rect(x, y, TILE_SIZE * 2, TILE_SIZE // 2),
                        "phase": (r_idx + c_idx) * 0.4,
                        "active": True,
                    })
                elif ch == "C":
                    self.crushers.append({
                        "rect": pygame.Rect(x, y, TILE_SIZE, TILE_SIZE),
                        "fy": float(y),
                        "top_y": float(y),
                        "bot_y": float(y + TILE_SIZE * 4.5),
                        "dir": 1,
                        "speed": 240.0,
                    })
                elif ch == "G":
                    self.grav_zones.append(pygame.Rect(x, y - TILE_SIZE * 2, TILE_SIZE * 2, TILE_SIZE * 4))
                elif ch == "X":
                    self.flip_zones.append({"rect": pygame.Rect(x, y - TILE_SIZE, TILE_SIZE, TILE_SIZE * 2), "triggered": False})
                elif ch == "I":
                    self.invisible_blocks.append({"rect": pygame.Rect(x, y, TILE_SIZE, TILE_SIZE), "revealed": False})
                elif ch == "K":
                    self.fake_checkpoints.append({"rect": pygame.Rect(x, y - TILE_SIZE, TILE_SIZE, TILE_SIZE * 2), "triggered": False})

        if not self.spawns:
            self.spawns.append((TILE_SIZE * 2, TILE_SIZE * 6))

    def get_active_solids(self):
        solids = list(self.static_solids) + list(self.alt_solids)
        for ff in self.falling_floors:
            if not ff["fallen"]:
                solids.append(ff["rect"])
        for mp in self.moving_plats:
            solids.append(mp["rect"])
        for vp in self.vanishing_plats:
            if vp["active"]:
                solids.append(vp["rect"])
        for ib in self.invisible_blocks:
            solids.append(ib["rect"])
        return solids

    def update(self, dt, players):
        self.elapsed += dt
        self.grav_dir = 1

        # 1. Falling floors (position trigger when player gets close)
        for ff in self.falling_floors:
            if not ff["fallen"]:
                for p in players:
                    dist_x = abs(p.rect.centerx - ff["rect"].centerx)
                    dist_y = abs(p.rect.bottom - ff["rect"].top)
                    if dist_x < TILE_SIZE * 1.4 and dist_y < TILE_SIZE * 1.5:
                        ff["triggered"] = True
                if ff["triggered"]:
                    ff["vy"] += 1200.0 * dt
                    ff["fy"] += ff["vy"] * dt
                    ff["rect"].y = int(round(ff["fy"]))
                    if ff["rect"].top > self.world_h + 120:
                        ff["fallen"] = True

        # 2. Hidden spikes (position trigger: slide out when player approaches)
        for hs in self.hidden_spikes:
            for p in players:
                if abs(p.rect.centerx - hs["base"].centerx) < TILE_SIZE * 2.2 and abs(p.rect.centery - hs["base"].centery) < TILE_SIZE * 2.0:
                    hs["extended"] = True
            target = 1.0 if hs["extended"] else 0.0
            hs["progress"] += (target - hs["progress"]) * min(1.0, dt * 14.0)
            slide_up = int(round(hs["progress"] * (TILE_SIZE // 2)))
            hs["rect"] = pygame.Rect(
                hs["base"].x,
                hs["base"].y - slide_up,
                hs["base"].w,
                hs["base"].h + slide_up,
            )

        # 3. Runaway door (position trigger: slides right when player gets close)
        for p in players:
            dist = math.hypot(p.rect.centerx - self.door_rect.centerx, p.rect.centery - self.door_rect.centery)
            if dist < TILE_SIZE * 3.2 and self.door_rect.right < self.world_w - TILE_SIZE:
                self.door_rect.x += int(round(230.0 * dt))
                self.door_fled = True

        # 4. Moving platforms (time-based oscillation)
        for mp in self.moving_plats:
            old_x = mp["rect"].x
            mp["fx"] = mp["origin_x"] + math.sin(self.elapsed * mp["speed"]) * mp["amp"]
            mp["rect"].x = int(round(mp["fx"]))
            dx = mp["rect"].x - old_x
            for p in players:
                if p.on_ground and abs(p.rect.bottom - mp["rect"].top) <= 4 and p.rect.right > mp["rect"].left and p.rect.left < mp["rect"].right:
                    p.fx += dx
                    p.rect.x = int(round(p.fx))

        # 5. Vanishing platforms (time-based cycle)
        for vp in self.vanishing_plats:
            cycle = (self.elapsed + vp["phase"]) % 3.2
            vp["active"] = cycle < 2.0

        # 6. Crushers (time/patrol vertical slam)
        for cr in self.crushers:
            cr["fy"] += cr["dir"] * cr["speed"] * dt
            if cr["fy"] >= cr["bot_y"]:
                cr["fy"] = cr["bot_y"]
                cr["dir"] = -1
            elif cr["fy"] <= cr["top_y"]:
                cr["fy"] = cr["top_y"]
                cr["dir"] = 1
            cr["rect"].y = int(round(cr["fy"]))

        # 7. Reverse gravity zones (position trigger)
        for gz in self.grav_zones:
            for p in players:
                if p.rect.colliderect(gz):
                    self.grav_dir = -1

        # 8. Screen flip trap (position trigger toggles screen flip)
        for fz in self.flip_zones:
            for p in players:
                if p.rect.colliderect(fz["rect"]) and not fz["triggered"]:
                    fz["triggered"] = True
                    self.screen_flipped = not self.screen_flipped

        # 9. Invisible blocks (position trigger reveals on touch/proximity)
        for ib in self.invisible_blocks:
            for p in players:
                if p.rect.inflate(18, 18).colliderect(ib["rect"]):
                    ib["revealed"] = True

        # 10. Fake checkpoints (position trigger spawns a trap spike above it)
        for fc in self.fake_checkpoints:
            for p in players:
                if p.rect.colliderect(fc["rect"]) and not fc["triggered"]:
                    fc["triggered"] = True
                    spike_rect = pygame.Rect(fc["rect"].x, fc["rect"].top - TILE_SIZE // 2, TILE_SIZE, TILE_SIZE // 2)
                    self.hidden_spikes.append({
                        "base": spike_rect,
                        "rect": spike_rect.copy(),
                        "extended": True,
                        "progress": 1.0,
                    })

    def check_hazards(self, player):
        if player.rect.top > self.world_h + 60 or player.rect.bottom < -60:
            return True
        for hs in self.hidden_spikes:
            if hs["progress"] > 0.35 and player.rect.colliderect(hs["rect"].inflate(-6, -4)):
                return True
        for cr in self.crushers:
            if player.rect.colliderect(cr["rect"].inflate(-4, -4)):
                return True
        return False

# ---------------------------------------------------------------------------
# PARALLAX BACKGROUND & VIEWPORT RENDERING WITH TILE CULLING
# ---------------------------------------------------------------------------
def draw_parallax(surface, vp_rect, cam):
    pygame.draw.rect(surface, (24, 28, 44), vp_rect)
    # Far mountain / hill layer (0.2x camera offset)
    far_offset_x = -(cam.cx * 0.2) % 240
    for i in range(-1, int(vp_rect.w / 240) + 3):
        bx = vp_rect.x + i * 240 + far_offset_x
        by = vp_rect.bottom - 180
        pygame.draw.polygon(surface, (36, 44, 68), [(bx, vp_rect.bottom), (bx + 120, by), (bx + 240, vp_rect.bottom)])

    # Mid-ground pillars/ridges (0.45x camera offset)
    mid_offset_x = -(cam.cx * 0.45) % 160
    for i in range(-1, int(vp_rect.w / 160) + 3):
        mx = vp_rect.x + i * 160 + mid_offset_x
        pygame.draw.rect(surface, (46, 56, 84), (mx, vp_rect.bottom - 90, 48, 90))

def render_viewport(surface, vp_rect, cam, world, players, keys_held):
    """Render a single viewport with tile culling; returns (drawn_tiles, total_tiles)."""
    prev_clip = surface.get_clip()
    surface.set_clip(vp_rect)

    draw_parallax(surface, vp_rect, cam)

    total_tiles = world.h_tiles * world.w_tiles
    drawn_tiles = 0

    # Determine visible tile index range for fast culling
    vis_left = cam.cx - (vp_rect.w * 0.5) / cam.zoom - TILE_SIZE
    vis_right = cam.cx + (vp_rect.w * 0.5) / cam.zoom + TILE_SIZE
    vis_top = cam.cy - (vp_rect.h * 0.5) / cam.zoom - TILE_SIZE
    vis_bottom = cam.cy + (vp_rect.h * 0.5) / cam.zoom + TILE_SIZE

    c_start = max(0, int(vis_left // TILE_SIZE))
    c_end = min(world.w_tiles, int(vis_right // TILE_SIZE) + 1)
    r_start = max(0, int(vis_top // TILE_SIZE))
    r_end = min(world.h_tiles, int(vis_bottom // TILE_SIZE) + 1)

    for r in range(r_start, r_end):
        for c in range(c_start, c_end):
            ch = world.rows[r][c]
            if ch in ("#", "B"):
                w_rect = pygame.Rect(c * TILE_SIZE, r * TILE_SIZE, TILE_SIZE, TILE_SIZE)
                s_rect = cam.rect_to_screen(w_rect, vp_rect)
                if s_rect.colliderect(vp_rect):
                    img = SCALED_BLOCKS[0 if ch == "#" else 1]
                    if img.get_size() != (s_rect.w, s_rect.h):
                        img = pygame.transform.smoothscale(img, (s_rect.w, s_rect.h))
                    surface.blit(img, s_rect.topleft)
                    drawn_tiles += 1

    # Falling floors
    for ff in world.falling_floors:
        if not ff["fallen"]:
            s_rect = cam.rect_to_screen(ff["rect"], vp_rect)
            if s_rect.colliderect(vp_rect):
                img = pygame.transform.smoothscale(SCALED_BLOCKS[2], (s_rect.w, s_rect.h))
                surface.blit(img, s_rect.topleft)
                drawn_tiles += 1

    # Moving platforms
    for mp in world.moving_plats:
        s_rect = cam.rect_to_screen(mp["rect"], vp_rect)
        if s_rect.colliderect(vp_rect):
            pygame.draw.rect(surface, (90, 195, 230), s_rect, border_radius=4)
            drawn_tiles += 1

    # Vanishing platforms
    for vp in world.vanishing_plats:
        if vp["active"]:
            s_rect = cam.rect_to_screen(vp["rect"], vp_rect)
            if s_rect.colliderect(vp_rect):
                pygame.draw.rect(surface, (235, 190, 75), s_rect, border_radius=4)
                drawn_tiles += 1

    # Invisible blocks (only drawn once revealed)
    for ib in world.invisible_blocks:
        if ib["revealed"]:
            s_rect = cam.rect_to_screen(ib["rect"], vp_rect)
            if s_rect.colliderect(vp_rect):
                img = pygame.transform.smoothscale(SCALED_BLOCKS[3], (s_rect.w, s_rect.h))
                surface.blit(img, s_rect.topleft)
                drawn_tiles += 1

    # Crushers
    for cr in world.crushers:
        s_rect = cam.rect_to_screen(cr["rect"], vp_rect)
        if s_rect.colliderect(vp_rect):
            img = pygame.transform.smoothscale(SCALED_BLOCKS[4], (s_rect.w, s_rect.h))
            surface.blit(img, s_rect.topleft)
            pygame.draw.rect(surface, (220, 60, 60), s_rect, 2)

    # Hidden spikes using spike.png
    for hs in world.hidden_spikes:
        if hs["progress"] > 0.05:
            s_rect = cam.rect_to_screen(hs["rect"], vp_rect)
            if s_rect.colliderect(vp_rect):
                sp_img = pygame.transform.smoothscale(SCALED_SPIKE, (s_rect.w, s_rect.h))
                surface.blit(sp_img, s_rect.topleft)

    # Fake checkpoints
    for fc in world.fake_checkpoints:
        s_rect = cam.rect_to_screen(fc["rect"], vp_rect)
        if s_rect.colliderect(vp_rect):
            col = (240, 80, 80) if fc["triggered"] else (120, 220, 140)
            pygame.draw.rect(surface, col, (s_rect.centerx - 4, s_rect.top, 8, s_rect.h))

    # Door
    d_rect = cam.rect_to_screen(world.door_rect, vp_rect)
    if d_rect.colliderect(vp_rect):
        d_img = pygame.transform.smoothscale(SCALED_DOOR, (d_rect.w, d_rect.h))
        surface.blit(d_img, d_rect.topleft)

    # Players
    for p in players:
        moving_input = keys_held[p.controls["left"]] or keys_held[p.controls["right"]]
        sprite = p.get_current_sprite(moving_input)
        p_srect = cam.rect_to_screen(p.rect, vp_rect)
        p_img = pygame.transform.smoothscale(sprite, (p_srect.w, p_srect.h))
        surface.blit(p_img, p_srect.topleft)

    # Culling stats overlay inside viewport
    stats_surf = FONT_SM.render(f"Drawn Tiles: {drawn_tiles} / {total_tiles}", True, (255, 235, 130))
    surface.blit(stats_surf, (vp_rect.x + 12, vp_rect.y + 48))

    pygame.draw.rect(surface, (95, 110, 145), vp_rect, 2)
    surface.set_clip(prev_clip)
    return drawn_tiles, total_tiles

def render_minimap(surface, mini_rect, world, players):
    """Third viewport placed between split screens near the bottom."""
    pygame.draw.rect(surface, (15, 18, 28), mini_rect)
    if world.world_w <= 0 or world.world_h <= 0:
        return

    scale_x = (mini_rect.w - 12) / world.world_w
    scale_y = (mini_rect.h - 24) / world.world_h
    scale = min(scale_x, scale_y)
    ox = mini_rect.x + 6
    oy = mini_rect.y + 18

    for r in range(world.h_tiles):
        for c in range(world.w_tiles):
            if world.rows[r][c] in ("#", "B"):
                rx = ox + c * TILE_SIZE * scale
                ry = oy + r * TILE_SIZE * scale
                rw = max(2, int(math.ceil(TILE_SIZE * scale)))
                rh = max(2, int(math.ceil(TILE_SIZE * scale)))
                pygame.draw.rect(surface, (130, 145, 175), (int(rx), int(ry), rw, rh))

    # Door marker
    dx = ox + world.door_rect.centerx * scale
    dy = oy + world.door_rect.centery * scale
    pygame.draw.circle(surface, (255, 215, 60), (int(dx), int(dy)), 4)

    # Player markers
    for idx, p in enumerate(players):
        px = ox + p.rect.centerx * scale
        py = oy + p.rect.centery * scale
        col = (70, 165, 255) if idx == 0 else (255, 85, 85)
        pygame.draw.circle(surface, col, (int(px), int(py)), 5)

    lbl = FONT_SM.render("MINIMAP", True, (200, 215, 240))
    surface.blit(lbl, (mini_rect.x + 8, mini_rect.y + 2))
    pygame.draw.rect(surface, (140, 160, 200), mini_rect, 2)

# ---------------------------------------------------------------------------
# IN-GAME LEVEL EDITOR OVERLAY
# ---------------------------------------------------------------------------
EDITOR_BRUSHES = ["#", "B", "F", "S", "D", "M", "V", "C", "G", "X", "I", "K", "P", "."]

def draw_editor_hud(surface, brush_char, status_msg):
    bar = pygame.Rect(20, height - 56, width - 360, 44)
    pygame.draw.rect(surface, (20, 24, 36), bar, border_radius=6)
    pygame.draw.rect(surface, (110, 140, 200), bar, 2, border_radius=6)
    txt = FONT_SM.render(
        f"EDITOR [E] | Brush: '{brush_char}' (1-9/Tab cycle) | LMB: Paint | RMB: Erase | F5: Save TXT | F9: Load TXT | {status_msg}",
        True,
        (240, 245, 255),
    )
    surface.blit(txt, (bar.x + 12, bar.y + 13))

# ---------------------------------------------------------------------------
# GAME SESSION STATE
# ---------------------------------------------------------------------------
P1_CONTROLS = {"left": pygame.K_a, "right": pygame.K_d, "jump": pygame.K_w}
P2_CONTROLS = {"left": pygame.K_LEFT, "right": pygame.K_RIGHT, "jump": pygame.K_UP}

level_index = 0
world = LevelWorld(LEVELS[level_index])
players = []
cam1 = Camera(width, height, zoom=1.0)
cam2 = Camera(width // 2 - 90, height - 110, zoom=1.0)

deaths = 0
run_start_time = time.time()
elapsed_run_time = 0.0
leaderboard = []  # List of dicts: {'mode', 'level', 'time', 'deaths'}
editor_enabled = False
brush_idx = 0
editor_status = ""

def start_session(mode):
    global level_index, world, players, deaths, run_start_time, elapsed_run_time, editor_enabled
    level_index = 0
    deaths = 0
    run_start_time = time.time()
    elapsed_run_time = 0.0
    editor_enabled = False
    load_level(level_index, mode)

def load_level(idx, mode):
    global world, players
    world = LevelWorld(LEVELS[idx])
    sx, sy = world.spawns[0]
    p1 = Player("Blue (P1)", sx, sy, P1_CONTROLS, blue_player_standing, blue_run_frames, blue_jump_frames)
    players = [p1]
    if mode == "player2":
        sx2, sy2 = world.spawns[1] if len(world.spawns) > 1 else (sx + 38, sy)
        p2 = Player("Red (P2)", sx2, sy2, P2_CONTROLS, red_player_standing, red_run_frames, red_jump_frames)
        players.append(p2)

    cam1.cx = float(p1.rect.centerx)
    cam1.cy = float(p1.rect.centery)
    cam2.cx = float(players[-1].rect.centerx)
    cam2.cy = float(players[-1].rect.centery)

def record_leaderboard(mode, lvl_num, clear_time, death_count):
    leaderboard.append({
        "mode": mode,
        "level": lvl_num,
        "time": round(clear_time, 2),
        "deaths": death_count,
    })
    leaderboard.sort(key=lambda entry: (entry["time"], entry["deaths"]))
    del leaderboard[5:]

# ---------------------------------------------------------------------------
# MAIN LOOP
# ---------------------------------------------------------------------------
running = True
game_state = "home_page"

while running:
    dt = min(0.05, clock.tick(FPS) / 1000.0)
    jump_pressed_p1 = False
    jump_released_p1 = False
    jump_pressed_p2 = False
    jump_released_p2 = False

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_w:
                jump_pressed_p1 = True
            if event.key == pygame.K_UP:
                jump_pressed_p2 = True

            if game_state == "game_page":
                if event.key == pygame.K_e:
                    editor_enabled = not editor_enabled
                    editor_status = "Editor ON" if editor_enabled else "Editor OFF"
                elif editor_enabled:
                    if event.key == pygame.K_TAB:
                        brush_idx = (brush_idx + 1) % len(EDITOR_BRUSHES)
                    elif pygame.K_1 <= event.key <= pygame.K_9:
                        brush_idx = (event.key - pygame.K_1) % len(EDITOR_BRUSHES)
                    elif event.key == pygame.K_F5:
                        plain_rows = ["".join(r) for r in world.rows]
                        save_level_to_txt(plain_rows, CUSTOM_LEVEL_PATH)
                        LEVELS[level_index] = plain_rows
                        editor_status = f"Saved {CUSTOM_LEVEL_PATH}"
                    elif event.key == pygame.K_F9:
                        loaded = load_level_from_txt(CUSTOM_LEVEL_PATH)
                        if loaded:
                            LEVELS[level_index] = loaded
                            load_level(level_index, game_mode)
                            editor_status = f"Loaded {CUSTOM_LEVEL_PATH}"
                        else:
                            editor_status = "No saved TXT found"
                else:
                    # Level switcher hotkeys (N / P)
                    if event.key == pygame.K_n:
                        level_index = (level_index + 1) % len(LEVELS)
                        load_level(level_index, game_mode)
                    elif event.key == pygame.K_p:
                        level_index = (level_index - 1) % len(LEVELS)
                        load_level(level_index, game_mode)

        elif event.type == pygame.KEYUP:
            if event.key == pygame.K_w:
                jump_released_p1 = True
            if event.key == pygame.K_UP:
                jump_released_p2 = True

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

        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if home_btn_click and btn1_rect.collidepoint(event.pos):
                game_state = "game_page"
                game_mode = "player1"
                home_btn_click = False
                start_session(game_mode)
            elif home_btn_click and btn2_rect.collidepoint(event.pos):
                home_btn_click = False
                game_state = "game_page"
                game_mode = "player2"
                start_session(game_mode)
            elif home_btn_click and btn3_rect.collidepoint(event.pos):
                home_btn_click = False
                running = False
            elif home_btn_click and btn4_rect.collidepoint(event.pos):
                home_btn_click = False
                running = False
            elif game_btn_click and btn4_rect.collidepoint(event.pos):
                game_btn_click = False
                running = False
            elif game_btn_click and btn5_rect.collidepoint(event.pos):
                game_btn_click = False
                game_state = "home_page"
                game_mode = "none"

    if game_state == "home_page":
        screen.blit(h_bg, (0, 0))
        screen.blit(btn1, btn1_rect)
        screen.blit(btn2, btn2_rect)
        screen.blit(btn3, btn3_rect)
        screen.blit(btn4, btn4_rect)

        # Compact leaderboard card on home screen if runs exist
        if leaderboard:
            lb_box = pygame.Rect(30, 30, 310, 175)
            pygame.draw.rect(screen, (18, 22, 34), lb_box, border_radius=8)
            pygame.draw.rect(screen, (140, 165, 210), lb_box, 2, border_radius=8)
            screen.blit(FONT_MD.render("LEADERBOARD", True, (255, 215, 75)), (44, 38))
            for i, entry in enumerate(leaderboard):
                line = f"#{i+1} {entry['mode']} L{entry['level']} - {entry['time']}s ({entry['deaths']}d)"
                screen.blit(FONT_SM.render(line, True, (235, 240, 250)), (44, 70 + i * 24))

        pygame.display.flip()

    elif game_state == "game_page":
        keys = pygame.key.get_pressed()

        if not editor_enabled:
            elapsed_run_time = time.time() - run_start_time
            world.update(dt, players)
            solids = world.get_active_solids()

            died_this_frame = False
            for idx, p in enumerate(players):
                jp = jump_pressed_p1 if idx == 0 else jump_pressed_p2
                jr = jump_released_p1 if idx == 0 else jump_released_p2
                p.update(dt, keys, jp, jr, solids, grav_dir=world.grav_dir)

                if world.check_hazards(p):
                    died_this_frame = True

                if p.rect.colliderect(world.door_rect):
                    p.finished = True

            if died_this_frame:
                deaths += 1
                if SND_EXPLOSION:
                    SND_EXPLOSION.play()
                for p in players:
                    p.respawn()
                world.build_entities()

            all_finished = len(players) > 0 and all(p.finished for p in players)
            if all_finished:
                if SND_DOOR:
                    SND_DOOR.play()
                record_leaderboard(game_mode, level_index + 1, elapsed_run_time, deaths)
                if level_index + 1 < len(LEVELS):
                    level_index += 1
                    load_level(level_index, game_mode)
                else:
                    # Completed all 8 levels -> return to home page
                    game_state = "home_page"
                    game_mode = "none"
                    pygame.display.flip()
                    continue

        # Editor mouse painting (screen -> world reverse transform)
        if editor_enabled:
            mouse_btns = pygame.mouse.get_pressed()
            mx, my = pygame.mouse.get_pos()
            if mouse_btns[0] or mouse_btns[2]:
                active_vp = pygame.Rect(16, 64, width - 32, height - 130)
                if active_vp.collidepoint((mx, my)):
                    wx = cam1.cx + (mx - (active_vp.x + active_vp.w * 0.5)) / cam1.zoom
                    wy = cam1.cy + (my - (active_vp.y + active_vp.h * 0.5)) / cam1.zoom
                    tc = int(wx // TILE_SIZE)
                    tr = int(wy // TILE_SIZE)
                    if 0 <= tr < world.h_tiles and 0 <= tc < world.w_tiles:
                        new_ch = "." if mouse_btns[2] else EDITOR_BRUSHES[brush_idx]
                        world.rows[tr][tc] = new_ch
                        LEVELS[level_index][tr] = "".join(world.rows[tr])
                        world.build_entities()

        # Render viewports
        canvas = pygame.Surface((width, height))
        canvas.fill((15, 18, 28))

        if game_mode == "player2" and len(players) >= 2:
            gap = 12
            vp_w = (width - 32 - gap) // 2
            vp_h = height - 190
            left_vp = pygame.Rect(16, 60, vp_w, vp_h)
            right_vp = pygame.Rect(16 + vp_w + gap, 60, vp_w, vp_h)
            mini_vp = pygame.Rect(width // 2 - 140, height - 122, 280, 108)

            cam1.set_viewport(left_vp.w, left_vp.h)
            cam2.set_viewport(right_vp.w, right_vp.h)
            cam1.update(players[0].rect.centerx, players[0].rect.centery, world.world_w, world.world_h)
            cam2.update(players[1].rect.centerx, players[1].rect.centery, world.world_w, world.world_h)

            render_viewport(canvas, left_vp, cam1, world, players, keys)
            render_viewport(canvas, right_vp, cam2, world, players, keys)
            render_minimap(canvas, mini_vp, world, players)
        else:
            main_vp = pygame.Rect(16, 60, width - 32, height - 130)
            cam1.set_viewport(main_vp.w, main_vp.h)
            cam1.update(players[0].rect.centerx, players[0].rect.centery, world.world_w, world.world_h)
            render_viewport(canvas, main_vp, cam1, world, players, keys)

        # Screen flip trap effect
        if world.screen_flipped:
            canvas = pygame.transform.flip(canvas, False, True)

        screen.blit(canvas, (0, 0))

        # Top HUD (Level, Timer, Deaths, Controls)
        hud_text = (
            f"Level {level_index + 1}/{len(LEVELS)} | Mode: {game_mode} | "
            f"Time: {elapsed_run_time:.1f}s | Deaths: {deaths} | "
            f"P1: WASD | P2: Arrows | [E] Editor | [N/P] Level"
        )
        screen.blit(FONT_MD.render(hud_text, True, (245, 248, 255)), (20, 16))

        if editor_enabled:
            draw_editor_hud(screen, EDITOR_BRUSHES[brush_idx], editor_status)

        screen.blit(btn4, btn4_rect)
        screen.blit(btn5, btn5_rect)
        pygame.display.flip()

pygame.quit()
