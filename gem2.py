import math
import os
import pygame

pygame.init()
try:
    pygame.mixer.init()
except pygame.error:
    pass

width, height = 1500, 800
screen = pygame.display.set_mode((width, height))
pygame.display.set_caption("Level Devil - Troll Platformer")
clock = pygame.time.Clock()
FONT = pygame.font.SysFont("consolas", 18)
FONT_BOLD = pygame.font.SysFont("consolas", 22, bold=True)

TILE_SIZE = 48

# ==============================================================================
# SOUND LOADING (GRACEFUL FALLBACK IF MISSING)
# ==============================================================================
def load_sound(path, volume=0.5):
    try:
        snd = pygame.mixer.Sound(path)
        snd.set_volume(volume)
        return snd
    except Exception:
        return None

try:
    if os.path.exists("homepage_bg_music.wav"):
        pygame.mixer.music.load("homepage_bg_music.wav")
        pygame.mixer.music.set_volume(0.35)
        pygame.mixer.music.play(-1)
except Exception:
    pass

snd_jump = load_sound("jump.mp3", 0.45)
snd_explosion = load_sound("explosion.wav", 0.6)
snd_door = load_sound("entered_door.wav", 0.6)
snd_footstep = load_sound("footstep.mp3", 0.25)

# ==============================================================================
# HOME & UI BUTTONS (PRESERVED FROM FOUNDATION)
# ==============================================================================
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

btn1 = pygame.transform.smoothscale(pygame.image.load("single_btn.jpg").convert(), (btn1_w, btn1_h))
btn2 = pygame.transform.smoothscale(pygame.image.load("double_btn.jpg").convert(), (btn1_w, btn1_h))
btn3 = pygame.transform.smoothscale(pygame.image.load("quit_btn.jpg").convert(), (btn1_w, btn1_h))
btn4 = pygame.transform.smoothscale(pygame.image.load("close_btn.jpg").convert(), (btn4_w, btn4_h))
btn5 = pygame.transform.smoothscale(pygame.image.load("home_btn.jpg").convert(), (btn5_w, btn5_h))

btn1_rect = btn1.get_rect(topleft=(btn1_w_pos, height * 0.5))
btn2_rect = btn2.get_rect(topleft=(btn1_w_pos, height * 0.67))
btn3_rect = btn3.get_rect(topleft=(btn1_w_pos, height * 0.84))
btn4_rect = btn4.get_rect(topleft=(btn4_w_pos, 0))
btn5_rect = btn5.get_rect(topleft=(btn5_w_pos, 0))

# ==============================================================================
# GAME SPRITES
# ==============================================================================
blue_player_standing = pygame.image.load("sprites/blue-run/tile1.png").convert_alpha()
red_player_standing = pygame.image.load("sprites/red-run/tile1.png").convert_alpha()
game_door_image = pygame.image.load("door.png").convert_alpha()
spike_image = pygame.image.load("spike.png").convert_alpha()

blue_run_frames = [
    pygame.image.load(f"sprites/blue-run/tile{i}.png").convert_alpha() for i in range(2, 8)
]
red_run_frames = [
    pygame.image.load(f"sprites/red-run/tile{i}.png").convert_alpha() for i in range(2, 8)
]
blue_jump_frames = [
    pygame.image.load(f"sprites/blue-jump/tile{i}.png").convert_alpha() for i in range(1, 6)
]
red_jump_frames = [
    pygame.image.load(f"sprites/red-jump/tile{i}.png").convert_alpha() for i in range(1, 6)
]
different_blocks = [
    pygame.image.load(f"sprites/blocks/tile{i}.png").convert_alpha() for i in range(1, 6)
]

# ==============================================================================
# PLAIN-TEXT LEVELS (8 LEVELS, LIST OF STRINGS, 1 CHAR PER TILE — NO JSON)
# ==============================================================================
PLAIN_TEXT_LEVELS = [
    [
        "########################################",
        "#                                      #",
        "#                                      #",
        "#                                      #",
        "#                                      #",
        "#                                      #",
        "#                                      #",
        "#                                      #",
        "#                                      #",
        "#      S        F    F                 #",
        "#   P  ###     ###  ###       S     D  #",
        "#####      ###           ###  ###  #####",
        "########################################",
    ],
    [
        "########################################",
        "#                                      #",
        "#                                      #",
        "#                                      #",
        "#                                      #",
        "#                              R       #",
        "#                          ###         #",
        "#                  I  I                #",
        "#               ###                    #",
        "#      S                               #",
        "#   P  ###         S           D       #",
        "#####      ####   ###   ####   #########",
        "########################################",
    ],
    [
        "########################################",
        "#                     G                #",
        "#                 #########            #",
        "#                                      #",
        "#                                      #",
        "#              C                       #",
        "#             ###             X        #",
        "#                            ###       #",
        "#        S                             #",
        "#   P   ###       F      S             #",
        "#  ###           ###    ###       D    #",
        "########################################",
    ],
    [
        "########################################",
        "#                                      #",
        "#                  U                   #",
        "#                 ###                  #",
        "#                                      #",
        "#         X               X            #",
        "#        ###             ###           #",
        "#                                      #",
        "#     S          F               S     #",
        "#  P ###        ###             ### D  #",
        "########################################",
    ],
    [
        "########################################",
        "#                                      #",
        "#                                      #",
        "#                                      #",
        "#              M       V               #",
        "#            #####   #####             #",
        "#                                      #",
        "#        S                   S         #",
        "#   P   ###      F          ###    D   #",
        "#  ###          ###        #####       #",
        "########################################",
    ],
    [
        "########################################",
        "#                                      #",
        "#                        G             #",
        "#                    ########          #",
        "#             C                        #",
        "#            ###           X           #",
        "#                         ###          #",
        "#       S       I    I                 #",
        "#  P   ###     ###  ###        R   D   #",
        "########################################",
    ],
    [
        "########################################",
        "#          G               U           #",
        "#        #####           #####         #",
        "#                                      #",
        "#               F      F               #",
        "#              ###    ###              #",
        "#        X                   X         #",
        "#       ###                 ###        #",
        "#   P        S         S          D    #",
        "#  ###      ###       ###      #####   #",
        "########################################",
    ],
    [
        "########################################",
        "#                  U                   #",
        "#                 ###                  #",
        "#          G               G           #",
        "#        #####           #####         #",
        "#              C      X                #",
        "#             ###    ###       R       #",
        "#      S       I    I    S             #",
        "#  P  ###     ###  ###  ###       D    #",
        "########################################",
    ],
]

