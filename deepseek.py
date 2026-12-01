"""
Project Troll Platformer (Level Devil-style) — single-file Pygame build.

Controls
--------
Home page:  click SINGLE / DOUBLE / QUIT (close top-right also quits)
Game:       P1 (Blue) = WASD,   P2 (Red) = Arrow keys
            R = restart level,  ESC = back to home,  E = level editor
            In editor: 1..5 tiles, 6 door, 7 spike, 8 falling floor,
                       9 runaway door, 0 crusher, I invisible block,
                       F reverse-gravity trap, C fake checkpoint, X screen flip
                       S = save,  L = load,  G = grid toggle,  ESC = play test

Everything is in this one file. Levels are plain-text tile maps (list of strings).
"""

import pygame, math, random, os, sys, time

pygame.init()
pygame.mixer.init()

# ----------------------------------------------------------------------------
# Window / clock
# ----------------------------------------------------------------------------
width, height = 1500, 800
screen = pygame.display.set_mode((width, height))
pygame.display.set_caption("Level Devil — Troll Platformer")
clock = pygame.time.Clock()
FONT      = pygame.font.SysFont("consolas", 22, bold=True)
BIG_FONT  = pygame.font.SysFont("consolas", 40, bold=True)
SMALL_FONT= pygame.font.SysFont("consolas", 16, bold=True)

TILE = 50                          # tile size in pixels (world units)
GRAVITY       = 0.75
MOVE_SPEED    = 5.0
JUMP_VELOCITY = -14.0
MAX_FALL      = 20.0
COYOTE_FRAMES = 8                  # ~0.13s of grace after leaving a ledge
JUMP_CUT      = 0.45               # velocity multiplier when jump released early

# ----------------------------------------------------------------------------
# Utilities
# ----------------------------------------------------------------------------
def clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v

def sign(v):
    return -1 if v < 0 else (1 if v > 0 else 0)

def load_img(path, size=None):
    img = pygame.image.load(path).convert_alpha()
    if size:
        img = pygame.transform.smoothscale(img, size)
    return img

# ----------------------------------------------------------------------------
# ASSETS (uses the paths from your brief)
# ----------------------------------------------------------------------------
def safe_load(path, size=None, fallback_color=None):
    """Load an image; if missing, create a coloured placeholder so the game
    still runs (useful while wiring up assets)."""
    try:
        return load_img(path, size)
    except Exception:
        if fallback_color is None:
            fallback_color = (200, 60, 200)
        surf = pygame.Surface(size or (TILE, TILE), pygame.SRCALPHA)
        surf.fill(fallback_color)
        pygame.draw.rect(surf, (0, 0, 0), surf.get_rect(), 2)
        return surf

# Home page
h_bg  = safe_load("home_bg.jpeg", (width, height), (30, 30, 50))
btn1  = safe_load("single_btn.jpg", (int(width/4), int(height/6.67)), (60,120,200))
btn2  = safe_load("double_btn.jpg", (int(width/4), int(height/6.67)), (200,80,80))
btn3  = safe_load("quit_btn.jpg",   (int(width/4), int(height/6.67)), (80,80,80))
btn4  = safe_load("close_btn.jpg",  (int(width*0.055), int(height*0.063)), (160,40,40))
btn5  = safe_load("home_btn.jpg",   (int(width*0.10),  int(height*0.063)), (40,120,160))

btn1_rect = btn1.get_rect(topleft=((width/2)-(btn1.get_width()/2), height*0.50))
btn2_rect = btn2.get_rect(topleft=((width/2)-(btn1.get_width()/2), height*0.67))
btn3_rect = btn3.get_rect(topleft=((width/2)-(btn1.get_width()/2), height*0.84))
btn4_rect = btn4.get_rect(topleft=(width - btn4.get_width(), 0))
btn5_rect = btn5.get_rect(topleft=(width - btn4.get_width() - 8 - btn5.get_width(), 0))

# Player sprites
blue_stand = safe_load("sprites/blue-run/tile1.png", (TILE, TILE), (60,120,220))
red_stand  = safe_load("sprites/red-run/tile1.png",  (TILE, TILE), (220,60,60))

def _load_seq(folder, count, start=1, size=(TILE,TILE), col=(60,120,220)):
    return [safe_load(f"sprites/{folder}/tile{i}.png", size, col) for i in range(start, start+count)]

blue_run = _load_seq("blue-run", 6, start=2, col=(60,120,220))
red_run  = _load_seq("red-run",  6, start=2, col=(220,60,60))
blue_jump= _load_seq("blue-jump",5, start=1, col=(60,120,220))
red_jump = _load_seq("red-jump", 5, start=1, col=(220,60,60))
blocks   = _load_seq("blocks",   5, start=1, col=(120,120,120))

door_img  = safe_load("door.png",  (TILE, TILE), (140,90,40))
spike_img = safe_load("spike.png", (TILE, TILE), (200,200,220))

# ----------------------------------------------------------------------------
# SOUNDS (best-effort load)
# ----------------------------------------------------------------------------
def try_sound(path, vol=0.5):
    try:
        s = pygame.mixer.Sound(path); s.set_volume(vol); return s
    except Exception:
        return None

