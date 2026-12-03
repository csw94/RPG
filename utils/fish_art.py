"""Chunky outlined fish, drawn from each fish's three colours (body, belly, fins)."""

import pygame

from gameplay.fishing import FISH

OUTLINE = (34, 26, 24)
SHADOW = (72, 62, 60)


def draw_fish(surface, center, fish_id, length=48, silhouette=False, facing=1):
    """Draw a fish ``length`` pixels long, nose toward ``facing`` (1 = right, -1 = left)."""
    body, belly, fin = ((SHADOW,) * 3) if silhouette else FISH[fish_id]["colors"]
    cx, cy = center
    height = max(8, length * 2 // 5)
    body_width = length - length // 6
    # The tail fans out from just inside the body's back end.
    tail_x = cx + facing * length // 14 - facing * body_width // 2
    tail = [(tail_x + facing * length // 10, cy), (tail_x - facing * length // 6, cy - height // 2),
            (tail_x - facing * length // 6, cy + height // 2)]
    pygame.draw.polygon(surface, fin, tail)
    pygame.draw.polygon(surface, OUTLINE, tail, 2)
    top_fin = [(cx - facing * length // 6, cy - height // 2 + 2), (cx + facing * length // 10, cy - height // 2 + 2),
               (cx - facing * length // 10, cy - height // 2 - length // 7)]
    pygame.draw.polygon(surface, fin, top_fin)
    pygame.draw.polygon(surface, OUTLINE, top_fin, 2)
    rect = pygame.Rect(0, 0, body_width, height)
    rect.center = (cx + facing * length // 14, cy)
    pygame.draw.ellipse(surface, body, rect)
    belly_rect = pygame.Rect(0, 0, rect.width * 3 // 4, height // 2)
    belly_rect.midbottom = (rect.centerx, rect.bottom - 1)
    pygame.draw.ellipse(surface, belly, belly_rect)
    pygame.draw.ellipse(surface, OUTLINE, rect, 2)
    if not silhouette:
        eye = (rect.centerx + facing * rect.width // 3, cy - height // 7)
        pygame.draw.circle(surface, (250, 250, 240), eye, max(2, length // 14))
        pygame.draw.circle(surface, OUTLINE, eye, max(1, length // 28))
    return rect


def draw_ingredient(surface, center, item_id, size=40, silhouette=False):
    """A simple outlined icon for an enemy ingredient, about ``size`` pixels across."""
    from gameplay.ingredients import INGREDIENTS

    info = INGREDIENTS[item_id]
    main, light, dark = ((SHADOW,) * 3) if silhouette else info["colors"]
    cx, cy = center
    s = size // 2

    def shape(points, color):
        pygame.draw.polygon(surface, color, points)
        pygame.draw.polygon(surface, OUTLINE, points, 2)

    kind = info["shape"]
    if kind == "blob":  # wobbly jelly
        rect = pygame.Rect(cx - s, cy - s * 2 // 3, s * 2, s * 4 // 3)
        pygame.draw.ellipse(surface, main, rect)
        pygame.draw.ellipse(surface, light, (cx - s // 2, cy - s // 2, s // 2, s // 3))
        pygame.draw.ellipse(surface, OUTLINE, rect, 2)
    elif kind == "meat":  # drumstick with a bone
        pygame.draw.line(surface, OUTLINE, (cx, cy), (cx + s, cy + s * 2 // 3), 8)
        pygame.draw.line(surface, (240, 232, 214), (cx, cy), (cx + s, cy + s * 2 // 3), 4)
        rect = pygame.Rect(cx - s, cy - s * 3 // 4, s * 3 // 2, s * 5 // 4)
        pygame.draw.ellipse(surface, main, rect)
        pygame.draw.ellipse(surface, light, (rect.x + 5, rect.y + 4, rect.width // 3, rect.height // 4))
        pygame.draw.ellipse(surface, OUTLINE, rect, 2)
    elif kind == "cap":  # mushroom
        shape([(cx - s // 4, cy), (cx + s // 4, cy), (cx + s // 4, cy + s), (cx - s // 4, cy + s)], light)
        pygame.draw.circle(surface, main, (cx, cy), s, draw_top_left=True, draw_top_right=True)
        pygame.draw.circle(surface, OUTLINE, (cx, cy), s, 2, draw_top_left=True, draw_top_right=True)
        pygame.draw.line(surface, OUTLINE, (cx - s, cy), (cx + s, cy), 2)
        for dx, dy in ((-s // 2, -s // 2), (s // 3, -s * 2 // 3), (s // 2 + 2, -s // 4)):
            pygame.draw.circle(surface, light, (cx + dx, cy + dy), max(2, s // 6))
    elif kind == "pouch":  # tied sack
        shape([(cx - s // 3, cy - s * 2 // 3), (cx + s // 3, cy - s * 2 // 3), (cx + s, cy + s * 2 // 3),
               (cx - s, cy + s * 2 // 3)], main)
        pygame.draw.line(surface, dark, (cx - s // 2, cy - s // 3), (cx + s // 2, cy - s // 3), 3)
        pygame.draw.circle(surface, light, (cx, cy - s * 2 // 3), max(3, s // 4))
        pygame.draw.circle(surface, OUTLINE, (cx, cy - s * 2 // 3), max(3, s // 4), 2)
    elif kind == "tail":  # curled scorpion tail with a stinger
        for index in range(4):
            x = cx - s + index * s // 2
            y = cy + s // 3 - (index * index) * s // 10
            pygame.draw.circle(surface, main, (x, y), s // 3)
            pygame.draw.circle(surface, OUTLINE, (x, y), s // 3, 2)
        shape([(cx + s // 2, cy - s // 2), (cx + s, cy - s), (cx + s * 3 // 4, cy - s // 4)], dark)
    elif kind == "wing":  # bat wing
        shape([(cx - s, cy - s // 2), (cx + s, cy - s // 2), (cx + s * 2 // 3, cy + s // 2), (cx + s // 3, cy + s // 4),
               (cx, cy + s // 2), (cx - s // 3, cy + s // 4), (cx - s * 2 // 3, cy + s // 2)], main)
        for x in (-s // 3, 0, s // 3):
            pygame.draw.line(surface, light, (cx, cy - s // 2), (cx + x * 2, cy + s // 3), 1)
    elif kind == "pepper":
        shape([(cx - s, cy - s // 3), (cx - s // 3, cy - s // 2), (cx + s, cy + s // 3), (cx + s // 2, cy + s // 2),
               (cx - s // 2, cy + s // 6)], main)
        pygame.draw.line(surface, light, (cx - s // 2, cy - s // 4), (cx + s // 3, cy + s // 6), 2)
        shape([(cx - s, cy - s // 3), (cx - s - 4, cy - s), (cx - s // 2, cy - s // 2)], dark)
    else:  # crystal
        shape([(cx, cy - s), (cx + s * 2 // 3, cy - s // 4), (cx + s // 3, cy + s), (cx - s // 3, cy + s),
               (cx - s * 2 // 3, cy - s // 4)], main)
        shape([(cx, cy - s), (cx + s // 4, cy - s // 4), (cx, cy + s), (cx - s // 4, cy - s // 4)], light)