CUSTOM_LEVEL_FILE = "custom_level_plain.txt"

# ==============================================================================
# CAMERA CLASS (PATCHED: WORLD CLAMPING + SMOOTHING SETTLE SNAP)
# ==============================================================================
class Camera:
    def __init__(self, vp_rect, zoom=1.0, smooth=8.0, deadzone_ratio=(0.22, 0.22)):
        self.vp_rect = pygame.Rect(vp_rect)
        self.x = 0.0
        self.y = 0.0
        self.target_x = 0.0
        self.target_y = 0.0
        self.zoom = zoom
        self.smooth = smooth
        self.deadzone_ratio = deadzone_ratio

    def snap_to(self, wx, wy):
        self.x = float(wx)
        self.y = float(wy)
        self.target_x = float(wx)
        self.target_y = float(wy)

    def update(self, target_wx, target_wy, dt, world_w=None, world_h=None):
        dz_half_w = (self.vp_rect.width / max(self.zoom, 0.25)) * self.deadzone_ratio[0]
        dz_half_h = (self.vp_rect.height / max(self.zoom, 0.25)) * self.deadzone_ratio[1]

        dx = target_wx - self.target_x
        dy = target_wy - self.target_y

        if abs(dx) > dz_half_w:
            self.target_x += dx - math.copysign(dz_half_w, dx)
        if abs(dy) > dz_half_h:
            self.target_y += dy - math.copysign(dz_half_h, dy)

        if world_w is not None and world_h is not None:
            vis_w = self.vp_rect.width / max(self.zoom, 0.25)
            vis_h = self.vp_rect.height / max(self.zoom, 0.25)
            if world_w > vis_w:
                self.target_x = max(vis_w * 0.5, min(world_w - vis_w * 0.5, self.target_x))
            else:
                self.target_x = world_w * 0.5
            if world_h > vis_h:
                self.target_y = max(vis_h * 0.5, min(world_h - vis_h * 0.5, self.target_y))
            else:
                self.target_y = world_h * 0.5

        alpha = 1.0 - math.exp(-self.smooth * dt)
        rem_x = self.target_x - self.x
        rem_y = self.target_y - self.y

        # Snap once within 0.35 px so the camera stops oscillating at sub-pixel deltas
        self.x = self.target_x if abs(rem_x) < 0.35 else self.x + rem_x * alpha
        self.y = self.target_y if abs(rem_y) < 0.35 else self.y + rem_y * alpha

    def world_to_screen(self, wx, wy):
        sx = self.vp_rect.x + (self.vp_rect.width * 0.5) + (wx - self.x) * self.zoom
        sy = self.vp_rect.y + (self.vp_rect.height * 0.5) + (wy - self.y) * self.zoom
        return sx, sy

    def world_rect_to_screen(self, rect):
        sx1, sy1 = self.world_to_screen(rect.x, rect.y)
        sx2, sy2 = self.world_to_screen(rect.right, rect.bottom)
        left = int(round(sx1))
        top = int(round(sy1))
        w = max(1, int(round(sx2)) - left)
        h = max(1, int(round(sy2)) - top)
        return pygame.Rect(left, top, w, h)

    def screen_to_world(self, sx, sy):
        wx = self.x + (sx - self.vp_rect.x - self.vp_rect.width * 0.5) / self.zoom
        wy = self.y + (sy - self.vp_rect.y - self.vp_rect.height * 0.5) / self.zoom
        return wx, wy

    def visible_world_rect(self):
        half_w = (self.vp_rect.width * 0.5) / self.zoom
        half_h = (self.vp_rect.height * 0.5) / self.zoom
        return pygame.Rect(
            int(self.x - half_w) - TILE_SIZE,
            int(self.y - half_h) - TILE_SIZE,
            int(half_w * 2) + TILE_SIZE * 2,
            int(half_h * 2) + TILE_SIZE * 2,
        )

