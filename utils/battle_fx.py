"""Battle effects: short-lived hit, spell and status animations plus flying particles.

``Effects`` keeps a list of timed effects and particles; the battle scene adds them as it plays
back each engine event and draws them over the fighters. ``draw_ambient`` adds per-place
weather (leaves, snow, embers, dust, fireflies, rain) that needs no state.
"""

import math
import random

import pygame

HERO_X, ENEMY_X, FEET = 238, 598, 304
BODY = FEET - 58          # roughly the middle of a fighter

COLORS = {"none": (255, 255, 255), "light": (255, 236, 150), "wind": (150, 230, 190), "earth": (214, 170, 110),
          "fire": (255, 140, 70), "dark": (170, 120, 220), "heal": (130, 230, 140), "guard": (150, 200, 255),
          "poison": (150, 96, 190), "burn": (230, 110, 54), "stun": (240, 214, 90), "level_up": (255, 222, 110),
          "claw": (255, 110, 90), "miss": (210, 220, 236)}
DURATION = {"slash": 0.3, "claw": 0.35, "impact": 0.2, "fire": 0.55, "wind": 0.55, "earth": 0.55, "light": 0.6,
            "dark": 0.6, "heal": 0.7, "guard": 0.55, "poison": 0.6, "burn": 0.6, "stun": 0.7, "level_up": 1.0,
            "charge": 0.45, "miss": 0.35}
DURATION = {kind: seconds * 0.8 for kind, seconds in DURATION.items()}  # quicker, to match battle PACE
ELEMENTS = ("fire", "wind", "earth", "light", "dark")


def popup_scale(age):
    """Damage numbers pop in big and settle to normal size."""
    if age < 0.08:
        return 1.6 - 0.8 * (age / 0.08) * 0.5
    if age < 0.18:
        return 1.2 - 0.2 * (age - 0.08) / 0.1
    return 1.0


class Effect:
    __slots__ = ("kind", "x", "y", "age", "duration", "color")

    def __init__(self, kind, x, y, color=None):
        self.kind, self.x, self.y = kind, x, y
        self.age, self.duration = 0.0, DURATION[kind]
        self.color = color or COLORS.get(kind, (255, 255, 255))

    @property
    def t(self):
        return min(1.0, self.age / self.duration)


class Particle:
    __slots__ = ("x", "y", "vx", "vy", "life", "age", "color", "size", "gravity")

    def __init__(self, x, y, vx, vy, life, color, size=3, gravity=0.0):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.life, self.age, self.color, self.size, self.gravity = life, 0.0, color, size, gravity


