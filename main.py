import pygame
import math
import os
import random

pygame.init()
width, height = 1500, 800  # old 800,600 currently 1500,800 WINDOWS 1190 x 700
screen = pygame.display.set_mode((width, height))
pygame.display.set_caption("level devil")
clock = pygame.time.Clock()

# (the old demo rectangle `player = pygame.Rect(...)` and `player_speed` were removed)

# ----------------------------------------------------------------------------
# HOME PAGE ASSETS  (unchanged from the foundation, floats cast to int)
# ----------------------------------------------------------------------------
h_bg = pygame.image.load("home_bg.jpeg").convert()
h_bg = pygame.transform.smoothscale(h_bg, (width, height))
home_btn_click = False
game_btn_click = False
game_mode = "none"

btn1_w = int(width / 4)
btn1_h = int(height / 6.67)
btn1_w_pos = (width / 2) - (btn1_w / 2)

btn4_w = int(width * 0.055)
btn4_h = int(height * 0.063)
btn4_w_pos = width - btn4_w

btn5_w = int(width * 0.10)
btn5_h = int(height * 0.063)
btn5_w_pos = width - (btn4_w * 0.02) - btn5_w - btn4_w

btn1 = pygame.transform.smoothscale(pygame.image.load("single_btn.jpg").convert(), (btn1_w, btn1_h))
btn2 = pygame.transform.smoothscale(pygame.image.load("double_btn.jpg").convert(), (btn1_w, btn1_h))
btn3 = pygame.transform.smoothscale(pygame.image.load("quit_btn.jpg").convert(), (btn1_w, btn1_h))
btn4 = pygame.transform.smoothscale(pygame.image.load("close_btn.jpg").convert(), (btn4_w, btn4_h))
btn5 = pygame.transform.smoothscale(pygame.image.load("home_btn.jpg").convert(), (btn5_w, btn5_h))  # GAME button

btn1_rect = btn1.get_rect(topleft=(btn1_w_pos, height * 0.5))
btn2_rect = btn2.get_rect(topleft=(btn1_w_pos, height * 0.67))
btn3_rect = btn3.get_rect(topleft=(btn1_w_pos, height * 0.84))
btn4_rect = btn4.get_rect(topleft=(btn4_w_pos, 0))
btn5_rect = btn5.get_rect(topleft=(btn5_w_pos, 0))

# Extra home buttons (drawn with code - no image files needed)
editor_btn_rect = pygame.Rect(30, height - 140, 240, 52)
lb_btn_rect = pygame.Rect(30, height - 76, 240, 52)

# ----------------------------------------------------------------------------
# GAME SPRITES (raw images, as loaded in the foundation)
# ----------------------------------------------------------------------------
blue_player_standing = pygame.image.load("sprites/blue-run/tile1.png").convert_alpha()
red_player_standing = pygame.image.load("sprites/red-run/tile1.png").convert_alpha()
game_door_image = pygame.image.load("door.png").convert_alpha()

blue_run_frames = [pygame.image.load("sprites/blue-run/tile%d.png" % i).convert_alpha() for i in range(2, 8)]
red_run_frames = [pygame.image.load("sprites/red-run/tile%d.png" % i).convert_alpha() for i in range(2, 8)]
blue_jump_frames = [pygame.image.load("sprites/blue-jump/tile%d.png" % i).convert_alpha() for i in range(1, 6)]
red_jump_frames = [pygame.image.load("sprites/red-jump/tile%d.png" % i).convert_alpha() for i in range(1, 6)]
different_blocks = [pygame.image.load("sprites/blocks/tile%d.png" % i).convert_alpha() for i in range(1, 6)]

# ----------------------------------------------------------------------------
# CONSTANTS  (all physics are "pixels per frame" at a fixed 60 FPS step)
# ----------------------------------------------------------------------------
TILE = 48                     # world size of one tile in pixels
PW, PH = 30, 44               # player hit-box
SPR_H = 48                    # drawn sprite height
RUN_SPEED = 5.2
ACC_GROUND, ACC_AIR = 0.95, 0.55
FRIC_GROUND, FRIC_AIR = 0.9, 0.18
GRAVITY = 0.55
LOW_JUMP = 2.3                # extra gravity multiplier when jump is released early -> variable jump height
JUMP_V = 11.6
MAX_FALL = 14.0
COYOTE = 6                    # frames you can still jump after leaving a ledge
JUMP_BUF = 6                  # frames a jump press is remembered before landing
SNAP = 0.35                   # camera snap threshold (px)
GRAV_FLIP_FRAMES = 360        # reverse gravity lasts 6 s
SCREEN_FLIP_FRAMES = 300      # upside-down screen lasts 5 s
LEVELS_FILE = "levels.txt"
LB_FILE = "leaderboard.txt"

# which block image is used for what (change the numbers if your tiles look different)
IDX_TOP, IDX_FILL, IDX_MOVER, IDX_VANISH, IDX_CRUSH, IDX_INVIS = 0, 1, 2, 3, 4, 4

FONT_S = pygame.font.SysFont(None, 22)
FONT_M = pygame.font.SysFont(None, 32)
FONT_L = pygame.font.SysFont(None, 68)


# ----------------------------------------------------------------------------
# SOUND (missing files never crash the game)
# ----------------------------------------------------------------------------
def load_sound(path, vol=0.6):
    try:
        s = pygame.mixer.Sound(path)
        s.set_volume(vol)
        return s
    except Exception as e:
        print("sound not loaded:", path, e)
        return None


def play(s):
    if s:
        s.play()


SND_JUMP = load_sound("jump.mp3", 0.45)
SND_BOOM = load_sound("explosion.wav", 0.6)
SND_DOOR = load_sound("entered_door.wav", 0.7)
SND_STEP = load_sound("footstep.mp3", 0.25)


def start_home_music():
    try:
        if not pygame.mixer.music.get_busy():
            pygame.mixer.music.load("homepage_bg_music.wav")
            pygame.mixer.music.set_volume(0.4)
            pygame.mixer.music.play(-1)
    except Exception as e:
        print("music not loaded:", e)


def stop_music():
    try:
        pygame.mixer.music.stop()
    except Exception:
        pass


# ----------------------------------------------------------------------------
# SPRITE PREPARATION
# ----------------------------------------------------------------------------
def scale_h(img, h):
    w = max(1, int(img.get_width() * h / img.get_height()))
    return pygame.transform.smoothscale(img, (w, h))


def build_anim(stand, run, jump):
    return {"stand": scale_h(stand, SPR_H),
            "run": [scale_h(i, SPR_H) for i in run],
            "jump": [scale_h(i, SPR_H) for i in jump]}


ANIMS = {"blue": build_anim(blue_player_standing, blue_run_frames, blue_jump_frames),
         "red": build_anim(red_player_standing, red_run_frames, red_jump_frames)}

_flip_cache = {}


def oriented(img, flip_x, flip_y):
    """MIRROR PRINCIPLE: sprites are drawn facing right. Moving backwards (left) just
    flips the same image horizontally; reversed gravity flips it vertically.
    Flipped copies are cached so we never flip twice."""
    if not flip_x and not flip_y:
        return img
    key = (id(img), flip_x, flip_y)
    if key not in _flip_cache:
        _flip_cache[key] = pygame.transform.flip(img, flip_x, flip_y)
    return _flip_cache[key]


BLOCKS = [pygame.transform.smoothscale(b, (TILE, TILE)) for b in different_blocks]
BLK_TOP, BLK_FILL = BLOCKS[IDX_TOP], BLOCKS[IDX_FILL]
BLK_MOVER, BLK_VANISH, BLK_CRUSH = BLOCKS[IDX_MOVER], BLOCKS[IDX_VANISH], BLOCKS[IDX_CRUSH]
BLK_INVIS = BLOCKS[IDX_INVIS].copy()
BLK_INVIS.set_alpha(150)
DOOR_H = int(TILE * 1.4)
DOOR_IMG = pygame.transform.smoothscale(game_door_image, (TILE, DOOR_H))

try:
    SPIKE_IMG = pygame.transform.smoothscale(pygame.image.load("spike.png").convert_alpha(), (TILE, TILE))
