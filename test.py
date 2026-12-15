"""
CAMERA CONCEPTS DEMO  -  press 1..9 to pick a concept, ESC to quit.

Put this file in the SAME folder as your game (next to home_bg.jpeg, door.png, spike.png and
the sprites/ folder) and run it:   python camera_concepts_demo.py
Missing images never crash it - a coloured placeholder is used instead.

  1  World vs Screen coordinates      6  Multiple viewports (+ minimap)
  2  Camera follow + dead-zone        7  Culling (with an "x-ray" view)
  3  Smoothing (easing)               8  Clipping
  4  Zoom                             9  Parallax
  5  Window -> Viewport mapping

To keep every demo about the CAMERA, the player simply flies (no gravity, no collisions).
"""
import math
import os
import random
import time

import pygame

os.chdir(os.path.dirname(os.path.abspath(__file__)))
pygame.init()
W, H = 1280, 720
screen = pygame.display.set_mode((W, H))
pygame.display.set_caption("Camera concepts demo  (keys 1-9)")
clock = pygame.time.Clock()
SCREEN_RECT = pygame.Rect(0, 0, W, H)

FONT_S = pygame.font.SysFont(None, 22)
FONT_M = pygame.font.SysFont(None, 30)

TILE = 48
PW, PH = 30, 44          # player hit-box
SPR_H = 48               # drawn sprite height
SPEED = 8                # fly speed (px per frame)
SNAP = 0.35              # camera snap threshold (px)
SKY, VOID = (110, 170, 235), (14, 16, 26)


# ----------------------------------------------------------------------------
# IMAGES (your files; placeholders if a file is missing)
# ----------------------------------------------------------------------------
def load_img(path, size=None, fallback=(200, 60, 200), fb_size=None, alpha=True):
    try:
        img = pygame.image.load(path)
        img = img.convert_alpha() if alpha else img.convert()
    except Exception as e:
        print("missing image %s -> placeholder (%s)" % (path, e))
        img = pygame.Surface(size or fb_size or (TILE, TILE), pygame.SRCALPHA)
        img.fill(fallback)
        pygame.draw.rect(img, (0, 0, 0), img.get_rect(), 2)
        return img
    if size and img.get_size() != tuple(size):
        img = pygame.transform.smoothscale(img, size)
    return img


def scale_h(img, h):
    return pygame.transform.smoothscale(img, (max(1, int(img.get_width() * h / img.get_height())), h))


BLK_TOP = load_img("sprites/blocks/tile1.png", (TILE, TILE), fallback=(70, 170, 70))
BLK_FILL = load_img("sprites/blocks/tile2.png", (TILE, TILE), fallback=(120, 85, 55))
DOOR_H = int(TILE * 1.4)
DOOR_IMG = load_img("door.png", (TILE, DOOR_H), fallback=(150, 100, 40))
SPIKE_IMG = load_img("spike.png", (TILE, TILE), fallback=(215, 215, 225))


def make_anim(folder, fb):
    ld = lambda i: scale_h(load_img("sprites/%s-run/tile%d.png" % (folder, i), fallback=fb, fb_size=(30, 48)), SPR_H)
    return {"stand": ld(1), "run": [ld(i) for i in range(2, 8)]}


ANIMS = {"blue": make_anim("blue", (70, 130, 255)), "red": make_anim("red", (255, 90, 90))}

# sky gradient strip (used when home_bg.jpeg is missing, and as an alternative backdrop)
_strip = pygame.Surface((1, 256))
for _y in range(256):
    _t = _y / 255.0
    _strip.set_at((0, _y), (int(80 + 110 * _t), int(140 + 85 * _t), int(225 + 30 * _t)))
BG_SKY = pygame.transform.scale(_strip, (W + 120, H))
try:
    BG_IMG = pygame.transform.smoothscale(pygame.image.load("home_bg.jpeg").convert(), (W + 120, H))
    HAVE_BG = True
except Exception as _e:
    print("home_bg.jpeg missing -> using the generated sky", _e)
    BG_IMG, HAVE_BG = BG_SKY, False

_flip = {}


def flipped(img):
    if id(img) not in _flip:
        _flip[id(img)] = pygame.transform.flip(img, True, False)
    return _flip[id(img)]


# ----------------------------------------------------------------------------
# THE WORLD  (80 x 22 tiles = 3840 x 1056 world pixels, generated once)
# ----------------------------------------------------------------------------
COLS, ROWS = 80, 22
WORLD_W, WORLD_H = COLS * TILE, ROWS * TILE
SOLID = [[False] * COLS for _ in range(ROWS)]
OBJECTS = []             # (image, world rect): spikes + the door


def build_world():
    rnd = random.Random(7)
    for c in range(COLS):
        SOLID[0][c] = SOLID[ROWS - 1][c] = SOLID[ROWS - 2][c] = True
    for r in range(ROWS):
        SOLID[r][0] = SOLID[r][COLS - 1] = True
    for _ in range(34):                                   # floating platforms
        c, r, n = rnd.randint(4, COLS - 10), rnd.randint(4, ROWS - 7), rnd.randint(3, 6)
        for k in range(n):
            SOLID[r][c + k] = True
    c = 8
    while c < COLS - 6:                                   # pillars standing on the ground
        for k in range(rnd.randint(2, 5)):
            SOLID[ROWS - 3 - k][c] = True
        c += rnd.randint(5, 9)
    for c in range(10, COLS - 6):                         # spikes
        if rnd.random() < 0.12 and not SOLID[ROWS - 3][c]:
            OBJECTS.append((SPIKE_IMG, pygame.Rect(c * TILE, (ROWS - 3) * TILE, TILE, TILE)))
    SOLID[ROWS - 3][COLS - 3] = False
    OBJECTS.append((DOOR_IMG, pygame.Rect((COLS - 3) * TILE, (ROWS - 3) * TILE + TILE - DOOR_H, TILE, DOOR_H)))


