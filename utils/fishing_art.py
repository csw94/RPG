"""Art for the fishing screen.

``backdrop`` paints the still scenery (sky, hills, far trees, water, the near bank) once per
place, time of day and weather and caches it. The other functions draw the moving bits each
frame: clouds, stars, glints, rain rings, reeds, the bending rod, the sagging line, the float,
the fish under the water, splashes and the timing bar.
"""

import math
import random

import pygame

from gameplay.fishing import FISH
from utils.fish_art import OUTLINE, draw_fish

WIDTH, HEIGHT = 800, 500     # the scenery above the wooden footer
WATERLINE = 300
FLOAT_AT = (520, 330)
HOLE = pygame.Rect(0, 0, 150, 56)
HOLE.center = (FLOAT_AT[0], FLOAT_AT[1] + 6)
JUMP_TIME = 0.45             # seconds the caught fish spends leaping before its card shows
CARD_END = 1.95              # the card goes away and the fish drops into the bucket
WIND_UP, RELEASE = 0.38, 0.55  # cast progress: rod swung back by WIND_UP, float let go at RELEASE
BUCKET = (64, WATERLINE + 92)
LINE_SAG = {"wait": 22, "bite": 8, "reel": 0, "caught": 0, "escaped": 34}
ROD_BEND = {"wait": 0.12, "bite": 0.35, "reel": 0.75, "caught": 0.05, "escaped": 0.0}
BANK = [(0, WATERLINE - 10), (250, WATERLINE - 10), (300, WATERLINE + 60), (300, HEIGHT), (0, HEIGHT)]

SKY = {  # top, horizon
    "day": ((92, 156, 222), (198, 228, 246)),
    "evening": ((64, 66, 132), (248, 170, 112)),
    "night": ((8, 12, 34), (38, 48, 94)),
}
RAIN_SKY = {
    "day": ((108, 118, 134), (170, 178, 188)),
    "evening": ((62, 60, 80), (138, 118, 114)),
    "night": ((12, 14, 24), (36, 40, 54)),
}
LIGHT = {"day": (255, 255, 255), "evening": (250, 192, 160), "night": (78, 92, 156)}
RAIN_LIGHT = (190, 196, 206)
GLINT = {"day": (232, 244, 252), "evening": (255, 214, 160), "night": (226, 222, 170)}

PLACES = {
    "village": {"grass": (118, 172, 86), "water": (78, 146, 200), "deep": (34, 86, 148),
                "hills": (126, 166, 122), "trees": (66, 126, 70), "pines": False, "snow": False,
                "lilies": True, "flowers": ((244, 204, 90), (236, 132, 152), (250, 250, 240))},
    "field": {"grass": (110, 164, 80), "water": (70, 136, 192), "deep": (30, 80, 140),
              "hills": (118, 158, 116), "trees": (62, 120, 66), "pines": False, "snow": False,
              "lilies": False, "flowers": ((244, 222, 100), (250, 250, 240))},
    "field_east": {"grass": (88, 140, 72), "water": (58, 120, 132), "deep": (24, 66, 80),
                   "hills": (92, 126, 98), "trees": (46, 98, 58), "pines": True, "snow": False,
                   "lilies": True, "flowers": ((198, 160, 232), (250, 250, 240))},
    "field_north": {"grass": (236, 242, 250), "water": (110, 160, 204), "deep": (44, 84, 134),
                    "hills": (178, 194, 216), "trees": (70, 106, 98), "pines": True, "snow": True,
                    "lilies": False, "flowers": ()},
}
EARTH = (122, 86, 56)
STONE = (128, 128, 132)

_BACKDROPS = {}


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def place(world):
    return PLACES.get(world, PLACES["field"])


def rarity(fish_id):
    """1-3 stars: common, uncommon, rare (by how often the fish bites)."""
    weight = FISH[fish_id]["weight"]
    return 1 if weight >= 30 else 2 if weight >= 10 else 3


# --- geometry ---------------------------------------------------------------------------
def line_curve(start, end, sag, steps=16):
    """Points of a fishing line from ``start`` to ``end`` that hangs ``sag`` pixels at its middle."""
    (x0, y0), (x1, y1) = start, end
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2 + sag * 2
    points = []
    for index in range(steps + 1):
        t = index / steps
        u = 1 - t
        points.append((round(u * u * x0 + 2 * u * t * cx + t * t * x1),
                       round(u * u * y0 + 2 * u * t * cy + t * t * y1)))
    return points