# ==============================================================================
# PLAYER CLASS (PATCHED: STEADY GROUNDED POSITION & SMOOTHSCALED SPRITES)
# ==============================================================================
class Player:
    def __init__(self, name, x, y, standing_img, run_frames, jump_frames, controls):
        self.name = name
        self.spawn_x = float(x)
        self.spawn_y = float(y)
        self.rect = pygame.Rect(int(x), int(y), 42, 54)
        self.vx = 0.0
        self.vy = 0.0
        self.facing_right = True
        self.on_ground = False
        self.coyote_timer = 0.0
        self.jump_held = False
        self.anim_timer = 0.0
        self.anim_idx = 0
        self.step_timer = 0.0
        self.dead = False
        self.won = False
        self.gravity_inverted = False

        self.standing_img = pygame.transform.smoothscale(standing_img, (46, 56))
        self.run_frames = [pygame.transform.smoothscale(f, (46, 56)) for f in run_frames]
        self.jump_frames = [pygame.transform.smoothscale(f, (46, 56)) for f in jump_frames]
        self.controls = controls

    def respawn(self):
        self.rect.topleft = (int(self.spawn_x), int(self.spawn_y))
        self.vx = 0.0
        self.vy = 0.0
        self.facing_right = True
        self.on_ground = False
        self.coyote_timer = 0.0
        self.jump_held = False
        self.dead = False
        self.won = False
        self.gravity_inverted = False

    def kill(self, world_state):
        if not self.dead and not self.won:
            self.dead = True
            world_state["deaths"] += 1
            if snd_explosion:
                snd_explosion.play()

    def update(self, keys, dt, solid_rects, world_state):
        if self.dead or self.won:
            return

        move_speed = 310.0
        gravity = 1650.0 * (-1.0 if self.gravity_inverted else 1.0)
        jump_vel = -640.0 * (-1.0 if self.gravity_inverted else 1.0)

        left_pressed = keys[self.controls["left"]]
        right_pressed = keys[self.controls["right"]]
        jump_pressed = keys[self.controls["jump"]]

        moving_x = False
        if left_pressed and not right_pressed:
            self.vx = -move_speed
            self.facing_right = False
            moving_x = True
        elif right_pressed and not left_pressed:
            self.vx = move_speed
            self.facing_right = True
            moving_x = True
        else:
            self.vx = 0.0

        if self.on_ground:
            self.coyote_timer = 0.11
        else:
            self.coyote_timer = max(0.0, self.coyote_timer - dt)

        if jump_pressed and not self.jump_held and self.coyote_timer > 0.0:
            self.vy = jump_vel
            self.on_ground = False
            self.coyote_timer = 0.0
            if snd_jump:
                snd_jump.play()

        if not jump_pressed and self.jump_held:
            if not self.gravity_inverted and self.vy < -180.0:
                self.vy *= 0.52
            elif self.gravity_inverted and self.vy > 180.0:
                self.vy *= 0.52

        self.jump_held = jump_pressed

        # Only integrate gravity when airborne; when grounded keep vy at 0
        if not self.on_ground:
            self.vy += gravity * dt
            self.vy = max(-1100.0, min(1100.0, self.vy))
        else:
            self.vy = 0.0

        self.rect.x += int(round(self.vx * dt))
        for s in solid_rects:
            if self.rect.colliderect(s):
                if self.vx > 0:
                    self.rect.right = s.left
                elif self.vx < 0:
                    self.rect.left = s.right

        if not self.on_ground:
            self.rect.y += int(round(self.vy * dt))

        grounded_now = False
        for s in solid_rects:
            if self.rect.colliderect(s):
                if not self.gravity_inverted:
                    if self.vy >= 0:
                        self.rect.bottom = s.top
                        self.vy = 0.0
                        grounded_now = True
                    elif self.vy < 0:
                        self.rect.top = s.bottom
                        self.vy = 0.0
                else:
                    if self.vy <= 0:
                        self.rect.top = s.bottom
                        self.vy = 0.0
                        grounded_now = True
                    elif self.vy > 0:
                        self.rect.bottom = s.top
                        self.vy = 0.0

        # Verify floor is still directly underneath when grounded
        if not grounded_now and self.on_ground:
            probe = self.rect.move(0, -1 if self.gravity_inverted else 2)
            grounded_now = any(probe.colliderect(s) for s in solid_rects)

        self.on_ground = grounded_now

        if self.on_ground and moving_x:
            self.step_timer += dt
            if self.step_timer >= 0.26:
                self.step_timer = 0.0
                if snd_footstep:
                    snd_footstep.play()
        else:
            self.step_timer = 0.0

        if self.on_ground and not moving_x:
            self.anim_idx = 0
            self.anim_timer = 0.0
        elif not self.on_ground:
            self.anim_timer += dt * 10.0
            self.anim_idx = int(self.anim_timer) % len(self.jump_frames)
        else:
            self.anim_timer += dt * 14.0
            self.anim_idx = int(self.anim_timer) % len(self.run_frames)

        if self.rect.top > world_state["level_h"] + 160 or self.rect.bottom < -160:
            self.kill(world_state)

    def get_current_sprite(self):
        moving_x = abs(self.vx) > 0.1
        if self.on_ground and not moving_x:
            sprite = self.standing_img
        elif not self.on_ground:
            sprite = self.jump_frames[self.anim_idx % len(self.jump_frames)]
        else:
            sprite = self.run_frames[self.anim_idx % len(self.run_frames)]

        if not self.facing_right:
            return pygame.transform.flip(sprite, True, False)
        return sprite

    def draw(self, surface, camera):
        if self.dead:
            return
        sprite = self.get_current_sprite()
        scaled_w = max(1, int(round(sprite.get_width() * camera.zoom)))
        scaled_h = max(1, int(round(sprite.get_height() * camera.zoom)))
        scaled_sprite = pygame.transform.smoothscale(sprite, (scaled_w, scaled_h))
        sx, sy = camera.world_to_screen(
            self.rect.centerx - sprite.get_width() * 0.5,
            self.rect.bottom - sprite.get_height(),
        )
        surface.blit(scaled_sprite, (int(round(sx)), int(round(sy))))

