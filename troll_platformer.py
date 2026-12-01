"""
TROLL PLATFORMER — Level Devil-style
Single-file Pygame project.

Controls
--------
Player 1 (blue): A/D move, W or SPACE jump
Player 2 (red): LEFT/RIGHT move, UP jump
E: toggle level editor (editor uses mouse + 1..8 tile/trap keys)
F5: save current edited level to levels_saved.txt
F9: load levels_saved.txt
R: restart level; N: next level; ESC: return to menu
M: toggle minimap in single-player

Map legend (ASCII text maps)
----------------------------
# solid tile     ^ spike       F falling floor
H hidden spike   D exit door   C fake checkpoint
G crusher zone   I invisible block
V reverse-gravity trigger     S screen-flip trigger
. empty space

The eight maps are text strings embedded in this one Python file. They are
parsed into tile grids at startup. F5/F9 optionally save/load plain text maps.
"""

import os
import math
import pygame

pygame.init()
try:
    if pygame.mixer.get_init() is None:
        pygame.mixer.init()
except pygame.error:
    pass

# ---------------------------------------------------------------------------
# DISPLAY / GENERAL SETTINGS
# ---------------------------------------------------------------------------
WIDTH, HEIGHT = 1500, 800
FPS = 60
TILE = 48
PLAYER_W, PLAYER_H = 34, 44
GRAVITY = 1900.0
JUMP_SPEED = 690.0
MOVE_SPEED = 330.0
COYOTE_TIME = 0.11
JUMP_BUFFER = 0.12
LEVEL_COUNT = 8

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Troll Platformer")
clock = pygame.time.Clock()

FONT = pygame.font.SysFont("consolas", 20)
SMALL = pygame.font.SysFont("consolas", 14)
BIG = pygame.font.SysFont("consolas", 42, bold=True)

# ---------------------------------------------------------------------------
# ASSET LOADING — retains the names and folders from your original project.
# If an image or sound is missing, the game uses a simple fallback instead
# of crashing. Keep the assets beside this file in the paths below.
# ---------------------------------------------------------------------------
def load_image(path, size=None, alpha=True, fallback_color=(220, 80, 180)):
    try:
        img = pygame.image.load(path)
        img = img.convert_alpha() if alpha else img.convert()
        if size:
            img = pygame.transform.smoothscale(img, size)
        return img
    except (pygame.error, FileNotFoundError):
        surf = pygame.Surface(size or (TILE, TILE), pygame.SRCALPHA)
        surf.fill(fallback_color)
        pygame.draw.rect(surf, (30, 30, 30), surf.get_rect(), 2)
        return surf

def load_sound(path):
    try:
        return pygame.mixer.Sound(path)
    except (pygame.error, FileNotFoundError):
        return None

home_bg = load_image("home_bg.jpeg", (WIDTH, HEIGHT), alpha=False, fallback_color=(30, 35, 65))
single_btn = load_image("single_btn.jpg", (375, 120), alpha=False, fallback_color=(30, 110, 220))
double_btn = load_image("double_btn.jpg", (375, 120), alpha=False, fallback_color=(190, 45, 65))
quit_btn = load_image("quit_btn.jpg", (375, 120), alpha=False, fallback_color=(70, 70, 70))
close_btn = load_image("close_btn.jpg", (82, 50), alpha=False, fallback_color=(180, 40, 40))
home_btn = load_image("home_btn.jpg", (150, 50), alpha=False, fallback_color=(30, 100, 180))
door_image = load_image("door.png", (TILE, TILE * 2), fallback_color=(230, 190, 40))

blue_standing = load_image("sprites/blue-run/tile1.png", (PLAYER_W, PLAYER_H))
red_standing = load_image("sprites/red-run/tile1.png", (PLAYER_W, PLAYER_H), fallback_color=(220, 55, 55))
blue_run = [load_image(f"sprites/blue-run/tile{i}.png", (PLAYER_W, PLAYER_H)) for i in range(2, 8)]
red_run = [load_image(f"sprites/red-run/tile{i}.png", (PLAYER_W, PLAYER_H), fallback_color=(220, 55, 55)) for i in range(2, 8)]
blue_jump = [load_image(f"sprites/blue-jump/tile{i}.png", (PLAYER_W, PLAYER_H)) for i in range(1, 6)]
red_jump = [load_image(f"sprites/red-jump/tile{i}.png", (PLAYER_W, PLAYER_H), fallback_color=(220, 55, 55)) for i in range(1, 6)]
block_images = [load_image(f"sprites/blocks/tile{i}.png", (TILE, TILE), fallback_color=(80 + i*12, 100, 130)) for i in range(1, 6)]