except Exception as e:
    print("spike.png missing, using fallback", e)
    SPIKE_IMG = pygame.Surface((TILE, TILE), pygame.SRCALPHA)
    pygame.draw.polygon(SPIKE_IMG, (215, 215, 225), [(4, TILE), (TILE // 2, 4), (TILE - 4, TILE)])

# ----------------------------------------------------------------------------
# LEVELS  - plain text tile maps (one character = one tile). NO JSON.
#   #  solid block            .  empty             P  player start      D  door
#   F  falling floor (looks like normal ground, drops when you get near)
#   S  hidden spike (slides out of the floor using spike.png)
#   R  runaway door (slides away when you approach)
#   G  reverse-gravity trigger zone (invisible)    V  screen-flip trigger zone (invisible)
#   C  fake checkpoint (it is a bomb!)             X  crusher (slams down when you walk under)
#   I  invisible block (appears when bumped)       M  moving platform     W  vanishing platform
# ----------------------------------------------------------------------------
LEVELS = [
    ('Warm Up', [
        "##############################################",
        "#............................................#",
        "#............................................#",
        "#............................................#",
        "#............................................#",
        "#............................................#",
        "#............................................#",
        "#............................................#",
        "#............................................#",
        "#.P........S...............................D.#",
        "################...######FFF##################",
        "################...######...##################",
    ]),
    ('Trust Issues', [
        "####################################################",
        "#..................................................#",
        "#..................................................#",
        "#..................................................#",
        "#..................................................#",
        "#..................................................#",
        "#..................................................#",
        "#..................................................#",
        "#........I..............................I..........#",
        "#.P......I................SS............I........D.#",
        "##############FFF###FFF########...##################",
        "##############...###...########...##################",
    ]),
    ('Come Here!', [
        "######################################################",
        "#.........X.....X....................................#",
        "#....................................................#",
        "#....................................................#",
        "#....................................................#",
        "#....................................................#",
        "#....................................................#",
        "#....................................................#",
        "#....................................................#",
        "#.P...............................S.........R..S.....#",
        "######################...####FF#######################",
        "######################...####..#######################",
    ]),
    ('Totally Safe Checkpoint', [
        "##########################################################",
        "#........................................................#",
        "#........................................................#",
        "#........................................................#",
        "#........................................................#",
        "#........................................................#",
        "#........................................................#",
        "#........................................................#",
        "#..............................................I.........#",
        "#.P.....C.........M.........S.........C........I.......D.#",
        "##############..........########FFF#######...#############",
        "##############..........########...#######...#############",
    ]),
    ('Flip It', [
        "############################################################",
        "#..........................................................#",
        "#..........................................................#",
        "#..........................................................#",
        "#.........V................................................#",
        "#.........V................................................#",
        "#.........V................................................#",
        "#.........V................................................#",
        "#.........V................................................#",
        "#.P.......V.........W...W...W...W.........S..............D.#",
        "##################...................#########FFF###########",
        "##################...................#########...###########",
    ]),
    ('Upside Down', [
        "########################################################",
        "#........................#................X............#",
        "#........................#.............................#",
        "#......................................................#",
        "#...........G..........................................#",
        "#...........G..........................................#",
        "#...........G..........................................#",
        "#...........G..........................................#",
        "#...........G..........................................#",
        "#.P.........G.................................S......D.#",
        "################...................#####################",
        "################...................#####################",
    ]),
    ('Crush Hour', [
        "##############################################################",
        "#.........X....X....X....X.............................X.....#",
        "#............................................................#",
        "#............................................................#",
        "#............................................................#",
        "#............................................................#",
        "#............................................................#",
        "#............................................................#",
        "#............................................I...............#",
        "#.P...........................S.........C....I.............D.#",
        "##################################...############FFF##########",
        "##################################...############...##########",
    ]),
    ('The Finale', [
        "####################################################################################",
        "#.................................................................#.......X........#",
        "#.................................................................#................#",
        "#..................................................................................#",
        "#..........................V............................G..........................#",
        "#..........................V............................G..........................#",
        "#..........................V............................G..........................#",
        "#..........................V............................G..........................#",
        "#.............I............V............................G..........................#",
        "#.P.....S.....I............V.....W...W...W...W......C...G.....................R....#",
        "###################FFF#########.................############.............###########",
        "###################...#########.................############.............###########",
    ]),
]


def normalize(rows):
    w = max(len(r) for r in rows)
    return [r.replace(" ", ".").ljust(w, ".") for r in rows]


def levels_to_text(levels):
    """Save format:  '@Level name' line, then one text row per tile row, blank line between levels."""
    out = []
    for name, rows in levels:
        out.append("@" + name)
        out.extend(rows)
        out.append("")
    return "\n".join(out)


def text_to_levels(text):
    levels, cur = [], None
    for line in text.splitlines():
        line = line.rstrip()
        if line.startswith("@"):
            cur = [line[1:].strip() or "Untitled", []]
            levels.append(cur)
        elif cur is not None and line.strip() != "":
            cur[1].append(line)
    return [(n, normalize(r)) for n, r in levels if r]


def load_levels_file():
    """Replace LEVELS in place from levels.txt (if it exists). Returns True on success."""
    if not os.path.exists(LEVELS_FILE):
        return False
    try:
        with open(LEVELS_FILE, "r") as f:
            loaded = text_to_levels(f.read())
        if not loaded:
            return False
        LEVELS[:] = loaded
        return True
    except Exception as e:
        print("could not load levels:", e)
        return False


def save_levels_file():
    with open(LEVELS_FILE, "w") as f:
        f.write(levels_to_text(LEVELS))


LEVELS[:] = [(n, normalize(r)) for n, r in LEVELS]
load_levels_file()


# ----------------------------------------------------------------------------
# GENERIC DRAW HELPERS
# ----------------------------------------------------------------------------
def draw_text(surf, text, font, color, pos, center=False, shadow=True):
    img = font.render(text, True, color)
    r = img.get_rect(center=pos) if center else img.get_rect(topleft=pos)
    if shadow:
        surf.blit(font.render(text, True, (0, 0, 0)), r.move(2, 2))
    surf.blit(img, r)
    return r


def panel(surf, rect, alpha=150, color=(0, 0, 0)):
    s = pygame.Surface(rect.size, pygame.SRCALPHA)
    s.fill((color[0], color[1], color[2], alpha))
    surf.blit(s, rect.topleft)


def draw_button(rect, text):
    hover = rect.collidepoint(pygame.mouse.get_pos())
    pygame.draw.rect(screen, (70, 110, 200) if hover else (40, 60, 120), rect, border_radius=10)
    pygame.draw.rect(screen, (240, 240, 255), rect, 2, border_radius=10)
    draw_text(screen, text, FONT_M, (255, 255, 255), rect.center, center=True)


def fmt_time(s):
    return "%02d:%05.2f" % (int(s // 60), s % 60)


# ----------------------------------------------------------------------------
# PARALLAX BACKGROUND (stretch goal)
# Each layer scrolls at a fraction f of the camera speed:  screen_x = world_x - cam_x * f
# f < 1 => the layer feels far away.  Layers are PAR_W wide and seamless, so we tile them.
# ----------------------------------------------------------------------------
PAR_W = 1024
PAR_H = 300


def make_layer(base, amp, color, seed, clouds=False):
    surf = pygame.Surface((PAR_W, PAR_H), pygame.SRCALPHA)
    if clouds:
        rnd = random.Random(seed)
        for _ in range(9):
            cx, cy = rnd.randint(0, PAR_W), rnd.randint(30, 150)
            w, hh = rnd.randint(110, 220), rnd.randint(24, 40)
            for off in (-PAR_W, 0, PAR_W):
                pygame.draw.ellipse(surf, color, (cx + off - w // 2, cy, w, hh))
                pygame.draw.ellipse(surf, color, (cx + off - w // 4, cy - hh // 2, w // 2, hh))
    else:
        pts = [(0, PAR_H)]
        for x in range(0, PAR_W + 1, 8):
            y = base + amp * math.sin(2 * math.pi * x / PAR_W * 2 + seed) + amp * 0.5 * math.sin(2 * math.pi * x / PAR_W * 5 + seed * 2)
            pts.append((x, y))
        pts.append((PAR_W, PAR_H))
        pygame.draw.polygon(surf, color, pts)
    return surf


LAYERS = [
    {"img": make_layer(0, 0, (255, 255, 255, 80), 3, clouds=True), "f": 0.08, "fill": None},
    {"img": make_layer(140, 40, (70, 95, 150), 1.0), "f": 0.20, "fill": (70, 95, 150)},
    {"img": make_layer(195, 50, (45, 65, 115), 2.3), "f": 0.40, "fill": (45, 65, 115)},
]
_sky = pygame.Surface((1, 256))
for _y in range(256):
    _t = _y / 255.0
    _sky.set_at((0, _y), (int(80 + 110 * _t), int(140 + 85 * _t), int(225 + 30 * _t)))
_sky_cache = {}


def draw_parallax(surf, camx, camy, ph):
    sw, sh = surf.get_size()
    if (sw, sh) not in _sky_cache:
        if len(_sky_cache) > 12:
            _sky_cache.clear()
        _sky_cache[(sw, sh)] = pygame.transform.scale(_sky, (sw, sh))
    surf.blit(_sky_cache[(sw, sh)], (0, 0))
    for L in LAYERS:
        f = L["f"]
        if L["fill"] is None:
            top = int(10 - camy * f * 0.5)
        else:
            top = int(ph - 60 - camy * f) - PAR_H
            if top + PAR_H < sh:
                pygame.draw.rect(surf, L["fill"], (0, top + PAR_H, sw, sh - top - PAR_H))
        x0 = -int(camx * f) % PAR_W - PAR_W
        for x in range(x0, sw, PAR_W):
            surf.blit(L["img"], (x, top))


# ----------------------------------------------------------------------------
# TRAP / WORLD OBJECTS.  Every object has: update(player, world), bounds(), draw(surf, ox, oy)
# and optionally solid_rect() and hazard().   (ox, oy) = camera top-left in world px:
#   screen_pos = world_pos - camera_pos     <-- the whole "world -> screen" transform
# ----------------------------------------------------------------------------
class FallingFloor:
    """TRAP 1 - falling floor. Looks like normal ground, shakes then drops when you come close."""
    def __init__(s, x, y):
        s.x, s.y, s.state, s.timer, s.vy = x, float(y), 0, 0, 0.0

    def solid_rect(s):
        return pygame.Rect(s.x, int(s.y), TILE, TILE) if s.state < 2 else None

    def bounds(s):
        return pygame.Rect(s.x - 3, int(s.y) - 3, TILE + 6, TILE + 6)

    def update(s, p, w):
        if s.state == 0:
            if abs(p.cx - (s.x + TILE / 2)) < 2.6 * TILE and abs(p.cy - (s.y + TILE / 2)) < 3.2 * TILE:
                s.state, s.timer = 1, 10
        elif s.state == 1:
            s.timer -= 1
            if s.timer <= 0:
                s.state = 2
        else:
            s.vy = min(s.vy + 0.8, 18)
            s.y += s.vy

    def draw(s, surf, ox, oy):
        if s.y > 4000:
            return
        dx = random.randint(-2, 2) if s.state == 1 else 0
        surf.blit(BLK_TOP, (s.x - ox + dx, int(s.y) - oy))


class HiddenSpike:
    """TRAP 2 - hidden spike that slides out of the floor (spike.png) when you get near."""
    def __init__(s, x, y):
        s.x, s.y, s.prog, s.on = x, y, 0.0, False

    def bounds(s):
        return pygame.Rect(s.x, s.y, TILE, TILE)

    def update(s, p, w):
        if not s.on and abs(p.cx - (s.x + TILE / 2)) < 1.9 * TILE and abs(p.cy - (s.y + TILE / 2)) < 2.6 * TILE:
            s.on = True
        if s.on and s.prog < 1:
            s.prog = min(1.0, s.prog + 1 / 6.0)

    def hazard(s):
        if s.prog < 0.5:
            return None
        vis = int(TILE * s.prog)
        return pygame.Rect(s.x + 12, s.y + TILE - vis + 8, TILE - 24, vis - 8)

    def draw(s, surf, ox, oy):
        off = int((1 - s.prog) * TILE)
        if off < TILE:
            surf.blit(SPIKE_IMG, (s.x - ox, s.y - oy + off), area=pygame.Rect(0, 0, TILE, TILE - off))


class Crusher:
    """TRAP 6 - crusher hanging from the ceiling; slams down when you walk beneath it."""
    def __init__(s, x, y, floor_y):
        s.x, s.y, s.y0, s.fy = x, float(y), y, floor_y
        s.state, s.v, s.t = "idle", 0.0, 0

    def solid_rect(s):
        return None if s.state == "slam" else pygame.Rect(s.x, int(s.y), TILE, TILE)

    def hazard(s):
        return pygame.Rect(s.x + 2, int(s.y) + 2, TILE - 4, TILE - 2) if s.state == "slam" else None

    def bounds(s):
        return pygame.Rect(s.x, s.y0 - 4, TILE, int(s.fy - s.y0) + TILE + 8)

    def update(s, p, w):
        if s.state == "idle":
            if abs(p.cx - (s.x + TILE / 2)) < TILE * 1.0 and p.cy > s.y + TILE:
                s.state, s.v = "slam", 0.0
        elif s.state == "slam":
            s.v = min(s.v + 1.2, 16)
            s.y += s.v
            if s.y >= s.fy:
                s.y, s.state, s.t = s.fy, "down", 45
        elif s.state == "down":
            s.t -= 1
            if s.t <= 0:
                s.state = "rise"
        else:
            s.y -= 6
            if s.y <= s.y0:
                s.y, s.state = s.y0, "idle"

    def draw(s, surf, ox, oy):
        pygame.draw.rect(surf, (90, 90, 100), (s.x + TILE // 2 - 3 - ox, s.y0 - TILE - oy, 6, int(s.y - s.y0) + TILE))
        surf.blit(BLK_CRUSH, (s.x - ox, int(s.y) - oy))
        pygame.draw.rect(surf, (200, 40, 40), (s.x + 4 - ox, int(s.y) + TILE - 6 - oy, TILE - 8, 6))


class Mover:
    """TRAP 7a - moving platform (time based): sine wave +-3 tiles, 5 s period."""
    def __init__(s, x, y):
        s.x0, s.x, s.y, s.dx = x, float(x), y, 0.0

    def solid_rect(s):
        return pygame.Rect(int(s.x), s.y, 2 * TILE, TILE // 2)

    def bounds(s):
        return pygame.Rect(int(s.x) - 2, s.y - 2, 2 * TILE + 4, TILE // 2 + 4)

    def update(s, p, w):
        nx = s.x0 + 3 * TILE * math.sin(w.t * 2 * math.pi / 5.0)
        s.dx, s.x = nx - s.x, nx

    def draw(s, surf, ox, oy):
        for i in range(2):
            surf.blit(BLK_MOVER, (int(s.x) + i * TILE - ox, s.y - oy), area=pygame.Rect(0, 0, TILE, TILE // 2))


class Vanish:
    """TRAP 7b - vanishing platform (time based): visible 2 s, gone 1.5 s, blinks before it vanishes."""
    CYCLE, VIS = 210, 120

    def __init__(s, x, y, i):
        s.x, s.y, s.t, s.vis = x, y, (i * 70) % s.CYCLE, True

    def rect(s):
        return pygame.Rect(s.x, s.y, 2 * TILE, TILE // 2)

    def solid_rect(s):
        return s.rect() if s.vis else None

    def bounds(s):
        return s.rect().inflate(4, 4)

    def update(s, p, w):
        s.t = (s.t + 1) % s.CYCLE
        want = s.t < s.VIS
        if want and not s.vis and s.rect().inflate(2, 2).colliderect(p.rect):
            s.t = s.CYCLE - 1      # never re-appear inside the player
            want = False
        s.vis = want

    def draw(s, surf, ox, oy):
        if not s.vis or (s.t > s.VIS - 30 and (s.t // 5) % 2 == 0):
            return
        for i in range(2):
            surf.blit(BLK_VANISH, (s.x + i * TILE - ox, s.y - oy), area=pygame.Rect(0, 0, TILE, TILE // 2))


class Invisible:
    """TRAP 8 - invisible block. Solid from the start; only shows up after you bump into it."""
    def __init__(s, x, y):
        s.x, s.y, s.shown = x, y, False

    def solid_rect(s):
        return pygame.Rect(s.x, s.y, TILE, TILE)

    def bounds(s):
        return pygame.Rect(s.x, s.y, TILE, TILE)

    def update(s, p, w):
        if not s.shown and p.rect.inflate(6, 6).colliderect(s.solid_rect()):
            s.shown = True

    def draw(s, surf, ox, oy):
        if s.shown:
            surf.blit(BLK_INVIS, (s.x - ox, s.y - oy))


class FakeCheck:
    """TRAP 5 - fake checkpoint: looks like a flag, 0.9 s after you touch it, it explodes."""
    def __init__(s, x, y):
        s.x, s.y, s.state, s.t = x, y, 0, 0

    def flag_rect(s):
        return pygame.Rect(s.x + 10, s.y - TILE // 2, TILE - 20, TILE + TILE // 2)

    def bounds(s):
        return pygame.Rect(s.x - 6, s.y - TILE, TILE + 12, 2 * TILE)

    def update(s, p, w):
        if s.state == 0 and s.flag_rect().colliderect(p.rect):
            s.state, s.t = 1, 55
            w.say("Checkpoint saved!")
        elif s.state == 1:
            s.t -= 1
            if s.t <= 0:
                s.state = 2
                cx, cy = s.x + TILE / 2, s.y + TILE / 2
                w.boom(cx, cy, (255, 160, 40))
                play(SND_BOOM)
                if math.hypot(p.cx - cx, p.cy - cy) < 2.4 * TILE and not p.dead:
                    p.die()
                    w.say("It was a bomb!")
                else:
                    w.say("...that was a bomb. You ran!")

    def draw(s, surf, ox, oy):
        x, y = s.x - ox, s.y - oy
        if s.state == 2:
            pygame.draw.ellipse(surf, (30, 25, 25), (x + 4, y + TILE - 10, TILE - 8, 10))
            return
        jx = random.randint(-1, 1) if s.state == 1 else 0
        pygame.draw.rect(surf, (225, 225, 230), (x + TILE // 2 - 2 + jx, y - TILE // 2, 4, TILE + TILE // 2))
        col = (60, 220, 90) if s.state == 1 else (230, 70, 70)
        pygame.draw.polygon(surf, col, [(x + TILE // 2 + 2 + jx, y - TILE // 2), (x + TILE - 4 + jx, y - TILE // 2 + 11), (x + TILE // 2 + 2 + jx, y - TILE // 2 + 22)])


class Zone:
    """TRAPS 3/4 - invisible trigger zones. kind 'G' = reverse gravity, 'V' = screen flip."""
    def __init__(s, x, y, kind):
        s.rect, s.kind, s.used = pygame.Rect(x, y, TILE, TILE), kind, False

    def bounds(s):
        return s.rect

    def update(s, p, w):
        if not s.used and s.rect.colliderect(p.rect):
            s.used = True
            if s.kind == 'G':
                p.set_gravity(-1)
                w.grav_t = GRAV_FLIP_FRAMES
                w.say("Gravity? Never heard of it.")
            else:
                w.flip_t = SCREEN_FLIP_FRAMES
                w.say("Whoa - the screen flipped!")

    def draw(s, surf, ox, oy):
        pass


class Door:
    """The goal. With runaway=True it slides away (up to 4 tiles) when you come close."""
    def __init__(s, x, y, runaway):
        s.x, s.y, s.run, s.escapes, s.target = float(x), y, runaway, 2 if runaway else 0, None

    def rect(s):
        return pygame.Rect(int(s.x) + 8, s.y + TILE - DOOR_H + 4, TILE - 16, DOOR_H - 4)

    def bounds(s):
        return pygame.Rect(int(s.x), s.y + TILE - DOOR_H, TILE, DOOR_H)

    def update(s, p, w):
        if not s.run:
            return
        if s.target is None and s.escapes > 0 and abs(p.cx - (s.x + TILE / 2)) < 2.6 * TILE and abs(p.cy - s.y) < 3 * TILE:
            d = 1 if p.cx < s.x + TILE / 2 else -1
            c, r, k = int(s.x) // TILE, s.y // TILE, 0
            while k < 4:
                nc = c + d * (k + 1)
                if nc < 0 or nc >= w.w or w.solid[r][nc] or r + 1 >= w.h or not w.solid[r + 1][nc]:
                    break
                k += 1
            if k > 0:
                s.target, s.escapes = (c + d * k) * TILE, s.escapes - 1
                w.say("The door ran away!")
        if s.target is not None:
            dx = s.target - s.x
            if abs(dx) <= 18:
                s.x, s.target = float(s.target), None
            else:
                s.x += 18 if dx > 0 else -18

    def draw(s, surf, ox, oy):
        surf.blit(DOOR_IMG, (int(s.x) - ox, s.y + TILE - DOOR_H - oy))


# ----------------------------------------------------------------------------
# WORLD  (one per player, so each racer gets their own private copy of the traps)
# ----------------------------------------------------------------------------
class World:
    def __init__(self, rows):
        self.rows = rows
        self.h, self.w = len(rows), len(rows[0])
        self.pw, self.ph = self.w * TILE, self.h * TILE
        self.solid = [[ch == '#' for ch in row] for row in rows]
        self.total_tiles = sum(sum(1 for v in row if v) for row in self.solid)
        self.spawn = (1, self.h - 3)
        self.door_cell = None
        for r, row in enumerate(rows):
            for c, ch in enumerate(row):
                if ch == 'P':
                    self.spawn = (c, r)
                elif ch in 'DR':
                    self.door_cell = (c, r)
        self.reset()

    def reset(self):
        self.t = 0.0
        self.grav_t = 0
        self.flip_t = 0
        self.msg, self.msg_t = "", 0
        self.particles = []
        self.objs, self.dyn = [], []
        vi = 0
        for r, row in enumerate(self.rows):
            for c, ch in enumerate(row):
                x, y = c * TILE, r * TILE
                o = None
                if ch == 'F': o = FallingFloor(x, y)
                elif ch == 'S': o = HiddenSpike(x, y)
                elif ch == 'X':
                    rr = r + 1
                    while rr < self.h and not self.solid[rr][c]:
                        rr += 1
                    o = Crusher(x, y, (rr - 1) * TILE)
                elif ch == 'M': o = Mover(x, y)
                elif ch == 'W':
                    o = Vanish(x, y, vi)
                    vi += 1
                elif ch == 'I': o = Invisible(x, y)
                elif ch == 'C': o = FakeCheck(x, y)
                elif ch in 'GV': o = Zone(x, y, ch)
                elif ch == 'D': o = Door(x, y, False)
                elif ch == 'R': o = Door(x, y, True)
                if o is not None:
                    self.objs.append(o)
                    if hasattr(o, "solid_rect"):
                        self.dyn.append(o)
                    if isinstance(o, (Door,)):
                        self.door = o
        if not any(isinstance(o, Door) for o in self.objs):
            self.door = Door((self.w - 3) * TILE, (self.h - 3) * TILE, False)
            self.objs.append(self.door)

    def say(self, text):
        self.msg, self.msg_t = text, 150

    def boom(self, x, y, color):
        for _ in range(30):
            a, sp = random.uniform(0, 6.283), random.uniform(1.5, 7)
            self.particles.append([x, y, math.cos(a) * sp, math.sin(a) * sp - 2, random.randint(25, 50), color])

    def update(self, p):
        self.t += 1 / 60.0
        if self.msg_t > 0: self.msg_t -= 1
        if self.flip_t > 0: self.flip_t -= 1
        if self.grav_t > 0:
            self.grav_t -= 1
            if self.grav_t == 0:
                p.set_gravity(1)
        for o in self.objs:
            o.update(p, self)
        for q in self.particles:
            q[0] += q[2]; q[1] += q[3]; q[3] += 0.3; q[4] -= 1
        self.particles = [q for q in self.particles if q[4] > 0]

    def solids_near(self, rect):
        res = []
        c0, c1 = max(0, rect.left // TILE), min(self.w - 1, (rect.right - 1) // TILE)
        r0, r1 = max(0, rect.top // TILE), min(self.h - 1, (rect.bottom - 1) // TILE)
        for r in range(r0, r1 + 1):
            for c in range(c0, c1 + 1):
                if self.solid[r][c]:
                    res.append((pygame.Rect(c * TILE, r * TILE, TILE, TILE), None))
        for o in self.dyn:
            sr = o.solid_rect()
            if sr is not None and sr.colliderect(rect):
                res.append((sr, o))
        return res

    def hazards(self):
        out = []
        for o in self.objs:
            if hasattr(o, "hazard"):
                h = o.hazard()
                if h is not None:
                    out.append(h)
        return out


# ----------------------------------------------------------------------------
# PLAYER
# ----------------------------------------------------------------------------
class Player:
    def __init__(self, color, kl, kr, kj, world):
        self.color, self.kl, self.kr, self.kj, self.world = color, kl, kr, kj, world
        self.deaths = 0
        self.respawn()

    def respawn(self):
        c, r = self.world.spawn
        self.x, self.y = float(c * TILE + (TILE - PW) // 2), float((r + 1) * TILE - PH)
        self.vx = self.vy = 0.0
        self.on_ground, self.coyote, self.jump_buf, self.jump_prev = False, 0, 0, False
        self.facing, self.anim_t, self.gdir = 1, 0.0, 1
        self.moving, self.stepping, self.step_t = False, False, 0
        self.ride, self.dead, self.dead_t, self.finished = None, False, 0, False

    @property
    def rect(self):
        return pygame.Rect(int(self.x), int(self.y), PW, PH)

    @property
    def cx(self):
        return self.x + PW / 2

    @property
    def cy(self):
        return self.y + PH / 2

    def set_gravity(self, d):
        self.gdir, self.on_ground, self.ride, self.vy, self.coyote = d, False, None, 0.0, 0

    def die(self):
        if self.dead:
            return
        self.dead, self.dead_t = True, 50
        self.deaths += 1
        play(SND_BOOM)
        self.world.boom(self.cx, self.cy, (70, 140, 255) if self.color == "blue" else (255, 80, 80))

    def update(self, keys):
        w = self.world
        if self.finished:
            return
        if self.dead:
            self.dead_t -= 1
            if self.dead_t <= 0:
                w.reset()
                self.respawn()
            return
        L = any(keys[k] for k in self.kl)
        R = any(keys[k] for k in self.kr)
        J = any(keys[k] for k in self.kj)
        move = int(R) - int(L)
        self.moving = move != 0

        # --- horizontal velocity: accelerate with input, friction without
        if move:
            self.vx = max(-RUN_SPEED, min(RUN_SPEED, self.vx + move * (ACC_GROUND if self.on_ground else ACC_AIR)))
            self.facing = move
        else:
            fr = FRIC_GROUND if self.on_ground else FRIC_AIR
            self.vx = 0.0 if abs(self.vx) <= fr else self.vx - fr * (1 if self.vx > 0 else -1)

        # --- ride moving platforms
        if self.on_ground and self.ride is not None:
            self.x += getattr(self.ride, "dx", 0.0)
        old_x = self.x

        # --- jump: buffer + coyote time
        edge = J and not self.jump_prev
        self.jump_prev = J
        if edge:
            self.jump_buf = JUMP_BUF
        elif self.jump_buf > 0:
            self.jump_buf -= 1
        if self.on_ground:
            self.coyote = COYOTE
        elif self.coyote > 0:
            self.coyote -= 1
        if self.jump_buf > 0 and self.coyote > 0:
            self.vy, self.on_ground, self.coyote, self.jump_buf, self.ride = -JUMP_V * self.gdir, False, 0, 0, None
            play(SND_JUMP)

        # --- gravity ONLY when airborne; vy is pinned to 0 while grounded (anti-shake rule)
        if self.on_ground:
            self.vy = 0.0
        else:
            g = GRAVITY * self.gdir
            if self.vy * self.gdir < 0 and not J:
                g *= LOW_JUMP                    # released jump early -> shorter hop (variable height)
            self.vy = max(-MAX_FALL, min(MAX_FALL, self.vy + g))

        # --- move X, then resolve
        self.x = max(0.0, min(float(w.pw - PW), self.x + self.vx))
        for s, o in w.solids_near(self.rect):
            r = self.rect
            if r.colliderect(s):
                if self.vx > 0 or (self.vx == 0 and r.centerx < s.centerx):
                    self.x = float(s.left - PW)
                else:
                    self.x = float(s.right)
                self.vx = 0.0

        # --- move Y (airborne) or probe the floor (grounded)
        if not self.on_ground:
            self.y += self.vy
            for s, o in w.solids_near(self.rect):
                r = self.rect
                if r.colliderect(s):
                    if self.vy > 0:
                        self.y = float(s.top - PH)
                        if self.gdir == 1:
                            self.on_ground, self.ride = True, o
                    elif self.vy < 0:
                        self.y = float(s.bottom)
                        if self.gdir == -1:
                            self.on_ground, self.ride = True, o
                    self.vy = 0.0
        else:
            probe = self.rect.move(0, self.gdir)       # look 1 px "down" (or up when gravity is reversed)
            hits = w.solids_near(probe)
            if not any(probe.colliderect(s) for s, o in hits):
                self.on_ground, self.ride = False, None  # walked off a ledge
            else:
                self.ride = next((o for s, o in hits if o is not None and probe.colliderect(s)), None)

        # --- animation bookkeeping
        self.stepping = abs(self.x - old_x) > 0.3
        if self.on_ground and self.moving and self.stepping:
            self.anim_t += 0.22
            self.step_t -= 1
            if self.step_t <= 0:
                play(SND_STEP)
                self.step_t = 16
        else:
            self.anim_t, self.step_t = 0.0, 0

        # --- deadly things
        body = self.rect.inflate(-6, -6)
        for hz in w.hazards():
            if body.colliderect(hz):
                self.die()
                return
        if self.y > w.ph + 120 or self.y < -160:
            self.die()
            return
        if w.door.rect().colliderect(self.rect):
            self.finished = True

    def image(self):
        a = ANIMS[self.color]
        if not self.on_ground:                      # JUMP frames: pick by vertical speed
            v = -self.vy * self.gdir                # >0 while rising
            idx = 0 if v > 6 else 1 if v > 2 else 2 if v > -2 else 3 if v > -6 else 4
            img = a["jump"][min(idx, len(a["jump"]) - 1)]
        elif self.moving and self.stepping:         # RUN frames only while really moving
            img = a["run"][int(self.anim_t) % len(a["run"])]
        else:                                       # idle always wins -> STANDING frame
            img = a["stand"]
        return oriented(img, self.facing < 0, self.gdir < 0)


# ----------------------------------------------------------------------------
# CAMERA  (built by hand - no pygame camera helpers)
#
#  world -> screen:   screen = (world - cam_topleft) * zoom,   cam_topleft = center - view/2
#  view size (world units) = viewport size / zoom        (zoom 2 => we see half as much world)
#  This is the window-to-viewport transform: the "window" is a rectangle of the world,
#  the "viewport" is the rectangle of the screen it is mapped to.
#  Because we draw tiles at (tile_pos - cam_pos) the camera "moves" by scrolling the
#  tiles in the opposite direction.
#
#  FOLLOW + DEAD-ZONE: with d = target - cam_center, if |d| <= dead_half nothing moves.
#      otherwise the wanted center is  target - dead_half*sign(d)   (target rests on the zone edge).
#  SMOOTHING: cam += (wanted - cam) * k  (exponential easing, k = 0.12 per frame).
#  CLAMP: if level is wider than the view the center is limited to [view/2, level - view/2],
#      otherwise the level is centered. Applied to the wanted value AND the result.
#  SNAP: when |wanted - cam| < 0.35 px we jump to wanted, so the easing never oscillates.
# ----------------------------------------------------------------------------
class Camera:
    def __init__(self, vw, vh):
        self.vw, self.vh = vw, vh
        self.cx = self.cy = 0.0
        self.zoom = self.tzoom = 1.0       # default zoom 1.0 -> pixel perfect, no scaling
        self.dz_w, self.dz_h, self.k = 70.0, 45.0, 0.12

    def view_size(self):
        return self.vw / self.zoom, self.vh / self.zoom

    @staticmethod
    def clamp_center(c, view, level):
        if level <= view:
            return level / 2.0
        return max(view / 2.0, min(level - view / 2.0, c))

    @staticmethod
    def dead(c, t, half):
        d = t - c
        if d > half: return t - half
        if d < -half: return t + half
        return c

    def smooth(self, cur, want):
        d = want - cur
        return want if abs(d) < SNAP else cur + d * self.k

    def snap(self, tx, ty, lw, lh):
        self.zoom = self.tzoom
        vw, vh = self.view_size()
        self.cx, self.cy = self.clamp_center(tx, vw, lw), self.clamp_center(ty, vh, lh)

    def follow(self, tx, ty, lw, lh):
        dz = self.tzoom - self.zoom
        self.zoom = self.tzoom if abs(dz) < 0.004 else self.zoom + dz * 0.15
        vw, vh = self.view_size()
        wx = self.clamp_center(self.dead(self.cx, tx, self.dz_w), vw, lw)
        wy = self.clamp_center(self.dead(self.cy, ty, self.dz_h), vh, lh)
        self.cx = self.clamp_center(self.smooth(self.cx, wx), vw, lw)
        self.cy = self.clamp_center(self.smooth(self.cy, wy), vh, lh)


_surf_cache = {}


def get_surface(w, h):
    if (w, h) not in _surf_cache:
        if len(_surf_cache) > 10:
            _surf_cache.clear()
        _surf_cache[(w, h)] = pygame.Surface((w, h)).convert()
    return _surf_cache[(w, h)]


def draw_view(dest, vp, world, cam, player):
    """Render one viewport. CULLING: only tiles whose indices fall inside the camera rectangle are
    visited/blitted. Returns (tiles_drawn, tiles_total, objs_drawn, objs_total)."""
    sw, sh = int(math.ceil(vp.w / cam.zoom)), int(math.ceil(vp.h / cam.zoom))
    surf = get_surface(sw, sh)
    camx, camy = int(round(cam.cx - sw / 2.0)), int(round(cam.cy - sh / 2.0))
    view = pygame.Rect(camx, camy, sw, sh)
    draw_parallax(surf, camx, camy, world.ph)

    c0, c1 = max(0, camx // TILE), min(world.w - 1, (camx + sw) // TILE)
    r0, r1 = max(0, camy // TILE), min(world.h - 1, (camy + sh) // TILE)
    drawn = 0
    for r in range(r0, r1 + 1):
        row = world.solid[r]
        for c in range(c0, c1 + 1):
            if row[c]:
                img = BLK_TOP if (r == 0 or not world.solid[r - 1][c]) else BLK_FILL
                surf.blit(img, (c * TILE - camx, r * TILE - camy))
                drawn += 1

    od = 0
    for o in world.objs:
        if o.bounds().colliderect(view):
            o.draw(surf, camx, camy)
            od += 1

    if not player.dead:
        img = player.image()
        px, py = int(player.x + PW / 2) - camx, int(player.y) - camy
        r = img.get_rect(midbottom=(px, py + PH + 2)) if player.gdir == 1 else img.get_rect(midtop=(px, py - 2))
        surf.blit(img, r)
    for q in world.particles:
        pygame.draw.rect(surf, q[5], (int(q[0]) - camx, int(q[1]) - camy, 5, 5))

    if world.flip_t > 0:                                   # TRAP: screen flip
        surf = pygame.transform.flip(surf, False, True)
    if (sw, sh) != (vp.w, vp.h):                           # zoom != 1 -> window to viewport scaling
        surf = pygame.transform.smoothscale(surf, (vp.w, vp.h))
    dest.blit(surf, vp.topleft)
    return drawn, world.total_tiles, od, len(world.objs)


# ----------------------------------------------------------------------------
# MINIMAP (third viewport) - the WHOLE level scaled down, built once and cached
# ----------------------------------------------------------------------------
_mini_cache = {}


def minimap_base(rows, size):
    key = (hash(tuple(rows)), size)
    if key not in _mini_cache:
        if len(_mini_cache) > 6:
            _mini_cache.clear()
        s = pygame.Surface(size)
        s.fill((18, 22, 34))
        sc = min(size[0] / (len(rows[0]) * TILE), size[1] / (len(rows) * TILE))
        t = max(1, int(math.ceil(TILE * sc)))
        ox, oy = (size[0] - len(rows[0]) * TILE * sc) / 2, (size[1] - len(rows) * TILE * sc) / 2
        for r, row in enumerate(rows):
            for c, ch in enumerate(row):
                col = (120, 140, 170) if ch == '#' else (255, 215, 60) if ch in 'DR' else None
                if col:
                    pygame.draw.rect(s, col, (ox + c * TILE * sc, oy + r * TILE * sc, t, t))
        _mini_cache[key] = (s, sc, ox, oy)
    return _mini_cache[key]


def draw_minimap(dest, rect, match):
    panel(dest, rect, 200, (10, 12, 20))
    draw_text(dest, "MINIMAP", FONT_S, (230, 230, 240), (rect.centerx, rect.y + 11), center=True)
    inner = pygame.Rect(rect.x + 6, rect.y + 24, rect.w - 12, rect.h - 30)
    base, sc, ox, oy = minimap_base(match.players[0].world.rows, inner.size)
    dest.blit(base, inner.topleft)
    for p, cam in zip(match.players, match.cams):
        col = (80, 150, 255) if p.color == "blue" else (255, 90, 90)
        vw, vh = cam.view_size()
        vr = pygame.Rect(int(inner.x + ox + (cam.cx - vw / 2) * sc), int(inner.y + oy + (cam.cy - vh / 2) * sc), int(vw * sc), int(vh * sc))
        vr = vr.clip(inner)
        pygame.draw.rect(dest, col, vr, 1)                # shows each camera's window in the world
        pygame.draw.circle(dest, col, (int(inner.x + ox + p.cx * sc), int(inner.y + oy + p.cy * sc)), 4)
    pygame.draw.rect(dest, (230, 230, 240), rect, 2)


# ----------------------------------------------------------------------------
# LEADERBOARD (plain text:  name|seconds|deaths|mode)
# ----------------------------------------------------------------------------
def lb_load():
    out = []
    if os.path.exists(LB_FILE):
        try:
            for line in open(LB_FILE):
                n, t, d, m = line.strip().split("|")
                out.append((n, float(t), int(d), m))
        except Exception as e:
            print("leaderboard read error:", e)
    return out


def lb_add(name, secs, deaths, mode):
    try:
        with open(LB_FILE, "a") as f:
            f.write("%s|%.2f|%d|%s\n" % (name.replace("|", "/"), secs, deaths, mode))
    except Exception as e:
        print("leaderboard write error:", e)


def draw_leaderboard(highlight):
    screen.blit(h_bg, (0, 0))
    panel(screen, pygame.Rect(0, 0, width, height), 175)
    draw_text(screen, "LEADERBOARD", FONT_L, (255, 230, 120), (width // 2, 70), center=True)
    entries = lb_load()
    for mode, title, cx in (("player1", "SINGLE PLAYER", width * 0.28), ("player2", "TWO PLAYER (winner)", width * 0.72)):
        draw_text(screen, title, FONT_M, (180, 220, 255), (cx, 150), center=True)
        rows = sorted([e for e in entries if e[3] == mode], key=lambda e: e[1])[:8]
        if not rows:
            draw_text(screen, "no runs yet", FONT_S, (200, 200, 200), (cx, 200), center=True)
        for i, e in enumerate(rows):
            col = (255, 255, 120) if highlight and e[0] == highlight[0] and abs(e[1] - highlight[1]) < 0.01 else (255, 255, 255)
            draw_text(screen, "%d.  %-10s %s   deaths %d" % (i + 1, e[0][:10], fmt_time(e[1]), e[2]), FONT_M, col, (cx - 190, 195 + i * 40))
    draw_text(screen, "ESC / HOME to go back", FONT_S, (220, 220, 220), (width // 2, height - 30), center=True)


# ----------------------------------------------------------------------------
# MATCH  (single or two-player race through all levels)
# ----------------------------------------------------------------------------
class Match:
    GAP = 320

    def __init__(self, mode, level=0, test=False):
        self.mode, self.two, self.test = mode, mode == "player2", test
        self.level, self.state = level, "playing"
        self.level_time = self.total_time = 0.0
        self.scores, self.winner, self.clear_t, self.exit_request, self.name = [0, 0], None, 0, None, ""
        rows = LEVELS[level][1]
        if self.two:
            vw = (width - self.GAP) // 2
            self.vps = [pygame.Rect(0, 0, vw, height), pygame.Rect(width - vw, 0, vw, height)]
            self.mid = pygame.Rect(vw, 0, self.GAP, height)
            self.mini_rect = pygame.Rect(self.mid.x + 10, height - 220, self.GAP - 20, 210)
            self.players = [Player("blue", [pygame.K_a], [pygame.K_d], [pygame.K_w], World(rows)),
                            Player("red", [pygame.K_LEFT], [pygame.K_RIGHT], [pygame.K_UP], World(rows))]
        else:
            self.vps = [pygame.Rect(0, 0, width, height)]
            self.players = [Player("blue", [pygame.K_a, pygame.K_LEFT], [pygame.K_d, pygame.K_RIGHT],
                                   [pygame.K_w, pygame.K_UP, pygame.K_SPACE], World(rows))]
        self.cams = [Camera(vp.w, vp.h) for vp in self.vps]
        self.stats = [(0, 0, 0, 0)] * len(self.players)
        for p, c in zip(self.players, self.cams):
            c.snap(p.cx, p.cy, p.world.pw, p.world.ph)

    def load_level(self, i):
        self.level, self.winner, self.level_time, self.state = i, None, 0.0, "playing"
        rows = LEVELS[i][1]
        for p, c in zip(self.players, self.cams):
            p.world = World(rows)
            p.respawn()
            c.snap(p.cx, p.cy, p.world.pw, p.world.ph)

    def zoom_by(self, dy):
        for c in self.cams:
            c.tzoom = max(0.6, min(1.6, c.tzoom * (1.1 ** dy)))

    def zoom_reset(self):
        for c in self.cams:
            c.tzoom = 1.0

    def update(self, keys):
        if self.state == "playing":
            self.level_time += 1 / 60.0
            self.total_time += 1 / 60.0
            for p in self.players:
                p.world.update(p)
                p.update(keys)
            for i, p in enumerate(self.players):
                if p.finished and self.winner is None:
                    self.winner = i
                    self.scores[i] += 1
                    play(SND_DOOR)
                    self.state, self.clear_t = "clear", 130
        elif self.state == "clear":
            self.clear_t -= 1
            if self.clear_t <= 0:
                if self.test:
                    self.exit_request = "leave"
                elif self.level + 1 >= len(LEVELS):
                    self.state = "name_entry"
                else:
                    self.load_level(self.level + 1)
        for p, c in zip(self.players, self.cams):
            c.follow(p.cx, p.cy, p.world.pw, p.world.ph)

    def final_winner(self):
        if not self.two:
            return 0
        a, b = self.scores
        if a != b:
            return 0 if a > b else 1
        return 0 if self.players[0].deaths <= self.players[1].deaths else 1

    def key_name(self, event):
        if event.key == pygame.K_RETURN:
            w = self.final_winner()
            name = self.name.strip() or self.players[w].color.upper()
            lb_add(name, self.total_time, self.players[w].deaths, self.mode)
            return ("saved", (name, self.total_time))
        if event.key == pygame.K_BACKSPACE:
            self.name = self.name[:-1]
        elif event.unicode and event.unicode.isprintable() and len(self.name) < 10:
            self.name += event.unicode
        return None

    def draw(self, surf):
        surf.fill((10, 12, 20))
        for i, p in enumerate(self.players):
            self.stats[i] = draw_view(surf, self.vps[i], p.world, self.cams[i], p)
            self.draw_hud(surf, i)
        if self.two:
            self.draw_middle(surf)
            draw_minimap(surf, self.mini_rect, self)
            pygame.draw.line(surf, (255, 255, 255), (self.mid.x, 0), (self.mid.x, height), 3)
            pygame.draw.line(surf, (255, 255, 255), (self.mid.right, 0), (self.mid.right, height), 3)
        else:
            draw_text(surf, "A/D or arrows move   W/Up/Space jump   wheel or +/- zoom   ESC menu", FONT_S, (255, 255, 255), (width // 2, height - 16), center=True)
        if self.state == "clear":
            self.draw_overlay(surf, "LEVEL CLEAR!" if not self.two else "%s WINS THE LEVEL!" % self.players[self.winner].color.upper(),
                              "Time %s" % fmt_time(self.level_time) if not self.test else "Back to the editor...")
        elif self.state == "name_entry":
            w = self.final_winner()
            lines = ["Total time %s   Deaths %d" % (fmt_time(self.total_time), self.players[w].deaths)]
            if self.two:
                lines.insert(0, "%s wins the race  %d - %d" % (self.players[w].color.upper(), self.scores[0], self.scores[1]))
            self.draw_overlay(surf, "ALL %d LEVELS CLEARED!" % len(LEVELS), lines[0], lines[1:] + ["Enter name: %s_" % self.name, "Press ENTER to save to the leaderboard"])

    def draw_overlay(self, surf, title, sub, extra=()):
        box = pygame.Rect(0, 0, 760, 260)
        box.center = (width // 2, height // 2)
        panel(surf, box, 215, (5, 5, 15))
        pygame.draw.rect(surf, (255, 255, 255), box, 3)
        draw_text(surf, title, FONT_L, (255, 230, 90), (box.centerx, box.y + 60), center=True)
        draw_text(surf, sub, FONT_M, (255, 255, 255), (box.centerx, box.y + 120), center=True)
        for i, l in enumerate(extra if not isinstance(extra, str) else [extra]):
            draw_text(surf, l, FONT_M, (200, 230, 255), (box.centerx, box.y + 165 + i * 34), center=True)

    def draw_hud(self, surf, i):
        vp, p, (dr, tot, od, ot) = self.vps[i], self.players[i], self.stats[i]
        lines = ["%s   Deaths: %d" % (p.color.upper(), p.deaths)]
        if not self.two:
            lines.insert(0, "Level %d/%d: %s" % (self.level + 1, len(LEVELS), LEVELS[self.level][0]))
            lines.append("Level %s   Total %s" % (fmt_time(self.level_time), fmt_time(self.total_time)))
        box = pygame.Rect(vp.x + 8, vp.y + 8, 330 if not self.two else 250, 12 + 24 * len(lines))
        panel(surf, box, 130)
        for k, l in enumerate(lines):
            draw_text(surf, l, FONT_S, (255, 255, 255), (box.x + 8, box.y + 8 + 24 * k), shadow=False)
        cull = "Tiles drawn %d / %d (culled %d)   Objects %d / %d" % (dr, tot, tot - dr, od, ot)
        r = pygame.Rect(vp.x + 8, vp.bottom - 56, FONT_S.size(cull)[0] + 16, 24)
        panel(surf, r, 130)
        draw_text(surf, cull, FONT_S, (180, 255, 180), (r.x + 8, r.y + 4), shadow=False)
        w = p.world
        if w.msg_t > 0:
            draw_text(surf, w.msg, FONT_M, (255, 255, 120), (vp.centerx, vp.y + 110), center=True)
        if w.flip_t > 0:
            draw_text(surf, "SCREEN FLIP %.1fs" % (w.flip_t / 60.0), FONT_S, (120, 200, 255), (vp.centerx, vp.y + 140), center=True)
        if w.grav_t > 0:
            draw_text(surf, "REVERSE GRAVITY %.1fs" % (w.grav_t / 60.0), FONT_S, (230, 150, 255), (vp.centerx, vp.y + 160), center=True)

    def draw_middle(self, surf):
        pygame.draw.rect(surf, (16, 18, 28), self.mid)
        cx = self.mid.centerx
        draw_text(surf, "LEVEL %d / %d" % (self.level + 1, len(LEVELS)), FONT_M, (255, 230, 120), (cx, 70), center=True)
        draw_text(surf, LEVELS[self.level][0], FONT_S, (255, 255, 255), (cx, 100), center=True)
        draw_text(surf, "Time  " + fmt_time(self.level_time), FONT_M, (255, 255, 255), (cx, 140), center=True)
        draw_text(surf, "Total " + fmt_time(self.total_time), FONT_S, (200, 200, 210), (cx, 170), center=True)
        draw_text(surf, "BLUE %d  -  %d RED" % (self.scores[0], self.scores[1]), FONT_M, (255, 255, 255), (cx, 215), center=True)
        draw_text(surf, "deaths  %d  |  %d" % (self.players[0].deaths, self.players[1].deaths), FONT_S, (255, 255, 255), (cx, 245), center=True)
        draw_text(surf, "BLUE: A D move, W jump", FONT_S, (130, 180, 255), (cx, 300), center=True)
        draw_text(surf, "RED: arrows move, Up jump", FONT_S, (255, 130, 130), (cx, 325), center=True)
        draw_text(surf, "wheel / +/- zoom, ESC menu", FONT_S, (200, 200, 200), (cx, 350), center=True)
        draw_text(surf, "First to the door wins the level!", FONT_S, (255, 255, 120), (cx, 390), center=True)


# ----------------------------------------------------------------------------
# LEVEL EDITOR (tiles + traps, saves/loads the same plain text format)
# ----------------------------------------------------------------------------
PALETTE = [('#', "Block"), ('.', "Erase"), ('P', "Start"), ('D', "Door"), ('R', "RunDoor"), ('F', "FallFloor"),
           ('S', "Spike"), ('G', "RevGrav"), ('C', "FakeChk"), ('X', "Crusher"), ('V', "Flip"), ('I', "Invis"),
           ('M', "Mover"), ('W', "Vanish")]
TRAP_COL = {'F': (210, 100, 60), 'S': (230, 60, 60), 'G': (180, 90, 230), 'C': (80, 210, 100), 'X': (150, 150, 160),
            'V': (70, 170, 240), 'I': (240, 240, 120), 'M': (240, 170, 60), 'W': (90, 230, 210), 'R': (255, 160, 60)}


def draw_editor_tile(surf, ch, x, y, size=TILE):
    if ch == '.':
        return
    if ch == '#':
        surf.blit(BLK_FILL, (x, y))
        return
    if ch in 'DR':
        surf.blit(DOOR_IMG, (x, y + TILE - DOOR_H))
    elif ch == 'P':
        img = ANIMS["blue"]["stand"]
        surf.blit(img, img.get_rect(midbottom=(x + TILE // 2, y + TILE)))
    elif ch == 'S':
        surf.blit(SPIKE_IMG, (x, y))
    elif ch == 'F':
        surf.blit(BLK_TOP, (x, y))
    if ch in TRAP_COL:
        col = TRAP_COL[ch]
        ov = pygame.Surface((TILE, TILE), pygame.SRCALPHA)
        ov.fill((col[0], col[1], col[2], 70))
        surf.blit(ov, (x, y))
        pygame.draw.rect(surf, col, (x, y, TILE, TILE), 2)
        draw_text(surf, ch, FONT_S, (255, 255, 255), (x + 4, y + 3))


class Editor:
    PAL_H = 90

    def __init__(self):
        self.idx, self.sel = 0, '#'
        self.cx = self.cy = 0
        self.msg, self.msg_t = "", 0
        self.load_idx(0)
        self.view = pygame.Rect(0, 0, width, height - self.PAL_H)
        self.pal_rects = [pygame.Rect(10 + i * 100, height - self.PAL_H + 10, 94, 70) for i in range(len(PALETTE))]

    def load_idx(self, i):
        self.name, rows = LEVELS[i]
        self.grid = [list(r) for r in rows]

    def commit(self):
        LEVELS[self.idx] = (self.name, ["".join(r) for r in self.grid])

    def say(self, t):
        self.msg, self.msg_t = t, 150

    def switch(self, d):
        self.commit()
        self.idx = (self.idx + d) % len(LEVELS)
        self.load_idx(self.idx)
        self.cx = self.cy = 0

    def set_tile(self, c, r, ch):
        if ch in 'P':
            for row in self.grid:
                for k in range(len(row)):
                    if row[k] == 'P': row[k] = '.'
        if ch in 'DR':
            for row in self.grid:
                for k in range(len(row)):
                    if row[k] in 'DR': row[k] = '.'
        self.grid[r][c] = ch

    def click(self, pos):
        for rect, (ch, _) in zip(self.pal_rects, PALETTE):
            if rect.collidepoint(pos):
                self.sel = ch

    def key(self, k):
        if k == pygame.K_ESCAPE:
            return "home"
        if k == pygame.K_s:
            self.commit()
            try:
                save_levels_file()
                self.say("Saved all levels to %s" % LEVELS_FILE)
            except Exception as e:
                self.say("Save failed: %s" % e)
        elif k == pygame.K_l:
            self.commit()
            if load_levels_file():
                self.idx = min(self.idx, len(LEVELS) - 1)
                self.load_idx(self.idx)
                self.say("Loaded %s" % LEVELS_FILE)
            else:
                self.say("No %s to load" % LEVELS_FILE)
        elif k == pygame.K_t:
            return "test"
        elif k == pygame.K_COMMA:
            self.switch(-1)
        elif k == pygame.K_PERIOD:
            self.switch(1)
        elif k == pygame.K_RIGHTBRACKET:
            for r in self.grid: r.append('#' if r is self.grid[0] or r is self.grid[-1] else '.')
        elif k == pygame.K_LEFTBRACKET and len(self.grid[0]) > 20:
            for r in self.grid: r.pop()
        elif k == pygame.K_EQUALS:
            self.grid.append(['.'] * len(self.grid[0]))
        elif k == pygame.K_MINUS and len(self.grid) > 8:
            self.grid.pop()
        return None

    def update(self, keys):
        if self.msg_t > 0: self.msg_t -= 1
        sp = 14
        if keys[pygame.K_LEFT]: self.cx -= sp
        if keys[pygame.K_RIGHT]: self.cx += sp
        if keys[pygame.K_UP]: self.cy -= sp
        if keys[pygame.K_DOWN]: self.cy += sp
        pw, ph = len(self.grid[0]) * TILE, len(self.grid) * TILE
        self.cx = max(0, min(max(0, pw - self.view.w), self.cx))
        self.cy = max(0, min(max(0, ph - self.view.h), self.cy))
        mx, my = pygame.mouse.get_pos()
        mb = pygame.mouse.get_pressed()
        if (mb[0] or mb[2]) and self.view.collidepoint((mx, my)) and not btn4_rect.collidepoint((mx, my)) and not btn5_rect.collidepoint((mx, my)):
            c, r = (mx + self.cx) // TILE, (my + self.cy) // TILE
            if 0 <= c < len(self.grid[0]) and 0 <= r < len(self.grid):
                self.set_tile(c, r, self.sel if mb[0] else '.')

    def draw(self, surf):
        surf.fill((30, 34, 48))
        c0, c1 = self.cx // TILE, min(len(self.grid[0]) - 1, (self.cx + self.view.w) // TILE)
        r0, r1 = self.cy // TILE, min(len(self.grid) - 1, (self.cy + self.view.h) // TILE)
        for r in range(r0, r1 + 1):                 # culled: only visible cells are drawn
            for c in range(c0, c1 + 1):
                x, y = c * TILE - self.cx, r * TILE - self.cy
                pygame.draw.rect(surf, (44, 50, 70), (x, y, TILE, TILE), 1)
                draw_editor_tile(surf, self.grid[r][c], x, y)
        mx, my = pygame.mouse.get_pos()
        if self.view.collidepoint((mx, my)):
            c, r = (mx + self.cx) // TILE, (my + self.cy) // TILE
            pygame.draw.rect(surf, (255, 255, 0), (c * TILE - self.cx, r * TILE - self.cy, TILE, TILE), 2)
        pygame.draw.rect(surf, (20, 22, 32), (0, height - self.PAL_H, width, self.PAL_H))
        for rect, (ch, label) in zip(self.pal_rects, PALETTE):
            pygame.draw.rect(surf, (70, 80, 110) if ch != self.sel else (120, 150, 230), rect, border_radius=6)
            draw_editor_tile(surf, ch if ch != '.' else '.', rect.x + 23, rect.y + 2)
            if ch == '.':
                draw_text(surf, "X", FONT_M, (255, 120, 120), (rect.x + 36, rect.y + 12))
            draw_text(surf, label, FONT_S, (255, 255, 255), (rect.centerx, rect.bottom - 11), center=True)
        panel(surf, pygame.Rect(0, 0, 1180, 58), 170)
        draw_text(surf, "EDITOR  Level %d/%d: %s   (%dx%d)" % (self.idx + 1, len(LEVELS), self.name, len(self.grid[0]), len(self.grid)), FONT_M, (255, 230, 120), (10, 6), shadow=False)
        draw_text(surf, "LMB paint  RMB erase  arrows pan  S save  L load  T test  , . level  [ ] columns  - = rows  ESC back", FONT_S, (255, 255, 255), (10, 36), shadow=False)
        if self.msg_t > 0:
            draw_text(surf, self.msg, FONT_M, (120, 255, 150), (width // 2, height - self.PAL_H - 30), center=True)


# ----------------------------------------------------------------------------
# STATE HELPERS + MAIN LOOP
# ----------------------------------------------------------------------------
game_state = "home_page"
match = None
editor = None
lb_highlight = None


def start_match(mode):
    global match, game_state, game_mode
    match, game_state, game_mode = Match(mode), "game_page", mode
    stop_music()


def open_editor():
    global editor, game_state
    editor, game_state = Editor(), "editor_page"


def open_leaderboard(highlight=None):
    global game_state, lb_highlight
    game_state, lb_highlight = "leaderboard_page", highlight


def go_back():
    """HOME button / ESC: game -> home (or back to editor when play-testing)."""
    global game_state, match, game_mode
    if game_state == "game_page":
        was_test = match is not None and match.test
        match = None
        if was_test:
            game_state = "editor_page"
            return
    elif game_state == "editor_page" and editor is not None:
        editor.commit()
    game_state, game_mode = "home_page", "none"
    start_home_music()


start_home_music()
running = True

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        # pygame.MOUSEBUTTONDOWN (click without release) and event.button == 1 (left click)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if game_state == "home_page":
                if any(r.collidepoint(event.pos) for r in (btn1_rect, btn2_rect, btn3_rect, btn4_rect, editor_btn_rect, lb_btn_rect)):
                    home_btn_click = True
            else:
                if btn4_rect.collidepoint(event.pos) or btn5_rect.collidepoint(event.pos):
                    game_btn_click = True
                elif game_state == "editor_page":
                    editor.click(event.pos)

        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if game_state == "home_page" and home_btn_click:
                home_btn_click = False
                if btn1_rect.collidepoint(event.pos):
                    start_match("player1")
                elif btn2_rect.collidepoint(event.pos):
                    start_match("player2")
                elif btn3_rect.collidepoint(event.pos) or btn4_rect.collidepoint(event.pos):
                    running = False
                elif editor_btn_rect.collidepoint(event.pos):
                    open_editor()
                elif lb_btn_rect.collidepoint(event.pos):
                    open_leaderboard()
            elif game_state != "home_page" and game_btn_click:
                game_btn_click = False
                if btn4_rect.collidepoint(event.pos):
                    running = False
                elif btn5_rect.collidepoint(event.pos):
                    go_back()
            else:
                home_btn_click = game_btn_click = False

        elif event.type == pygame.MOUSEWHEEL:
            if game_state == "game_page" and match:
                match.zoom_by(event.y)

        elif event.type == pygame.KEYDOWN:
            if game_state == "home_page":
                if event.key == pygame.K_e:
                    open_editor()
                elif event.key == pygame.K_l:
                    open_leaderboard()
            elif game_state == "game_page" and match:
                if match.state == "name_entry":
                    res = match.key_name(event)
                    if res:
                        match = None
                        open_leaderboard(res[1])
                        lb_highlight = res[1]
                        start_home_music()
                elif event.key == pygame.K_ESCAPE:
                    go_back()
                elif event.key in (pygame.K_EQUALS, pygame.K_PLUS, pygame.K_KP_PLUS):
                    match.zoom_by(1)
                elif event.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                    match.zoom_by(-1)
                elif event.key == pygame.K_0:
                    match.zoom_reset()
            elif game_state == "editor_page":
                act = editor.key(event.key)
                if act == "home":
                    go_back()
                elif act == "test":
                    editor.commit()
                    match, game_state = Match("player1", editor.idx, test=True), "game_page"
                    stop_music()
            elif game_state == "leaderboard_page" and event.key == pygame.K_ESCAPE:
                go_back()

    keys = pygame.key.get_pressed()

    if game_state == "home_page":
        screen.blit(h_bg, (0, 0))
        screen.blit(btn1, btn1_rect)
        screen.blit(btn2, btn2_rect)
        screen.blit(btn3, btn3_rect)
        screen.blit(btn4, btn4_rect)
        draw_button(editor_btn_rect, "LEVEL EDITOR (E)")
        draw_button(lb_btn_rect, "LEADERBOARD (L)")

    elif game_state == "game_page" and match:
        match.update(keys)
        if match.exit_request == "leave":
            go_back()
        else:
            match.draw(screen)
            screen.blit(btn4, btn4_rect)
            screen.blit(btn5, btn5_rect)

    elif game_state == "editor_page":
        editor.update(keys)
        editor.draw(screen)
        screen.blit(btn4, btn4_rect)
        screen.blit(btn5, btn5_rect)

    elif game_state == "leaderboard_page":
        draw_leaderboard(lb_highlight)
        screen.blit(btn4, btn4_rect)
        screen.blit(btn5, btn5_rect)

    pygame.display.flip()
    clock.tick(60)

pygame.quit()