# ==============================================================================
# LEVEL & 8 TROLL TRAP TYPES
# ==============================================================================
def build_level(grid):
    solids = []
    platforms = []
    falling_floors = []
    hidden_spikes = []
    runaway_doors = []
    gravity_zones = []
    fake_checkpoints = []
    crushers = []
    screen_flip_traps = []
    invisible_blocks = []
    moving_platforms = []
    vanishing_platforms = []
    spawn = (100, 200)

    for r_idx, row in enumerate(grid):
        for c_idx, ch in enumerate(row):
            wx = c_idx * TILE_SIZE
            wy = r_idx * TILE_SIZE
            rect = pygame.Rect(wx, wy, TILE_SIZE, TILE_SIZE)

            if ch == "#":
                solids.append({"rect": rect, "img": different_blocks[0]})
            elif ch == "=":
                platforms.append({"rect": pygame.Rect(wx, wy, TILE_SIZE, 18), "img": different_blocks[1]})
            elif ch == "P":
                spawn = (wx, wy)
            elif ch == "D":
                runaway_doors.append({
                    "rect": pygame.Rect(wx, wy - 16, TILE_SIZE, TILE_SIZE + 16),
                    "home": pygame.Rect(wx, wy - 16, TILE_SIZE, TILE_SIZE + 16),
                    "runaway": False,
                    "vx": 0.0,
                })
            elif ch == "R":
                runaway_doors.append({
                    "rect": pygame.Rect(wx, wy - 16, TILE_SIZE, TILE_SIZE + 16),
                    "home": pygame.Rect(wx, wy - 16, TILE_SIZE, TILE_SIZE + 16),
                    "runaway": True,
                    "vx": 155.0,
                })
            elif ch == "F":
                falling_floors.append({
                    "rect": rect.copy(),
                    "home": rect.copy(),
                    "img": different_blocks[2],
                    "triggered": False,
                    "timer": 0.0,
                    "vy": 0.0,
                })
            elif ch == "S":
                hidden_spikes.append({
                    "rect": pygame.Rect(wx + 4, wy + TILE_SIZE - 22, TILE_SIZE - 8, 22),
                    "base_y": wy + TILE_SIZE,
                    "extended_y": wy + TILE_SIZE - 24,
                    "cur_y": float(wy + TILE_SIZE),
                    "active": False,
                    "phase_timer": 0.0,
                })
            elif ch == "G":
                gravity_zones.append({"rect": pygame.Rect(wx - 24, wy - 96, TILE_SIZE + 48, TILE_SIZE * 3)})
            elif ch == "C":
                fake_checkpoints.append({
                    "rect": pygame.Rect(wx + 8, wy - 12, 32, TILE_SIZE + 12),
                    "triggered": False,
                    "drop_spike": pygame.Rect(wx + 12, wy - 160, 24, 24),
                })
            elif ch == "X":
                crushers.append({
                    "rect": pygame.Rect(wx, wy, TILE_SIZE, TILE_SIZE),
                    "home_y": float(wy),
                    "vy": 0.0,
                    "state": "idle",
                    "wait": 0.0,
                    "img": different_blocks[3],
                })
            elif ch == "U":
                screen_flip_traps.append({
                    "rect": pygame.Rect(wx, wy, TILE_SIZE, TILE_SIZE),
                    "cooldown": 0.0,
                })
            elif ch == "I":
                invisible_blocks.append({
                    "rect": rect.copy(),
                    "revealed": False,
                    "img": different_blocks[4],
                })
            elif ch == "M":
                moving_platforms.append({
                    "rect": pygame.Rect(wx, wy, TILE_SIZE * 2, 20),
                    "start_x": float(wx),
                    "amp": 95.0,
                    "speed": 2.2,
                    "phase": float(c_idx),
                    "img": different_blocks[1],
                })
            elif ch == "V":
                vanishing_platforms.append({
                    "rect": pygame.Rect(wx, wy, TILE_SIZE * 2, 20),
                    "timer": 0.0,
                    "visible": True,
                    "img": different_blocks[2],
                })

    level_w = max((len(r) for r in grid), default=20) * TILE_SIZE
    level_h = len(grid) * TILE_SIZE

    return {
        "grid": [list(r) for r in grid],
        "spawn": spawn,
        "level_w": level_w,
        "level_h": level_h,
        "solids": solids,
        "platforms": platforms,
        "falling_floors": falling_floors,
        "hidden_spikes": hidden_spikes,
        "runaway_doors": runaway_doors,
        "gravity_zones": gravity_zones,
        "fake_checkpoints": fake_checkpoints,
        "crushers": crushers,
        "screen_flip_traps": screen_flip_traps,
        "invisible_blocks": invisible_blocks,
        "moving_platforms": moving_platforms,
        "vanishing_platforms": vanishing_platforms,
        "screen_flipped": False,
        "elapsed": 0.0,
        "deaths": 0,
        "status_msg": "",
        "status_timer": 0.0,
    }