snd_jump     = try_sound("jump.mp3", 0.5)
snd_explode  = try_sound("explosion.wav", 0.6)
snd_door     = try_sound("entered_door.wav", 0.7)
snd_step     = try_sound("footstep.mp3", 0.25)
snd_home_mus = None
try:
    pygame.mixer.music.load("homepage_bg_music.wav")
    pygame.mixer.music.set_volume(0.35)
    pygame.mixer.music.play(-1)
except Exception:
    pass

# ----------------------------------------------------------------------------
# LEVELS — plain-text tile maps (one char per tile)
# Legend:
#   '#' solid ground   '=' floating block   '^' hidden spike (starts retracted)
#   'D' door           'F' falling floor    'R' runaway door
#   'C' crusher        'I' invisible block  'V' reverse-gravity zone
#   'K' fake checkpoint'@' player spawn     'P' player 2 spawn
#   '.' empty          'X' screen-flip trap
# ----------------------------------------------------------------------------
LEVELS = [
    # 1 — tutorial: plain run to door
    [
        "........................................",
        "........................................",
        "........................................",
        "........................................",
        "........................................",
        "........................................",
        "........................................",
        "....................@..............D....",
        "########################################",
        "########################################",
    ],
    # 2 — falling floor before the door
    [
        "........................................",
        "........................................",
        "........................................",
        "........................................",
        "........................................",
        "........................................",
        "...........@............................",
        "###############################F..F..F..",
        "################################D#######",
        "########################################",
    ],
    # 3 — hidden spikes
    [
        "........................................",
        "........................................",
        "........................................",
        "........................................",
        "........................................",
        "........@...............................",
        "#######^####################^######D####",
        "########################################",
        "########################################",
        "########################################",
    ],
    # 4 — runaway door
    [
        "........................................",
        "........................................",
        "........................................",
        "........................................",
        "..........@....................R........",
        "#####################.........##########",
        "########################################",
        "########################################",
        "########################################",
        "########################################",
    ],
    # 5 — crushers
    [
        "........................................",
        "........@...............................",
        "############################............",
        "...........................C............",
        "...........................C............",
        "...........................C............",
        "####################################D###",
        "########################################",
        "########################################",
        "########################################",
    ],
    # 6 — invisible blocks (jump puzzle)
    [
        "........................................",
        "........................................",
        "........................................",
        "........................................",
        "........@........I..........I...........",
        "###########......I....I....I....D#######",
        "########################################",
        "########################################",
        "########################################",
        "########################################",
    ],
    # 7 — reverse gravity + fake checkpoint
    [
        "########################################",
        "########################################",
        "##########V#############################",
        "........................................",
        "........@..........K....................",
        "........................................",
        "........................................",
        "##########################D#############",
        "########################################",
        "########################################",
    ],
    # 8 — screen flip finale
    [
        "........................................",
        "........................................",
        "........................................",
        "........@...............................",
        "#####################X...........D######",
        "########################################",
        "########################################",
        "########################################",
        "########################################",
        "########################################",
    ],
    # Two-player test map
    [
        "........................................",
        "........................................",
        "........................................",
        "........................................",
        "..@.......................P........D...",
        "#############################...########",
        "#############################...########",
        "#############################...########",
        "#############################...########",
        "#############################...########",
    ],
]
TWO_PLAYER_LEVEL = len(LEVELS) - 1

# ----------------------------------------------------------------------------
# Camera
# ----------------------------------------------------------------------------
class Camera:
    """Custom follow camera with dead-zone, smoothing, zoom, and clamping.

    Math:
      world (tile coords)  ->  *TILE  ->  world pixels
      world pixels -> camera:  sx = (wx - cx)*zoom + vw/2
                               sy = (wy - cy)*zoom + vh/2
      We move the camera target with a dead-zone: if the player is inside the
      central rectangle, the camera does not move. Otherwise we pull the
      camera center toward the player by a smoothing factor.
      Clamping: the camera center is clamped so the visible rect stays inside
      the level, i.e. cx in [vw/(2*zoom), level_w - vw/(2*zoom)].
      Snap: if |target - current| < SNAP we assign directly to kill sub-pixel
      jitter.
    """
    SNAP = 0.35
    def __init__(self, level_w_px, level_h_px, view_w, view_h, zoom=1.0):
        self.level_w = level_w_px
        self.level_h = level_h_px
        self.vw = view_w
        self.vh = view_h
        self.zoom = zoom
        self.cx = level_w_px * 0.5
        self.cy = level_h_px * 0.5
        self.dead_x = view_w * 0.15
        self.dead_y = view_h * 0.15

    def resize(self, view_w, view_h):
        self.vw, self.vh = view_w, view_h

    def clamp_center(self, cx, cy):
        half_w = self.vw / (2 * self.zoom)
        half_h = self.vh / (2 * self.zoom)
        cx = clamp(cx, half_w, self.level_w - half_w)
        cy = clamp(cy, half_h, self.level_h - half_h)
        return cx, cy

    def update(self, target_x, target_y, smoothing=0.15):
        # dead-zone: only move if target leaves the inner rectangle
        dx = target_x - self.cx
        dy = target_y - self.cy
        tx, ty = self.cx, self.cy
        if abs(dx) > self.dead_x:
            tx = target_x - sign(dx) * self.dead_x
        if abs(dy) > self.dead_y:
            ty = target_y - sign(dy) * self.dead_y
        # smoothing (frame-rate independent-ish)
        ncx = self.cx + (tx - self.cx) * smoothing
        ncy = self.cy + (ty - self.cy) * smoothing
        ncx, ncy = self.clamp_center(ncx, ncy)
        # snap sub-pixel deltas
        if abs(ncx - self.cx) < self.SNAP: ncx = tx if abs(tx-ncx) < self.SNAP else ncx
        if abs(ncy - self.cy) < self.SNAP: ncy = ty if abs(ty-ncy) < self.SNAP else ncy
        self.cx, self.cy = self.clamp_center(ncx, ncy)

    def world_to_screen(self, wx, wy):
        sx = (wx - self.cx) * self.zoom + self.vw / 2
        sy = (wy - self.cy) * self.zoom + self.vh / 2
        return sx, sy

    def visible_world_rect(self):
        # area (in world pixels) that is inside the viewport
        half_w = self.vw / (2 * self.zoom)
        half_h = self.vh / (2 * self.zoom)
        return pygame.Rect(self.cx - half_w, self.cy - half_h,
                           self.vw / self.zoom, self.vh / self.zoom)

