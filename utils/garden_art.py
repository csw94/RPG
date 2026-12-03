"""Crops: an icon for each crop, and the garden plot on the village map at every stage."""

import math

import pygame

from gameplay.garden import CROPS
from utils.fish_art import OUTLINE, SHADOW

SOIL, SOIL_WET, FURROW = (150, 104, 70), (104, 70, 50), (120, 80, 56)
LEAF, LEAF_LIGHT, LEAF_DRY = (86, 150, 70), (130, 190, 96), (170, 160, 80)
_TILES = {}


def draw_crop(surface, center, crop_id, size=36, silhouette=False):
    """An outlined crop icon about ``size`` pixels tall."""
    main, light, leaf = ((SHADOW,) * 3) if silhouette else CROPS[crop_id]["colors"]
    cx, cy = center
    s = size // 2
    if crop_id == "carrot":
        body = [(cx - s // 2, cy - s // 3), (cx + s // 2, cy - s // 3), (cx, cy + s)]
        pygame.draw.polygon(surface, main, body)
        pygame.draw.polygon(surface, OUTLINE, body, 2)
        for dy in (0, s // 3):
            pygame.draw.line(surface, light, (cx - s // 4, cy + dy), (cx, cy + dy), 1)
        top = cy - s // 3
    elif crop_id == "star_berry":
        body = [(cx - s * 3 // 5, cy - s // 3), (cx + s * 3 // 5, cy - s // 3), (cx + s // 3, cy + s // 2),
                (cx, cy + s * 4 // 5), (cx - s // 3, cy + s // 2)]
        pygame.draw.polygon(surface, main, body)
        pygame.draw.polygon(surface, OUTLINE, body, 2)
        if not silhouette:
            for dx, dy in ((-s // 4, 0), (s // 4, 0), (0, s // 3)):
                pygame.draw.circle(surface, (255, 236, 130), (cx + dx, cy + dy), 1)
        top = cy - s // 3
    else:  # turnip: a round bulb, purple on top
        bulb = pygame.Rect(0, 0, s * 3 // 2, s * 3 // 2)
        bulb.center = (cx, cy + s // 4)
        pygame.draw.ellipse(surface, main, bulb)
        if not silhouette:
            pygame.draw.ellipse(surface, light, (bulb.x + 2, bulb.y + 1, bulb.width - 4, bulb.height // 2))
        pygame.draw.ellipse(surface, OUTLINE, bulb, 2)
        pygame.draw.line(surface, OUTLINE, (cx, bulb.bottom), (cx, bulb.bottom + s // 4), 2)
        top = bulb.top + 2
    for dx in (-s // 3, 0, s // 3):  # leaves
        tip = (cx + dx * 2, top - s * 2 // 3)
        pygame.draw.line(surface, OUTLINE, (cx, top), tip, 5)
        pygame.draw.line(surface, leaf, (cx, top), tip, 3)


def _tile(crop_id, stage, wet):
    """A 16x16 plot (scaled later): furrowed soil, then seeds, a sprout, leaves, the ripe crop."""
    tile = pygame.Surface((16, 16))
    tile.fill(SOIL_WET if wet else SOIL)
    for y in (4, 11):
        pygame.draw.line(tile, (84, 56, 40) if wet else FURROW, (0, y + 2), (15, y + 2))
    if crop_id is None:
        return tile
    main, light, leaf = CROPS[crop_id]["colors"]
    for x, y in ((4, 5), (11, 5), (4, 12), (11, 12)):
        if stage == 0:
            tile.set_at((x, y), (232, 214, 160))
        elif stage == 1:
            pygame.draw.line(tile, leaf, (x, y), (x, y - 2))
            tile.set_at((x - 1, y - 3), LEAF_LIGHT)
            tile.set_at((x + 1, y - 3), LEAF_LIGHT)
        elif stage == 2:
            pygame.draw.line(tile, leaf, (x, y), (x - 2, y - 4))
            pygame.draw.line(tile, leaf, (x, y), (x + 2, y - 4))
            pygame.draw.line(tile, LEAF_LIGHT, (x, y), (x, y - 4))
        else:
            pygame.draw.circle(tile, OUTLINE, (x, y), 3)
            pygame.draw.circle(tile, main, (x, y), 2)
            tile.set_at((x - 1, y - 1), light)
            pygame.draw.line(tile, leaf, (x, y - 3), (x - 2, y - 5))
            pygame.draw.line(tile, leaf, (x, y - 3), (x + 2, y - 5))
    return tile


def plot_tile(crop_id, stage, wet, size):
    key = (crop_id, stage, wet, size)
    if key not in _TILES:
        _TILES[key] = pygame.transform.scale(_tile(crop_id, stage, wet), (size, size))
    return _TILES[key]


def draw_ripe_sparkle(surface, rect, clock):
    """A twinkle over a plot that is ready to pick."""
    if math.sin(clock * 4 + rect.x * 0.1) < 0.2:
        return
    x, y = rect.right - 6, rect.top + 4
    pygame.draw.line(surface, (255, 250, 200), (x - 3, y), (x + 3, y), 2)
    pygame.draw.line(surface, (255, 250, 200), (x, y - 3), (x, y + 3), 2)


def draw_thirsty(surface, rect, clock):
    """A small water drop bobbing over a plot that still needs watering today."""
    x, y = rect.centerx, rect.top - 6 + round(math.sin(clock * 3) * 2)
    pygame.draw.polygon(surface, OUTLINE, [(x, y - 6), (x + 5, y + 2), (x - 5, y + 2)])
    pygame.draw.circle(surface, OUTLINE, (x, y + 2), 5)
    pygame.draw.polygon(surface, (110, 180, 240), [(x, y - 4), (x + 3, y + 2), (x - 3, y + 2)])
    pygame.draw.circle(surface, (110, 180, 240), (x, y + 2), 3)