def update_traps(lvl, players, dt):
    lvl["elapsed"] += dt
    if lvl["status_timer"] > 0:
        lvl["status_timer"] = max(0.0, lvl["status_timer"] - dt)
        if lvl["status_timer"] == 0:
            lvl["status_msg"] = ""

    for ff in lvl["falling_floors"]:
        if not ff["triggered"]:
            for p in players:
                if not p.dead and abs(p.rect.centerx - ff["rect"].centerx) < 75 and abs(p.rect.top - ff["rect"].bottom) < 95:
                    ff["triggered"] = True
                    ff["timer"] = 0.18
                    break
        else:
            if ff["timer"] > 0:
                ff["timer"] = max(0.0, ff["timer"] - dt)
            else:
                ff["vy"] += 1500.0 * dt
                ff["rect"].y += int(round(ff["vy"] * dt))

    for sp in lvl["hidden_spikes"]:
        sp["phase_timer"] += dt
        near = any(
            not p.dead and abs(p.rect.centerx - sp["rect"].centerx) < 88 and abs(p.rect.centery - sp["rect"].centery) < 75
            for p in players
        )
        time_pulse = (sp["phase_timer"] % 3.2) > 2.4
        sp["active"] = near or time_pulse
        goal_y = sp["extended_y"] if sp["active"] else sp["base_y"]
        sp["cur_y"] += (goal_y - sp["cur_y"]) * min(1.0, 18.0 * dt)
        sp["rect"].top = int(round(sp["cur_y"]))
        for p in players:
            if not p.dead and sp["active"] and p.rect.colliderect(sp["rect"]):
                p.kill(lvl)

    for door in lvl["runaway_doors"]:
        for p in players:
            if p.dead or p.won:
                continue
            dist_x = abs(p.rect.centerx - door["rect"].centerx)
            dist_y = abs(p.rect.centery - door["rect"].centery)
            if door["runaway"] and dist_x < 135 and dist_y < 90:
                direction = 1 if door["rect"].centerx >= p.rect.centerx else -1
                door["rect"].x += int(round(direction * door["vx"] * dt))
                door["rect"].x = max(TILE_SIZE, min(lvl["level_w"] - TILE_SIZE * 2, door["rect"].x))
            if p.rect.colliderect(door["rect"]):
                p.won = True
                if snd_door:
                    snd_door.play()

    for p in players:
        if p.dead or p.won:
            continue
        in_gz = any(p.rect.colliderect(gz["rect"]) for gz in lvl["gravity_zones"])
        p.gravity_inverted = in_gz

    for fc in lvl["fake_checkpoints"]:
        for p in players:
            if not p.dead and not fc["triggered"] and p.rect.colliderect(fc["rect"]):
                fc["triggered"] = True
                lvl["status_msg"] = "FAKE CHECKPOINT!"
                lvl["status_timer"] = 1.6
            if fc["triggered"]:
                fc["drop_spike"].y += int(round(560.0 * dt))
                if p.rect.colliderect(fc["drop_spike"]):
                    p.kill(lvl)

    for cr in lvl["crushers"]:
        near_below = any(
            not p.dead and abs(p.rect.centerx - cr["rect"].centerx) < 90 and p.rect.top >= cr["rect"].bottom - 10
            for p in players
        )
        if cr["state"] == "idle":
            if near_below or (int(lvl["elapsed"] * 10) % 28 == 0 and near_below):
                cr["state"] = "slam"
                cr["vy"] = 680.0
        elif cr["state"] == "slam":
            cr["rect"].y += int(round(cr["vy"] * dt))
            if cr["rect"].y >= cr["home_y"] + TILE_SIZE * 2.2:
                cr["rect"].y = int(cr["home_y"] + TILE_SIZE * 2.2)
                cr["state"] = "return"
                cr["wait"] = 0.25
        elif cr["state"] == "return":
            if cr["wait"] > 0:
                cr["wait"] = max(0.0, cr["wait"] - dt)
            else:
                cr["rect"].y -= int(round(220.0 * dt))
                if cr["rect"].y <= cr["home_y"]:
                    cr["rect"].y = int(cr["home_y"])
                    cr["state"] = "idle"
        for p in players:
            if not p.dead and p.rect.colliderect(cr["rect"]):
                p.kill(lvl)

    for sf in lvl["screen_flip_traps"]:
        if sf["cooldown"] > 0:
            sf["cooldown"] = max(0.0, sf["cooldown"] - dt)
        for p in players:
            if not p.dead and sf["cooldown"] <= 0.0 and p.rect.colliderect(sf["rect"]):
                lvl["screen_flipped"] = not lvl["screen_flipped"]
                sf["cooldown"] = 1.0
                lvl["status_msg"] = "SCREEN FLIPPED!"
                lvl["status_timer"] = 1.5

    for ib in lvl["invisible_blocks"]:
        for p in players:
            if not p.dead and p.rect.colliderect(ib["rect"]):
                ib["revealed"] = True

    for mp in lvl["moving_platforms"]:
        mp["rect"].x = int(round(mp["start_x"] + math.sin(lvl["elapsed"] * mp["speed"] + mp["phase"]) * mp["amp"]))

    for vp in lvl["vanishing_platforms"]:
        vp["timer"] += dt
        if vp["timer"] >= 1.8:
            vp["timer"] = 0.0
            vp["visible"] = not vp["visible"]