# ----------------------------------------------------------------------------
# Player
# ----------------------------------------------------------------------------
class Player:
    def __init__(self, x, y, color, keys, stand, run, jump):
        self.rect = pygame.Rect(x, y, TILE, TILE)
        self.vel_y = 0.0
        self.vx = 0.0
        self.on_ground = False
        self.coyote = 0
        self.jump_held = False
        self.facing = 1
        self.anim_time = 0.0
        self.frame = 0
        self.color = color
        self.keys = keys                 # dict: left/right/jump
        self.stand_img = stand
        self.run_frames = run
        self.jump_frames = jump
        self.alive = True
        self.finished = False
        self.deaths = 0
        self.reverse_gravity = False
        self.dead_timer = 0

    # ---- physics ----
    def _probe_ground(self, solid_rects):
        """Directly probe one pixel under the feet so grounded players stay
        seated (avoids jitter)."""
        probe = self.rect.move(0, 1)
        for r in solid_rects:
            if probe.colliderect(r):
                return True
        return False

    def update(self, keys, solid_rects, trap_rects, invisible_rects):
        if not self.alive:
            self.dead_timer -= 1
            if self.dead_timer <= 0:
                self.alive = True
                return "respawn"
            return None

        # ----- horizontal input -----
        left  = keys[self.keys['left']]
        right = keys[self.keys['right']]
        self.vx = 0
        if left and not right:
            self.vx = -MOVE_SPEED; self.facing = -1
        elif right and not left:
            self.vx = MOVE_SPEED;  self.facing = 1

        # ----- vertical / jump -----
        jump = keys[self.keys['jump']]
        grav_dir = -1 if self.reverse_gravity else 1
        if jump and not self.jump_held and (self.on_ground or self.coyote > 0):
            self.vel_y = JUMP_VELOCITY * grav_dir
            self.on_ground = False
            self.coyote = 0
            if snd_jump: snd_jump.play()
        self.jump_held = jump
        # variable height: cut jump short when key released while rising
        if not jump and self.vel_y * grav_dir < 0:
            self.vel_y *= JUMP_CUT

        # gravity only when airborne (rock-steady rule)
        if not self.on_ground:
            self.vel_y += GRAVITY * grav_dir
            self.vel_y = clamp(self.vel_y, -MAX_FALL, MAX_FALL)
        else:
            self.vel_y = 0
            self.coyote = COYOTE_FRAMES if self.coyote == 0 else self.coyote

        # ----- horizontal move + collide -----
        self.rect.x += int(self.vx)
        for r in solid_rects + trap_rects + invisible_rects:
            if self.rect.colliderect(r):
                if self.vx > 0: self.rect.right = r.left
                elif self.vx < 0: self.rect.left = r.right

        # ----- vertical move + collide -----
        self.rect.y += int(self.vel_y)
        landed = False
        for r in solid_rects + trap_rects + invisible_rects:
            if self.rect.colliderect(r):
                if self.vel_y > 0 and grav_dir > 0:
                    self.rect.bottom = r.top; landed = True
                elif self.vel_y < 0 and grav_dir < 0:
                    self.rect.top = r.bottom; landed = True
                elif self.vel_y > 0 and grav_dir < 0:
                    self.rect.bottom = r.top
                elif self.vel_y < 0 and grav_dir > 0:
                    self.rect.top = r.bottom
                self.vel_y = 0

        # ----- grounded state -----
        if landed:
            self.on_ground = True
            self.coyote = COYOTE_FRAMES
        else:
            # keep seated if feet are on a floor
            if self._probe_ground(solid_rects + trap_rects + invisible_rects) and self.vel_y >= 0:
                self.on_ground = True
                self.vel_y = 0
                self.coyote = COYOTE_FRAMES
            else:
                self.on_ground = False
                if self.coyote > 0:
                    self.coyote -= 1

        # ----- animation selection (standing overrides idle) -----
        moving = (self.vx != 0)
        if not self.on_ground:
            frames = self.jump_frames
            self.anim_time += 0.25
            self.frame = int(self.anim_time) % len(frames)
        elif moving:
            frames = self.run_frames
            self.anim_time += 0.25
            self.frame = int(self.anim_time) % len(frames)
        else:
            frames = None  # -> draw standing
            self.anim_time = 0
            self.frame = 0
        self._frames = frames
        return None

    def draw(self, surface, cam, draw_counts):
        wx, wy = self.rect.topleft
        sx, sy = cam.world_to_screen(wx, wy)
        sx, sy = int(sx), int(sy)
        if self._frames is None:
            img = self.stand_img
        else:
            img = self._frames[self.frame]
        # mirror backwards
        if self.facing < 0:
            img = pygame.transform.flip(img, True, False)
        if cam.zoom != 1.0:
            img = pygame.transform.smoothscale(
                img, (int(img.get_width()*cam.zoom), int(img.get_height()*cam.zoom)))
        surface.blit(img, (sx, sy))
        draw_counts['sprites'] = draw_counts.get('sprites', 0) + 1

    def die(self):
        if self.alive:
            self.alive = False
            self.dead_timer = 45
            self.deaths += 1
            if snd_explode: snd_explode.play()