build_world()
TOTAL_SOLID = sum(sum(1 for v in row if v) for row in SOLID)


# ----------------------------------------------------------------------------
# ACTOR (a flying player, just so there is something to follow)
# ----------------------------------------------------------------------------
class Actor:
    def __init__(s, color, x, y):
        s.color, s.x, s.y = color, float(x), float(y)
        s.facing, s.t, s.moving = 1, 0.0, False

    @property
    def cx(s):
        return s.x + PW / 2

    @property
    def cy(s):
        return s.y + PH / 2

    def update(s, keys, scheme):
        l, r, u, d = scheme
        dx = int(any(keys[k] for k in r)) - int(any(keys[k] for k in l))
        dy = int(any(keys[k] for k in d)) - int(any(keys[k] for k in u))
        s.moving = bool(dx or dy)
        if dx:
            s.facing = dx
        s.x = max(0, min(WORLD_W - PW, s.x + dx * SPEED))
        s.y = max(0, min(WORLD_H - PH, s.y + dy * SPEED))
        s.t = s.t + 0.22 if s.moving else 0.0


K = pygame
BOTH = ([K.K_a, K.K_LEFT], [K.K_d, K.K_RIGHT], [K.K_w, K.K_UP], [K.K_s, K.K_DOWN])
BLUE_KEYS = ([K.K_a], [K.K_d], [K.K_w], [K.K_s])
RED_KEYS = ([K.K_LEFT], [K.K_RIGHT], [K.K_UP], [K.K_DOWN])


def start_pos():
    return 3 * TILE, (ROWS - 3) * TILE - PH


def draw_actor(surf, a, camx, camy):
    an = ANIMS[a.color]
    img = an["run"][int(a.t) % len(an["run"])] if a.moving else an["stand"]
    if a.facing < 0:
        img = flipped(img)
    surf.blit(img, img.get_rect(midbottom=(int(a.x + PW / 2) - camx, int(a.y + PH) + 2 - camy)))