def collect_active_solids(lvl):
    rects = [s["rect"] for s in lvl["solids"]]
    rects.extend([p["rect"] for p in lvl["platforms"]])
    for ff in lvl["falling_floors"]:
        if ff["rect"].y < lvl["level_h"] + 120:
            rects.append(ff["rect"])
    for ib in lvl["invisible_blocks"]:
        if ib["revealed"]:
            rects.append(ib["rect"])
    for mp in lvl["moving_platforms"]:
        rects.append(mp["rect"])
    for vp in lvl["vanishing_platforms"]:
        if vp["visible"]:
            rects.append(vp["rect"])
    return rects

# ==============================================================================
# PARALLAX BACKGROUND & VIEWPORT RENDERING WITH CULLING + DRAW COUNTS
# ==============================================================================
def draw_parallax(surface, vp_rect, cam):
    pygame.draw.rect(surface, (24, 28, 42), vp_rect)
    for i in range(-2, 18):
        px = vp_rect.x + ((i * 220 - int(cam.x * 0.2)) % (vp_rect.width + 440)) - 220
        py = vp_rect.y + int(vp_rect.height * 0.55)
        pygame.draw.rect(surface, (36, 42, 62), (px, py, 140, vp_rect.height))
    for i in range(-2, 18):
        px = vp_rect.x + ((i * 310 - int(cam.x * 0.45)) % (vp_rect.width + 620)) - 310
        py = vp_rect.y + int(vp_rect.height * 0.72)
        pygame.draw.rect(surface, (48, 56, 78), (px, py, 180, vp_rect.height))

def render_viewport(surface, vp_rect, cam, lvl, players, label=""):
    prev_clip = surface.get_clip()
    surface.set_clip(vp_rect)
    draw_parallax(surface, vp_rect, cam)

    vis = cam.visible_world_rect()
    total_tiles = 0
    drawn_tiles = 0

    def draw_tile_item(rect, img, tint_color=None):
        nonlocal total_tiles, drawn_tiles
        total_tiles += 1
        if not rect.colliderect(vis):
            return
        drawn_tiles += 1
        s_rect = cam.world_rect_to_screen(rect)
        scaled = pygame.transform.scale(img, (max(1, s_rect.width), max(1, s_rect.height)))
        if tint_color:
            scaled = scaled.copy()
            scaled.fill(tint_color, special_flags=pygame.BLEND_RGBA_MULT)
        surface.blit(scaled, s_rect.topleft)

    for s in lvl["solids"]:
        draw_tile_item(s["rect"], s["img"])
    for p in lvl["platforms"]:
        draw_tile_item(p["rect"], p["img"], (210, 225, 255, 255))
    for ff in lvl["falling_floors"]:
        draw_tile_item(ff["rect"], ff["img"], (255, 190, 140, 255))
    for ib in lvl["invisible_blocks"]:
        if ib["revealed"]:
            draw_tile_item(ib["rect"], ib["img"], (190, 255, 220, 255))
    for mp in lvl["moving_platforms"]:
        draw_tile_item(mp["rect"], mp["img"], (150, 220, 255, 255))
    for vp in lvl["vanishing_platforms"]:
        if vp["visible"]:
            draw_tile_item(vp["rect"], vp["img"], (235, 180, 255, 255))
    for cr in lvl["crushers"]:
        draw_tile_item(cr["rect"], cr["img"], (255, 110, 110, 255))

    for sp in lvl["hidden_spikes"]:
        total_tiles += 1
        if sp["rect"].colliderect(vis):
            drawn_tiles += 1
            s_rect = cam.world_rect_to_screen(sp["rect"])
            sp_scaled = pygame.transform.scale(spike_image, (max(1, s_rect.width), max(1, s_rect.height)))
            surface.blit(sp_scaled, s_rect.topleft)

    for fc in lvl["fake_checkpoints"]:
        if fc["triggered"]:
            s_rect = cam.world_rect_to_screen(fc["drop_spike"])
            sp_scaled = pygame.transform.scale(spike_image, (max(1, s_rect.width), max(1, s_rect.height)))
            surface.blit(sp_scaled, s_rect.topleft)

    for door in lvl["runaway_doors"]:
        if door["rect"].colliderect(vis):
            s_rect = cam.world_rect_to_screen(door["rect"])
            d_scaled = pygame.transform.scale(game_door_image, (max(1, s_rect.width), max(1, s_rect.height)))
            surface.blit(d_scaled, s_rect.topleft)

    for p in players:
        p.draw(surface, cam)

    pygame.draw.rect(surface, (90, 105, 140), vp_rect, 2)
    hud_text = f"{label} Culled: {drawn_tiles}/{total_tiles} tiles | Zoom: {cam.zoom:.1f}x"
    hud_surf = FONT.render(hud_text, True, (240, 248, 255))
    surface.blit(hud_surf, (vp_rect.x + 10, vp_rect.y + 8))

    surface.set_clip(prev_clip)
    return drawn_tiles, total_tiles

