"""Rosa's kitchen: a plate (or bowl) for every dish, a covered cloche for unknown ones, and the stove."""

import math

import pygame

from gameplay.cooking import RECIPES
from gameplay.fishing import FISH
from utils.fish_art import OUTLINE, draw_fish

STYLES = ("braise", "grill", "fried", "soup", "skewer", "feast", "steak", "dessert", "rice", "stew")
STYLE = {
    "crucian_stew": "braise", "salted_trout": "grill", "herb_bass": "grill", "smelt_fritters": "fried",
    "catfish_soup": "soup", "minnow_skewers": "skewer", "golden_carp_feast": "feast", "frost_trout_steak": "steak",
    "star_salmon_course": "feast", "moon_eel_grill": "grill", "loach_soup": "soup", "jelly_pudding": "dessert",
    "wolf_stew": "stew", "mushroom_soup": "soup", "spiced_fish_rice": "rice", "bat_wing_crisps": "fried",
    "scorpion_skewers": "skewer", "pepper_stew": "stew", "frost_sorbet": "dessert",
    "turnip_pickle": "soup", "carrot_soup": "soup", "berry_tart": "dessert",
}
SAUCE = {  # broth colours for bowls
    "crucian_stew": (140, 80, 40), "catfish_soup": (204, 74, 44), "loach_soup": (196, 146, 74),
    "mushroom_soup": (238, 224, 192), "wolf_stew": (150, 92, 52), "pepper_stew": (214, 62, 34),
    "spiced_fish_rice": (240, 214, 150), "turnip_pickle": (236, 196, 196), "carrot_soup": (240, 150, 60),
}
GARNISH = {"herb_bass": "herbs", "star_salmon_course": "stars", "golden_carp_feast": "gold",
           "frost_trout_steak": "frost", "frost_sorbet": "frost", "moon_eel_grill": "glaze"}
PLATE, PLATE_IN = (246, 244, 236), (224, 222, 212)
BOWL, BOWL_DARK = (196, 120, 84), (150, 86, 60)


def style(recipe_id):
    return STYLE.get(recipe_id, "stew")


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def _main_colors(recipe_id):
    """(main, light, dark) colours of the dish's first ingredient or fish."""
    recipe = RECIPES[recipe_id]
    if recipe.get("crops"):
        from gameplay.garden import CROPS
        return CROPS[next(iter(recipe["crops"]))]["colors"]
    if recipe.get("ingredients"):
        from gameplay.ingredients import INGREDIENTS
        return INGREDIENTS[next(iter(recipe["ingredients"]))]["colors"]
    body, belly, fin = FISH[next(iter(recipe["fish"]))]["colors"]
    return body, belly, fin


def _first_fish(recipe_id):
    fish = RECIPES[recipe_id]["fish"]
    return next(iter(fish)) if fish else None


