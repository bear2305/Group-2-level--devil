from pathlib import Path

code = r'''"""
TROLL PLATFORMER — single-file Pygame project
============================================
Run with: python main.py
Required external assets are kept in the folders/paths used by the original project.

Controls
--------
Home: click Single Player / Two Players / Quit
Blue: WASD, Space to jump, hold Space for a variable-height jump
Red: Arrow keys, Right Ctrl to jump
E: toggle level editor (from a game)
Editor: 1..9 choose tile/trap, left click place, right click erase,
        F5 save current map, F9 load current map, Escape exits editor
R: restart current level; N: next level; H: return home

Plain-text map symbols
----------------------
. empty    # solid block    P platform    D door
F falling floor    ^ hidden spike    G reverse gravity
C fake checkpoint    X crusher    V screen-flip zone
I invisible block    M moving/vanishing platform

The embedded levels are ordinary strings. The editor save format is also plain
text: map rows, a separator, then simple key=value metadata (never JSON).
"""

import math
import os
import sys
import time
import pygame

# ---------------------------------------------------------------------------
# Display and constants
# ---------------------------------------------------------------------------
pygame.init()
pygame.mixer.init() if pygame.mixer.get_init() else None

WIDTH, HEIGHT = 1500, 800
FPS = 60
SCREEN = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Level Devil — Troll Platformer")
CLOCK = pygame.time.Clock()

TILE = 48
GRAVITY = 1900.0
JUMP_SPEED = 690.0
RUN_SPEED = 310.0
COYOTE_TIME = 0.11
JUMP_BUFFER = 0.12
PLAYER_SIZE = (34, 44)
CAMERA_ZOOM = 1.0
SAVE_FILE = "custom_level.txt"
LEADERBOARD_FILE = "leaderboard.txt"

WHITE = (245, 245, 245)
BLACK = (12, 14, 20)
SKY = (112, 184, 224)
DARK = (22, 28, 40)
GOLD = (255, 210, 80)
GREEN = (70, 210, 130)
RED = (235, 75, 85)
BLUE = (75, 145, 255)

FONT = pygame.font.SysFont("arial", 20)
SMALL = pygame.font.SysFont("arial", 15)
BIG = pygame.font.SysFont("arial", 48, bold=True)

# ---------------------------------------------------------------------------
# Asset loading: missing files get safe visual/audio fallbacks so the program
# can still start while assets are being arranged.
# ---------------------------------------------------------------------------
def image_or_fallback(path, size=(48, 48), color=(180, 80, 180)):
    try:
        return pygame.image.load(path).convert_alpha()
    except (pygame.error, FileNotFoundError):
        surf = pygame.Surface(size, pygame.SRCALPHA)
        pygame.draw.rect(surf, color, surf.get_rect(), border_radius=5)
        pygame.draw.line(surf, WHITE, (2, 2), (size[0]-2, size[1]-2), 3)
        pygame.draw.line(surf, WHITE, (size[0]-2, 2), (2, size[1]-2), 3)
        return surf

def scaled_image(path, size, fallback=(150, 100, 170)):
    return pygame.transform.smoothscale(image_or_fallback(path, size, fallback), size)

def load_sound(path):
    try:
        return pygame.mixer.Sound(path)
    except (pygame.error, FileNotFoundError):
        return None

def play(sound):
    if sound:
        sound.play()

home_bg = scaled_image("home_bg.jpeg", (WIDTH, HEIGHT), (25, 35, 60))
btn_w, btn_h = int(WIDTH / 4), int(HEIGHT / 6.67)
single_btn = scaled_image("single_btn.jpg", (btn_w, btn_h))
double_btn = scaled_image("double_btn.jpg", (btn_w, btn_h))
quit_btn = scaled_image("quit_btn.jpg", (btn_w, btn_h))
close_btn = scaled_image("close_btn.jpg", (82, 50))
home_btn = scaled_image("home_btn.jpg", (150, 50))

button_x = (WIDTH - btn_w) // 2
single_rect = single_btn.get_rect(topleft=(button_x, int(HEIGHT * .48)))
double_rect = double_btn.get_rect(topleft=(button_x, int(HEIGHT * .64)))
quit_rect = quit_btn.get_rect(topleft=(button_x, int(HEIGHT * .80)))
close_rect = close_btn.get_rect(topright=(WIDTH - 8, 8))
home_rect = home_btn.get_rect(topright=(WIDTH - 102, 8))

blue_stand = image_or_fallback("sprites/blue-run/tile1.png", PLAYER_SIZE, BLUE)
red_stand = image_or_fallback("sprites/red-run/tile1.png", PLAYER_SIZE, RED)
blue_run = [image_or_fallback(f"sprites/blue-run/tile{i}.png", PLAYER_SIZE, BLUE) for i in range(2, 8)]
red_run = [image_or_fallback(f"sprites/red-run/tile{i}.png", PLAYER_SIZE, RED) for i in range(2, 8)]
blue_jump = [image_or_fallback(f"sprites/blue-jump/tile{i}.png", PLAYER_SIZE, BLUE) for i in range(1, 6)]
red_jump = [image_or_fallback(f"sprites/red-jump/tile{i}.png", PLAYER_SIZE, RED) for i in range(1, 6)]
block_images = [image_or_fallback(f"sprites/blocks/tile{i}.png", (TILE, TILE), (95, 105, 125)) for i in range(1, 6)]
door_image = image_or_fallback("door.png", (TILE, TILE * 2), GOLD)
spike_image = image_or_fallback("spike.png", (TILE, TILE), (230, 50, 60))

jump_sound = load_sound("jump.mp3")
explosion_sound = load_sound("explosion.wav")
door_sound = load_sound("entered_door.wav")
footstep_sound = load_sound("footstep.mp3")
try:
    pygame.mixer.music.load("homepage_bg_music.wav")
    pygame.mixer.music.set_volume(.35)
    pygame.mixer.music.play(-1)
except (pygame.error, FileNotFoundError):
    pass

# ---------------------------------------------------------------------------
# Eight embedded plain-text levels. Every character represents one tile.
# The rows are padded to equal width by the parser.
# ---------------------------------------------------------------------------
LEVEL_TEXTS = [
r"""
................................................................................
................................................................................
................................................................................
................................................................................
................................................................................
....................^...........................................................
.............#######..............F.F.F...............M.M.......................
................................................................................
......P....................P....................P...............................
................................................................................
..S..............G....................C......................X..................
##########################....####################....##########################
""",
r"""
................................................................................
................................................................................
................................................................................
................................................................................
................................................................................
.............^...............^..................................................
...........#####...........#####..............F.F.F..............................
................................................................................
....P................P................P....................M.M..................
................................................................................
..............I.................G..................C.............................
################....###############....####################....##################
""",
r"""
................................................................................
................................................................................
................................................................................
................................................................................
................................................................................
.........................^......................................................
..............#####..............#####.............#####.........................
................................................................................
.....P......................P..................P...............................
................................................................................
..F.F.F.............X...................V....................G...................
########################....########################....########################
""",
r"""
................................................................................
................................................................................
................................................................................
................................................................................
................................................................................
.............^.....................^.............................................
.........#####.................#####..............F.F.F..........................
................................................................................
....P................P.....................M.M..................................
................................................................................
..............C..............I...................X...............................
###############....#################....####################....################
""",
r"""
................................................................................
................................................................................
................................................................................
................................................................................
................................................................................
....................^...........................................................
........P........#####...............P..............#####........................
................................................................................
..M.M.......................F.F.F.........................P......................
................................................................................
..............G...................V....................C.........................
####################....####################....####################....##########
""",
r"""
................................................................................
................................................................................
................................................................................
................................................................................
................................................................................
........^...............^...................^....................................
......#####...........#####...............#####...............F.F.F................
................................................................................
..P..............P..................M.M..................P........................
................................................................................
...........I................X....................G...............................
################....####################....####################....##############
""",
r"""
................................................................................
................................................................................
................................................................................
................................................................................
................................................................................
......................^....................^......................................
.................#####.................#####..............M.M......................
................................................................................
....P....................P.....................P...............................
................................................................................
..F.F.F...............V.....................X.................C...................
########################....########################....########################
""",
r"""
................................................................................
................................................................................
................................................................................
................................................................................
................................................................................
...........^....................^.....................^..........................
.........#####................#####.................#####.........................
................................................................................
..P...............M.M....................P.....................P...................
................................................................................
...........G....................I....................V.............X..............
################....####################....####################....##############
"""
]

# Normalize the embedded text maps to rectangular lists of strings.
def parse_map(text):
    rows = [line.strip() for line in text.strip("\n").splitlines() if line.strip()]
    width = max(map(len, rows))
    return [row.ljust(width, ".") for row in rows]

LEVELS = [parse_map(t) for t in LEVEL_TEXTS]

# ---------------------------------------------------------------------------
# Level and trap state
# ---------------------------------------------------------------------------
class Level:
    def __init__(self, rows, number=1):
        self.rows = [list(row) for row in rows]
        self.number = number
        self.width = max(len(r) for r in self.rows)
        for row in self.rows:
            row.extend(["."] * (self.width - len(row)))
        self.height = len(self.rows)
        self.world_w = self.width * TILE
        self.world_h = self.height * TILE
        self.trap_state = {}
        self.start_positions = [(2*TILE, (self.height-3)*TILE),
                                (3*TILE, (self.height-3)*TILE)]
        self.door_pos = (max(3, self.width-4)*TILE, (self.height-3)*TILE)
        self._find_specials()

    def _find_specials(self):
        for y, row in enumerate(self.rows):
            for x, ch in enumerate(row):
                if ch == "D":
                    self.door_pos = (x*TILE, y*TILE)
                if ch in "F^GCXVIM":
                    self.trap_state.setdefault((x, y), {"triggered": False, "time": 0.0, "active": True})
        # Door is always present even if the map has no D character.
        self.rows[self.door_pos[1] // TILE][self.door_pos[0] // TILE] = "D"

    def tile(self, tx, ty):
        if tx < 0 or tx >= self.width or ty >= self.height:
            return "#"
        if ty < 0:
            return "."
        return self.rows[ty][tx]

    def set_tile(self, tx, ty, value):
        if 0 <= tx < self.width and 0 <= ty < self.height:
            self.rows[ty][tx] = value
            self.trap_state.setdefault((tx, ty), {"triggered": False, "time": 0.0, "active": True})

    def is_solid(self, tx, ty):
        ch = self.tile(tx, ty)
        if ch in "#PI":
            if ch == "I":
                return self.trap_state.get((tx, ty), {}).get("visible", False)
            return True
        if ch == "M":
            state = self.trap_state.setdefault((tx, ty), {"triggered": False, "time": 0.0, "active": True})
            return state["active"]
        if ch == "F":
            state = self.trap_state.setdefault((tx, ty), {"triggered": False, "time": 0.0, "active": True})
            return state["active"]
        return False

    def save_text(self, path):
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join("".join(row) for row in self.rows))
            f.write("\n---TRAPS---\n")
            f.write(f"level={self.number}\n")
            for (x, y), state in sorted(self.trap_state.items()):
                f.write(f"trap={x},{y},{int(state.get('triggered', False))},{int(state.get('active', True))}\n")

    @classmethod
    def load_text(cls, path):
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
        map_part, _, meta = content.partition("---TRAPS---")
        rows = parse_map(map_part)
        number = 1
        trap_values = []
        for line in meta.splitlines():
            if line.startswith("level="):
                try: number = int(line.split("=", 1)[1])
                except ValueError: pass
            elif line.startswith("trap="):
                try:
                    x, y, triggered, active = map(int, line.split("=", 1)[1].split(","))
                    trap_values.append((x, y, triggered, active))
                except ValueError:
                    continue
        level = cls(rows, number)
        for x, y, triggered, active in trap_values:
            level.trap_state[(x, y)] = {"triggered": bool(triggered), "time": 0.0,
                                        "active": bool(active)}
        return level

# ---------------------------------------------------------------------------
# Player physics
# ---------------------------------------------------------------------------
class Player:
    def __init__(self, color_name, start, controls):
        self.color_name = color_name
        self.controls = controls
        self.images_stand = blue_stand if color_name == "blue" else red_stand
        self.run_frames = blue_run if color_name == "blue" else red_run
        self.jump_frames = blue_jump if color_name == "blue" else red_jump
        self.rect = pygame.Rect(start[0], start[1], *PLAYER_SIZE)
        self.spawn = start
        self.vx = 0.0
        self.vy = 0.0
        self.on_ground = False
        self.facing = 1
        self.coyote = 0.0
        self.jump_buffer = 0.0
        self.run_clock = 0.0
        self.jump_clock = 0.0
        self.deaths = 0
        self.finished = False
        self.gravity_sign = 1
        self.screen_flipped = False
        self.checkpoint = start
        self.fake_checkpoint = None
        self.last_footstep = 0.0
        self.anim_image = self.images_stand

    def reset(self, start=None):
        self.rect.topleft = start if start else self.checkpoint
        self.vx = self.vy = 0.0
        self.on_ground = False
        self.coyote = self.jump_buffer = 0.0
        self.finished = False
        self.gravity_sign = 1
        self.screen_flipped = False

    def kill(self):
        self.deaths += 1
        play(explosion_sound)
        self.reset()

    def update_animation(self, dt, moving):
        # Idle takes priority: no movement input + grounded always means stand.
        if self.on_ground and not moving:
            self.anim_image = self.images_stand
        elif not self.on_ground:
            idx = min(len(self.jump_frames)-1, int(self.jump_clock * 12) % len(self.jump_frames))
            self.anim_image = self.jump_frames[idx]
        elif moving:
            idx = int(self.run_clock * 13) % len(self.run_frames)
            self.anim_image = self.run_frames[idx]
        else:
            self.anim_image = self.images_stand

    def draw_image(self):
        # Mirror the same animation frame to run/jump backwards.
        if self.facing < 0:
            return pygame.transform.flip(self.anim_image, True, False)
        return self.anim_image

# ---------------------------------------------------------------------------
# Camera: world-to-screen transform, dead zone, smoothing, zoom and clamping.
# A world point (wx, wy) is rendered at:
#   sx = viewport.centerx + (wx - camera.centerx) * zoom
#   sy = viewport.centery + (wy - camera.centery) * zoom
# The camera follows only after the player leaves a central dead-zone.
# Smoothing is exponential: delta *= (1 - exp(-speed * dt)).
# The camera center is clamped so the viewport cannot reveal beyond the map.
# At zoom=1, one world pixel maps to one screen pixel.
# ---------------------------------------------------------------------------
class Camera:
    def __init__(self):
        self.x = self.y = 0.0
        self.zoom = CAMERA_ZOOM
        self.smooth_speed = 8.5

    def update(self, target, level, viewport, dt):
        half_w = viewport.width / (2 * self.zoom)
        half_h = viewport.height / (2 * self.zoom)
        desired_x, desired_y = self.x, self.y
        dead_w, dead_h = half_w * .30, half_h * .25
        dx, dy = target.centerx - self.x, target.centery - self.y
        if abs(dx) > dead_w:
            desired_x = target.centerx - math.copysign(dead_w, dx)
        if abs(dy) > dead_h:
            desired_y = target.centery - math.copysign(dead_h, dy)
        # Clamp camera center to level bounds. If map is smaller than view,
        # center the map instead of exposing empty space around it.
        if level.world_w <= 2 * half_w:
            desired_x = level.world_w / 2
        else:
            desired_x = max(half_w, min(level.world_w-half_w, desired_x))
        if level.world_h <= 2 * half_h:
            desired_y = level.world_h / 2
        else:
            desired_y = max(half_h, min(level.world_h-half_h, desired_y))
        factor = 1.0 - math.exp(-self.smooth_speed * dt)
        self.x += (desired_x-self.x) * factor
        self.y += (desired_y-self.y) * factor
        # Eliminate tiny residual camera movement that can shimmer at rest.
        if abs(desired_x-self.x) < .35: self.x = desired_x
        if abs(desired_y-self.y) < .35: self.y = desired_y

    def world_to_screen(self, pos, viewport):
        return (round(viewport.centerx + (pos[0]-self.x)*self.zoom),
                round(viewport.centery + (pos[1]-self.y)*self.zoom))

    def screen_to_world(self, pos, viewport):
        return (self.x + (pos[0]-viewport.centerx)/self.zoom,
                self.y + (pos[1]-viewport.centery)/self.zoom)

# ---------------------------------------------------------------------------
# Game session
# ---------------------------------------------------------------------------
def make_level(index):
    return Level(LEVELS[index % len(LEVELS)], index+1)

class Game:
    def __init__(self, mode):
        self.mode = mode
        self.level_index = 0
        self.level = make_level(0)
        self.players = [Player("blue", self.level.start_positions[0],
                               {"left": pygame.K_a, "right": pygame.K_d, "jump": pygame.K_w})]
        if mode == "player2":
            self.players.append(Player("red", self.level.start_positions[1],
                                       {"left": pygame.K_LEFT, "right": pygame.K_RIGHT, "jump": pygame.K_UP}))
            self.players[1].controls["jump"] = pygame.K_RCTRL
        self.cameras = [Camera() for _ in self.players]
        self.elapsed = 0.0
        self.winner = None
        self.editor = False
        self.editor_tile = "#"
        self.editor_message = ""
        self.editor_message_time = 0.0
        self.total_deaths = 0
        self.parallax_offset = 0.0
        self.trap_global_time = 0.0
        self.level_start_time = time.time()
        self.footstep_accumulator = 0.0

    def restart_level(self):
        self.level = make_level(self.level_index)
        for i, p in enumerate(self.players):
            p.checkpoint = self.level.start_positions[min(i, 1)]
            p.reset(p.checkpoint)
        self.cameras = [Camera() for _ in self.players]
        self.elapsed = 0.0
        self.winner = None
        self.level_start_time = time.time()

    def next_level(self):
        self.level_index = (self.level_index + 1) % len(LEVELS)
        self.restart_level()

    def set_message(self, msg):
        self.editor_message = msg
        self.editor_message_time = 2.5

    def solid_at(self, tx, ty):
        return self.level.is_solid(tx, ty)

    def move_and_collide(self, player, dt):
        # Horizontal movement and axis-separated tile collision.
        player.rect.x += round(player.vx * dt)
        left = player.rect.left // TILE
        right = (player.rect.right-1) // TILE
        top = player.rect.top // TILE
        bottom = (player.rect.bottom-1) // TILE
        for ty in range(top, bottom+1):
            for tx in range(left, right+1):
                if self.solid_at(tx, ty):
                    tile_rect = pygame.Rect(tx*TILE, ty*TILE, TILE, TILE)
                    if player.rect.colliderect(tile_rect):
                        if player.vx > 0: player.rect.right = tile_rect.left
                        elif player.vx < 0: player.rect.left = tile_rect.right
                        player.vx = 0

        # Vertical motion only integrates gravity while airborne. Ground probing
        # seats the player's feet on the exact tile top and forces vy to zero.
        player.rect.y += round(player.vy * dt)
        left = player.rect.left // TILE
        right = (player.rect.right-1) // TILE
        top = player.rect.top // TILE
        bottom = (player.rect.bottom-1) // TILE
        player.on_ground = False
        for ty in range(top, bottom+1):
            for tx in range(left, right+1):
                if self.solid_at(tx, ty):
                    tile_rect = pygame.Rect(tx*TILE, ty*TILE, TILE, TILE)
                    if player.rect.colliderect(tile_rect):
                        if player.vy * player.gravity_sign > 0:
                            if player.gravity_sign > 0:
                                player.rect.bottom = tile_rect.top
                            else:
                                player.rect.top = tile_rect.bottom
                            player.on_ground = True
                        elif player.vy * player.gravity_sign < 0:
                            if player.gravity_sign > 0:
                                player.rect.top = tile_rect.bottom
                            else:
                                player.rect.bottom = tile_rect.top
                        player.vy = 0.0
        if player.on_ground:
            player.vy = 0.0
            player.coyote = COYOTE_TIME
        else:
            # Direct one-pixel probe under feet (or above head for inverted gravity).
            probe_y = player.rect.bottom if player.gravity_sign > 0 else player.rect.top-1
            ty = probe_y // TILE
            for tx in (player.rect.left//TILE, (player.rect.right-1)//TILE):
                if self.solid_at(tx, ty):
                    player.on_ground = True
                    if player.gravity_sign > 0:
                        player.rect.bottom = ty*TILE
                    else:
                        player.rect.top = (ty+1)*TILE
                    player.vy = 0.0
                    player.coyote = COYOTE_TIME
                    break

    def trigger_traps(self, player, dt):
        px, py = player.rect.centerx // TILE, player.rect.centery // TILE
        # Position-triggered traps use a small proximity radius.
        for (tx, ty), state in list(self.level.trap_state.items()):
            ch = self.level.tile(tx, ty)
            near = abs(px-tx) <= 2 and abs(py-ty) <= 2
            state["time"] += dt
            if ch == "F" and near and not state["triggered"]:
                state["triggered"] = True
                state["time"] = 0.0
            elif ch == "^" and near:
                state["triggered"] = True  # hidden spike slides out
            elif ch == "G" and near and not state["triggered"]:
                state["triggered"] = True
                player.gravity_sign *= -1
                player.vy = -player.gravity_sign * 350
            elif ch == "C" and near and not state["triggered"]:
                state["triggered"] = True
                player.fake_checkpoint = (tx*TILE, ty*TILE)
                # A fake checkpoint looks safe but is a trap.
            elif ch == "X" and near:
                state["triggered"] = True  # crusher drops after proximity/time
            elif ch == "V" and near:
                state["triggered"] = True
                player.screen_flipped = True
            elif ch == "I" and near:
                state["visible"] = True  # invisible block appears near player
            elif ch == "M":
                # Moving/vanishing platform alternates active state over time.
                state["active"] = (int((self.trap_global_time + tx*.3) / 1.6) % 2 == 0)

            if ch == "F" and state["triggered"] and state["time"] > .35:
                state["active"] = False
            if ch == "^" and state["triggered"]:
                spike_rect = pygame.Rect(tx*TILE, ty*TILE, TILE, TILE)
                if player.rect.colliderect(spike_rect):
                    player.kill()
                    return
            if ch == "C" and state["triggered"] and state["time"] > 1.0:
                # Fake checkpoint bursts if the player stays on it.
                if player.rect.colliderect(pygame.Rect(tx*TILE, ty*TILE, TILE, TILE)):
                    player.kill()
                    return
            if ch == "X" and state["triggered"] and state["time"] > .45:
                crusher_rect = pygame.Rect(tx*TILE, ty*TILE, TILE, TILE*2)
                crusher_rect.y += min(TILE, int((state["time"]-.45)*500))
                if player.rect.colliderect(crusher_rect):
                    player.kill()
                    return
            if ch == "V" and state["triggered"]:
                if state["time"] > 2.2:
                    player.screen_flipped = False
                    state["triggered"] = False
                    state["time"] = 0.0

        # Door runs away horizontally while a player approaches it.
        door_x, door_y = self.level.door_pos
        door_rect = pygame.Rect(door_x, door_y, TILE, TILE*2)
        if abs(player.rect.centerx-door_rect.centerx) < TILE*2 and abs(player.rect.centery-door_rect.centery) < TILE*2:
            if self.level.number % 2 == 0:
                new_x = min(self.level.world_w-TILE, door_x + int(150*dt))
                self.level.door_pos = (new_x, door_y)
        door_rect = pygame.Rect(*self.level.door_pos, TILE, TILE*2)
        if player.rect.colliderect(door_rect):
            player.finished = True
            play(door_sound)
            if self.winner is None:
                self.winner = player.color_name
                self.save_score(player)

    def save_score(self, player):
        duration = max(.01, time.time()-self.level_start_time)
        line = f"{player.color_name},level {self.level.number},{duration:.2f}s,{player.deaths} deaths\n"
        try:
            with open(LEADERBOARD_FILE, "a", encoding="utf-8") as f:
                f.write(line)
        except OSError:
            pass

    def update_player(self, p, keys, dt):
        left = keys[p.controls["left"]]
        right = keys[p.controls["right"]]
        jump = keys[p.controls["jump"]]
        moving = bool(left) != bool(right)
        p.vx = (-RUN_SPEED if left else RUN_SPEED if right else 0.0)
        if p.vx:
            p.facing = 1 if p.vx > 0 else -1
            p.run_clock += dt
        if jump:
            p.jump_buffer = JUMP_BUFFER
        else:
            # Variable jump height: releasing jump while rising cuts upward speed.
            if p.vy * p.gravity_sign < -120:
                p.vy *= .52
        p.jump_buffer = max(0.0, p.jump_buffer-dt)
        p.coyote = max(0.0, p.coyote-dt)
        if p.jump_buffer > 0 and (p.on_ground or p.coyote > 0):
            p.vy = -JUMP_SPEED * p.gravity_sign
            p.on_ground = False
            p.coyote = 0.0
            p.jump_buffer = 0.0
            p.jump_clock = 0.0
            play(jump_sound)
        if not p.on_ground:
            p.vy += GRAVITY * p.gravity_sign * dt
            p.jump_clock += dt
        else:
            p.vy = 0.0
        self.move_and_collide(p, dt)
        self.trigger_traps(p, dt)
        if p.rect.top > self.level.world_h + 200 or p.rect.bottom < -200:
            p.kill()
        if p.rect.left < 0:
            p.rect.left = 0
        if p.rect.right > self.level.world_w:
            p.rect.right = self.level.world_w
        p.update_animation(dt, moving)
        if moving and p.on_ground:
            p.last_footstep += dt
            if p.last_footstep > .34:
                play(footstep_sound)
                p.last_footstep = 0.0
        else:
            p.last_footstep = .25

    def update(self, dt):
        self.elapsed += dt
        self.trap_global_time += dt
        self.parallax_offset += dt * 12
        keys = pygame.key.get_pressed()
        for p in self.players:
            if not p.finished:
                self.update_player(p, keys, dt)
        for i, p in enumerate(self.players):
            # Two-player viewports are handled independently; each camera tracks
            # its own player while preserving identical world coordinates.
            viewport = self.get_viewports()[i]
            self.cameras[i].update(p.rect, self.level, viewport, dt)

    def get_viewports(self):
        if self.mode == "player1":
            return [pygame.Rect(0, 0, WIDTH, HEIGHT)]
        # Two equal play viewports at the top. The minimap is centered below.
        return [pygame.Rect(0, 0, WIDTH//2, 650),
                pygame.Rect(WIDTH//2, 0, WIDTH-WIDTH//2, 650)]

    # -----------------------------------------------------------------------
    # Renderer and tile culling
    # -----------------------------------------------------------------------
    def draw_world(self, target_surface, viewport, camera, player):
        pygame.draw.rect(target_surface, SKY, viewport)
        old_clip = target_surface.get_clip()
        target_surface.set_clip(viewport)

        # Parallax: distant bands move slower than the world.
        band_shift = int((self.parallax_offset * .22) % 260)
        for x in range(-260, viewport.width+260, 260):
            sx = x-band_shift
            pygame.draw.circle(target_surface, (151, 205, 229),
                               (viewport.x+sx, viewport.y+120), 75)

        half_w = viewport.width/(2*camera.zoom)
        half_h = viewport.height/(2*camera.zoom)
        min_tx = max(0, int((camera.x-half_w)//TILE)-1)
        max_tx = min(self.level.width-1, int((camera.x+half_w)//TILE)+1)
        min_ty = max(0, int((camera.y-half_h)//TILE)-1)
        max_ty = min(self.level.height-1, int((camera.y+half_h)//TILE)+1)
        drawn = 0
        total = self.level.width*self.level.height

        for ty in range(min_ty, max_ty+1):
            for tx in range(min_tx, max_tx+1):
                ch = self.level.tile(tx, ty)
                if ch == ".":
                    continue
                wx, wy = tx*TILE, ty*TILE
                sx, sy = camera.world_to_screen((wx, wy), viewport)
                size = max(1, int(TILE*camera.zoom))
                dest = pygame.Rect(sx, sy, size, size)
                if not dest.colliderect(viewport):
                    continue
                if ch in "#P":
                    img = block_images[(tx+ty) % len(block_images)]
                    target_surface.blit(pygame.transform.smoothscale(img, (size, size)), dest)
                elif ch == "F":
                    state = self.level.trap_state.get((tx, ty), {})
                    if state.get("active", True):
                        pygame.draw.rect(target_surface, (135, 91, 58), dest)
                elif ch == "^":
                    state = self.level.trap_state.get((tx, ty), {})
                    if state.get("triggered"):
                        target_surface.blit(pygame.transform.smoothscale(spike_image, (size, size)), dest)
                    else:
                        pygame.draw.rect(target_surface, (95, 105, 120), dest)
                elif ch == "D":
                    door_rect = pygame.Rect(sx, sy-size, size, size*2)
                    target_surface.blit(pygame.transform.smoothscale(door_image, door_rect.size), door_rect)
                elif ch == "G":
                    pygame.draw.circle(target_surface, (170, 90, 230), dest.center, max(5, size//4))
                elif ch == "C":
                    pygame.draw.rect(target_surface, GOLD, dest, 3)
                    pygame.draw.circle(target_surface, GOLD, dest.center, max(4, size//5))
                elif ch == "X":
                    pygame.draw.rect(target_surface, (90, 90, 100), dest)
                    state = self.level.trap_state.get((tx, ty), {})
                    if state.get("triggered"):
                        pygame.draw.rect(target_surface, RED, pygame.Rect(dest.x, dest.y, size, size//2))
                elif ch == "V":
                    pygame.draw.rect(target_surface, (80, 210, 220), dest, 3)
                elif ch == "I":
                    state = self.level.trap_state.get((tx, ty), {})
                    if state.get("visible"):
                        pygame.draw.rect(target_surface, (170, 200, 230), dest)
                elif ch == "M":
                    state = self.level.trap_state.get((tx, ty), {})
                    if state.get("active", True):
                        pygame.draw.rect(target_surface, (230, 170, 55), dest)
                drawn += 1

        # Player world position is converted through the same camera transform.
        ppos = camera.world_to_screen(player.rect.topleft, viewport)
        psize = (max(1, int(player.rect.width*camera.zoom)),
                 max(1, int(player.rect.height*camera.zoom)))
        sprite = pygame.transform.smoothscale(player.draw_image(), psize)
        if player.screen_flipped:
            sprite = pygame.transform.flip(sprite, True, True)
        target_surface.blit(sprite, ppos)

        # Culling count includes non-empty tile objects actually visited/drawn.
        count_text = SMALL.render(f"Tiles drawn: {drawn} / {total}", True, WHITE)
        target_surface.blit(count_text, (viewport.x+10, viewport.y+10))
        target_surface.set_clip(old_clip)

    def draw_minimap(self, surface):
        # The minimap represents the entire level in a small bottom-center panel.
        panel = pygame.Rect(WIDTH//2-220, 660, 440, 125)
        pygame.draw.rect(surface, (15, 20, 30), panel, border_radius=8)
        pygame.draw.rect(surface, (180, 190, 205), panel, 2, border_radius=8)
        scale = min((panel.width-16)/self.level.world_w, (panel.height-16)/self.level.world_h)
        ox, oy = panel.x+8, panel.y+8
        for y, row in enumerate(self.level.rows):
            for x, ch in enumerate(row):
                if ch == ".": continue
                col = (100, 110, 125)
                if ch == "D": col = GOLD
                elif ch == "^": col = RED
                elif ch in "FGV": col = (180, 90, 220)
                elif ch == "M": col = (230, 170, 55)
                pygame.draw.rect(surface, col,
                    (ox+x*TILE*scale, oy+y*TILE*scale,
                     max(1, TILE*scale), max(1, TILE*scale)))
        for p in self.players:
            px = ox+p.rect.centerx*scale
            py = oy+p.rect.centery*scale
            pygame.draw.circle(surface, BLUE if p.color_name == "blue" else RED,
                               (int(px), int(py)), 5)
        label = SMALL.render("WHOLE LEVEL MAP", True, WHITE)
        surface.blit(label, (panel.x+8, panel.y-18))

    def draw_hud(self, surface):
        elapsed = time.time()-self.level_start_time
        label = f"Level {self.level.number}/8   Time: {elapsed:05.1f}s"
        surface.blit(FONT.render(label, True, WHITE), (12, HEIGHT-34 if self.mode == "player1" else 620))
        for i, p in enumerate(self.players):
            text = f"{p.color_name.upper()} deaths: {p.deaths}"
            surface.blit(SMALL.render(text, True, WHITE), (12+i*190, 40))
        if self.winner:
            msg = BIG.render(f"{self.winner.upper()} WINS!", True, GOLD)
            surface.blit(msg, msg.get_rect(center=(WIDTH//2, 360)))
            hint = FONT.render("Press N for next level or R to race again", True, WHITE)
            surface.blit(hint, hint.get_rect(center=(WIDTH//2, 410)))
        if self.editor:
            msg = "EDITOR: 1 #  2 P  3 F  4 ^  5 G  6 C  7 X  8 V  9 I  0 M  | F5 save | F9 load | E exit"
            surface.blit(SMALL.render(msg, True, GOLD), (12, HEIGHT-22))
        if self.editor_message_time > 0:
            surface.blit(FONT.render(self.editor_message, True, GOLD), (WIDTH//2-150, 60))

    def draw(self, surface):
        surface.fill(BLACK)
        viewports = self.get_viewports()
        for i, viewport in enumerate(viewports):
            self.draw_world(surface, viewport, self.cameras[i], self.players[i])
            pygame.draw.rect(surface, (230, 230, 230), viewport, 2)
        if self.mode == "player2":
            pygame.draw.line(surface, WHITE, (WIDTH//2, 0), (WIDTH//2, 650), 3)
            self.draw_minimap(surface)
        self.draw_hud(surface)
        surface.blit(close_btn, close_rect)
        surface.blit(home_btn, home_rect)

    # -----------------------------------------------------------------------
    # In-game editor
    # -----------------------------------------------------------------------
    def editor_click(self, pos, button):
        if self.mode == "player2":
            viewport = self.get_viewports()[0]
        else:
            viewport = self.get_viewports()[0]
        if not viewport.collidepoint(pos):
            return
        world = self.cameras[0].screen_to_world(pos, viewport)
        tx, ty = int(world[0]//TILE), int(world[1]//TILE)
        if button == 1:
            self.level.set_tile(tx, ty, self.editor_tile)
        elif button == 3:
            self.level.set_tile(tx, ty, ".")

    def editor_key(self, key):
        palette = {
            pygame.K_1:"#", pygame.K_2:"P", pygame.K_3:"F",
            pygame.K_4:"^", pygame.K_5:"G", pygame.K_6:"C",
            pygame.K_7:"X", pygame.K_8:"V", pygame.K_9:"I",
            pygame.K_0:"M"
        }
        if key in palette:
            self.editor_tile = palette[key]
        elif key == pygame.K_F5:
            try:
                self.level.save_text(SAVE_FILE)
                self.set_message(f"Saved plain-text map: {SAVE_FILE}")
            except OSError as exc:
                self.set_message(f"Save failed: {exc}")
        elif key == pygame.K_F9:
            try:
                self.level = Level.load_text(SAVE_FILE)
                self.level_index = max(0, min(7, self.level.number-1))
                self.set_message(f"Loaded {SAVE_FILE}")
            except (OSError, ValueError) as exc:
                self.set_message(f"Load failed: {exc}")

# ---------------------------------------------------------------------------
# Home page
# ---------------------------------------------------------------------------
def draw_home(surface):
    surface.blit(home_bg, (0, 0))
    title = BIG.render("TROLL PLATFORMER", True, WHITE)
    surface.blit(title, title.get_rect(center=(WIDTH//2, 150)))
    surface.blit(single_btn, single_rect)
    surface.blit(double_btn, double_rect)
    surface.blit(quit_btn, quit_rect)
    surface.blit(close_btn, close_rect)

# ---------------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------------
game_state = "home_page"
game_mode = "none"
game = None
running = True

while running:
    dt = min(CLOCK.tick(FPS)/1000.0, 0.035)
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if game_state == "home_page":
                if single_rect.collidepoint(event.pos):
                    game_mode = "player1"
                    game = Game(game_mode)
                    game_state = "game_page"
                elif double_rect.collidepoint(event.pos):
                    game_mode = "player2"
                    game = Game(game_mode)
                    game_state = "game_page"
                elif quit_rect.collidepoint(event.pos) or close_rect.collidepoint(event.pos):
                    running = False
            elif game_state == "game_page":
                if close_rect.collidepoint(event.pos):
                    running = False
                elif home_rect.collidepoint(event.pos):
                    game_state = "home_page"
                    game_mode = "none"
                    game = None
                elif game and game.editor:
                    game.editor_click(event.pos, event.button)

        elif event.type == pygame.MOUSEBUTTONUP and event.button == 3:
            if game_state == "game_page" and game and game.editor:
                game.editor_click(event.pos, 3)

        elif event.type == pygame.KEYDOWN and game_state == "game_page" and game:
            if event.key == pygame.K_ESCAPE:
                if game.editor:
                    game.editor = False
                else:
                    game_state = "home_page"
                    game = None
            elif event.key == pygame.K_e:
                game.editor = not game.editor
            elif game.editor:
                game.editor_key(event.key)
            elif event.key == pygame.K_r:
                game.restart_level()
            elif event.key == pygame.K_n and game.winner:
                game.next_level()
            elif event.key == pygame.K_h:
                game_state = "home_page"
                game = None

    if game_state == "home_page":
        draw_home(SCREEN)
    elif game_state == "game_page" and game:
        if not game.editor:
            game.update(dt)
        else:
            game.editor_message_time = max(0.0, game.editor_message_time-dt)
        game.draw(SCREEN)

    pygame.display.flip()

pygame.quit()
sys.exit()
'''

path = Path("/mnt/data/main.py")
path.write_text(code, encoding="utf-8")
print(f"Created {path} ({len(code.splitlines())} lines, {path.stat().st_size:,} bytes)")