def draw_minimap(surface, mini_rect, lvl, players):
    pygame.draw.rect(surface, (15, 18, 28), mini_rect)
    pygame.draw.rect(surface, (140, 165, 210), mini_rect, 2)
    if lvl["level_w"] <= 0 or lvl["level_h"] <= 0:
        return
    sx_scale = (mini_rect.width - 12) / lvl["level_w"]
    sy_scale = (mini_rect.height - 18) / lvl["level_h"]
    scale = min(sx_scale, sy_scale)

    ox = mini_rect.x + 6
    oy = mini_rect.y + 14

    for s in lvl["solids"]:
        pygame.draw.rect(
            surface,
            (110, 125, 155),
            (ox + s["rect"].x * scale, oy + s["rect"].y * scale, max(2, s["rect"].width * scale), max(2, s["rect"].height * scale)),
        )
    for door in lvl["runaway_doors"]:
        pygame.draw.rect(
            surface,
            (80, 230, 120),
            (ox + door["rect"].x * scale, oy + door["rect"].y * scale, max(4, door["rect"].width * scale), max(4, door["rect"].height * scale)),
        )
    colors = [(50, 165, 255), (255, 80, 80)]
    for idx, p in enumerate(players):
        if not p.dead:
            pygame.draw.circle(
                surface,
                colors[idx % len(colors)],
                (int(ox + p.rect.centerx * scale), int(oy + p.rect.centery * scale)),
                4,
            )

    lbl = FONT.render("MINIMAP", True, (200, 220, 255))
    surface.blit(lbl, (mini_rect.x + 8, mini_rect.y + 1))

# ==============================================================================
# PLAIN-TEXT SAVE / LOAD FOR LEVEL EDITOR
# ==============================================================================
def save_plain_text_level(grid, path=CUSTOM_LEVEL_FILE):
    with open(path, "w", encoding="utf-8") as f:
        for row in grid:
            f.write("".join(row) + "\n")

def load_plain_text_level(path=CUSTOM_LEVEL_FILE):
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        lines = [line.rstrip("\r\n") for line in f if line.strip("\r\n")]
    if not lines:
        return None
    max_len = max(len(r) for r in lines)
    return [r.ljust(max_len, " ") for r in lines]

# ==============================================================================
# GAME SESSION STATE
# ==============================================================================
current_level_idx = 0
current_lvl = build_level(PLAIN_TEXT_LEVELS[0])
leaderboard = []
leaderboard_recorded = False
editor_mode = False
editor_brush = "#"
EDITOR_BRUSHES = ["#", "=", " ", "P", "D", "F", "S", "R", "G", "C", "X", "U", "I", "M", "V"]

p1_controls = {"left": pygame.K_a, "right": pygame.K_d, "jump": pygame.K_w}
p2_controls = {"left": pygame.K_LEFT, "right": pygame.K_RIGHT, "jump": pygame.K_UP}

player_blue = Player("Blue", 100, 200, blue_player_standing, blue_run_frames, blue_jump_frames, p1_controls)
player_red = Player("Red", 130, 200, red_player_standing, red_run_frames, red_jump_frames, p2_controls)

single_vp = pygame.Rect(0, 56, width, height - 56)
cam_single = Camera(single_vp, zoom=1.0, smooth=9.0)

