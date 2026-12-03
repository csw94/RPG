"""Fishing screen art: the cached backdrop, the bending rod, the sagging line and every state drawn."""

import os
import random
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

from gameplay import daytime
from gameplay.fishing import FISH
from scenes.field_scene import FieldScene
from scenes.fishing_scene import FishingScene
from scenes.village_scene import VillageScene
from utils import fishing_art, ui


class FakeGame:
    active_slot = 1
    colors = {"gold": (210, 166, 78), "cream": (242, 222, 177), "panel": (57, 43, 33),
              "ink": (25, 31, 28), "muted": (190, 170, 133), "red": (181, 68, 51),
              "green": (73, 139, 91), "blue": (92, 156, 205)}

    def __init__(self):
        self.field = self.scene = None
        self.scene_name = "field"

    def save_game(self):
        pass

    def font(self, size):
        return pygame.font.Font(None, size)


def setUpModule():
    pygame.init()


def scene_at(world="field", **state):
    game = FakeGame()
    cls = VillageScene if world == "village" else FieldScene
    spot = (15, 15) if world == "village" else (6, 9)
    game.field = game.scene = cls(game, {"world": world, "x": spot[0], "y": spot[1], **state})
    return FishingScene(game, game.field, rng=random.Random(4))


def brightness(surface, rect):
    return sum(pygame.transform.average_color(surface, rect)[:3])


class LineAndRodTests(unittest.TestCase):
    def test_line_runs_from_tip_to_float(self):
        points = fishing_art.line_curve((100, 100), (300, 200), sag=20)
        self.assertEqual(points[0], (100, 100))
        self.assertEqual(points[-1], (300, 200))

    def test_a_slack_line_hangs_below_a_straight_one(self):
        points = fishing_art.line_curve((100, 100), (300, 100), sag=20)
        middle = points[len(points) // 2]
        self.assertGreater(middle[1], 110)
        taut = fishing_art.line_curve((100, 100), (300, 100), sag=0)
        self.assertTrue(all(y == 100 for _, y in taut))

    def test_the_rod_bends_down_toward_the_fish(self):
        grip = (200, 250)
        straight = fishing_art.rod_points(grip, bend=0.0)[-1]
        bent = fishing_art.rod_points(grip, bend=1.0)[-1]
        self.assertGreater(bent[1], straight[1])

    def test_line_sag_follows_the_round(self):
        self.assertGreater(fishing_art.LINE_SAG["wait"], fishing_art.LINE_SAG["bite"])
        self.assertEqual(fishing_art.LINE_SAG["reel"], 0)

    def test_rarity_stars(self):
        self.assertEqual(fishing_art.rarity("crucian"), 1)
        self.assertEqual(fishing_art.rarity("star_salmon"), 3)
        self.assertTrue(all(1 <= fishing_art.rarity(f) <= 3 for f in FISH))


class BackdropTests(unittest.TestCase):
    def test_backdrop_is_cached_per_place_time_and_weather(self):
        first = fishing_art.backdrop("village", "day", False)
        self.assertIs(first, fishing_art.backdrop("village", "day", False))
        self.assertIsNot(first, fishing_art.backdrop("village", "night", False))
        self.assertIsNot(first, fishing_art.backdrop("village", "day", True))

    def test_night_is_darker_than_day(self):
        water = pygame.Rect(320, 320, 400, 150)
        sky = pygame.Rect(0, 0, 800, 200)
        for world in ("village", "field", "field_east", "field_north"):
            day = fishing_art.backdrop(world, "day", False)
            night = fishing_art.backdrop(world, "night", False)
            self.assertLess(brightness(night, water), brightness(day, water), world)
            self.assertLess(brightness(night, sky), brightness(day, sky), world)

    def test_rain_dims_the_sky(self):
        sky = pygame.Rect(0, 0, 800, 200)
        self.assertLess(brightness(fishing_art.backdrop("field", "day", True), sky),
                        brightness(fishing_art.backdrop("field", "day", False), sky))

    def test_unknown_places_fall_back_to_the_field(self):
        self.assertIsNotNone(fishing_art.backdrop("field_south", "day", False))


class SceneArtTests(unittest.TestCase):
    def test_every_state_draws_in_every_place_time_and_weather(self):
        surface = pygame.Surface((800, 600))
        for world in ("village", "field", "field_east", "field_north"):
            for hour in (8, 18, 23):
                for weather in daytime.WEATHERS:
                    scene = scene_at(world, hour=hour, weather=weather)
                    for state in ("wait", "bite", "reel", "caught", "escaped"):
                        scene.round.state = state
                        for anim in (0.0, 0.3, 2.0):
                            scene.anim = anim
                            scene.clock += 0.37
                            scene.draw(surface)

    def test_anim_clock_restarts_when_the_round_changes_state(self):
        scene = scene_at()
        scene.update(0.5)
        self.assertGreater(scene.anim, 0)
        scene.round.state = "bite"
        scene.update(0.01)
        self.assertLess(scene.anim, 0.05)
        scene.cast()
        self.assertEqual(scene.anim, 0.0)

    def test_the_catch_card_waits_for_the_jump(self):
        scene = scene_at()
        scene.round.state = "caught"
        corner = (250 + 24, 110 + 170 - 16)  # inside the card, below the fish's light rays
        jumping, shown = pygame.Surface((800, 600)), pygame.Surface((800, 600))
        scene.anim = 0.1
        scene.draw(jumping)
        scene.anim = fishing_art.JUMP_TIME + 0.2
        scene.draw(shown)
        paper = (ui.PARCHMENT, ui.PARCHMENT_SHADE)
        self.assertIn(tuple(shown.get_at(corner)[:3]), paper)
        self.assertNotIn(tuple(jumping.get_at(corner)[:3]), paper)

if __name__ == "__main__":
    unittest.main()