def rod_points(grip, bend, length=104, steps=8, angle=-52):
    """Points along the rod from the grip; ``bend`` 0 is straight, 1 is pulled hard toward the water.

    ``angle`` is the rod's direction in degrees (-90 straight up, 0 pointing at the water).
    """
    x, y = grip
    angle = math.radians(angle)
    points = [(round(x), round(y))]
    for index in range(1, steps + 1):
        angle += bend * 0.32 * (index / steps) ** 2
        x += math.cos(angle) * length / steps
        y += math.sin(angle) * length / steps
        points.append((round(x), round(y)))
    return points


def _ease(t):
    return t * t * (3 - 2 * t)


def cast_angle(t):
    """The rod's angle ``t`` (0 → 1) of the way through a cast: wind up over the shoulder, whip forward, settle."""
    if t < WIND_UP:
        return -52 + (-128 + 52) * _ease(t / WIND_UP)
    if t < RELEASE:
        return -128 + (-22 + 128) * _ease((t - WIND_UP) / (RELEASE - WIND_UP))
    return -22 + (-52 + 22) * _ease((t - RELEASE) / (1 - RELEASE))


def cast_float_pos(tip, t):
    """The float in flight, ``t`` (0 → 1) from the rod tip to where it lands."""
    (x0, y0), (x1, y1) = tip, FLOAT_AT
    return round(x0 + (x1 - x0) * t), round(y0 + (y1 - y0) * t - 340 * t * (1 - t))


def arc_pos(start, end, t, height=120):
    (x0, y0), (x1, y1) = start, end
    return round(x0 + (x1 - x0) * t), round(y0 + (y1 - y0) * t - height * t * (1 - t))


# --- the cached backdrop ----------------------------------------------------------------
def backdrop(world, phase, rain):
    key = (world if world in PLACES else "field", phase, bool(rain))
    if key not in _BACKDROPS:
        _BACKDROPS[key] = _paint_backdrop(*key)
    return _BACKDROPS[key]