class Effects:
    def __init__(self, rng=None):
        self.effects = []
        self.particles = []
        self.rng = rng or random.Random(11)

    # --- adding ---------------------------------------------------------------------------
    def add(self, kind, x, y, color=None):
        self.effects.append(Effect(kind, x, y, color))
        burst = {"fire": ((255, 170, 70), 10, -60, 0), "earth": ((170, 120, 76), 12, -160, 520),
                 "light": ((255, 246, 190), 8, -40, 0), "dark": ((190, 140, 240), 8, 0, 0),
                 "heal": ((170, 250, 170), 8, -50, 0), "level_up": ((255, 230, 130), 16, -90, 0),
                 "wind": ((200, 250, 220), 8, -20, 0)}.get(kind)
        if burst:
            color, count, rise, gravity = burst
            self.sparks(x, y, color, count, speed=110, rise=rise, gravity=gravity)

    def sparks(self, x, y, color, count, speed=160, rise=-60, gravity=380, size=3, life=0.5):
        for _ in range(count):
            angle = self.rng.uniform(0, math.tau)
            v = self.rng.uniform(speed * 0.4, speed)
            self.particles.append(Particle(x, y, math.cos(angle) * v, math.sin(angle) * v + rise,
                                           self.rng.uniform(life * 0.6, life), color,
                                           self.rng.choice((size - 1, size, size + 1)), gravity))

    def shatter(self, x, y, colors, count=28):
        """The beaten enemy breaks into drifting pixels."""
        for _ in range(count):
            px, py = x + self.rng.uniform(-40, 40), y + self.rng.uniform(-50, 30)
            self.particles.append(Particle(px, py, self.rng.uniform(-40, 40), self.rng.uniform(-120, -30),
                                           self.rng.uniform(0.6, 1.1), self.rng.choice(colors), 4, -20))

    # --- time -------------------------------------------------------------------------------
    def update(self, dt):
        for effect in self.effects:
            effect.age += dt
        self.effects = [e for e in self.effects if e.age < e.duration]
        for p in self.particles:
            p.age += dt
            p.vy += p.gravity * dt
            p.x += p.vx * dt
            p.y += p.vy * dt
        self.particles = [p for p in self.particles if p.age < p.life]

    # --- drawing ----------------------------------------------------------------------------
    def draw_ground(self, surface, offset=(0, 0)):
        """Effects that sit under the fighters (magic circles)."""
        for effect in self.effects:
            if effect.kind == "charge":
                _charge(surface, effect, offset)

    def draw(self, surface, offset=(0, 0)):
        layer = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        for effect in self.effects:
            painter = PAINTERS.get(effect.kind)
            if painter:
                painter(layer, effect, offset)
        surface.blit(layer, (0, 0))
        ox, oy = offset
        for p in self.particles:
            fade = 1 - p.age / p.life
            size = max(1, round(p.size * (0.5 + fade / 2)))
            pygame.draw.rect(surface, p.color, (round(p.x + ox) - size // 2, round(p.y + oy) - size // 2, size, size))


# --- painters (draw on an alpha layer) ---------------------------------------------------
def _alpha(effect, peak=230):
    t = effect.t
    return round(peak * (1 - t) if t > 0.3 else peak)


def _pos(effect, offset):
    return effect.x + offset[0], effect.y + offset[1]


def _slash(layer, effect, offset):
    x, y = _pos(effect, offset)
    t = effect.t
    reach = min(1.0, t * 3)
    for index, (dx, width) in enumerate(((-10, 6), (0, 10), (10, 5))):
        start = (x + 60 + dx, y - 64)
        end = (x + 60 + dx - 120 * reach, y - 64 + 128 * reach)
        color = (255, 255, 255, _alpha(effect)) if index == 1 else (*effect.color, _alpha(effect, 160))
        pygame.draw.line(layer, color, start, end, width)


def _claw(layer, effect, offset):
    x, y = _pos(effect, offset)
    reach = min(1.0, effect.t * 3)
    for dx in (-18, 0, 18):
        start = (x - 30 + dx, y - 40)
        end = (start[0] + 50 * reach, start[1] + 76 * reach)
        pygame.draw.line(layer, (*effect.color, _alpha(effect)), start, end, 5)
        pygame.draw.line(layer, (255, 240, 230, _alpha(effect)), start, end, 2)


def _impact(layer, effect, offset):
    x, y = _pos(effect, offset)
    r = 10 + effect.t * 40
    alpha = _alpha(effect, 240)
    for index in range(8):
        a = index * math.pi / 4 + 0.3
        inner, outer = r * 0.5, r
        pygame.draw.line(layer, (255, 250, 220, alpha), (x + math.cos(a) * inner, y + math.sin(a) * inner),
                         (x + math.cos(a) * outer, y + math.sin(a) * outer), 3)
    pygame.draw.circle(layer, (255, 255, 255, alpha), (x, y), max(2, round(12 * (1 - effect.t))))


def _fire(layer, effect, offset):
    x, y = _pos(effect, offset)
    t = effect.t
    for index, (r, color) in enumerate(((56, (230, 80, 40)), (40, (255, 150, 60)), (22, (255, 230, 140)))):
        radius = round(r * min(1.0, t * 2.5) * (1.1 - t * 0.3))
        pygame.draw.circle(layer, (*color, _alpha(effect, 200 - index * 10)), (x, y + 10 - index * 6), radius)
    for index in range(6):  # licking flames
        fx = x - 40 + index * 16
        h = 30 + (index * 17) % 24
        top = y - h * min(1.0, t * 3)
        pygame.draw.polygon(layer, (255, 180, 70, _alpha(effect, 200)), [(fx - 7, y + 20), (fx + 7, y + 20), (fx, top)])


def _wind(layer, effect, offset):
    x, y = _pos(effect, offset)
    t = effect.t
    for ring in range(3):
        r = 18 + ring * 16 + t * 20
        start = t * 9 + ring * 2.1
        rect = pygame.Rect(0, 0, round(r * 2), round(r * 1.2))
        rect.center = (x, y - ring * 8)
        pygame.draw.arc(layer, (*effect.color, _alpha(effect)), rect, start, start + 3.6, 4)
        pygame.draw.arc(layer, (240, 255, 248, _alpha(effect)), rect, start + 0.2, start + 1.6, 2)


def _earth(layer, effect, offset):
    x, y = _pos(effect, offset)
    t = effect.t
    ground = FEET + offset[1]
    for index in range(5):  # stone spikes erupting from the ground
        sx = x - 48 + index * 24
        h = (30 + (index * 23) % 30) * min(1.0, t * 3) * (1 - max(0.0, t - 0.6) * 2)
        pygame.draw.polygon(layer, (150, 110, 74, _alpha(effect, 240)), [(sx - 10, ground), (sx + 10, ground),
                                                                        (sx + 2, ground - h)])
        pygame.draw.polygon(layer, (200, 160, 110, _alpha(effect, 240)), [(sx - 2, ground), (sx + 6, ground),
                                                                         (sx + 2, ground - h)])


def _light(layer, effect, offset):
    x, y = _pos(effect, offset)
    t = effect.t
    width = round(70 * (1 - t) + 8)
    alpha = _alpha(effect, 170)
    pygame.draw.rect(layer, (*effect.color, alpha), (x - width // 2, 0, width, FEET + offset[1]))
    pygame.draw.rect(layer, (255, 255, 240, alpha), (x - width // 6, 0, max(2, width // 3), FEET + offset[1]))
    for index in range(4):
        a = t * 6 + index * math.pi / 2
        sx, sy = x + math.cos(a) * 46, y + math.sin(a) * 30
        pygame.draw.line(layer, (255, 255, 230, alpha), (sx - 6, sy), (sx + 6, sy), 2)
        pygame.draw.line(layer, (255, 255, 230, alpha), (sx, sy - 6), (sx, sy + 6), 2)


def _dark(layer, effect, offset):
    x, y = _pos(effect, offset)
    t = effect.t
    alpha = _alpha(effect, 210)
    for index in range(7):  # orbs spiralling in, then a burst
        a = index * math.tau / 7 + t * 5
        r = 80 * (1 - min(1.0, t * 1.6))
        pygame.draw.circle(layer, (120, 70, 180, alpha), (x + math.cos(a) * r, y + math.sin(a) * r * 0.7), 9)
        pygame.draw.circle(layer, (220, 180, 255, alpha), (x + math.cos(a) * r, y + math.sin(a) * r * 0.7), 4)
    if t > 0.55:
        pygame.draw.circle(layer, (150, 90, 210, alpha), (x, y), round(20 + (t - 0.55) * 120), 6)


def _heal(layer, effect, offset):
    x, y = _pos(effect, offset)
    t = effect.t
    alpha = _alpha(effect, 200)
    pygame.draw.ellipse(layer, (*effect.color, alpha // 2), (x - 50, FEET + offset[1] - 12, 100, 24))
    for index in range(5):
        px = x - 36 + index * 18
        py = y + 40 - ((t * 90 + index * 23) % 90)
        pygame.draw.rect(layer, (*effect.color, alpha), (px - 2, py - 7, 4, 14))
        pygame.draw.rect(layer, (*effect.color, alpha), (px - 7, py - 2, 14, 4))


def _guard(layer, effect, offset):
    x, y = _pos(effect, offset)
    x += 52
    t = effect.t
    alpha = _alpha(effect, 220)
    grow = min(1.0, t * 4)
    points = [(x + math.cos(a) * 30 * grow, y + math.sin(a) * 52 * grow)
              for a in (math.pi * k / 3 + math.pi / 6 for k in range(6))]
    pygame.draw.polygon(layer, (*effect.color, alpha // 3), points)
    pygame.draw.polygon(layer, (220, 240, 255, alpha), points, 3)


def _status(layer, effect, offset):
    x, y = _pos(effect, offset)
    t = effect.t
    alpha = _alpha(effect, 230)
    for index in range(6):
        a = index * math.tau / 6 + t * 4
        px, py = x + math.cos(a) * 40, y - 20 + math.sin(a) * 12 - t * 30
        if effect.kind == "stun":  # little stars circling the head
            for dx, dy in ((-5, 0), (5, 0), (0, -5), (0, 5)):
                pygame.draw.line(layer, (*effect.color, alpha), (px, py), (px + dx, py + dy), 2)
        elif effect.kind == "burn":
            pygame.draw.polygon(layer, (*effect.color, alpha), [(px - 6, py + 6), (px + 6, py + 6), (px, py - 10)])
        else:  # poison bubbles
            pygame.draw.circle(layer, (*effect.color, alpha), (px, py), 6, 2)


def _level_up(layer, effect, offset):
    x, y = _pos(effect, offset)
    t = effect.t
    alpha = _alpha(effect, 150)
    for index, width in enumerate((90, 54, 20)):
        w = round(width * (0.6 + 0.4 * math.sin(t * 12 + index)))
        pygame.draw.rect(layer, (*effect.color, alpha // (index + 1) + 30), (x - w // 2, 0, w, FEET + offset[1]))


def _charge(surface, effect, offset):
    x, y = effect.x + offset[0], FEET + offset[1]
    t = effect.t
    layer = pygame.Surface((180, 60), pygame.SRCALPHA)
    alpha = _alpha(effect, 220)
    grow = min(1.0, t * 3)
    rect = pygame.Rect(0, 0, round(150 * grow), round(40 * grow))
    rect.center = (90, 30)
    if rect.width > 4:
        pygame.draw.ellipse(layer, (*effect.color, alpha), rect, 3)
        pygame.draw.ellipse(layer, (*effect.color, alpha // 2), rect.inflate(-30, -10), 2)
        for index in range(6):
            a = t * 8 + index * math.pi / 3
            px, py = 90 + math.cos(a) * rect.width / 2.6, 30 + math.sin(a) * rect.height / 2.6
            pygame.draw.rect(layer, (*effect.color, alpha), (px - 2, py - 2, 4, 4))
    surface.blit(layer, (x - 90, y - 30))


def _miss(layer, effect, offset):
    x, y = _pos(effect, offset)
    alpha = _alpha(effect, 200)
    for index in range(3):
        sy = y - 30 + index * 22
        sx = x + 40 - effect.t * 60
        pygame.draw.line(layer, (*effect.color, alpha), (sx, sy), (sx + 40, sy), 3)


PAINTERS = {"slash": _slash, "claw": _claw, "impact": _impact, "fire": _fire, "wind": _wind, "earth": _earth,
            "light": _light, "dark": _dark, "heal": _heal, "guard": _guard, "poison": _status, "burn": _status,
            "stun": _status, "level_up": _level_up, "miss": _miss}


# --- ambient weather -----------------------------------------------------------------------
AMBIENT = {"forest": "leaves", "canyon": "dust", "volcanic": "embers", "village": "fireflies", "snow": "snow",
           "dungeon_wind": "dust", "dungeon_earth": "dust", "dungeon_fire": "embers", "dungeon_ice": "snow",
           "dungeon_abyss": "motes"}


def draw_ambient(surface, kind, clock, night=False, rain=False, height=374):
    style = AMBIENT.get(kind, "dust")
    if night and style == "leaves":
        style = "fireflies"
    width = surface.get_width()
    for index in range(22):
        seed = index * 97.13
        if style == "leaves":
            x = (seed + clock * (24 + index % 5 * 6) + math.sin(clock * 1.3 + index) * 24) % (width + 40) - 20
            y = (index * 41 + clock * (30 + index % 4 * 8)) % height
            color = ((120, 170, 70), (170, 150, 60), (96, 150, 64))[index % 3]
            tilt = round(math.sin(clock * 3 + index) * 3)
            pygame.draw.polygon(surface, color, [(x - 4, y + tilt), (x, y - 3), (x + 4, y - tilt), (x, y + 3)])
        elif style == "snow":
            x = (seed + clock * 14 + math.sin(clock + index) * 16) % width
            y = (index * 53 + clock * (26 + index % 3 * 12)) % height
            pygame.draw.circle(surface, (248, 250, 255), (round(x), round(y)), 1 + index % 3)
        elif style == "embers":
            x = (seed + math.sin(clock * 1.7 + index) * 20) % width
            y = height - (index * 37 + clock * (40 + index % 4 * 14)) % height
            glow = (255, 150 + (index * 23) % 90, 70)
            pygame.draw.rect(surface, glow, (round(x), round(y), 3, 3))
        elif style == "fireflies":
            if math.sin(clock * 2.5 + index * 1.9) < 0:
                continue
            x = (seed * 3) % width + math.sin(clock * 0.6 + index) * 22
            y = 150 + (index * 61) % 200 + math.cos(clock * 0.8 + index) * 12
            pygame.draw.circle(surface, (120, 150, 60), (round(x), round(y)), 4)
            pygame.draw.circle(surface, (236, 250, 150), (round(x), round(y)), 2)
        else:  # dust or violet motes drifting slowly
            x = (seed + clock * 8) % width
            y = (index * 29 + math.sin(clock * 0.7 + index) * 18) % height
            color = (196, 150, 255) if style == "motes" else (236, 220, 190)
            if (index + int(clock * 2)) % 3:
                pygame.draw.rect(surface, color, (round(x), round(y), 2, 2))
    if rain and style not in ("snow",) and not kind.startswith("dungeon_"):
        for index in range(70):
            x = (index * 97 + clock * 260) % (width + 40) - 20
            y = (index * 53 + clock * 560) % height
            pygame.draw.line(surface, (186, 206, 236), (x, y), (x - 4, y + 13), 1)