# ----------------------------------------------------------------------------
# THE CORE: draw the world as seen through a window.   screen = world - camera
# ----------------------------------------------------------------------------
def draw_world(surf, camx, camy, actors=(), cull=True, cull_rect=None, fill=True):
    """camx, camy = world position that appears at the top-left of `surf`.
    cull_rect = the world rect used for culling (defaults to what `surf` shows)."""
    sw, sh = surf.get_size()
    view = cull_rect if cull_rect is not None else pygame.Rect(camx, camy, sw, sh)
    if fill:
        surf.fill(VOID)
        pygame.draw.rect(surf, SKY, (-camx, -camy, WORLD_W, WORLD_H))
    if cull:   # convert the camera rectangle into a RANGE OF TILE INDICES
        c0, c1 = max(0, view.left // TILE), min(COLS - 1, (view.right - 1) // TILE)
        r0, r1 = max(0, view.top // TILE), min(ROWS - 1, (view.bottom - 1) // TILE)
    else:      # no culling: visit every single tile of the level
        c0, c1, r0, r1 = 0, COLS - 1, 0, ROWS - 1
    visited = max(0, c1 - c0 + 1) * max(0, r1 - r0 + 1)
    drawn = 0
    for r in range(r0, r1 + 1):
        row = SOLID[r]
        for c in range(c0, c1 + 1):
            if row[c]:
                img = BLK_TOP if (r == 0 or not SOLID[r - 1][c]) else BLK_FILL
                surf.blit(img, (c * TILE - camx, r * TILE - camy))     # <- world -> screen
                drawn += 1
    objs = 0
    for img, rect in OBJECTS:
        if not cull or rect.colliderect(view):
            surf.blit(img, (rect.x - camx, rect.y - camy))
            objs += 1
    for a in actors:
        draw_actor(surf, a, camx, camy)
    return {"visited": visited, "drawn": drawn, "objs": objs}


_surf_cache = {}


def get_surface(w, h):
    if (w, h) not in _surf_cache:
        if len(_surf_cache) > 10:
            _surf_cache.clear()
        _surf_cache[(w, h)] = pygame.Surface((w, h)).convert()
    return _surf_cache[(w, h)]


_full = None


def full_world():
    """The whole level drawn once on one big surface (used by the overview / minimap)."""
    global _full
    if _full is None:
        _full = pygame.Surface((WORLD_W, WORLD_H)).convert()
        draw_world(_full, 0, 0, (), cull=False)
    return _full


# ----------------------------------------------------------------------------
# CAMERA  (center based; window = rect in the world;  viewport = rect on the screen)
# ----------------------------------------------------------------------------
def clamp_center(c, view, level):
    if level <= view:
        return level / 2.0                       # level smaller than the view -> center it
    return max(view / 2.0, min(level - view / 2.0, c))


def dead(c, t, half):
    d = t - c
    if d > half:
        return t - half                          # target pushed past one edge: drag camera along
    if d < -half:
        return t + half
    return c                                     # inside the zone: camera stays still


def smooth(cur, want, k):
    d = want - cur
    return want if (k >= 1.0 or abs(d) < SNAP) else cur + d * k


class Camera:
    def __init__(s, vw, vh):
        s.vw, s.vh = vw, vh                      # viewport size in screen pixels
        s.cx = s.cy = 0.0
        s.zoom = s.tzoom = 1.0
        s.dz = None                              # (half_w, half_h) dead-zone or None
        s.k = 1.0                                # 1.0 = no smoothing
        s.want = (0.0, 0.0)

    def view_size(s):
        return s.vw / s.zoom, s.vh / s.zoom      # window size in WORLD pixels

    def window(s):
        sw, sh = int(math.ceil(s.vw / s.zoom)), int(math.ceil(s.vh / s.zoom))
        return pygame.Rect(int(round(s.cx - sw / 2.0)), int(round(s.cy - sh / 2.0)), sw, sh)

    def snap(s, tx, ty):
        s.zoom = s.tzoom
        vw, vh = s.view_size()
        s.cx, s.cy = clamp_center(tx, vw, WORLD_W), clamp_center(ty, vh, WORLD_H)
        s.want = (s.cx, s.cy)

    def follow(s, tx, ty):
        dz = s.tzoom - s.zoom
        s.zoom = s.tzoom if abs(dz) < 0.004 else s.zoom + dz * 0.15
        vw, vh = s.view_size()
        wx, wy = tx, ty
        if s.dz:
            wx, wy = dead(s.cx, tx, s.dz[0]), dead(s.cy, ty, s.dz[1])
        wx, wy = clamp_center(wx, vw, WORLD_W), clamp_center(wy, vh, WORLD_H)
        s.want = (wx, wy)
        s.cx = clamp_center(smooth(s.cx, wx, s.k), vw, WORLD_W)
        s.cy = clamp_center(smooth(s.cy, wy, s.k), vh, WORLD_H)


def render_view(dest, vp, cam, actors, cull=True):
    """WINDOW -> VIEWPORT: draw the window on an off-screen surface, scale it to the viewport."""
    win = cam.window()
    surf = get_surface(win.w, win.h)
    stats = draw_world(surf, win.x, win.y, actors, cull)
    if win.size != vp.size:
        surf = pygame.transform.smoothscale(surf, vp.size)
    dest.blit(surf, vp.topleft)
    return stats, win


# ----------------------------------------------------------------------------
# SMALL UI HELPERS
# ----------------------------------------------------------------------------
def txt(surf, text, pos, font=None, color=(255, 255, 255), center=False, shadow=True):
    font = font or FONT_S
    img = font.render(text, True, color)
    r = img.get_rect(center=pos) if center else img.get_rect(topleft=pos)
    if shadow:
        surf.blit(font.render(text, True, (0, 0, 0)), r.move(1, 1))
    surf.blit(img, r)
    return r


def panel(surf, rect, alpha=150, color=(0, 0, 0)):
    s = pygame.Surface(rect.size, pygame.SRCALPHA)
    s.fill((color[0], color[1], color[2], alpha))
    surf.blit(s, rect.topleft)


def info(surf, x, y, lines, w=None):
    items = [(l, (255, 255, 255)) if isinstance(l, str) else l for l in lines]
    w = w or max(FONT_S.size(t)[0] for t, _ in items) + 20
    panel(surf, pygame.Rect(x, y, w, 12 + 22 * len(items)))
    for i, (t, c) in enumerate(items):
        txt(surf, t, (x + 10, y + 8 + 22 * i), color=c, shadow=False)


GREEN, ORANGE, RED, CYAN, YELLOW = (120, 255, 150), (255, 190, 90), (255, 110, 110), (120, 230, 255), (255, 230, 90)


class Scene:
    name, desc, help = "", ("", ""), ""

    def event(s, e): pass
    def update(s, keys): pass
    def draw(s, surf): pass


# ============================================================================
# 1  WORLD vs SCREEN
# ============================================================================
class S1(Scene):
    name = "World/Screen"
    desc = ("WORLD coords = where things really are (tiles, player, traps).  SCREEN coords = pixels in the window.",
            "The only link between them is the camera:   screen = world - camera_top_left")
    help = "WASD / arrows fly     click = drop a flag (it is glued to the WORLD)"
    GRID = 4 * TILE

    def __init__(s):
        s.p = Actor("blue", *start_pos())
        s.cam = Camera(W, H)
        s.cam.snap(s.p.cx, s.p.cy)
        s.flags = []
        s.vline = pygame.Surface((2, H), pygame.SRCALPHA)
        s.vline.fill((255, 255, 255, 70))
        s.hline = pygame.Surface((W, 2), pygame.SRCALPHA)
        s.hline.fill((255, 255, 255, 70))

    def event(s, e):
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and e.pos[1] > 75:
            win = s.cam.window()
            s.flags.append((e.pos[0] + win.x, e.pos[1] + win.y))      # screen -> world

    def update(s, keys):
        s.p.update(keys, BOTH)
        s.cam.follow(s.p.cx, s.p.cy)

    def draw(s, surf):
        _, win = render_view(surf, SCREEN_RECT, s.cam, [s.p])
        g = s.GRID                                                     # world-space grid, labelled in WORLD coords
        for wx in range(((win.x + g - 1) // g) * g, win.right, g):
            surf.blit(s.vline, (wx - win.x, 0))
            txt(surf, "world x=%d" % wx, (wx - win.x + 4, 76), color=YELLOW)
        for wy in range(((win.y + g - 1) // g) * g, win.bottom, g):
            surf.blit(s.hline, (0, wy - win.y))
            txt(surf, "world y=%d" % wy, (4, wy - win.y + 4), color=YELLOW)
        sx, sy = int(s.p.cx - win.x), int(s.p.cy - win.y)
        pygame.draw.circle(surf, CYAN, (sx, sy), 30, 2)
        txt(surf, "world  (%d, %d)" % (s.p.cx, s.p.cy), (sx + 36, sy - 26), color=CYAN)
        txt(surf, "screen (%d, %d)" % (sx, sy), (sx + 36, sy - 6), color=CYAN)
        for wx, wy in s.flags:                                          # flags: fixed in world, moving on screen
            fx, fy = wx - win.x, wy - win.y
            if -200 < fx < W + 200 and -50 < fy < H + 50:
                pygame.draw.line(surf, (255, 255, 255), (fx, fy), (fx, fy - 26), 2)
                pygame.draw.polygon(surf, (230, 70, 70), [(fx, fy - 26), (fx + 18, fy - 19), (fx, fy - 12)])
                txt(surf, "world (%d,%d)" % (wx, wy), (fx + 22, fy - 36), color=(255, 160, 160))
                txt(surf, "screen (%d,%d)" % (fx, fy), (fx + 22, fy - 18), color=(255, 160, 160))
        mx, my = pygame.mouse.get_pos()
        if my > 75:
            pygame.draw.circle(surf, (255, 255, 255), (mx, my), 4, 1)
            txt(surf, "mouse screen (%d,%d)" % (mx, my), (min(mx + 12, W - 250), my + 10))
            txt(surf, "-> world (%d,%d)" % (mx + win.x, my + win.y), (min(mx + 12, W - 250), my + 30), color=GREEN)
        info(surf, 10, 100, [
            "player WORLD position        = (%d, %d)" % (s.p.cx, s.p.cy),
            "camera top-left (in WORLD)   = (%d, %d)" % (win.x, win.y),
            ("player SCREEN = world - camera = (%d, %d)" % (sx, sy), CYAN),
            ("mouse WORLD  = screen + camera = (%d, %d)" % (mx + win.x, my + win.y), GREEN),
            "flags keep their WORLD coords, their SCREEN coords change",
            "(near the level edge the camera is clamped, so the player leaves the center)"])


# ============================================================================
# 2  FOLLOW + DEAD-ZONE
# ============================================================================
class S2(Scene):
    name = "Dead-zone"
    desc = ("DEAD-ZONE: the camera stays still while the player moves inside the yellow box;",
            "it only scrolls when the player pushes against the edge of the box (hard follow, no smoothing here).")
    help = "WASD / arrows fly     Z dead-zone on/off     [ ] smaller / larger box"

    def __init__(s):
        s.p = Actor("blue", *start_pos())
        s.hw, s.on = 160, True
        s.cam = Camera(W, H)
        s.apply()
        s.cam.snap(s.p.cx, s.p.cy)

    def apply(s):
        s.cam.dz = (s.hw, s.hw * 0.625) if s.on else None

    def event(s, e):
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_z:
                s.on = not s.on
            elif e.key == pygame.K_LEFTBRACKET:
                s.hw = max(20, s.hw - 20)
            elif e.key == pygame.K_RIGHTBRACKET:
                s.hw = min(500, s.hw + 20)
            s.apply()

    def update(s, keys):
        s.p.update(keys, BOTH)
        s.cam.follow(s.p.cx, s.p.cy)

    def draw(s, surf):
        _, win = render_view(surf, SCREEN_RECT, s.cam, [s.p])
        c = s.cam
        zx, zy = c.cx - win.x, c.cy - win.y
        if s.on:
            hw, hh = s.hw, s.hw * 0.625
            r = pygame.Rect(zx - hw, zy - hh, 2 * hw, 2 * hh)
            panel(surf, r, 45, (255, 230, 0))
            pygame.draw.rect(surf, YELLOW, r, 3)
        pygame.draw.line(surf, (255, 255, 255), (zx - 10, zy), (zx + 10, zy), 2)
        pygame.draw.line(surf, (255, 255, 255), (zx, zy - 10), (zx, zy + 10), 2)
        inside = abs(s.p.cx - c.cx) <= s.hw + 0.5 and abs(s.p.cy - c.cy) <= s.hw * 0.625 + 0.5
        if not s.on:
            st = ("dead-zone OFF -> camera is glued to the player", ORANGE)
        elif inside:
            st = ("player INSIDE the box -> camera does not move", GREEN)
        else:
            st = ("player at the EDGE (or the level edge) -> camera follows", ORANGE)
        info(surf, 10, 100, [
            "dead(c, t, half):  d = target - cam_center",
            "   d >  half  -> cam = t - half      (drag it along)",
            "   d < -half  -> cam = t + half",
            "   otherwise  -> cam stays            (inside the zone)",
            "camera center (world) = (%d, %d)   box half-size = %d x %d" % (c.cx, c.cy, s.hw, s.hw * 0.625),
            st])


# ============================================================================
# 3  SMOOTHING
# ============================================================================
class S3(Scene):
    name = "Smoothing"
    desc = ("SMOOTHING: the camera does not jump to the wanted spot, it eases toward it:",
            "cam += (target - cam) * k     -> fast when far away, slow when close (exponential easing)")
    help = "WASD / arrows fly (try moving back and forth)     [ ] change k"

    def __init__(s):
        s.p = Actor("blue", *start_pos())
        s.cam = Camera(W, H)
        s.cam.k = 0.12
        s.cam.snap(s.p.cx, s.p.cy)
        s.hist = []

    def event(s, e):
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_LEFTBRACKET:
                s.cam.k = max(0.04, round(s.cam.k - 0.02, 2))
            elif e.key == pygame.K_RIGHTBRACKET:
                s.cam.k = min(1.0, round(s.cam.k + 0.02, 2))

    def update(s, keys):
        s.p.update(keys, BOTH)
        s.cam.follow(s.p.cx, s.p.cy)
        s.hist.append(math.hypot(s.cam.want[0] - s.cam.cx, s.cam.want[1] - s.cam.cy))
        if len(s.hist) > 240:
            s.hist.pop(0)

    def draw(s, surf):
        c = s.cam
        _, win = render_view(surf, SCREEN_RECT, c, [s.p])
        tx, ty = int(c.want[0] - win.x), int(c.want[1] - win.y)
        cx, cy = int(c.cx - win.x), int(c.cy - win.y)
        pygame.draw.line(surf, YELLOW, (tx, ty), (cx, cy), 2)
        pygame.draw.circle(surf, (255, 90, 90), (tx, ty), 14, 3)
        txt(surf, "wanted position", (tx + 18, ty - 24), color=(255, 140, 140))
        pygame.draw.line(surf, GREEN, (cx - 12, cy), (cx + 12, cy), 3)
        pygame.draw.line(surf, GREEN, (cx, cy - 12), (cx, cy + 12), 3)
        txt(surf, "camera center", (cx + 14, cy + 8), color=GREEN)
        gap = s.hist[-1] if s.hist else 0
        k = c.k
        info(surf, 10, 100, [
            ("k = %.2f      each frame the camera closes %d%% of the gap" % (k, round(k * 100)), YELLOW),
            "k = 1.00  -> no smoothing (camera glued to the target)",
            "gap (wanted - camera) now: %.1f px" % gap,
            "while flying at %d px/frame the steady lag is ~ %d px   (speed*(1-k)/k)" % (SPEED, SPEED * (1 - k) / k),
            "snap: when gap < %.2f px the camera jumps onto the target," % SNAP,
            "so the easing never creeps forever (no shimmer)"])
        g = pygame.Rect(W - 310, 100, 300, 130)
        panel(surf, g, 170)
        txt(surf, "gap over the last 4 s", (g.x + 8, g.y + 6), shadow=False)
        pts = [(g.x + 10 + i * 280 / 240.0, g.bottom - 10 - min(v, 300) / 300.0 * (g.h - 40)) for i, v in enumerate(s.hist)]
        if len(pts) > 1:
            pygame.draw.lines(surf, GREEN, False, pts, 2)
        pygame.draw.rect(surf, (200, 200, 210), g, 1)


# ============================================================================
# 4  ZOOM
# ============================================================================
class S4(Scene):
    name = "Zoom"
    desc = ("ZOOM changes the size of the WINDOW (how much of the world you see) - the world itself never changes.",
            "zoom 2 = window is half as big = you see less, magnified.   zoom 0.5 = window is twice as big.")
    help = "WASD / arrows fly     mouse wheel or + / -  zoom     0 reset"

    def __init__(s):
        s.p = Actor("blue", *start_pos())
        s.cam = Camera(W, H)
        s.cam.k = 0.2
        s.cam.snap(s.p.cx, s.p.cy)

    def zoom_by(s, f):
        s.cam.tzoom = max(0.5, min(2.0, s.cam.tzoom * f))

    def event(s, e):
        if e.type == pygame.MOUSEWHEEL:
            s.zoom_by(1.1 ** e.y)
        elif e.type == pygame.KEYDOWN:
            if e.key in (pygame.K_EQUALS, pygame.K_PLUS, pygame.K_KP_PLUS):
                s.zoom_by(1.1)
            elif e.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                s.zoom_by(1 / 1.1)
            elif e.key == pygame.K_0:
                s.cam.tzoom = 1.0

    def update(s, keys):
        s.p.update(keys, BOTH)
        s.cam.follow(s.p.cx, s.p.cy)

    def draw(s, surf):
        c = s.cam
        _, win = render_view(surf, SCREEN_RECT, c, [s.p])
        vw, vh = c.view_size()
        info(surf, 10, 100, [
            ("zoom = %.2f   (target %.2f)" % (c.zoom, c.tzoom), YELLOW),
            "window size = viewport / zoom = %d/%.2f x %d/%.2f" % (W, c.zoom, H, c.zoom),
            "            = %d x %d  WORLD pixels" % (vw, vh),
            "1 world pixel is drawn as %.2f screen pixels" % c.zoom,
            "screen = (world - window.topleft) * zoom",
            "the zoom eases to its target (15%% per frame)",
            "zoomed out more than the level? clamp_center() centers it"])


# ============================================================================
# 5  WINDOW -> VIEWPORT
# ============================================================================
class S5(Scene):
    name = "Window/Viewport"
    desc = ("WINDOW -> VIEWPORT: the window is a rectangle IN THE WORLD, the viewport is a rectangle ON THE SCREEN.",
            "Rendering stretches the window to fit the viewport:  screen = (world - window.topleft) * scale + viewport.topleft")
    help = "arrows move the window     [ ] resize     , . change only the width (distortion!)     R reset"
    OV = pygame.Rect(40, 95, 1200, 330)
    VP = pygame.Rect(40, 445, 427, 240)

    def __init__(s):
        s.reset()
        s.sc = s.OV.w / float(WORLD_W)
        s.ov = pygame.transform.smoothscale(full_world(), s.OV.size)

    def reset(s):
        s.x, s.y, s.w, s.h = 1200, 300, 640, 360

    def fit(s):
        s.w, s.h = int(max(160, min(WORLD_W, s.w))), int(max(90, min(WORLD_H, s.h)))
        s.x, s.y = max(0, min(WORLD_W - s.w, s.x)), max(0, min(WORLD_H - s.h, s.y))

    def event(s, e):
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_LEFTBRACKET:
                s.w, s.h = s.w * 0.9, s.h * 0.9
            elif e.key == pygame.K_RIGHTBRACKET:
                s.w, s.h = s.w * 1.1, s.h * 1.1
            elif e.key == pygame.K_COMMA:
                s.w *= 0.9
            elif e.key == pygame.K_PERIOD:
                s.w *= 1.1
            elif e.key == pygame.K_r:
                s.reset()
            s.fit()

    def update(s, keys):
        sp = 14
        s.x += (int(keys[pygame.K_RIGHT]) - int(keys[pygame.K_LEFT])) * sp
        s.y += (int(keys[pygame.K_DOWN]) - int(keys[pygame.K_UP])) * sp
        s.fit()

    def draw(s, surf):
        OV, VP, sc = s.OV, s.VP, s.sc
        surf.fill((18, 20, 32))
        surf.blit(s.ov, OV.topleft)
        pygame.draw.rect(surf, (255, 255, 255), OV, 2)
        txt(surf, "WORLD  (the whole level, scaled down to fit)", (OV.x + 8, OV.y + 6))
        wr = pygame.Rect(OV.x + s.x * sc, OV.y + s.y * sc, s.w * sc, s.h * sc)
        panel(surf, wr, 50, (255, 230, 0))
        pygame.draw.rect(surf, YELLOW, wr, 2)
        txt(surf, "WINDOW", (wr.x + 4, wr.y - 18), color=YELLOW)
        sub = get_surface(s.w, s.h)                                # 1) draw the window ...
        draw_world(sub, s.x, s.y, (), True)
        surf.blit(pygame.transform.smoothscale(sub, VP.size), VP.topleft)   # 2) ... stretch it into the viewport
        pygame.draw.rect(surf, (255, 255, 255), VP, 2)
        txt(surf, "VIEWPORT  (a rect on the screen)", (VP.x, VP.y - 20))
        sx, sy = VP.w / float(s.w), VP.h / float(s.h)
        ok = abs(sx - sy) < 0.01
        lines = [
            "WINDOW   (world px):   x=%d  y=%d   w=%d  h=%d" % (s.x, s.y, s.w, s.h),
            "VIEWPORT (screen px):  x=%d  y=%d   w=%d  h=%d" % (VP.x, VP.y, VP.w, VP.h),
            ("scale_x = vp.w / win.w = %.3f      scale_y = vp.h / win.h = %.3f" % (sx, sy), YELLOW),
            ("same scale in x and y -> no distortion" if ok else "different scales -> picture is STRETCHED", GREEN if ok else RED)]
        mx, my = pygame.mouse.get_pos()
        if VP.collidepoint(mx, my):
            wx, wy = s.x + (mx - VP.x) / sx, s.y + (my - VP.y) / sy        # viewport -> window (inverse transform)
            pygame.draw.circle(surf, (255, 80, 80), (int(OV.x + wx * sc), int(OV.y + wy * sc)), 6, 2)
            pygame.draw.circle(surf, (255, 80, 80), (mx, my), 6, 2)
            lines.append(("mouse in viewport (%d,%d)  ->  world (%d,%d)   (red marks)" % (mx, my, wx, wy), CYAN))
        else:
            lines.append("move the mouse over the viewport: it is mapped back to WORLD coordinates")
        info(surf, 520, 445, lines)


# ============================================================================
# 6  MULTIPLE VIEWPORTS
# ============================================================================
class S6(Scene):
    name = "Multi-Viewport"
    desc = ("MULTIPLE VIEWPORTS: every player has their own Camera and their own viewport rectangle.",
            "The minimap is a 3rd viewport whose window is the ENTIRE level.")
    help = "BLUE: W A S D       RED: arrow keys"
    GAP = 360

    def __init__(s):
        vw = (W - s.GAP) // 2
        s.vps = [pygame.Rect(0, 0, vw, H), pygame.Rect(W - vw, 0, vw, H)]
        s.mid = pygame.Rect(vw, 0, s.GAP, H)
        gy = (ROWS - 3) * TILE - PH
        s.pl = [Actor("blue", 3 * TILE, gy), Actor("red", 40 * TILE, gy)]
        s.cams = []
        for p, vp in zip(s.pl, s.vps):
            c = Camera(vp.w, vp.h)
            c.dz, c.k = (70, 45), 0.12
            c.snap(p.cx, p.cy)
            s.cams.append(c)
        s.sc = (s.GAP - 20) / float(WORLD_W)
        s.inner = pygame.Rect(s.mid.x + 10, 350, s.GAP - 20, int(WORLD_H * s.sc))
        s.mini = pygame.transform.smoothscale(full_world(), s.inner.size)

    def update(s, keys):
        s.pl[0].update(keys, BLUE_KEYS)
        s.pl[1].update(keys, RED_KEYS)
        for p, c in zip(s.pl, s.cams):
            c.follow(p.cx, p.cy)

    def draw(s, surf):
        surf.fill((16, 18, 28))
        wins = []
        for p, vp, c in zip(s.pl, s.vps, s.cams):
            _, win = render_view(surf, vp, c, s.pl)       # both players are visible in both views
            wins.append(win)
        txt(surf, "BLUE camera / viewport 0", (s.vps[0].x + 10, 76), color=(130, 180, 255))
        txt(surf, "RED camera / viewport 1", (s.vps[1].x + 10, 76), color=(255, 140, 140))
        cx = s.mid.centerx
        txt(surf, "2 cameras, 2 viewports", (cx, 95), font=FONT_M, color=YELLOW, center=True)
        for i, (vp, win, col) in enumerate(zip(s.vps, wins, ((130, 180, 255), (255, 140, 140)))):
            txt(surf, "viewport %d = Rect(%d, %d, %d, %d)" % (i, vp.x, vp.y, vp.w, vp.h), (s.mid.x + 14, 125 + i * 70), color=col)
            txt(surf, "window %d   = Rect(%d, %d, %d, %d)" % (i, win.x, win.y, win.w, win.h), (s.mid.x + 14, 147 + i * 70), color=col)
            txt(surf, "(Camera(vp.w, vp.h) -> own clamp/dead-zone)", (s.mid.x + 14, 169 + i * 70), color=(190, 190, 200))
        txt(surf, "3rd viewport: MINIMAP", (cx, 300), font=FONT_M, color=YELLOW, center=True)
        txt(surf, "window = whole level, scale = %.3f" % s.sc, (cx, 326), center=True)
        surf.blit(s.mini, s.inner.topleft)
        for p, win, col in zip(s.pl, wins, ((80, 150, 255), (255, 90, 90))):
            r = pygame.Rect(s.inner.x + win.x * s.sc, s.inner.y + win.y * s.sc, win.w * s.sc, win.h * s.sc).clip(s.inner)
            pygame.draw.rect(surf, col, r, 2)             # each camera's window inside the world
            pygame.draw.circle(surf, col, (int(s.inner.x + p.cx * s.sc), int(s.inner.y + p.cy * s.sc)), 4)
        pygame.draw.rect(surf, (230, 230, 240), s.inner, 2)
        txt(surf, "colored boxes = each camera's WINDOW", (cx, s.inner.bottom + 18), color=(200, 200, 210), center=True)
        pygame.draw.line(surf, (255, 255, 255), (s.mid.x, 0), (s.mid.x, H), 3)
        pygame.draw.line(surf, (255, 255, 255), (s.mid.right, 0), (s.mid.right, H), 3)


# ============================================================================
# 7  CULLING
# ============================================================================
class S7(Scene):
    name = "Culling"
    desc = ("CULLING = do not draw what cannot be seen. We only loop over the tile indices inside the camera window.",
            "X-RAY shows 4x more of the world than the camera sees. The yellow box is the real camera window.")
    help = "WASD / arrows fly     C culling on/off     X x-ray view on/off"

    def __init__(s):
        s.p = Actor("blue", *start_pos())
        s.cam = Camera(W, H)
        s.cam.dz, s.cam.k = (60, 40), 0.15
        s.cam.snap(s.p.cx, s.p.cy)
        s.cull = s.xray = True

    def event(s, e):
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_c:
                s.cull = not s.cull
            elif e.key == pygame.K_x:
                s.xray = not s.xray

    def update(s, keys):
        s.p.update(keys, BOTH)
        s.cam.follow(s.p.cx, s.p.cy)

    def draw(s, surf):
        win = s.cam.window()
        t0 = time.perf_counter()
        if s.xray:
            big = get_surface(W * 2, H * 2)                       # a view 2x wider and 2x taller than the camera
            bx, by = win.centerx - W, win.centery - H
            st = draw_world(big, bx, by, [s.p], s.cull, cull_rect=win)   # ...but culled with the REAL window
            dt = (time.perf_counter() - t0) * 1000
            surf.blit(pygame.transform.scale(big, (W, H)), (0, 0))
            r = pygame.Rect(W // 4, H // 4, W // 2, H // 2)
            pygame.draw.rect(surf, YELLOW, r, 3)
            txt(surf, "real camera window (what the player sees)", (r.x + 8, r.bottom + 6), color=YELLOW)
        else:
            st = draw_world(surf, win.x, win.y, [s.p], s.cull)
            dt = (time.perf_counter() - t0) * 1000
        info(surf, 10, 100, [
            ("culling %s" % ("ON  - only tiles inside the window are visited" if s.cull else "OFF - every tile of the level is visited"),
             GREEN if s.cull else RED),
            "tile cells visited : %5d / %d" % (st["visited"], COLS * ROWS),
            "solid tiles blitted: %5d / %d" % (st["drawn"], TOTAL_SOLID),
            "objects drawn      : %5d / %d" % (st["objs"], len(OBJECTS)),
            "draw time          : %.2f ms" % dt,
            "c0..c1 = window.left//TILE .. (window.right-1)//TILE   (same for rows)",
            "objects use a rect test:  obj.rect.colliderect(window)"])


# ============================================================================
# 8  CLIPPING
# ============================================================================
class S8(Scene):
    name = "Clipping"
    desc = ("CLIPPING = trim what was drawn to the boundary. Culling is coarse (whole tiles, plus a safety margin),",
            "clipping is exact (pixels). Tools: surface.set_clip(rect)  and  rect.clip(other).")
    help = "WASD / arrows fly     K clipping on/off     move the mouse for the Rect.clip() demo"
    VP = pygame.Rect(40, 100, 700, 400)
    FR = pygame.Rect(800, 130, 420, 280)

    def __init__(s):
        s.p = Actor("blue", *start_pos())
        s.cam = Camera(s.VP.w, s.VP.h)
        s.cam.dz, s.cam.k = (60, 40), 0.15
        s.cam.snap(s.p.cx, s.p.cy)
        s.clip = True

    def event(s, e):
        if e.type == pygame.KEYDOWN and e.key == pygame.K_k:
            s.clip = not s.clip

    def update(s, keys):
        s.p.update(keys, BOTH)
        s.cam.follow(s.p.cx, s.p.cy)

    def draw(s, surf):
        surf.fill((24, 26, 38))
        VP, win = s.VP, s.cam.window()
        if s.clip:
            surf.set_clip(VP)                                       # everything drawn now is trimmed to VP
        surf.fill(SKY, VP)
        # culling keeps anything that MIGHT be visible: window + 2-tile margin
        draw_world(surf, win.x - VP.x, win.y - VP.y, [s.p], True, cull_rect=win.inflate(4 * TILE, 4 * TILE), fill=False)
        surf.set_clip(None)
        pygame.draw.rect(surf, (255, 255, 255), VP, 2)
        txt(surf, "VIEWPORT", (VP.x, VP.y - 20))
        info(surf, VP.x, VP.bottom + 14, [
            ("clipping %s" % ("ON  -> set_clip(viewport): pixels outside are discarded" if s.clip
                              else "OFF -> tiles from the culling margin leak outside the viewport!"), GREEN if s.clip else RED),
            "1) CULLING (coarse): skip tiles/objects that cannot be visible",
            "2) CLIPPING (exact): trim the rest to the viewport rectangle",
            "you need both: culling saves time, clipping guarantees correctness"], w=VP.w)
        m = pygame.Rect(0, 0, 200, 150)
        m.center = pygame.mouse.get_pos()
        panel(surf, s.FR, 200, (30, 50, 110))
        pygame.draw.rect(surf, (130, 170, 255), s.FR, 3)
        txt(surf, "blue = frame (like the minimap box)", (s.FR.x, s.FR.y - 24), color=(150, 190, 255))
        c = m.clip(s.FR)                                             # Rect.clip = the intersection
        if c.w > 0 and c.h > 0:
            pygame.draw.rect(surf, (60, 220, 100), c)
        pygame.draw.rect(surf, YELLOW, m, 2)
        info(surf, s.FR.x, s.FR.bottom + 14, [
            ("yellow = a rect that follows your mouse", YELLOW),
            ("green  = yellow.clip(blue)  (the visible part)", GREEN),
            "clip = Rect(%d, %d, %d, %d)" % (c.x, c.y, c.w, c.h),
            "minimap code:  vr = vr.clip(inner)"], w=s.FR.w)


# ============================================================================
# 9  PARALLAX
# ============================================================================
PAR_W, PAR_H = 1024, 300


def make_layer(base, amp, color, seed, clouds=False):
    surf = pygame.Surface((PAR_W, PAR_H), pygame.SRCALPHA)
    if clouds:
        rnd = random.Random(seed)
        for _ in range(9):
            cx, cy = rnd.randint(0, PAR_W), rnd.randint(30, 150)
            w, hh = rnd.randint(110, 220), rnd.randint(24, 40)
            for off in (-PAR_W, 0, PAR_W):                       # drawn 3x so the strip wraps seamlessly
                pygame.draw.ellipse(surf, color, (cx + off - w // 2, cy, w, hh))
                pygame.draw.ellipse(surf, color, (cx + off - w // 4, cy - hh // 2, w // 2, hh))
    else:
        pts = [(0, PAR_H)]
        for x in range(0, PAR_W + 1, 8):                          # whole number of sine periods -> seamless
            y = base + amp * math.sin(2 * math.pi * x / PAR_W * 2 + seed) + amp * 0.5 * math.sin(2 * math.pi * x / PAR_W * 5 + seed * 2)
            pts.append((x, y))
        pts.append((PAR_W, PAR_H))
        pygame.draw.polygon(surf, color, pts)
    return surf


LAYERS = [
    {"name": "clouds", "img": make_layer(0, 0, (255, 255, 255, 110), 3, clouds=True), "f": 0.08, "fill": None},
    {"name": "far hills", "img": make_layer(140, 40, (70, 95, 150), 1.0), "f": 0.20, "fill": (70, 95, 150)},
    {"name": "near hills", "img": make_layer(195, 50, (45, 65, 115), 2.3), "f": 0.40, "fill": (45, 65, 115)},
]
BG_F = 0.035        # the backdrop picture is 120 px wider than the screen: 2560 * 0.035 = 90 px of travel


class S9(Scene):
    name = "Parallax"
    desc = ("PARALLAX: each background layer scrolls at a fraction f of the camera speed:   screen_x = world_x - camera_x * f",
            "small f = far away (slow)     f = 1 = same speed as the world     f = 0 = never moves")
    help = "WASD / arrows fly     P parallax on/off (all layers f=1)     B backdrop: home_bg.jpeg / sky"

    def __init__(s):
        s.p = Actor("blue", *start_pos())
        s.cam = Camera(W, H)
        s.cam.k = 0.12
        s.cam.snap(s.p.cx, s.p.cy)
        s.on, s.use_bg = True, HAVE_BG

    def event(s, e):
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_p:
                s.on = not s.on
            elif e.key == pygame.K_b:
                s.use_bg = not s.use_bg and HAVE_BG

    def update(s, keys):
        s.p.update(keys, BOTH)
        s.cam.follow(s.p.cx, s.p.cy)

    def draw(s, surf):
        win = s.cam.window()
        camx, camy = win.x, win.y
        cmax = WORLD_H - H
        surf.blit(BG_IMG if s.use_bg else BG_SKY, (-int(camx * BG_F), 0))
        rows = [("backdrop  f=%.3f   scrolls %4d px" % (BG_F, int(camx * BG_F)), (255, 255, 255))]
        for L in LAYERS:
            f = L["f"] if s.on else 1.0
            if L["fill"] is None:
                top = int(20 - camy * f * 0.5)
            else:
                top = int(H + (cmax - camy) * f) - PAR_H
                if top + PAR_H < H:
                    surf.fill(L["fill"], (0, top + PAR_H, W, H - top - PAR_H))
            x0 = -int(camx * f) % PAR_W - PAR_W                   # first strip at / left of the screen edge
            for x in range(x0, W, PAR_W):
                surf.blit(L["img"], (x, top))
                txt(surf, "%s  f=%.2f" % (L["name"], f), (x + 40, top + (10 if L["fill"] is None else PAR_H - 26)))
            rows.append(("%-10s f=%.2f   scrolls %4d px" % (L["name"], f, int(camx * f)), (255, 255, 255)))
        draw_world(surf, camx, camy, [s.p], True, fill=False)      # the real world: f = 1
        rows.append(("tiles+player f=1.00   scrolls %4d px" % camx, YELLOW))
        info(surf, 10, 100, [("parallax %s" % ("ON" if s.on else "OFF - every layer glued to the world (f=1)"), GREEN if s.on else RED),
                             "camera x = %d" % camx] + rows)


# ----------------------------------------------------------------------------
# MAIN LOOP
# ----------------------------------------------------------------------------
SCENES = [S1, S2, S3, S4, S5, S6, S7, S8, S9]


def draw_banner(surf, cur, scene):
    tw = W // len(SCENES)
    for i, cls in enumerate(SCENES):
        r = pygame.Rect(i * tw, 0, tw, 30)
        pygame.draw.rect(surf, (235, 185, 45) if i == cur else (25, 28, 45), r)
        pygame.draw.rect(surf, (90, 95, 120), r, 1)
        txt(surf, "%d %s" % (i + 1, cls.name), (r.centerx, r.centery), color=(0, 0, 0) if i == cur else (230, 230, 240),
            center=True, shadow=False)
    panel(surf, pygame.Rect(0, 30, W, 42), 195, (5, 6, 14))
    txt(surf, scene.desc[0], (10, 35), color=(255, 245, 190), shadow=False)
    txt(surf, scene.desc[1], (10, 53), color=(190, 225, 255), shadow=False)
    panel(surf, pygame.Rect(0, H - 26, W, 26), 200, (5, 6, 14))
    txt(surf, scene.help, (10, H - 20), color=(220, 220, 230), shadow=False)
    txt(surf, "%d FPS" % clock.get_fps(), (W - 70, H - 20), color=(160, 255, 160), shadow=False)


def main():
    cur = 0
    scene = SCENES[cur]()
    running = True
    while running:
        for e in pygame.event.get():
            if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                running = False
            elif e.type == pygame.KEYDOWN and pygame.K_1 <= e.key <= pygame.K_9 and e.key - pygame.K_1 < len(SCENES):
                cur = e.key - pygame.K_1
                scene = SCENES[cur]()
            else:
                scene.event(e)
        scene.update(pygame.key.get_pressed())
        scene.draw(screen)
        draw_banner(screen, cur, scene)
        pygame.display.flip()
        clock.tick(60)
    pygame.quit()


if __name__ == "__main__":
    main()