split_h = height - 64
left_vp = pygame.Rect(0, 56, width // 2, split_h - 56)
right_vp = pygame.Rect(width // 2, 56, width - width // 2, split_h - 56)
minimap_vp = pygame.Rect(width // 2 - 110, height - 165, 220, 155)

cam_left = Camera(left_vp, zoom=1.0, smooth=9.0)
cam_right = Camera(right_vp, zoom=1.0, smooth=9.0)

def start_level(idx, mode, custom_grid=None):
    global current_level_idx, current_lvl, leaderboard_recorded
    current_level_idx = idx % len(PLAIN_TEXT_LEVELS)
    grid = custom_grid if custom_grid is not None else PLAIN_TEXT_LEVELS[current_level_idx]
    current_lvl = build_level(grid)
    leaderboard_recorded = False

    sx, sy = current_lvl["spawn"]
    player_blue.spawn_x, player_blue.spawn_y = sx, sy
    player_blue.respawn()

    player_red.spawn_x, player_red.spawn_y = sx + 28, sy
    player_red.respawn()

    cam_single.snap_to(sx, sy)
    cam_left.snap_to(sx, sy)
    cam_right.snap_to(sx + 28, sy)

# ==============================================================================
# MAIN LOOP
# ==============================================================================
running = True
game_state = "home_page"

while running:
    dt = min(0.05, clock.tick(60) / 1000.0)

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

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
                    active_cam = cam_single if game_mode == "player1" else cam_left
                    wx, wy = active_cam.screen_to_world(*event.pos)
                    col = int(wx // TILE_SIZE)
                    row = int(wy // TILE_SIZE)
                    if 0 <= row < len(current_lvl["grid"]) and 0 <= col < len(current_lvl["grid"][row]):
                        current_lvl["grid"][row][col] = editor_brush
                        current_lvl = build_level(current_lvl["grid"])

        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if home_btn_click and btn1_rect.collidepoint(event.pos):
                home_btn_click = False
                game_state = "game_page"
                game_mode = "player1"
                start_level(current_level_idx, game_mode)
            elif home_btn_click and btn2_rect.collidepoint(event.pos):
                home_btn_click = False
                game_state = "game_page"
                game_mode = "player2"
                start_level(current_level_idx, game_mode)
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
                editor_mode = False

        elif event.type == pygame.KEYDOWN and game_state == "game_page":
            if event.key in (pygame.K_EQUALS, pygame.K_PLUS):
                cam_single.zoom = min(1.8, round(cam_single.zoom + 0.1, 2))
                cam_left.zoom = min(1.8, round(cam_left.zoom + 0.1, 2))
                cam_right.zoom = min(1.8, round(cam_right.zoom + 0.1, 2))
            elif event.key == pygame.K_MINUS:
                cam_single.zoom = max(0.6, round(cam_single.zoom - 0.1, 2))
                cam_left.zoom = max(0.6, round(cam_left.zoom - 0.1, 2))
                cam_right.zoom = max(0.6, round(cam_right.zoom - 0.1, 2))
            elif event.key == pygame.K_n:
                start_level(current_level_idx + 1, game_mode)
            elif pygame.K_1 <= event.key <= pygame.K_8:
                start_level(event.key - pygame.K_1, game_mode)
            elif event.key == pygame.K_r:
                player_blue.respawn()
                player_red.respawn()
            elif event.key == pygame.K_e:
                editor_mode = not editor_mode
            elif editor_mode:
                if event.key == pygame.K_TAB:
                    idx = (EDITOR_BRUSHES.index(editor_brush) + 1) % len(EDITOR_BRUSHES)
                    editor_brush = EDITOR_BRUSHES[idx]
                elif event.key == pygame.K_F5:
                    save_plain_text_level(current_lvl["grid"])
                    current_lvl["status_msg"] = f"Saved plain text -> {CUSTOM_LEVEL_FILE}"
                    current_lvl["status_timer"] = 2.0
                elif event.key == pygame.K_F9:
                    loaded = load_plain_text_level()
                    if loaded:
                        start_level(current_level_idx, game_mode, custom_grid=loaded)
                        current_lvl["status_msg"] = f"Loaded plain text <- {CUSTOM_LEVEL_FILE}"
                        current_lvl["status_timer"] = 2.0

    if game_state == "home_page":
        screen.blit(h_bg, (0, 0))
        screen.blit(btn1, btn1_rect)
        screen.blit(btn2, btn2_rect)
        screen.blit(btn3, btn3_rect)
        screen.blit(btn4, btn4_rect)
        pygame.display.flip()

    elif game_state == "game_page":
        keys = pygame.key.get_pressed()
        active_players = [player_blue] if game_mode == "player1" else [player_blue, player_red]

        if not editor_mode:
            update_traps(current_lvl, active_players, dt)
            solids = collect_active_solids(current_lvl)

            for p in active_players:
                p.update(keys, dt, solids, current_lvl)
                if p.dead:
                    p.respawn()

            level_won = (
                player_blue.won
                if game_mode == "player1"
                else (player_blue.won or player_red.won)
            )
            if level_won and not leaderboard_recorded:
                leaderboard_recorded = True
                winner_label = "Blue" if player_blue.won else "Red"
                current_lvl["status_msg"] = f"{winner_label} reached the door! Press N for next level."
                current_lvl["status_timer"] = 5.0
                leaderboard.append((
                    game_mode,
                    current_level_idx + 1,
                    current_lvl["deaths"],
                    round(current_lvl["elapsed"], 2),
                ))
                leaderboard.sort(key=lambda item: (item[2], item[3]))
                leaderboard = leaderboard[:5]

        if game_mode == "player1":
            cam_single.update(
                player_blue.rect.centerx,
                player_blue.rect.centery,
                dt,
                current_lvl["level_w"],
                current_lvl["level_h"],
            )
        else:
            cam_left.update(
                player_blue.rect.centerx,
                player_blue.rect.centery,
                dt,
                current_lvl["level_w"],
                current_lvl["level_h"],
            )
            cam_right.update(
                player_red.rect.centerx,
                player_red.rect.centery,
                dt,
                current_lvl["level_w"],
                current_lvl["level_h"],
            )

        world_canvas = pygame.Surface((width, height))
        world_canvas.fill((18, 22, 34))

        if game_mode == "player1":
            render_viewport(world_canvas, single_vp, cam_single, current_lvl, [player_blue], "P1")
        else:
            render_viewport(world_canvas, left_vp, cam_left, current_lvl, [player_blue, player_red], "P1 (WASD)")
            render_viewport(world_canvas, right_vp, cam_right, current_lvl, [player_blue, player_red], "P2 (Arrows)")
            draw_minimap(world_canvas, minimap_vp, current_lvl, [player_blue, player_red])

        if current_lvl["screen_flipped"]:
            world_canvas = pygame.transform.flip(world_canvas, True, True)

        screen.blit(world_canvas, (0, 0))

        pygame.draw.rect(screen, (14, 17, 26), (0, 0, width, 56))
        screen.blit(btn4, btn4_rect)
        screen.blit(btn5, btn5_rect)

        top_info = (
            f"Lvl {current_level_idx + 1}/{len(PLAIN_TEXT_LEVELS)} | "
            f"Time: {current_lvl['elapsed']:.1f}s | "
            f"Deaths: {current_lvl['deaths']} | "
            f"[1-8] Lvl [+/-] Zoom [E] Editor [R] Respawn"
        )
        screen.blit(FONT.render(top_info, True, (235, 240, 255)), (16, 18))

        if leaderboard:
            best = leaderboard[0]
            lb_txt = f"Best: L{best[1]} {best[2]}d {best[3]}s"
            screen.blit(FONT.render(lb_txt, True, (130, 245, 165)), (860, 18))

        if current_lvl["status_msg"]:
            msg_surf = FONT_BOLD.render(current_lvl["status_msg"], True, (255, 225, 90))
            screen.blit(msg_surf, (width // 2 - msg_surf.get_width() // 2, 72))

        if editor_mode:
            ed_txt = f"EDITOR ON | Brush: '{editor_brush}' [TAB] Cycle | Click: Paint | [F5] Save TXT | [F9] Load TXT"
            ed_surf = FONT.render(ed_txt, True, (255, 160, 90))
            screen.blit(ed_surf, (16, 98))

        pygame.display.flip()

pygame.quit()
