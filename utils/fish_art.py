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