# ----------------------------------------------------------------------------
# Level / trap management
# ----------------------------------------------------------------------------
class Level:
    def __init__(self, layout, two_player=False):
        self.layout = [list(r) for r in layout]
        self.rows = len(self.layout)
        self.cols = len(self.layout[0])
        self.w_px = self.cols * TILE
        self.h_px = self.rows * TILE
        self.two_player = two_player

        self.solids = []          # static solid rects
        self.spikes = []          # dict {rect, revealed, timer}
        self.falling = []         # dict {rect, triggered}
        self.runaway = None       # dict {rect, cx, cy}
        self.crushers = []        # dict {rect, base_y, phase}
        self.invisible = []       # rects (hidden until touched)
        self.fake_checkpoints = []
        self.reverse_zone = []
        self.screen_flip_trap = []
        self.spawns = []
        self.door = None
        self.trap_rects = []      # dyn (falling, crusher) treated as solid
        self.invisible_rects = []
        self._parse()

    def _parse(self):
        for r, row in enumerate(self.layout):
            for c, ch in enumerate(row):
                x, y = c * TILE, r * TILE
                rect = pygame.Rect(x, y, TILE, TILE)
                if ch == '#':
                    self.solids.append(rect)
                elif ch == '=':
                    self.solids.append(rect)
                elif ch == '^':
                    self.spikes.append({'rect': rect, 'revealed': False, 'timer': 0})
                elif ch == 'F':
                    self.falling.append({'rect': rect.copy(), 'triggered': False})
                    self.trap_rects.append(self.falling[-1]['rect'])
                elif ch == 'R':
                    self.runaway = {'rect': rect.copy(), 'home': rect.copy()}
                elif ch == 'C':
                    self.crushers.append({'rect': rect.copy(), 'base_y': y, 'phase': random.random()*math.tau})
                    self.trap_rects.append(self.crushers[-1]['rect'])
                elif ch == 'I':
                    rect = pygame.Rect(x, y, TILE, TILE)
                    self.invisible.append(rect)
                    self.invisible_rects.append(rect)
                elif ch == 'K':
                    self.fake_checkpoints.append(rect)
                elif ch == 'V':
                    self.reverse_zone.append(rect)
                elif ch == 'X':
                    self.screen_flip_trap.append(rect)
                elif ch == '@':
                    self.spawns.append(rect.copy())
                elif ch == 'P':
                    self.spawns.append(rect.copy())
                elif ch == 'D':
                    self.door = rect.copy()
        if not self.spawns:
            self.spawns.append(pygame.Rect(TILE, TILE, TILE, TILE))

    # ---- trap logic ----
    def update_traps(self, player, camera_flip):
        px, py = player.rect.center
        for s in self.spikes:
            r = s['rect']
            if not s['revealed']:
                if abs(r.centerx - px) < TILE*2 and abs(r.centery - py) < TILE*2:
                    s['revealed'] = True
                    s['timer'] = 30
        for f in self.falling:
            r = f['rect']
            if not f['triggered']:
                if abs(r.centerx - px) < TILE*1.5 and abs(r.centery - py) < TILE*2:
                    f['triggered'] = True
                    f['timer'] = 20
            elif 'timer' in f:
                f['timer'] -= 1
                if f['timer'] <= 0:
                    r.y += 6
        for c in self.crushers:
            c['phase'] += 0.05
            c['rect'].y = c['base_y'] + math.sin(c['phase'])*TILE*0.8
        if self.runaway:
            d = self.runaway['rect']
            if abs(d.centerx - px) < TILE*3 and abs(d.centery - py) < TILE*2:
                d.x += sign(d.x - px) * 2
        # screen flip trap fires when player passes it
        for s in self.screen_flip_trap:
            if player.rect.colliderect(s) and not getattr(self, '_flipped', False):
                self._flipped = True
                pygame.event.post(pygame.event.Event(pygame.USEREVENT, {'code': 'screenflip'}))
        # fake checkpoint = instant death (it's a troll)
        for k in self.fake_checkpoints:
            if player.rect.colliderect(k):
                player.die()
        # reverse gravity trigger zone
        for v in self.reverse_zone:
            if player.rect.colliderect(v):
                player.reverse_gravity = True
        # spikes kill
        for s in self.spikes:
            if s['revealed'] and player.rect.colliderect(s['rect']):
                player.die()
        # runaway door = victory
        if self.runaway and player.rect.colliderect(self.runaway['rect']):
            return "win"
        if self.door and player.rect.colliderect(self.door):
            return "win"
        return None