def _plate(surface, cx, cy, size, rim=PLATE):
    rect = pygame.Rect(0, 0, size, round(size * 0.42))
    rect.center = (cx, cy + round(size * 0.14))
    pygame.draw.ellipse(surface, OUTLINE, rect.inflate(4, 4))
    pygame.draw.ellipse(surface, rim, rect)
    pygame.draw.ellipse(surface, PLATE_IN, rect.inflate(-size // 5, -size // 10))
    return rect


def _bowl(surface, cx, cy, size, broth):
    w = round(size * 0.9)
    foot = pygame.Rect(0, 0, w // 3, round(size * 0.1))
    foot.midtop = (cx, cy + round(size * 0.24))
    pygame.draw.rect(surface, OUTLINE, foot.inflate(4, 4), border_radius=3)
    pygame.draw.rect(surface, BOWL_DARK, foot, border_radius=3)
    half = [(cx + math.cos(a) * w / 2, cy + 2 + math.sin(a) * size * 0.3)
            for a in (math.pi * step / 16 for step in range(17))]
    pygame.draw.polygon(surface, BOWL, half)
    pygame.draw.polygon(surface, OUTLINE, half, 2)
    pygame.draw.arc(surface, mix(BOWL, (255, 255, 255), 0.3), (cx - w // 2 + 8, cy - size * 0.2, w - 16, size * 0.44),
                    math.pi * 1.1, math.pi * 1.4, 3)
    rim = pygame.Rect(0, 0, w, round(size * 0.26))
    rim.center = (cx, cy + 2)
    pygame.draw.ellipse(surface, OUTLINE, rim.inflate(4, 4))
    pygame.draw.ellipse(surface, mix(BOWL, (255, 255, 255), 0.25), rim)
    pygame.draw.ellipse(surface, broth, rim.inflate(-8, -6))
    return rim


def _steam(surface, cx, top, size, clock=0.0):
    for index in (-1, 0, 1):
        x = cx + index * size // 6
        points = [(x + round(math.sin(clock * 3 + step * 0.9 + index) * 4), top - step * size // 14)
                  for step in range(5)]
        pygame.draw.lines(surface, (250, 250, 246), False, points, 2)


def _chunks(surface, rim, colors, count=5):
    main, light, dark = colors
    for index in range(count):
        a = index * 2.3
        x = rim.centerx + math.cos(a) * rim.width * 0.28
        y = rim.centery + math.sin(a) * rim.height * 0.22
        r = max(3, rim.width // 12)
        pygame.draw.circle(surface, dark, (round(x), round(y) + 1), r)
        pygame.draw.circle(surface, main if index % 2 else light, (round(x), round(y)), r)


def _garnish(surface, recipe_id, cx, cy, size):
    kind = GARNISH.get(recipe_id)
    if kind == "herbs":
        for dx in (-size // 4, size // 5):
            pygame.draw.ellipse(surface, (86, 150, 70), (cx + dx, cy - size // 10, size // 9, size // 16))
    elif kind in ("stars", "gold"):
        color = (250, 220, 110)
        for index, dx in enumerate((-size // 3, size // 3, 0)):
            x, y = cx + dx, cy - size // 5 - (index == 2) * size // 10
            pygame.draw.line(surface, color, (x - 4, y), (x + 4, y), 2)
            pygame.draw.line(surface, color, (x, y - 4), (x, y + 4), 2)
    elif kind == "frost":
        for dx in (-size // 3, size // 4):
            pygame.draw.polygon(surface, (190, 230, 255), [(cx + dx, cy - size // 4), (cx + dx + 5, cy - size // 6),
                                                         (cx + dx, cy - size // 10), (cx + dx - 5, cy - size // 6)])
    elif kind == "glaze":
        pygame.draw.line(surface, (240, 236, 200), (cx - size // 4, cy - 4), (cx + size // 4, cy - 6), 2)


def draw_dish(surface, center, recipe_id, size=90, clock=0.0):
    """The finished dish, about ``size`` pixels wide."""
    cx, cy = center
    kind = style(recipe_id)
    colors = _main_colors(recipe_id)
    main, light, dark = colors
    if kind in ("soup", "stew", "braise", "rice"):
        broth = SAUCE.get(recipe_id, mix(main, (230, 200, 150), 0.5))
        rim = _bowl(surface, cx, cy - size // 8, size, broth)
        if kind == "rice":
            mound = rim.inflate(-rim.width // 4, 0)
            mound.bottom = rim.centery + 4
            pygame.draw.ellipse(surface, (250, 246, 230), mound)
            _chunks(surface, rim, colors, 4)
        elif kind == "braise" and _first_fish(recipe_id):
            draw_fish(surface, rim.center, _first_fish(recipe_id), round(rim.width * 0.7))
            pygame.draw.ellipse(surface, mix(broth, (0, 0, 0), 0.1), rim.inflate(-rim.width // 2, -rim.height // 2), 2)
        else:
            _chunks(surface, rim, colors)
        _steam(surface, cx, rim.top - 4, size, clock)
    elif kind == "dessert":
        _plate(surface, cx, cy, round(size * 0.8))
        if recipe_id == "berry_tart":
            crust = pygame.Rect(0, 0, size * 3 // 5, size // 4)
            crust.midbottom = (cx, cy + size // 8)
            pygame.draw.rect(surface, OUTLINE, crust.inflate(4, 4), border_radius=6)
            pygame.draw.rect(surface, (222, 170, 100), crust, border_radius=5)
            pygame.draw.ellipse(surface, (250, 236, 220), (crust.x + 3, crust.y - 4, crust.width - 6, 10))
            for index in range(5):
                bx = crust.x + 8 + index * (crust.width - 16) // 4
                pygame.draw.circle(surface, OUTLINE, (bx, crust.y - 2), max(4, size // 14) + 1)
                pygame.draw.circle(surface, main, (bx, crust.y - 2), max(4, size // 14))
                pygame.draw.circle(surface, (255, 230, 120), (bx, crust.y - 3), 1)
        elif recipe_id == "frost_sorbet":
            cup = [(cx - size // 4, cy - size // 8), (cx + size // 4, cy - size // 8), (cx + size // 8, cy + size // 6),
                   (cx - size // 8, cy + size // 6)]
            pygame.draw.polygon(surface, (210, 236, 250), cup)
            pygame.draw.polygon(surface, OUTLINE, cup, 2)
            pygame.draw.ellipse(surface, (246, 250, 255), (cx - size // 4, cy - size // 3, size // 2, size // 4))
            pygame.draw.ellipse(surface, OUTLINE, (cx - size // 4, cy - size // 3, size // 2, size // 4), 2)
        else:
            dome = pygame.Rect(0, 0, size // 2, size * 2 // 5)
            dome.midbottom = (cx, cy + size // 8)
            pygame.draw.ellipse(surface, OUTLINE, dome.inflate(4, 4))
            pygame.draw.ellipse(surface, main, dome)
            pygame.draw.ellipse(surface, light, (dome.x + 6, dome.y + 5, dome.width // 3, dome.height // 4))
            pygame.draw.circle(surface, (230, 60, 70), (cx, dome.top + 2), max(3, size // 18))
    elif kind == "skewer":
        _plate(surface, cx, cy, size)
        start, end = (cx - size * 2 // 5, cy + size // 6), (cx + size * 2 // 5, cy - size // 8)
        pygame.draw.line(surface, OUTLINE, start, end, 4)
        pygame.draw.line(surface, (210, 180, 120), start, end, 2)
        for index in range(4):
            t = 0.2 + index * 0.2
            x, y = start[0] + (end[0] - start[0]) * t, start[1] + (end[1] - start[1]) * t
            piece = pygame.Rect(0, 0, size // 7, size // 6)
            piece.center = (round(x), round(y))
            pygame.draw.rect(surface, OUTLINE, piece.inflate(3, 3), border_radius=3)
            pygame.draw.rect(surface, mix(main if index % 2 else light, (150, 90, 40), 0.3), piece, border_radius=3)
    elif kind == "fried":
        _plate(surface, cx, cy, size)
        golden = (222, 170, 72) if recipe_id != "bat_wing_crisps" else mix(main, (120, 80, 50), 0.4)
        for index, (dx, dy) in enumerate(((-18, 2), (0, -4), (18, 2), (-9, -12), (9, -12))):
            piece = pygame.Rect(0, 0, size // 4, size // 7)
            piece.center = (cx + dx * size // 90, cy + dy * size // 90)
            pygame.draw.ellipse(surface, OUTLINE, piece.inflate(3, 3))
            pygame.draw.ellipse(surface, golden, piece)
            pygame.draw.circle(surface, mix(golden, (255, 255, 255), 0.4), (piece.x + 5, piece.y + 3), 2)
    elif kind == "steak":
        _plate(surface, cx, cy, size)
        meat = pygame.Rect(0, 0, size // 2, size // 4)
        meat.center = (cx, cy + 2)
        pygame.draw.rect(surface, OUTLINE, meat.inflate(4, 4), border_radius=8)
        pygame.draw.rect(surface, (226, 140, 110), meat, border_radius=7)
        for dx in (-size // 8, 0, size // 8):
            pygame.draw.line(surface, (140, 70, 50), (cx + dx - 6, meat.top + 3), (cx + dx + 6, meat.bottom - 3), 3)
    else:  # grill and feast: the fish itself on a plate
        rim = (250, 226, 140) if kind == "feast" else PLATE
        plate = _plate(surface, cx, cy, size, rim)
        fish = _first_fish(recipe_id)
        length = round(size * (0.78 if kind == "feast" else 0.66))
        body = draw_fish(surface, (cx, plate.centery - size // 10), fish, length)
        for index in range(3):  # grill marks
            x = body.x + body.width * (index + 1) // 4
            pygame.draw.line(surface, (90, 60, 40), (x - 4, body.top + 3), (x + 4, body.bottom - 3), 2)
        pygame.draw.circle(surface, (250, 226, 90), (plate.right - size // 7, plate.centery), max(3, size // 14))
        pygame.draw.circle(surface, OUTLINE, (plate.right - size // 7, plate.centery), max(3, size // 14), 1)
    _garnish(surface, recipe_id, cx, cy, size)


def draw_cloche(surface, center, size=90):
    """A covered dish: what Rosa will make once you have found the ingredients."""
    cx, cy = center
    plate = _plate(surface, cx, cy, size)
    dome = pygame.Rect(0, 0, round(size * 0.74), round(size * 0.62))
    dome.midbottom = (cx, plate.centery + 2)
    half = [(dome.centerx + math.cos(a) * dome.width / 2, dome.bottom - math.sin(a) * dome.height)
            for a in (math.pi * step / 16 for step in range(17))]
    pygame.draw.polygon(surface, (196, 202, 212), half)
    pygame.draw.polygon(surface, OUTLINE, half, 3)
    pygame.draw.ellipse(surface, (236, 240, 246), (dome.x + dome.width // 6, dome.y + dome.height // 6,
                                                   dome.width // 5, dome.height // 3))
    pygame.draw.circle(surface, OUTLINE, (cx, dome.top - 2), max(4, size // 16))
    pygame.draw.circle(surface, (176, 182, 194), (cx, dome.top - 2), max(3, size // 16) - 1)


def draw_stove(surface, rect, clock, boil=0.3):
    """A brick hearth with a crackling fire and a bubbling pot. ``boil`` 0-1 sets how hard it boils.

    Returns the centre of the pot's mouth (where ingredients drop in).
    """
    k = rect.height / 120
    cx = rect.centerx
    hearth = pygame.Rect(0, 0, round(170 * k), round(54 * k))
    hearth.midbottom = rect.midbottom
    pygame.draw.rect(surface, OUTLINE, hearth.inflate(4, 4))
    pygame.draw.rect(surface, (150, 78, 60), hearth)
    for row in range(3):
        y = hearth.y + round(row * 18 * k)
        pygame.draw.line(surface, (110, 56, 44), (hearth.x, y), (hearth.right, y), 2)
        for col in range(5):
            x = hearth.x + round((col * 36 + (row % 2) * 18) * k)
            pygame.draw.line(surface, (110, 56, 44), (x, y), (x, y + round(18 * k)), 2)
    mouth = pygame.Rect(0, 0, round(90 * k), round(30 * k))
    mouth.midbottom = (cx, hearth.bottom - round(6 * k))
    pygame.draw.rect(surface, (40, 24, 22), mouth, border_top_left_radius=round(14 * k),
                     border_top_right_radius=round(14 * k))
    for index in range(5):  # flames
        fx = mouth.x + round((12 + index * 16) * k)
        h = (14 + 10 * abs(math.sin(clock * (6 + index) + index)) + boil * 10) * k
        base = mouth.bottom
        pygame.draw.polygon(surface, (240, 120, 50), [(fx - 8 * k, base), (fx + 8 * k, base), (fx, base - h)])
        pygame.draw.polygon(surface, (255, 220, 120), [(fx - 4 * k, base), (fx + 4 * k, base), (fx, base - h * 0.55)])
    pot = pygame.Rect(0, 0, round(110 * k), round(56 * k))
    pot.midbottom = (cx, hearth.top + round(10 * k))
    pygame.draw.ellipse(surface, OUTLINE, pot.inflate(4, 4))
    pygame.draw.ellipse(surface, (70, 66, 72), pot)
    pygame.draw.ellipse(surface, (110, 106, 116), (pot.x + 8 * k, pot.y + 10 * k, pot.width // 4, pot.height // 4))
    for side in (-1, 1):
        handle = (cx + side * (pot.width // 2 + round(4 * k)), pot.y + round(14 * k))
        pygame.draw.circle(surface, OUTLINE, handle, round(7 * k), max(2, round(3 * k)))
    rim = pygame.Rect(0, 0, pot.width, round(18 * k))
    rim.center = (cx, pot.y + round(4 * k))
    pygame.draw.ellipse(surface, OUTLINE, rim.inflate(4, 4))
    pygame.draw.ellipse(surface, (96, 92, 100), rim)
    pygame.draw.ellipse(surface, (210, 170, 110), rim.inflate(-round(10 * k), -round(6 * k)))
    for index in range(2 + round(boil * 6)):  # bubbles
        t = (clock * (1.5 + boil * 2) + index * 0.37) % 1
        x = rim.x + rim.width * (0.2 + 0.6 * ((index * 0.618) % 1))
        y = rim.centery - t * 6 * k
        r = max(2, round((2 + 3 * t) * k))
        pygame.draw.circle(surface, (244, 220, 170), (round(x), round(y)), r, 1)
    lift = round(abs(math.sin(clock * 18)) * 6 * k) if boil > 0.8 else 0
    if boil > 0.8:  # the lid rattles
        lid = rim.inflate(round(6 * k), 0).move(0, -lift - round(6 * k))
        pygame.draw.ellipse(surface, OUTLINE, lid.inflate(4, 4))
        pygame.draw.ellipse(surface, (120, 116, 126), lid)
        pygame.draw.circle(surface, OUTLINE, (cx, lid.top), round(5 * k))
    for index in range(3):  # steam
        t = (clock * (0.6 + boil) + index / 3) % 1
        x = cx + round(math.sin(clock * 2 + index * 2) * 12 * k) + (index - 1) * round(24 * k)
        y = rim.top - lift - t * 50 * k
        r = round((6 + t * 10) * k)
        color = mix((250, 250, 246), (200, 190, 180), t)
        pygame.draw.circle(surface, color, (x, round(y)), r, max(1, round(2 * k)))
    return rim.center