# The sound filenames are the ones documented in your original file.
sounds = {
    "jump": load_sound("jump.mp3"),
    "death": load_sound("explosion.wav"),
    "door": load_sound("entered_door.wav"),
    "footstep": load_sound("footstep.mp3"),
}
try:
    pygame.mixer.music.load("homepage_bg_music.wav")
    pygame.mixer.music.set_volume(0.35)
    pygame.mixer.music.play(-1)
except (pygame.error, FileNotFoundError):
    pass

def play_sound(name):
    snd = sounds.get(name)
    if snd:
        snd.play()

# ---------------------------------------------------------------------------
# EIGHT LEVELS IN PLAIN-TEXT TILE-MAP FORMAT.
# Each row is a string. Rows are padded to the same width by parse_map().
# ---------------------------------------------------------------------------
LEVEL_TEXTS = [
[
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"##########....####....########....####....###############################D.....",
],
[
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"########....####....F....####....####....^^^^....#########################D.....",
],
[
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"########....####....H....####....^^^^....####....#########################D.....",
],
[
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"########....####....C....####....####....^^^^....#########################D.....",
],
[
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"########....####....G....####....####....^^^^....#########################D.....",
],
[
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"########....####....I....####....V....####....############################D.....",
],
[
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"########....####....S....####....^^^^....####....#########################D.....",
],
[
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"................................................................................",
"########....####....F....H....C....G....I....V....S....^^^^....############D.....",
],
]

def parse_map(rows):
    width = max(len(row) for row in rows)
    return [list(row.ljust(width, ".")) for row in rows]

LEVELS = [parse_map(rows) for rows in LEVEL_TEXTS]

# ---------------------------------------------------------------------------
# CAMERA: explicit world-to-screen transform, dead-zone, smoothing and zoom.
# Camera position is the world coordinate at the centre of the viewport.
# screen_x = (world_x - camera_x) * zoom + viewport_centre_x
# ---------------------------------------------------------------------------
class Camera:
    def __init__(self, viewport):
        self.viewport = pygame.Rect(viewport)
        self.x = 0.0
        self.y = 0.0
        self.zoom = 1.0
        self.dead_zone = pygame.Rect(0, 0, 150, 100)
        self.initialized = False

    def follow(self, target_rect, dt, world_width, world_height):
        cx, cy = target_rect.center
        if not self.initialized:
            self.x, self.y = cx, cy
            self.initialized = True
        # Dead-zone is expressed around the camera's viewport centre.
        dz_world_w = self.dead_zone.width / self.zoom
        dz_world_h = self.dead_zone.height / self.zoom
        left, right = self.x - dz_world_w/2, self.x + dz_world_w/2
        top, bottom = self.y - dz_world_h/2, self.y + dz_world_h/2
        if cx < left: self.x -= (left - cx)
        elif cx > right: self.x += (cx - right)
        if cy < top: self.y -= (top - cy)
        elif cy > bottom: self.y += (cy - bottom)
        # Exponential smoothing gives frame-rate independent easing.
        smooth = 1.0 - math.exp(-7.0 * dt)
        self.x += (cx - self.x) * smooth * 0.12
        self.y += (cy - self.y) * smooth * 0.12
        half_w = self.viewport.width / (2 * self.zoom)
        half_h = self.viewport.height / (2 * self.zoom)
        self.x = max(half_w, min(world_width - half_w, self.x))
        self.y = max(half_h, min(world_height - half_h, self.y))

    def world_to_screen(self, pos):
        vx, vy = self.viewport.center
        sx = (pos[0] - self.x) * self.zoom + vx
        sy = (pos[1] - self.y) * self.zoom + vy
        return round(sx), round(sy)

    def world_rect_to_screen(self, rect):
        x, y = self.world_to_screen(rect.topleft)
        return pygame.Rect(x, y, max(1, round(rect.width*self.zoom)), max(1, round(rect.height*self.zoom)))