# ----------------------------------------------------------------------------
# Viewport helpers
# ----------------------------------------------------------------------------
class Viewport:
    """A sub-window on the main screen (used for split-screen & minimap)."""
    def __init__(self, rect, camera, player):
        self.rect = rect
        self.camera = camera
        self.player = player
        self.flip = False

    def draw(self, surface, level, draw_counts, show_static=False):
        vp = self.rect
        old_clip = surface.get_clip()
        surface.set_clip(vp)
        cam = self.camera
        cam.resize(vp.w, vp.h)

        # parallax background (stretch goal)
        _draw_parallax(surface, vp, cam)

        # ---- culling: iterate only tiles inside visible world rect ----
        vis = cam.visible_world_rect()
        total = len(level.solids) + len(level.invisible) + len(level.spikes) + \
                len(level.falling) + len(level.crushers) + 1  # +door
        drawn = 0

        def blit_world(img, wx, wy):
            nonlocal drawn
            sx, sy = cam.world_to_screen(wx, wy)
            if cam.zoom != 1.0:
                img2 = pygame.transform.smoothscale(
                    img, (int(img.get_width()*cam.zoom), int(img.get_height()*cam.zoom)))
            else:
                img2 = img
            surface.blit(img2, (int(sx - vp.x) + vp.x, int(sy - vp.y) + vp.y))
            drawn += 1

        # ground blocks
        for r in level.solids:
            if vis.colliderect(r):
                img = blocks[(r.x//TILE) % len(blocks)]
                blit_world(img, r.x, r.y)
        # invisible blocks (rendered faintly so level is playable)
        for r in level.invisible:
            if vis.colliderect(r):
                img = blocks[2].copy()
                img.set_alpha(70)
                blit_world(img, r.x, r.y)
        # falling floors
        for f in level.falling:
            if vis.colliderect(f['rect']):
                img = blocks[3]
                blit_world(img, f['rect'].x, f['rect'].y)
        # crushers
        for c in level.crushers:
            if vis.colliderect(c['rect']):
                img = blocks[4]
                blit_world(img, c['rect'].x, c['rect'].y)
        # spikes
        for s in level.spikes:
            r = s['rect']
            if vis.colliderect(r):
                if s['revealed']:
                    blit_world(spike_img, r.x, r.y - 10)
                drawn += 1  # count as tile even when hidden
        # door
        target = level.runaway['rect'] if level.runaway else level.door
        if target and vis.colliderect(target):
            blit_world(door_img, target.x, target.y)

        # players
        for p in ([self.player] if isinstance(self.player, Player) else self.player):
            p.draw(surface, cam, draw_counts)

        surface.set_clip(old_clip)
        draw_counts['tiles_drawn'] = draw_counts.get('tiles_drawn', 0) + drawn
        draw_counts['tiles_total'] = draw_counts.get('tiles_total', 0) + total

        # ---- minimap rendering ----
        if show_static:
            _draw_minimap(surface, vp, level, self.player if not isinstance(self.player, list) else self.player[0])

def _draw_parallax(surface, vp, cam):
    # Simple two-layer parallax using camera offset
    for i, col in enumerate([(18,18,30), (28,28,48), (38,38,60)]):
        off = (cam.cx * (0.1 + i*0.05)) % 200
        rect = pygame.Rect(vp.x, vp.y + i*(vp.h//3), vp.w, vp.h//3)
        pygame.draw.rect(surface, col, rect)
        for k in range(-1, vp.w//200 + 2):
            cx = vp.x + k*200 - off
            pygame.draw.circle(surface, (col[0]+8, col[1]+8, col[2]+8),
                               (int(cx), rect.y + 40), 40)

def _draw_minimap(surface, parent_vp, level, player):
    """Small top-down map of the whole level, placed at bottom-center of parent."""
    mw = min(520, parent_vp.w - 40)
    mh = 110
    mx = parent_vp.x + (parent_vp.w - mw) // 2
    my = parent_vp.y + parent_vp.h - mh - 10
    pygame.draw.rect(surface, (10,10,20), (mx, my, mw, mh))
    pygame.draw.rect(surface, (200,200,220), (mx, my, mw, mh), 2)
    sx = mw / level.w_px
    sy = mh / level.h_px
    for r in level.solids:
        pygame.draw.rect(surface, (90,90,120),
                         (mx + r.x*sx, my + r.y*sy, max(1, TILE*sx), max(1, TILE*sy)))
    if level.door:
        pygame.draw.rect(surface, (230,200,80),
                         (mx + level.door.x*sx, my + level.door.y*sy, 4, 4))
    if isinstance(player, Player):
        pygame.draw.circle(surface, player.color,
                           (int(mx + player.rect.centerx*sx), int(my + player.rect.centery*sy)), 4)

# ----------------------------------------------------------------------------
# Leaderboard
# ----------------------------------------------------------------------------
LEADERBOARD_FILE = "leaderboard.txt"
def load_leaderboard():
    if not os.path.exists(LEADERBOARD_FILE):
        return []
    out = []
    try:
        with open(LEADERBOARD_FILE, "r") as f:
            for line in f:
                parts = line.strip().split(",")
                if len(parts) == 2:
                    out.append((float(parts[1]), parts[0]))
    except Exception:
        pass
    return sorted(out)[:5]

def save_score(name, seconds):
    board = load_leaderboard()
    board.append((seconds, name))
    board = sorted(board)[:5]
    with open(LEADERBOARD_FILE, "w") as f:
        for t, n in board:
            f.write(f"{n},{t}\n")

# ----------------------------------------------------------------------------
# Game state / main gameplay class
# ----------------------------------------------------------------------------
class Gameplay:
    def __init__(self, two_player):
        self.two_player = two_player
        self.level_index = 0
        self.level = Level(LEVELS[0], two_player=two_player)
        self.cameras = []
        self.players = []
        self.timer = 0.0
        self.total_deaths = 0
        self.screen_flipped = False
        self._build_level()

    def _build_level(self):
        self.level = Level(LEVELS[self.level_index], two_player=self.two_player)
        self.players = []
        spawns = self.level.spawns[:]
        # Single player: blue. Two player: blue + red
        if self.two_player and len(spawns) >= 2:
            p1_spawn, p2_spawn = spawns[0], spawns[1]
        else:
            p1_spawn = spawns[0]
            p2_spawn = pygame.Rect(TILE*2, TILE, TILE, TILE)
        if self.two_player:
            p1 = Player(p1_spawn.x, p1_spawn.y, (60,120,220),
                        {'left':pygame.K_a,'right':pygame.K_d,'jump':pygame.K_w},
                        blue_stand, blue_run, blue_jump)
            p2 = Player(p2_spawn.x, p2_spawn.y, (220,60,60),
                        {'left':pygame.K_LEFT,'right':pygame.K_RIGHT,'jump':pygame.K_UP},
                        red_stand, red_run, red_jump)
            self.players = [p1, p2]
        else:
            p1 = Player(p1_spawn.x, p1_spawn.y, (60,120,220),
                        {'left':pygame.K_a,'right':pygame.K_d,'jump':pygame.K_w},
                        blue_stand, blue_run, blue_jump)
            self.players = [p1]

        # cameras
        if self.two_player:
            half = width // 2
            c1 = Camera(self.level.w_px, self.level.h_px, half, height)
            c2 = Camera(self.level.w_px, self.level.h_px, half, height)
            # viewports: 0..half, half..width
            self.viewports = [
                Viewport(pygame.Rect(0, 0, half, height), c1, self.players[0]),
                Viewport(pygame.Rect(half, 0, half, height), c2, self.players[1]),
            ]
        else:
            c1 = Camera(self.level.w_px, self.level.h_px, width, height)
            self.viewports = [Viewport(pygame.Rect(0, 0, width, height), c1, self.players[0])]

        self.winner = None
        self.timer = 0.0
        self.screen_flipped = False

    def handle_event(self, event):
        if event.type == pygame.USEREVENT:
            if event.dict.get('code') == 'screenflip':
                self.screen_flipped = True
                self._flip_timer = 60
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_r:
                self.total_deaths += sum(p.deaths for p in self.players)
                self._build_level()
            elif event.key == pygame.K_ESCAPE:
                return "home"

    def update(self):
        self.timer += 1/60.0
        for vp in self.viewports:
            # camera target = player center
            p = vp.player
            vp.camera.update(p.rect.centerx, p.rect.centery, smoothing=0.15)

        # screen flip timer
        if self.screen_flipped:
            self._flip_timer -= 1
            if self._flip_timer <= 0:
                self.screen_flipped = False

        # update each player
        keys = pygame.key.get_pressed()
        for i, p in enumerate(self.players):
            if self.winner is not None: break
            res = p.update(keys, self.level.solids, self.level.trap_rects, self.level.invisible_rects)
            if res == "respawn":
                spawn = self.level.spawns[min(i, len(self.level.spawns)-1)]
                p.rect.topleft = spawn.topleft
                p.vel_y = 0; p.on_ground = False; p.reverse_gravity = False
                self.total_deaths += 1
            win = self.level.update_traps(p, self.screen_flipped)
            if win == "win":
                self.winner = i
                if snd_door: snd_door.play()
                save_score("PLAYER1" if i == 0 else "PLAYER2", self.timer)
                break

    def draw(self, surface):
        surface.fill((0,0,0))
        counts = {}
        # viewports first
        for vp in self.viewports:
            vp.draw(surface, self.level, counts, show_static=False)

        # screen flip effect (just flip the whole display surface copy)
        if self.screen_flipped:
            tmp = surface.copy()
            pygame.transform.flip(tmp, True, False, surface)

        # minimap between two screens at bottom (2p) or inside single view (1p)
        if self.two_player:
            mid_x = width//2
            _draw_minimap_center(surface, self.level, self.players,
                                 pygame.Rect(0, 0, width, height), counts)
        else:
            _draw_minimap_center(surface, self.level, self.players,
                                 self.viewports[0].rect, counts)

        # HUD
        _draw_hud(surface, self, counts)

        # winner overlay
        if self.winner is not None:
            msg = f"PLAYER {self.winner+1} WINS!  time {self.timer:.2f}s"
            txt = BIG_FONT.render(msg, True, (255,255,120))
            surface.blit(txt, (width//2 - txt.get_width()//2, height//2 - txt.get_height()//2))
            sub = FONT.render("R to restart, ESC for home", True, (220,220,220))
            surface.blit(sub, (width//2 - sub.get_width()//2, height//2 + 50))

        pygame.display.flip()
        return counts

def _draw_minimap_center(surface, level, players, parent, counts):
    mw = 620 if parent.w > 1000 else 400
    mh = 140
    mx = parent.x + (parent.w - mw)//2
    my = parent.y + parent.h - mh - 12
    pygame.draw.rect(surface, (8,8,16), (mx, my, mw, mh))
    pygame.draw.rect(surface, (220,220,255), (mx, my, mw, mh), 2)
    label = SMALL_FONT.render("MINIMAP", True, (220,220,255))
    surface.blit(label, (mx+6, my+2))
    sx = mw / level.w_px
    sy = mh / level.h_px
    for r in level.solids:
        pygame.draw.rect(surface, (80,80,120),
                         (mx + r.x*sx, my + r.y*sy, max(1, TILE*sx), max(1, TILE*sy)))
    if level.door:
        pygame.draw.rect(surface, (240,220,80),
                         (mx + level.door.x*sx, my + level.door.y*sy, 5, 5))
    if level.runaway:
        rr = level.runaway['rect']
        pygame.draw.rect(surface, (240,180,60),
                         (mx + rr.x*sx, my + rr.y*sy, 5, 5))
    for p in players:
        pygame.draw.circle(surface, p.color,
                           (int(mx + p.rect.centerx*sx), int(my + p.rect.centery*sy)), 4)

def _draw_hud(surface, gp, counts):
    # buttons
    surface.blit(btn4, btn4_rect)
    surface.blit(btn5, btn5_rect)
    y = 10
    hud = [
        f"Level {gp.level_index+1}/{len(LEVELS)}  mode={'2P' if gp.two_player else '1P'}",
        f"Deaths: {gp.total_deaths + sum(p.deaths for p in gp.players)}",
        f"Time: {gp.timer:.2f}s",
        f"Tiles drawn: {counts.get('tiles_drawn',0)} / {counts.get('tiles_total',0)}",
        f"Sprites: {counts.get('sprites',0)}",
    ]
    for line in hud:
        txt = SMALL_FONT.render(line, True, (255,255,255))
        surface.blit(txt, (10, y))
        y += 20
    board = load_leaderboard()
    if board:
        txt = SMALL_FONT.render("Leaderboard:", True, (255,240,120))
        surface.blit(txt, (10, y)); y += 18
        for t, n in board:
            txt = SMALL_FONT.render(f"  {n}  {t:.2f}s", True, (220,220,220))
            surface.blit(txt, (10, y)); y += 16

# ----------------------------------------------------------------------------
# Level editor
# ----------------------------------------------------------------------------
class Editor:
    TILES = ['#','=','^','F','R','C','I','V','K','X','@','P','D','.']
    def __init__(self):
        self.layout = [list(r) for r in LEVELS[0]]
        self.rows = len(self.layout); self.cols = len(self.layout[0])
        self.brush = '#'
        self.camera = Camera(self.cols*TILE, self.rows*TILE, width, height)
        self.grid_on = True
        self.msg = "Editor — 1..5 select, S save, L load, ESC play"

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return "play"
            if event.key == pygame.K_s:
                self.save(); return None
            if event.key == pygame.K_l:
                self.load(); return None
            if event.key == pygame.K_g:
                self.grid_on = not self.grid_on
            keymap = {
                pygame.K_1:'#', pygame.K_2:'=', pygame.K_3:'^', pygame.K_4:'F',
                pygame.K_5:'R', pygame.K_6:'D', pygame.K_7:'@', pygame.K_8:'C',
                pygame.K_9:'I', pygame.K_0:'K', pygame.K_f:'V', pygame.K_c:'X',
                pygame.K_x:'P',
            }
            if event.key in keymap:
                self.brush = keymap[event.key]
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos
            wx, wy = self.camera.cx + (mx - width/2), self.camera.cy + (my - height/2)
            c = int(wx // TILE); r = int(wy // TILE)
            if 0 <= r < self.rows and 0 <= c < self.cols:
                self.layout[r][c] = self.brush
        return None

    def update(self):
        keys = pygame.key.get_pressed()
        sp = 6
        if keys[pygame.K_a]: self.camera.cx -= sp
        if keys[pygame.K_d]: self.camera.cx += sp
        if keys[pygame.K_w]: self.camera.cy -= sp
        if keys[pygame.K_s]: self.camera.cy += sp

    def save(self):
        with open("level_editor.txt", "w") as f:
            for row in self.layout:
                f.write("".join(row) + "\n")
        self.msg = "Saved to level_editor.txt"

    def load(self):
        if os.path.exists("level_editor.txt"):
            with open("level_editor.txt") as f:
                lines = [l.rstrip("\n") for l in f if l.strip()]
            if lines:
                self.layout = [list(l) for l in lines]
                self.rows = len(self.layout); self.cols = len(self.layout[0])
                self.camera = Camera(self.cols*TILE, self.rows*TILE, width, height)
                self.msg = "Loaded level_editor.txt"

    def draw(self, surface):
        surface.fill((20,20,30))
        for r in range(self.rows):
            for c in range(self.cols):
                ch = self.layout[r][c]
                wx, wy = c*TILE, r*TILE
                sx, sy = self.camera.world_to_screen(wx, wy)
                if -TILE < sx < width+TILE and -TILE < sy < height+TILE:
                    rect = pygame.Rect(int(sx), int(sy), TILE, TILE)
                    if ch == '#': pygame.draw.rect(surface, (100,100,120), rect)
                    elif ch == '=': pygame.draw.rect(surface, (80,120,80), rect)
                    elif ch == '^': surface.blit(spike_img, rect)
                    elif ch == 'D': surface.blit(door_img, rect)
                    elif ch == 'F': pygame.draw.rect(surface, (150,120,60), rect)
                    elif ch == 'R': pygame.draw.rect(surface, (180,140,60), rect)
                    elif ch == 'C': pygame.draw.rect(surface, (120,60,60), rect)
                    elif ch == 'I': pygame.draw.rect(surface, (60,60,60), rect, 1)
                    elif ch == 'V': pygame.draw.rect(surface, (60,120,120), rect, 1)
                    elif ch == 'K': pygame.draw.rect(surface, (200,200,60), rect, 1)
                    elif ch == 'X': pygame.draw.rect(surface, (200,60,200), rect, 1)
                    elif ch in '@P': pygame.draw.circle(surface, (60,120,220),
                                                        rect.center, TILE//3)
                    if self.grid_on:
                        pygame.draw.rect(surface, (40,40,60), rect, 1)
        txt = SMALL_FONT.render(self.msg + f"  Brush={self.brush}", True, (255,255,200))
        surface.blit(txt, (10, 10))
        pygame.display.flip()

# ----------------------------------------------------------------------------
# Main loop
# ----------------------------------------------------------------------------
def main():
    running = True
    game_state = "home_page"
    game_mode = "none"
    home_btn_click = False
    game_btn_click = False
    gameplay = None
    editor = None

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if game_state == "home_page":
                    if btn1_rect.collidepoint(event.pos) or \
                       btn2_rect.collidepoint(event.pos) or \
                       btn3_rect.collidepoint(event.pos) or \
                       btn4_rect.collidepoint(event.pos):
                        home_btn_click = True
                elif game_state == "game_page":
                    if btn4_rect.collidepoint(event.pos) or btn5_rect.collidepoint(event.pos):
                        game_btn_click = True
            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                if game_state == "home_page" and home_btn_click:
                    if btn1_rect.collidepoint(event.pos):
                        game_mode = "player1"
                        gameplay = Gameplay(False)
                        game_state = "game_page"
                    elif btn2_rect.collidepoint(event.pos):
                        game_mode = "player2"
                        gameplay = Gameplay(True)
                        game_state = "game_page"
                    elif btn3_rect.collidepoint(event.pos) or btn4_rect.collidepoint(event.pos):
                        running = False
                    home_btn_click = False
                elif game_state == "game_page" and game_btn_click:
                    if btn4_rect.collidepoint(event.pos):
                        running = False
                    elif btn5_rect.collidepoint(event.pos):
                        game_state = "home_page"
                        gameplay = None
                    game_btn_click = False

            # gameplay / editor events
            if game_state == "game_page" and gameplay:
                res = gameplay.handle_event(event)
                if res == "home":
                    game_state = "home_page"; gameplay = None
                if event.type == pygame.KEYDOWN and event.key == pygame.K_e:
                    editor = Editor(); game_state = "editor"
            if game_state == "editor" and editor:
                res = editor.handle_event(event)
                if res == "play":
                    LEVELS[0] = ["".join(r) for r in editor.layout]
                    gameplay = Gameplay(game_mode == "player2")
                    game_state = "game_page"

        # ---------- update ----------
        if game_state == "game_page" and gameplay:
            gameplay.update()
        elif game_state == "editor" and editor:
            editor.update()

        # ---------- draw ----------
        if game_state == "home_page":
            screen.blit(h_bg, (0, 0))
            screen.blit(btn1, btn1_rect)
            screen.blit(btn2, btn2_rect)
            screen.blit(btn3, btn3_rect)
            screen.blit(btn4, btn4_rect)
            pygame.display.flip()
        elif game_state == "game_page" and gameplay:
            gameplay.draw(screen)
        elif game_state == "editor" and editor:
            editor.draw(screen)

        clock.tick(60)

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