def _paint_backdrop(world, phase, rain):
    info = place(world)
    rng = random.Random(world)
    surface = pygame.Surface((WIDTH, HEIGHT))
    top, horizon = (RAIN_SKY if rain else SKY)[phase]
    for y in range(WATERLINE):
        pygame.draw.line(surface, mix(top, horizon, (y / WATERLINE) ** 1.3), (0, y), (WIDTH, y))
    if not rain:
        _sky_body(surface, phase)
    else:
        _rain_clouds(surface, top)

    scenery = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    _hills(scenery, info, rng)
    _far_shore(scenery, info, rng)
    _water(scenery, info, rng)
    _bank(scenery, info, rng)
    light = LIGHT[phase]
    if rain:
        light = tuple(a * b // 255 for a, b in zip(light, RAIN_LIGHT))
    scenery.fill(light + (255,), special_flags=pygame.BLEND_RGBA_MULT)
    surface.blit(scenery, (0, 0))
    return surface


def _sky_body(surface, phase):
    if phase == "day":
        for radius, color in ((46, (226, 240, 250)), (34, (246, 248, 236)), (24, (255, 244, 186))):
            pygame.draw.circle(surface, color, (560, 78), radius)
    elif phase == "evening":
        for radius, color in ((70, (250, 184, 124)), (52, (252, 200, 132)), (36, (255, 222, 150))):
            pygame.draw.circle(surface, color, (600, 236), radius)
    else:
        rng = random.Random(7)
        for _ in range(70):
            x, y = rng.randrange(WIDTH), rng.randrange(230)
            shade = rng.randrange(120, 210)
            surface.set_at((x, y), (shade, shade, min(255, shade + 30)))
        pygame.draw.circle(surface, (60, 70, 120), (560, 82), 34)
        pygame.draw.circle(surface, (244, 238, 200), (560, 82), 22)
        pygame.draw.circle(surface, mix(SKY["night"][0], SKY["night"][1], 0.3), (570, 76), 18)  # crescent


def _rain_clouds(surface, top):
    rng = random.Random(3)
    dark = mix(top, (40, 44, 54), 0.35)
    for _ in range(26):
        x, y, w = rng.randrange(-60, WIDTH), rng.randrange(-30, 90), rng.randrange(120, 240)
        pygame.draw.ellipse(surface, dark, (x, y, w, w // 3))


def _hills(surface, info, rng):
    far = mix(info["hills"], SKY["day"][1], 0.5)
    seed = rng.random() * 6
    if info["snow"]:  # jagged peaks with snow caps
        x = -40
        while x < WIDTH + 40:
            w, h = rng.randrange(120, 200), rng.randrange(80, 150)
            base = WATERLINE - 6
            pygame.draw.polygon(surface, far, [(x, base), (x + w // 2, base - h), (x + w, base)])
            cap = h // 3
            pygame.draw.polygon(surface, (246, 250, 255), [
                (x + w // 2 - cap * w // (2 * h), base - h + cap), (x + w // 2, base - h),
                (x + w // 2 + cap * w // (2 * h), base - h + cap), (x + w // 2 + 4, base - h + cap - 8),
                (x + w // 2 - 6, base - h + cap - 4)])
            x += w * 2 // 3
    else:
        points = [(0, WATERLINE)]
        for x in range(0, WIDTH + 20, 20):
            points.append((x, WATERLINE - 70 - 26 * math.sin(x / 110 + seed) - 10 * math.sin(x / 41)))
        points.append((WIDTH, WATERLINE))
        pygame.draw.polygon(surface, far, points)
    near = mix(info["hills"], SKY["day"][1], 0.15)
    points = [(0, WATERLINE)]
    for x in range(0, WIDTH + 20, 20):
        points.append((x, WATERLINE - 34 - 14 * math.sin(x / 70 + seed * 2) - 6 * math.sin(x / 23)))
    points.append((WIDTH, WATERLINE))
    pygame.draw.polygon(surface, near, points)


def _far_shore(surface, info, rng):
    trees, light = info["trees"], mix(info["trees"], (255, 255, 255), 0.18)
    dark = mix(trees, (0, 0, 0), 0.25)
    pygame.draw.rect(surface, mix(info["grass"], trees, 0.4), (0, WATERLINE - 10, WIDTH, 10))
    x = 236
    while x < WIDTH + 30:
        if info["pines"]:
            h, w = rng.randrange(34, 56), rng.randrange(20, 28)
            base = WATERLINE - 6
            pygame.draw.rect(surface, (78, 56, 40), (x - 2, base - 6, 4, 8))
            for tier in range(3):
                y = base - 4 - tier * h // 4
                half = w // 2 - tier * 3
                pygame.draw.polygon(surface, dark if tier == 0 else trees,
                                    [(x - half, y), (x + half, y), (x, y - h // 2)])
                if info["snow"]:
                    pygame.draw.polygon(surface, (240, 246, 252),
                                        [(x - half // 3, y - h // 3), (x + half // 3, y - h // 3), (x, y - h // 2)])
            x += rng.randrange(14, 22)
        else:
            r = rng.randrange(16, 24)
            top = WATERLINE - 8 - r * 2 + rng.randrange(0, 8)
            pygame.draw.ellipse(surface, dark, (x - r, top + 6, r * 2, r * 2))
            pygame.draw.ellipse(surface, trees, (x - r, top, r * 2, r * 2 - 4))
            pygame.draw.ellipse(surface, light, (x - r // 2, top + 4, r, r // 2))
            x += rng.randrange(18, 28)
    # A soft mirror image of the far shore on the water.
    band = surface.subsurface((0, WATERLINE - 60, WIDTH, 60)).copy()
    mirror = pygame.transform.flip(band, False, True)
    mirror = pygame.transform.scale(mirror, (WIDTH, 36))
    mirror.fill((255, 255, 255, 90), special_flags=pygame.BLEND_RGBA_MULT)
    _water_gradient(surface, info)
    if not info["snow"]:  # ice does not reflect
        surface.blit(mirror, (0, WATERLINE))


def _water_gradient(surface, info):
    if info["snow"]:
        top, bottom = (226, 238, 248), (192, 214, 234)
    else:
        top, bottom = mix(info["water"], SKY["day"][1], 0.3), info["deep"]
    for y in range(WATERLINE, HEIGHT):
        pygame.draw.line(surface, mix(top, bottom, (y - WATERLINE) / (HEIGHT - WATERLINE)) + (255,),
                         (0, y), (WIDTH, y))


def _water(surface, info, rng):
    if info["snow"]:  # a frozen lake: cracks, drifts and the fishing hole
        for _ in range(9):
            x, y = rng.randrange(320, WIDTH), rng.randrange(WATERLINE + 10, HEIGHT)
            points = [(x, y)]
            for _ in range(4):
                x, y = x + rng.randrange(-30, 30), y + rng.randrange(4, 18)
                points.append((x, y))
            pygame.draw.lines(surface, (168, 196, 222), False, points, 1)
        for _ in range(5):
            x, y = rng.randrange(320, WIDTH), rng.randrange(WATERLINE + 30, HEIGHT - 10)
            pygame.draw.ellipse(surface, (244, 248, 254), (x, y, rng.randrange(60, 120), 14))
        rim = HOLE.inflate(16, 10)
        pygame.draw.ellipse(surface, (246, 250, 255), rim)
        for step in range(6):
            ring = HOLE.inflate(-step * 14, -step * 6)
            pygame.draw.ellipse(surface, mix(info["water"], info["deep"], step / 5), ring)
        pygame.draw.ellipse(surface, (150, 186, 214), HOLE, 3)
        pygame.draw.arc(surface, (255, 255, 255), rim, 0.3, 2.8, 2)
        return
    if info["lilies"]:
        for x, y, r in ((390, 372, 16), (664, 422, 20), (728, 336, 13), (452, 462, 18), (610, 352, 11)):
            points = [(x, y)]
            for step in range(15):
                a = math.radians(30 + step * 22)
                points.append((x + math.cos(a) * r, y + math.sin(a) * r * 0.45))
            pygame.draw.polygon(surface, (70, 138, 70), points)
            pygame.draw.polygon(surface, (40, 92, 48), points, 1)
        for x, y in ((664, 418), (452, 458)):
            pygame.draw.circle(surface, (250, 196, 214), (x, y - 3), 5)
            pygame.draw.circle(surface, (252, 236, 150), (x, y - 3), 2)


def _bank(surface, info, rng):
    grass = info["grass"]
    light, dark = mix(grass, (255, 255, 255), 0.12), mix(grass, (0, 0, 0), 0.22)
    shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    for y in range(WATERLINE - 10, HEIGHT):
        pygame.draw.line(shade, mix(light, dark, (y - WATERLINE + 10) / (HEIGHT - WATERLINE + 10)) + (255,),
                         (0, y), (310, y))
    mask = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    pygame.draw.polygon(mask, (255, 255, 255, 255), BANK)
    shade.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    edge = (170, 192, 214) if info["snow"] else EARTH
    pygame.draw.polygon(surface, edge, [(250, WATERLINE - 10), (262, WATERLINE - 4), (312, WATERLINE + 66),
                                        (312, HEIGHT), (300, HEIGHT), (300, WATERLINE + 60)])
    surface.blit(shade, (0, 0))
    pygame.draw.lines(surface, OUTLINE, False, BANK[:4], 3)
    for _ in range(5):  # wet stones at the water's edge
        x, y = rng.randrange(296, 330), rng.randrange(WATERLINE + 70, HEIGHT - 10)
        pygame.draw.ellipse(surface, STONE, (x, y, 18, 10))
        pygame.draw.ellipse(surface, mix(STONE, (255, 255, 255), 0.3), (x + 3, y + 1, 8, 4))
        pygame.draw.ellipse(surface, OUTLINE, (x, y, 18, 10), 1)
    for _ in range(34):  # tufts, flowers, snow ripples
        x, y = rng.randrange(10, 240), rng.randrange(WATERLINE + 2, HEIGHT - 8)
        if info["snow"]:
            pygame.draw.arc(surface, (196, 212, 232), (x, y, 26, 8), 0, math.pi, 1)
            continue
        for dx in (-3, 0, 3):
            pygame.draw.line(surface, dark, (x, y), (x + dx, y - 6), 1)
        if info["flowers"] and rng.random() < 0.35:
            pygame.draw.circle(surface, rng.choice(info["flowers"]), (x + 5, y - 3), 2)
    _bucket(surface, BUCKET)


def _bucket(surface, bottom):
    x, y = bottom
    body = [(x - 18, y - 30), (x + 18, y - 30), (x + 14, y), (x - 14, y)]
    pygame.draw.polygon(surface, (150, 104, 66), body)
    for band in (y - 24, y - 8):
        pygame.draw.line(surface, (96, 96, 104), (x - 17, band), (x + 17, band), 3)
    pygame.draw.polygon(surface, OUTLINE, body, 2)
    pygame.draw.ellipse(surface, (70, 120, 170), (x - 16, y - 35, 32, 10))
    pygame.draw.ellipse(surface, OUTLINE, (x - 18, y - 36, 36, 12), 2)
    pygame.draw.arc(surface, OUTLINE, (x - 18, y - 52, 36, 34), 0.2, math.pi - 0.2, 2)


# --- moving bits ------------------------------------------------------------------------
def draw_ambient(surface, world, phase, rain, clock):
    """Clouds, twinkling stars, glints on the water, fireflies, swaying reeds."""
    info = place(world)
    if not rain:
        cloud = {"day": (250, 252, 255), "evening": (250, 206, 186), "night": (40, 48, 86)}[phase]
        for index, (y, size, speed) in enumerate(((48, 1.0, 7), (110, 0.7, 11), (160, 0.55, 5))):
            x = (index * 290 + clock * speed) % (WIDTH + 240) - 120
            for dx, dy, w, h in ((0, 10, 110, 30), (22, -4, 56, 34), (52, 2, 46, 28)):
                pygame.draw.ellipse(surface, cloud, (x + dx * size, y + dy * size, w * size, h * size))
        if phase == "night":
            for index in range(14):
                twinkle = (math.sin(clock * 2.2 + index * 1.7) + 1) / 2
                if twinkle > 0.55:
                    x, y = (index * 157) % WIDTH, 16 + (index * 61) % 190
                    pygame.draw.line(surface, (240, 240, 255), (x - 2, y), (x + 2, y))
                    pygame.draw.line(surface, (240, 240, 255), (x, y - 2), (x, y + 2))
    if not rain and phase != "night":
        _birds(surface, phase, clock)
    if not info["snow"]:
        _swimmers(surface, clock)
        _water_glints(surface, info, phase, rain, clock)
        _leaping_fish(surface, info, phase, rain, clock)
        _reeds(surface, phase, clock)
        if phase == "day" and not rain:
            _dragonfly(surface, clock)
        if phase == "night" and not rain:
            for index in range(8):
                x = 60 + (index * 83) % 260 + math.sin(clock * 0.7 + index) * 18
                y = WATERLINE - 30 + (index * 37) % 90 + math.cos(clock * 0.9 + index * 2) * 10
                if math.sin(clock * 3 + index * 2.3) > -0.2:
                    pygame.draw.circle(surface, (120, 150, 60), (round(x), round(y)), 4)
                    pygame.draw.circle(surface, (236, 250, 150), (round(x), round(y)), 2)


def _water_glints(surface, info, phase, rain, clock):
    light = mix(info["water"], (255, 255, 255), 0.4)
    if phase != "day" or rain:
        light = mix(light, LIGHT[phase], 0.5) if not rain else mix(info["deep"], (200, 210, 220), 0.35)
        light = tuple(a * b // 255 for a, b in zip(light, LIGHT[phase]))
    for row in range(6):
        y = WATERLINE + 22 + row * 30
        offset = (clock * (14 + row * 3)) % 90
        for x in range(320 - 90, WIDTH, 90):
            length = 18 + (x * 7 + row * 11) % 16
            pygame.draw.line(surface, light, (x + offset, y), (x + offset + length, y), 2)
    if not rain:  # the sun's or moon's path on the water
        sun_x = 600 if phase == "evening" else 560
        for index, y in enumerate(range(WATERLINE + 6, WATERLINE + 150, 9)):
            width = 8 + (index % 3) * 6 + round(4 * math.sin(clock * 3 + index))
            x = sun_x + round(5 * math.sin(clock * 1.5 + index * 0.9))
            pygame.draw.line(surface, GLINT[phase], (x - width, y), (x + width, y), 2)


_SHADOWS = {}


def _shadow(fish_id, length, facing, alpha):
    key = (fish_id, length, facing, alpha)
    if key not in _SHADOWS:
        image = pygame.Surface((length + 20, length), pygame.SRCALPHA)
        draw_fish(image, (image.get_width() // 2, length // 2), fish_id, length, silhouette=True, facing=facing)
        image.fill((255, 255, 255, alpha), special_flags=pygame.BLEND_RGBA_MULT)
        _SHADOWS[key] = image
    return _SHADOWS[key]


def _swimmers(surface, clock):
    """Two fish drifting lazily under the water."""
    for index, (y, speed, start) in enumerate(((404, 16, 0), (458, -11, 260))):
        span = WIDTH - 360
        x = 340 + (start + clock * speed) % span if speed > 0 else 340 + span - (start - clock * speed) % span
        y += round(math.sin(clock * 0.8 + index * 2) * 6)
        image = _shadow("crucian", 40 - index * 8, 1 if speed > 0 else -1, 60)
        surface.blit(image, image.get_rect(center=(round(x), y)))


def _leaping_fish(surface, info, phase, rain, clock, period=5.5, air=0.7):
    """Now and then a small fish jumps far out on the water."""
    cycle, t = divmod(clock + 2.0, period)
    rng = random.Random(int(cycle) * 7 + 3)
    x, y = rng.randrange(560, WIDTH - 40), rng.randrange(WATERLINE + 16, WATERLINE + 60)
    facing = rng.choice((-1, 1))
    ring = mix(info["water"], (255, 255, 255), 0.4)
    ring = tuple(a * b // 255 for a, b in zip(ring, LIGHT[phase]))
    if t < air:
        k = t / air
        fx, fy = x + facing * round(40 * k), y - round(84 * k * (1 - k) * 2)
        draw_fish(surface, (fx, fy), "crucian", 28, silhouette=True, facing=facing)
        draw_splash(surface, (x, y), k * 1.6, ring, drops=5)
    if air * 0.9 < t < air + 1.4:
        draw_ripples(surface, (x + facing * 40, y), t - air, 2, 1.0, 22, ring)


def _birds(surface, phase, clock):
    color = (60, 64, 80) if phase == "day" else (90, 60, 70)
    for index in range(3):
        x = (clock * 34 + index * 26) % (WIDTH + 200) - 100
        y = 110 + index * 14 - (index % 2) * 10
        flap = round(math.sin(clock * 9 + index) * 4)
        pygame.draw.lines(surface, color, False, [(x - 7, y - 2 + flap), (x, y + 2), (x + 7, y - 2 + flap)], 2)


def _dragonfly(surface, clock):
    x = 330 + math.sin(clock * 0.9) * 34 + math.sin(clock * 3.1) * 6
    y = WATERLINE + 34 + math.sin(clock * 2.1) * 12
    x, y = round(x), round(y)
    wing = (220, 236, 250) if math.sin(clock * 40) > 0 else (190, 210, 236)
    pygame.draw.ellipse(surface, wing, (x - 7, y - 5, 7, 4))
    pygame.draw.ellipse(surface, wing, (x + 1, y - 5, 7, 4))
    pygame.draw.line(surface, (60, 110, 190), (x - 6, y), (x + 6, y), 2)
    pygame.draw.circle(surface, (40, 80, 150), (x + 6, y), 2)


def draw_bucket_fish(surface, count):
    """Fish tails poking out of the bucket, one per few fish caught (up to three)."""
    x, y = BUCKET
    for index in range(min(3, (count + 2) // 3)):
        fx = x - 9 + index * 9
        tail = [(fx, y - 34), (fx - 5, y - 46 + index * 2), (fx + 5, y - 46 + index * 2)]
        pygame.draw.polygon(surface, (150, 140, 92), tail)
        pygame.draw.polygon(surface, OUTLINE, tail, 1)


def _reeds(surface, phase, clock):
    stem = tuple(a * b // 255 for a, b in zip((84, 120, 60), LIGHT[phase]))
    head = tuple(a * b // 255 for a, b in zip((122, 84, 52), LIGHT[phase]))
    for index, (x, y, h) in enumerate(((292, WATERLINE + 76, 52), (306, WATERLINE + 92, 64),
                                       (318, WATERLINE + 70, 46), (334, WATERLINE + 112, 58),
                                       (284, WATERLINE + 132, 70))):
        sway = math.sin(clock * 1.6 + index) * 4
        top = (x + sway, y - h)
        pygame.draw.line(surface, stem, (x, y), top, 2)
        pygame.draw.line(surface, stem, (x, y), (x - 8 + sway / 2, y - h // 2), 2)
        pygame.draw.ellipse(surface, head, (top[0] - 3, top[1], 6, 16))


def draw_weather(surface, frozen, clock):
    """Falling rain with rings on the water, or snow over the frozen lake."""
    if frozen:
        for index in range(90):
            size = 1 + index % 3
            x = (index * 97 + clock * (30 + size * 12) + math.sin(clock + index) * 14) % (WIDTH + 40) - 20
            y = (index * 53 + clock * (50 + size * 22)) % HEIGHT
            pygame.draw.circle(surface, (245, 248, 255), (round(x), round(y)), size)
        return
    for index in range(16):  # raindrops landing on the water
        period = 0.9
        t = (clock + index * 0.37) % period / period
        cycle = int((clock + index * 0.37) / period)
        rng = random.Random(index * 1000 + cycle)
        x, y = rng.randrange(330, WIDTH - 10), rng.randrange(WATERLINE + 10, HEIGHT - 10)
        r = 2 + t * 12
        pygame.draw.ellipse(surface, (176, 200, 226), (x - r, y - r / 3, r * 2, r * 2 / 3), 1)
    for index in range(90):
        x = (index * 97 + clock * 260) % (WIDTH + 40) - 20
        y = (index * 53 + clock * 540) % HEIGHT
        pygame.draw.line(surface, (186, 206, 236), (x, y), (x - 4, y + 13), 1)


def draw_rod(surface, grip, bend, angle=-52):
    """A tapered rod with a cork grip and a reel; returns the tip."""
    points = rod_points(grip, bend, angle=angle)
    for index, (start, end) in enumerate(zip(points, points[1:])):
        width = max(2, 6 - index * 4 // len(points))
        pygame.draw.line(surface, OUTLINE, start, end, width + 2)
    for index, (start, end) in enumerate(zip(points, points[1:])):
        width = max(1, 5 - index * 4 // len(points))
        pygame.draw.line(surface, (176, 120, 70) if index > 1 else (128, 84, 50), start, end, width)
        if width > 2:
            pygame.draw.line(surface, (214, 164, 110), start, end, 1)
    gx, gy = grip
    pygame.draw.line(surface, OUTLINE, (gx - 6, gy + 8), (gx + 6, gy - 7), 9)
    pygame.draw.line(surface, (204, 160, 108), (gx - 5, gy + 7), (gx + 5, gy - 6), 6)
    pygame.draw.circle(surface, OUTLINE, (gx + 10, gy - 2), 7)
    pygame.draw.circle(surface, (180, 186, 196), (gx + 10, gy - 2), 5)
    pygame.draw.circle(surface, (96, 100, 110), (gx + 10, gy - 2), 2)
    return points[-1]


def draw_line(surface, start, end, sag):
    pygame.draw.lines(surface, (244, 244, 236), False, line_curve(start, end, sag), 1)


def draw_ripples(surface, pos, clock, count, period, size, color):
    x, y = pos
    for ring in range(count):
        t = (clock / period + ring / count) % 1
        r = 6 + t * size
        rect = pygame.Rect(0, 0, round(r * 2), max(2, round(r * 2 / 3)))
        rect.center = (x, y + 4)
        pygame.draw.ellipse(surface, color, rect, 1)


def draw_float(surface, pos, water):
    """A red-and-white float with a little antenna, half under ``water`` (None while it flies)."""
    x, y = pos
    pygame.draw.line(surface, OUTLINE, (x, y - 8), (x, y - 18), 3)
    pygame.draw.line(surface, (250, 214, 70), (x, y - 12), (x, y - 18), 1)
    pygame.draw.circle(surface, OUTLINE, (x, y), 9)
    pygame.draw.circle(surface, (236, 72, 60), (x, y), 7, draw_top_left=True, draw_top_right=True)
    pygame.draw.circle(surface, (250, 250, 240), (x, y), 7, draw_bottom_left=True, draw_bottom_right=True)
    pygame.draw.circle(surface, (255, 150, 140), (x - 3, y - 3), 2)
    if water is None:  # in the air: nothing to sink into
        return
    cover = pygame.Rect(x - 11, y + 3, 22, 8)
    pygame.draw.ellipse(surface, water, cover)
    pygame.draw.line(surface, mix(water, (255, 255, 255), 0.5), (x - 9, y + 4), (x + 9, y + 4), 1)


def draw_splash(surface, pos, t, color=(230, 242, 252), drops=8):
    """Droplets flying out of the water, ``t`` going 0 → 1."""
    if not 0 <= t <= 1:
        return
    x, y = pos
    for index in range(drops):
        spread = (index - (drops - 1) / 2) * 7
        height = 26 + (index * 13) % 18
        dx = spread * t * 1.6
        dy = -height * 4 * t * (1 - t)
        r = max(1, round(3 * (1 - t)) + 1)
        pygame.draw.circle(surface, color, (round(x + dx), round(y + dy)), r)


def draw_fish_shadow(surface, center, fish_id, clock):
    """The hooked fish thrashing under the water, as a dim silhouette."""
    shadow = pygame.Surface((90, 50), pygame.SRCALPHA)
    facing = 1 if math.cos(clock * 2.3) > 0 else -1
    draw_fish(shadow, (45, 25), fish_id, 58, silhouette=True, facing=facing)
    shadow.fill((255, 255, 255, 120), special_flags=pygame.BLEND_RGBA_MULT)
    surface.blit(shadow, shadow.get_rect(center=center))


def jump_pos(start, t):
    """Where the leaping fish is, ``t`` going 0 → 1 from the float up toward the hero."""
    (x0, y0), (x1, y1) = start, (330, 230)
    return round(x0 + (x1 - x0) * t), round(y0 + (y1 - y0) * t - 150 * t * (1 - t))


def draw_light_rays(surface, center, clock, radius=64, color=(250, 236, 178)):
    cx, cy = center
    for index in range(10):
        a = clock * 0.6 + index * math.pi / 5
        b = a + 0.18
        pygame.draw.polygon(surface, color, [(cx, cy), (cx + math.cos(a) * radius, cy + math.sin(a) * radius),
                                             (cx + math.cos(b) * radius, cy + math.sin(b) * radius)])


def draw_star(surface, center, r, filled):
    cx, cy = center
    points = []
    for index in range(10):
        a = -math.pi / 2 + index * math.pi / 5
        rr = r if index % 2 == 0 else r * 0.45
        points.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    pygame.draw.polygon(surface, (246, 200, 70) if filled else (214, 200, 168), points)
    pygame.draw.polygon(surface, OUTLINE, points, 1)


def draw_bar(surface, bar, rnd, clock):
    """The reel bar: a wooden frame, the green catch zone (glowing when the needle is in it), the needle."""
    pygame.draw.rect(surface, OUTLINE, bar.inflate(10, 10), border_radius=8)
    pygame.draw.rect(surface, (150, 104, 66), bar.inflate(6, 6), border_radius=7)
    for y in range(bar.top, bar.bottom):
        t = (y - bar.top) / bar.height
        pygame.draw.line(surface, mix((246, 236, 208), (212, 194, 154), t), (bar.left, y), (bar.right - 1, y))
    zone = pygame.Rect(0, bar.y, round(bar.width * rnd.zone), bar.height)
    zone.centerx = bar.x + round(bar.width * rnd.zone_center)
    inside = abs(rnd.needle - rnd.zone_center) <= rnd.zone / 2
    glow = (0.5 + 0.5 * math.sin(clock * 14)) if inside else 0
    base = mix((96, 176, 96), (150, 226, 130), glow)
    pygame.draw.rect(surface, base, zone)
    pygame.draw.rect(surface, mix(base, (255, 255, 255), 0.35), (zone.x, zone.y, zone.width, zone.height // 3))
    pygame.draw.line(surface, (52, 120, 60), (zone.centerx, zone.top + 3), (zone.centerx, zone.bottom - 4), 1)
    pygame.draw.rect(surface, (52, 120, 60), zone, 2)
    x = bar.x + round(bar.width * rnd.needle)
    pygame.draw.line(surface, OUTLINE, (x, bar.y - 4), (x, bar.bottom + 4), 4)
    pygame.draw.line(surface, (250, 214, 80), (x, bar.y - 4), (x, bar.bottom + 4), 2)
    tri = [(x - 9, bar.y - 18), (x + 9, bar.y - 18), (x, bar.y - 4)]
    pygame.draw.polygon(surface, (250, 214, 80), tri)
    pygame.draw.polygon(surface, OUTLINE, tri, 2)