# ---------------------------------------------------------------------------
# WORLD / PLAYER
# ---------------------------------------------------------------------------
class Player:
    def __init__(self, color, spawn, controls):
        self.color = color
        self.spawn = spawn
        self.controls = controls
        self.rect = pygame.Rect(spawn[0], spawn[1], PLAYER_W, PLAYER_H)
        self.vx = 0.0
        self.vy = 0.0
        self.facing = 1
        self.on_ground = False
        self.coyote = 0.0
        self.jump_buffer = 0.0
        self.anim_time = 0.0
        self.deaths = 0
        self.won = False
        self.reverse_gravity = False
        self.screen_flipped = False
        self.checkpoint = spawn
        self.spawn_time = 0.0

    def reset(self, count_death=False):
        if count_death:
            self.deaths += 1
            play_sound("death")
        self.rect.topleft = self.checkpoint
        self.vx = self.vy = 0.0
        self.on_ground = False
        self.coyote = 0
        self.jump_buffer = 0
        self.won = False
        self.reverse_gravity = False
        self.screen_flipped = False

    def update(self, keys, dt, world, elapsed):
        if self.won:
            return
        left, right, jump = self.controls
        move = int(keys[right]) - int(keys[left])
        self.vx = move * MOVE_SPEED
        if move:
            self.facing = 1 if move > 0 else -1
            self.anim_time += dt
        else:
            self.anim_time = 0
        if keys[jump]:
            self.jump_buffer = JUMP_BUFFER
        else:
            self.jump_buffer = max(0, self.jump_buffer-dt)

        if self.on_ground:
            self.coyote = COYOTE_TIME
        else:
            self.coyote = max(0, self.coyote-dt)

        gravity_sign = -1 if self.reverse_gravity else 1
        if self.jump_buffer > 0 and (self.on_ground or self.coyote > 0):
            self.vy = -JUMP_SPEED * gravity_sign
            self.jump_buffer = 0
            self.coyote = 0
            self.on_ground = False
            play_sound("jump")
        # Variable-height jump: releasing jump cuts upward velocity.
        if not keys[jump] and self.vy * gravity_sign < -180:
            self.vy *= 0.88
        self.vy += GRAVITY * gravity_sign * dt
        self.vy = max(-1000, min(1000, self.vy))

        self.rect.x += round(self.vx * dt)
        self._collide(world, axis="x")
        self.rect.y += round(self.vy * dt)
        self.on_ground = False
        self._collide(world, axis="y")

        self._check_traps(world, elapsed)
        # Check the exit's current (possibly moved) world position every frame.
        moving_door = pygame.Rect(world.door_x, world.door_y-TILE, TILE, TILE*2)
        if self.rect.colliderect(moving_door) and not self.won:
            self.won = True
            play_sound("door")

        if self.rect.top > world.pixel_height + 250 or self.rect.bottom < -250:
            self.reset(count_death=True)

    def _collide(self, world, axis):
        for tile_rect, char, tx, ty in world.nearby_solid_rects(self.rect):
            if char == "I" and not world.invisible_revealed:
                continue
            if axis == "x" and self.rect.colliderect(tile_rect):
                if self.vx > 0: self.rect.right = tile_rect.left
                elif self.vx < 0: self.rect.left = tile_rect.right
                self.vx = 0
            elif axis == "y" and self.rect.colliderect(tile_rect):
                if self.vy > 0:
                    self.rect.bottom = tile_rect.top
                    self.on_ground = True
                elif self.vy < 0:
                    self.rect.top = tile_rect.bottom
                self.vy = 0

    def _check_traps(self, world, elapsed):
        for char, tx, ty in world.nearby_traps(self.rect):
            # Trap markers are usually embedded in the floor row. Their active
            # area therefore extends upward into the space where the player stands.
            trap_rect = pygame.Rect(tx*TILE, ty*TILE-30, TILE, TILE+30)
            standing_on_marker = (self.rect.right > tx*TILE and self.rect.left < (tx+1)*TILE
                                  and abs(self.rect.bottom - ty*TILE) <= 5)
            touching = self.rect.colliderect(trap_rect)
            if char == "^" and touching:
                self.reset(count_death=True)
            elif char == "H" and touching and world.triggered:
                self.reset(count_death=True)
            elif char == "F" and standing_on_marker and elapsed-world.start_time > 0.15:
                world.falling_tiles.add((tx, ty))
            elif char == "C" and (touching or standing_on_marker):
                # Fake checkpoint: briefly appears to save, then resets player.
                if (tx, ty) not in world.triggered_tiles:
                    world.triggered_tiles.add((tx, ty))
                    self.reset(count_death=True)
            elif char == "G" and (touching or standing_on_marker):
                world.crusher_active.add((tx, ty))
                self.reset(count_death=True)
            elif char == "I" and (touching or standing_on_marker):
                world.invisible_revealed = True
            elif char == "V" and (touching or standing_on_marker):
                self.reverse_gravity = True
            elif char == "S" and (touching or standing_on_marker):
                self.screen_flipped = True
            elif char == "D":
                moving_door = pygame.Rect(world.door_x, world.door_y-TILE, TILE, TILE*2)
                if self.rect.colliderect(moving_door):
                    self.won = True
                    play_sound("door")

    def image(self):
        if self.color == "blue":
            standing, run_frames, jump_frames = blue_standing, blue_run, blue_jump
        else:
            standing, run_frames, jump_frames = red_standing, red_run, red_jump
        if not self.on_ground and jump_frames:
            idx = min(len(jump_frames)-1, int(self.anim_time*12) % len(jump_frames))
            img = jump_frames[idx]
        elif abs(self.vx) > 1 and run_frames:
            idx = int(self.anim_time*12) % len(run_frames)
            img = run_frames[idx]
        else:
            img = standing
        # Mirror sprite when facing left; screen-flip trap mirrors it too.
        flip = (self.facing < 0) ^ self.screen_flipped
        return pygame.transform.flip(img, flip, False)

class World:
    def __init__(self, level_index):
        self.level_index = level_index
        self.grid = [row[:] for row in LEVELS[level_index]]
        self.cols = len(self.grid[0])
        self.rows = len(self.grid)
        self.pixel_width = self.cols*TILE
        self.pixel_height = self.rows*TILE
        self.start_time = 0.0
        self.falling_tiles = set()
        self.triggered_tiles = set()
        self.crusher_active = set()
        self.invisible_revealed = False
        self.triggered = False
        door_cell = next(((x, y) for y, row in enumerate(self.grid) for x, c in enumerate(row) if c == "D"), (self.cols-3, self.rows-2))
        self.door_x = door_cell[0]*TILE
        self.door_y = door_cell[1]*TILE
        self.door_fled = False

    def tile_at(self, tx, ty):
        if 0 <= ty < self.rows and 0 <= tx < self.cols:
            return self.grid[ty][tx]
        return "."

    def nearby_solid_rects(self, rect):
        x0 = max(0, rect.left//TILE-1); x1 = min(self.cols-1, rect.right//TILE+1)
        y0 = max(0, rect.top//TILE-1); y1 = min(self.rows-1, rect.bottom//TILE+1)
        for ty in range(y0, y1+1):
            for tx in range(x0, x1+1):
                c = self.grid[ty][tx]
                if c == "#" or (c == "F" and (tx,ty) not in self.falling_tiles) or (c == "I" and self.invisible_revealed):
                    yield pygame.Rect(tx*TILE, ty*TILE, TILE, TILE), c, tx, ty

    def nearby_traps(self, rect):
        x0 = max(0, rect.left//TILE-1); x1 = min(self.cols-1, rect.right//TILE+1)
        y0 = max(0, rect.top//TILE-1); y1 = min(self.rows-1, rect.bottom//TILE+1)
        for ty in range(y0, y1+1):
            for tx in range(x0, x1+1):
                c = self.grid[ty][tx]
                if c in "^HF CGIVSD".replace(" ", ""):
                    yield c, tx, ty

    def draw(self, target, camera, elapsed, editor=False):
        # Culling: calculate only the tile coordinates covered by this viewport.
        half_w = camera.viewport.width/(2*camera.zoom)
        half_h = camera.viewport.height/(2*camera.zoom)
        min_x = max(0, int((camera.x-half_w)//TILE)-1)
        max_x = min(self.cols-1, int((camera.x+half_w)//TILE)+1)
        min_y = max(0, int((camera.y-half_h)//TILE)-1)
        max_y = min(self.rows-1, int((camera.y+half_h)//TILE)+1)
        drawn = 0
        target.set_clip(camera.viewport)
        pygame.draw.rect(target, (117, 184, 220), camera.viewport)
        # Distant parallax bands.
        for i in range(5):
            px = int((i*420 - camera.x*0.18) % (camera.viewport.width+500))-250
            pygame.draw.circle(target, (145, 205, 230), (camera.viewport.left+px, camera.viewport.top+85+(i%2)*35), 45)
        for ty in range(min_y, max_y+1):
            for tx in range(min_x, max_x+1):
                char = self.grid[ty][tx]
                if char == "." or (char == "F" and (tx,ty) in self.falling_tiles):
                    continue
                world_rect = pygame.Rect(tx*TILE, ty*TILE, TILE, TILE)
                sr = camera.world_rect_to_screen(world_rect)
                drawn += 1
                if char == "#":
                    target.blit(pygame.transform.scale(block_images[(tx+ty)%len(block_images)], sr.size), sr)
                elif char == "F":
                    pygame.draw.rect(target, (190, 125, 45), sr)
                    pygame.draw.line(target, (70, 45, 20), sr.topleft, sr.bottomright, 3)
                elif char == "^" or (char == "H" and self.triggered):
                    pygame.draw.polygon(target, (220, 35, 45), [sr.bottomleft, sr.midtop, sr.bottomright])
                elif char == "H":
                    pygame.draw.rect(target, (90, 100, 110), sr, 2)
                elif char == "C":
                    pygame.draw.rect(target, (50, 190, 100), sr, 3)
                    pygame.draw.circle(target, (240, 230, 80), sr.center, 7)
                elif char == "G":
                    crusher_y = sr.y + (int(abs(math.sin(elapsed*3))*20) if (tx,ty) in self.crusher_active else 0)
                    pygame.draw.rect(target, (75, 75, 85), (sr.x, crusher_y, sr.width, sr.height))
                    pygame.draw.line(target, (220, 45, 45), (sr.left, crusher_y+sr.height), (sr.right, crusher_y+sr.height), 4)
                elif char == "I":
                    if self.invisible_revealed:
                        pygame.draw.rect(target, (160, 70, 210), sr)
                elif char == "V":
                    pygame.draw.circle(target, (150, 50, 220), sr.center, max(8, sr.width//3))
                    label = SMALL.render("G", True, (255,255,255)); target.blit(label, label.get_rect(center=sr.center))
                elif char == "S":
                    pygame.draw.rect(target, (35, 35, 35), sr, 3)
                    label = SMALL.render("FLIP", True, (255,255,255)); target.blit(label, label.get_rect(center=sr.center))
                elif char == "D":
                    pass  # the moving door is drawn once below
        door_screen = camera.world_to_screen((self.door_x, self.door_y-TILE))
        door_size = (max(1, round(TILE*camera.zoom)), max(1, round(TILE*2*camera.zoom)))
        door_rect = pygame.Rect(door_screen, door_size)
        if camera.viewport.colliderect(door_rect):
            target.blit(pygame.transform.scale(door_image, door_size), door_rect)
            drawn += 1
        target.set_clip(None)
        return drawn, self.cols*self.rows

# ---------------------------------------------------------------------------
# LEVEL EDITOR — click a tile in the main game viewport to paint it.
# ---------------------------------------------------------------------------
EDITOR_TILES = ["#", ".", "^", "F", "H", "D", "C", "G", "I", "V", "S"]
editor_index = 0
editor_enabled = False

def save_level(world):
    try:
        with open("levels_saved.txt", "w", encoding="utf-8") as f:
            f.write(f"LEVEL {world.level_index+1}\n")
            for row in world.grid:
                f.write("".join(row) + "\n")
        return True
    except OSError:
        return False

def load_saved_level(world):
    try:
        with open("levels_saved.txt", "r", encoding="utf-8") as f:
            lines = [line.rstrip("\n") for line in f]
        rows = [line for line in lines if line and not line.startswith("LEVEL ")]
        if rows:
            world.grid = parse_map(rows)
            world.rows, world.cols = len(world.grid), len(world.grid[0])
            world.pixel_width, world.pixel_height = world.cols*TILE, world.rows*TILE
            return True
    except OSError:
        pass
    return False

def editor_paint(world, camera, mouse_pos):
    if not camera.viewport.collidepoint(mouse_pos):
        return
    wx = camera.x + (mouse_pos[0]-camera.viewport.centerx)/camera.zoom
    wy = camera.y + (mouse_pos[1]-camera.viewport.centery)/camera.zoom
    tx, ty = int(wx//TILE), int(wy//TILE)
    if 0 <= ty < world.rows and 0 <= tx < world.cols:
        world.grid[ty][tx] = EDITOR_TILES[editor_index]
        if EDITOR_TILES[editor_index] == "D":
            world.door_x, world.door_y = tx*TILE, ty*TILE

# ---------------------------------------------------------------------------
# GAME SETUP / HUD
# ---------------------------------------------------------------------------
def make_players():
    p1 = Player("blue", (TILE*2, TILE*10-PLAYER_H), (pygame.K_a, pygame.K_d, pygame.K_w))
    p2 = Player("red", (TILE*4, TILE*10-PLAYER_H), (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_UP))
    return p1, p2

def draw_player(target, player, camera):
    sr = camera.world_rect_to_screen(player.rect)
    img = pygame.transform.scale(player.image(), sr.size)
    target.blit(img, sr)

def draw_hud(target, players, level_no, elapsed, drawn_total):
    msg = f"LEVEL {level_no+1}/8   TIME {elapsed:05.1f}s"
    target.blit(FONT.render(msg, True, (255,255,255)), (18, 12))
    for i, p in enumerate(players):
        color = (30, 80, 255) if p.color == "blue" else (255, 70, 70)
        target.blit(SMALL.render(f"{p.color.upper()} deaths: {p.deaths}", True, color), (18, 42+i*20))
    target.blit(SMALL.render(f"Tiles drawn / total (view): {drawn_total[0]} / {drawn_total[1]}", True, (255,255,255)), (18, HEIGHT-24))

def draw_minimap(target, world, players, rect):
    pygame.draw.rect(target, (20, 24, 35), rect)
    sx = rect.width/world.pixel_width
    sy = rect.height/world.pixel_height
    scale = min(sx, sy)
    ox = rect.x + (rect.width-world.pixel_width*scale)/2
    oy = rect.y + (rect.height-world.pixel_height*scale)/2
    for ty, row in enumerate(world.grid):
        for tx, c in enumerate(row):
            if c == "#": color=(90,100,120)
            elif c in "^H": color=(220,45,50)
            elif c == "D": color=(240,190,30)
            elif c != ".": color=(180,120,220)
            else: continue
            pygame.draw.rect(target, color, (int(ox+tx*TILE*scale), int(oy+ty*TILE*scale), max(1,int(TILE*scale)), max(1,int(TILE*scale))))
    for p in players:
        color=(40,120,255) if p.color=="blue" else (255,60,60)
        px=ox+p.rect.centerx*scale; py=oy+p.rect.centery*scale
        pygame.draw.circle(target,color,(int(px),int(py)),5)

def draw_menu():
    screen.blit(home_bg, (0,0))
    title = BIG.render("TROLL PLATFORMER", True, (255,255,255))
    screen.blit(title, title.get_rect(center=(WIDTH//2, 170)))
    screen.blit(single_btn, single_btn.get_rect(center=(WIDTH//2, 350)))
    screen.blit(double_btn, double_btn.get_rect(center=(WIDTH//2, 495)))
    screen.blit(quit_btn, quit_btn.get_rect(center=(WIDTH//2, 640)))
    screen.blit(close_btn, close_btn.get_rect(topright=(WIDTH,0)))
    screen.blit(SMALL.render("BLUE: A/D + W     RED: ARROWS     ESC: MENU", True, (255,255,255)), (20, HEIGHT-28))


def record_leaderboard(player, level_no, elapsed):
    """Append a completed run to a small persistent text leaderboard."""
    try:
        with open("leaderboard.txt", "a", encoding="utf-8") as f:
            f.write(f"Level {level_no+1} | {player.color.upper()} | {elapsed:.2f}s | {player.deaths} deaths\n")
    except OSError:
        pass

def read_leaderboard(limit=4):
    try:
        with open("leaderboard.txt", "r", encoding="utf-8") as f:
            rows = [line.strip() for line in f if line.strip()]
        return rows[-limit:][::-1]
    except OSError:
        return []

# ---------------------------------------------------------------------------
# MAIN LOOP
# ---------------------------------------------------------------------------
game_state = "home"
game_mode = "single"
level_index = 0
players = make_players()
world = World(level_index)
cameras = []
game_start_ticks = 0
level_elapsed = 0.0
minimap_single = True
notice = ""
notice_until = 0.0
recorded_winners = set()
running = True

def start_level(index):
    global level_index, world, players, cameras, game_start_ticks, level_elapsed
    level_index = index % LEVEL_COUNT
    recorded_winners.clear()
    world = World(level_index)
    players = make_players()
    cameras = []
    game_start_ticks = pygame.time.get_ticks()
    level_elapsed = 0.0

def set_notice(text):
    global notice, notice_until
    notice = text
    notice_until = pygame.time.get_ticks()/1000 + 2.0

while running:
    dt = min(clock.tick(FPS)/1000.0, 0.033)
    now = pygame.time.get_ticks()/1000.0
    keys = pygame.key.get_pressed()

    # Viewports: two equal player views on top, shared minimap at the bottom.
    if game_mode == "double":
        margin, gap, mini_h = 12, 10, 150
        view_h = HEIGHT - mini_h - 3*margin
        left_view = pygame.Rect(margin, margin, (WIDTH-3*margin-gap)//2, view_h)
        right_view = pygame.Rect(left_view.right+gap, margin, left_view.width, view_h)
        mini_rect = pygame.Rect(WIDTH*0.25, HEIGHT-mini_h-8, WIDTH*0.5, mini_h)
        viewports = [left_view, right_view]
    else:
        viewports = [pygame.Rect(0, 0, WIDTH, HEIGHT)]
        mini_rect = pygame.Rect(WIDTH-310, HEIGHT-170, 290, 145)

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if game_state == "game":
                if event.key == pygame.K_ESCAPE:
                    game_state = "home"
                elif event.key == pygame.K_r:
                    start_level(level_index)
                elif event.key == pygame.K_n:
                    start_level(level_index+1)
                elif event.key == pygame.K_m and game_mode == "single":
                    minimap_single = not minimap_single
                elif event.key in (pygame.K_EQUALS, pygame.K_PLUS, pygame.K_KP_PLUS):
                    for cam in cameras: cam.zoom = min(1.5, cam.zoom + 0.1)
                elif event.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                    for cam in cameras: cam.zoom = max(0.65, cam.zoom - 0.1)
                elif event.key == pygame.K_e:
                    editor_enabled = not editor_enabled
                    set_notice("EDITOR ON" if editor_enabled else "EDITOR OFF")
                elif event.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5, pygame.K_6, pygame.K_7, pygame.K_8, pygame.K_9, pygame.K_0):
                    key_map = {pygame.K_1:0, pygame.K_2:1, pygame.K_3:2, pygame.K_4:3, pygame.K_5:4, pygame.K_6:5, pygame.K_7:6, pygame.K_8:7, pygame.K_9:8, pygame.K_0:9}
                    editor_index = key_map[event.key] % len(EDITOR_TILES)
                    set_notice(f"EDITOR TILE: {EDITOR_TILES[editor_index]}")
                elif event.key == pygame.K_F5 and editor_enabled:
                    set_notice("LEVEL SAVED" if save_level(world) else "SAVE FAILED")
                elif event.key == pygame.K_F9 and editor_enabled:
                    set_notice("LEVEL LOADED" if load_saved_level(world) else "NO SAVED LEVEL")
            elif game_state == "home":
                if event.key == pygame.K_ESCAPE:
                    running = False
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if game_state == "home":
                if single_btn.get_rect(center=(WIDTH//2,350)).collidepoint(event.pos):
                    game_mode = "single"; start_level(0); game_state = "game"
                elif double_btn.get_rect(center=(WIDTH//2,495)).collidepoint(event.pos):
                    game_mode = "double"; start_level(0); game_state = "game"
                elif quit_btn.get_rect(center=(WIDTH//2,640)).collidepoint(event.pos) or close_btn.get_rect(topright=(WIDTH,0)).collidepoint(event.pos):
                    running = False
            elif game_state == "game":
                if home_btn.get_rect(topright=(WIDTH-90,12)).collidepoint(event.pos):
                    game_state = "home"
                elif editor_enabled:
                    editor_paint(world, cameras[0], event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and game_state == "game" and editor_enabled:
            editor_paint(world, cameras[0], event.pos)

    if game_state == "home":
        draw_menu()
    else:
        level_elapsed = (pygame.time.get_ticks()-game_start_ticks)/1000.0
        world.triggered = level_elapsed > 1.5
        active_players = players if game_mode == "double" else players[:1]
        for p in active_players:
            p.update(keys, dt, world, level_elapsed)

        # Runaway exit: on selected levels the door flees once when approached.
        for p in active_players:
            if (level_index in (2, 7) and not world.door_fled and not p.won
                    and abs(p.rect.centerx-world.door_x) < TILE*4):
                world.door_x = min(world.pixel_width-TILE*2, world.door_x+TILE*3)
                world.door_fled = True
        # Update world camera for each player.
        cameras = [Camera(vp) for vp in viewports] if len(cameras) != len(viewports) else cameras
        for i, p in enumerate(active_players):
            cameras[i].follow(p.rect, dt, world.pixel_width, world.pixel_height)

        screen.fill((12, 15, 25))
        tile_stats = []
        for i, p in enumerate(active_players):
            cam = cameras[i]
            drawn, total = world.draw(screen, cam, level_elapsed, editor_enabled)
            tile_stats.append((drawn,total))
            draw_player(screen, p, cam)
            pygame.draw.rect(screen, (230,230,230), cam.viewport, 2)
            label = f"PLAYER {i+1} — {p.color.upper()}"
            screen.blit(FONT.render(label, True, (255,255,255)), (cam.viewport.x+12, cam.viewport.y+38))
        if game_mode == "double":
            # Minimap is the third viewport, centred between the two main views
            # along the bottom of the display.
            draw_minimap(screen, world, active_players, mini_rect)
            pygame.draw.rect(screen, (235,235,235), mini_rect, 2)
            screen.blit(SMALL.render("MINIMAP — WHOLE LEVEL", True, (255,255,255)), (mini_rect.x, mini_rect.y-19))
        elif minimap_single:
            draw_minimap(screen, world, active_players, mini_rect)
            pygame.draw.rect(screen, (235,235,235), mini_rect, 2)

        draw_hud(screen, active_players, level_index, level_elapsed, tile_stats[0])
        screen.blit(home_btn, home_btn.get_rect(topright=(WIDTH-90,12)))
        if editor_enabled:
            info = f"EDITOR ON | selected [{EDITOR_TILES[editor_index]}] | 1-0 choose | click paint | F5 save | F9 load"
            pygame.draw.rect(screen,(15,15,20),(8,HEIGHT-54,WIDTH-16,28))
            screen.blit(SMALL.render(info,True,(255,230,120)),(15,HEIGHT-49))
        if notice and now < notice_until:
            text = FONT.render(notice, True, (255,245,130))
            screen.blit(text, text.get_rect(center=(WIDTH//2, HEIGHT-80)))

        winners = [p for p in active_players if p.won]
        for winner in winners:
            if winner.color not in recorded_winners:
                record_leaderboard(winner, level_index, level_elapsed)
                recorded_winners.add(winner.color)
        # Compact persistent leaderboard, displayed in the lower-left corner.
        board_rows = read_leaderboard(3)
        board_title = SMALL.render("RECENT FINISHES", True, (255, 230, 120))
        screen.blit(board_title, (18, HEIGHT-86))
        for bi, entry in enumerate(board_rows):
            screen.blit(SMALL.render(entry[:58], True, (235, 235, 235)), (18, HEIGHT-68+bi*16))
        if winners:
            if game_mode == "single" or len(winners) == 2:
                banner = BIG.render("LEVEL COMPLETE!  PRESS N FOR NEXT", True, (255,240,100))
                screen.blit(banner, banner.get_rect(center=(WIDTH//2, HEIGHT//2)))
            elif winners:
                banner = FONT.render(f"{winners[0].color.upper()} REACHED THE DOOR!", True, (255,240,100))
                screen.blit(banner, banner.get_rect(center=(WIDTH//2, HEIGHT//2)))

        if all(p.won for p in active_players):
            pass

    pygame.display.flip()

pygame.quit()
