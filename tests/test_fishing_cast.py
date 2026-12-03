"""Casting: the rod swings and the float flies before a round starts, and every result is followed by a new cast."""

import os
import random
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

from gameplay.contest import CASTS
from scenes.field_scene import FieldScene
from scenes.fishing_scene import CATCH_HOLD, CAST_TIME, ESCAPE_HOLD, FishingScene
from scenes.village_scene import VillageScene
from utils import fishing_art


class FakeGame:
    active_slot = 1
    colors = {"gold": (210, 166, 78), "cream": (242, 222, 177), "panel": (57, 43, 33),
              "ink": (25, 31, 28), "muted": (190, 170, 133), "red": (181, 68, 51),
              "green": (73, 139, 91), "blue": (92, 156, 205)}

    def __init__(self):
        self.field = self.scene = None
        self.scene_name = "field"
        self.saves = 0

    def save_game(self):
        self.saves += 1

    def font(self, size):
        return pygame.font.Font(None, size)


def setUpModule():
    pygame.init()


def key(k):
    return pygame.event.Event(pygame.KEYDOWN, key=k)


def fishing_at(world="field", contest=False, **state):
    game = FakeGame()
    cls = VillageScene if world == "village" else FieldScene
    spot = (15, 15) if world == "village" else (6, 9)
    game.field = game.scene = cls(game, {"world": world, "x": spot[0], "y": spot[1], **state})
    return FishingScene(game, game.field, rng=random.Random(5), contest=contest)


def finish_cast(scene):
    scene.update(CAST_TIME + 0.01)


class CastMotionTests(unittest.TestCase):
    def test_a_new_scene_starts_with_the_cast_motion(self):
        scene = fishing_at()
        self.assertTrue(scene.casting)
        self.assertEqual(scene.round.state, "wait")
        scene.update(CAST_TIME / 2)
        self.assertTrue(scene.casting)
        self.assertEqual(scene.round.clock, 0.0)  # the round waits for the float to land
        finish_cast(scene)
        self.assertFalse(scene.casting)

    def test_space_during_the_cast_is_not_too_early(self):
        scene = fishing_at()
        scene.handle_events([key(pygame.K_SPACE)])
        self.assertEqual(scene.round.state, "wait")
        self.assertTrue(scene.casting)

    def test_leftover_time_goes_to_the_round(self):
        scene = fishing_at()
        scene.update(CAST_TIME + 0.2)
        self.assertFalse(scene.casting)
        self.assertAlmostEqual(scene.round.clock, 0.2, places=3)

    def test_escape_still_leaves_during_the_cast(self):
        scene = fishing_at()
        field = scene.field
        scene.handle_events([key(pygame.K_ESCAPE)])
        self.assertIs(scene.game.scene, field)


class AutoRecastTests(unittest.TestCase):
    def test_a_miss_is_followed_by_a_new_cast(self):
        scene = fishing_at()
        finish_cast(scene)
        first = scene.round
        hour = scene.field.hour
        scene.handle_events([key(pygame.K_SPACE)])  # too early
        self.assertEqual(first.state, "escaped")
        scene.update(ESCAPE_HOLD / 2)
        self.assertIs(scene.round, first)
        scene.update(ESCAPE_HOLD)
        self.assertIsNot(scene.round, first)
        self.assertEqual(scene.round.state, "wait")
        self.assertTrue(scene.casting)
        self.assertAlmostEqual(scene.field.hour, hour + 0.15, places=5)  # the cast was booked once

    def test_a_catch_is_followed_by_a_new_cast(self):
        scene = fishing_at()
        finish_cast(scene)
        first = scene.round
        first.state = "caught"
        scene.update(0.01)
        self.assertEqual(sum(scene.field.fish_bag.values()), 1)
        scene.update(CATCH_HOLD - 0.1)
        self.assertIs(scene.round, first)
        scene.update(0.2)
        self.assertIsNot(scene.round, first)
        self.assertTrue(scene.casting)
        self.assertEqual(sum(scene.field.fish_bag.values()), 1)

    def test_space_skips_the_wait(self):
        scene = fishing_at()
        finish_cast(scene)
        first = scene.round
        first.state = "escaped"
        scene.update(0.01)
        scene.handle_events([key(pygame.K_SPACE)])
        self.assertIsNot(scene.round, first)
        self.assertTrue(scene.casting)

    def test_contest_casts_again_until_the_last_one(self):
        scene = fishing_at("village", contest=True)
        for _ in range(CASTS):
            finish_cast(scene)
            scene.round.state = "escaped"
            scene.update(0.01)
            scene.update(ESCAPE_HOLD + 0.1)
        self.assertTrue(scene.contest.finished)
        self.assertIsNotNone(scene.standings)
        finished = scene.round
        scene.update(10)
        self.assertIs(scene.round, finished)  # results stay up; no more casts


class CastArtTests(unittest.TestCase):
    def test_wind_up_swings_the_rod_back(self):
        grip = (200, 280)
        ready = fishing_art.rod_points(grip, 0.0)[-1]
        back = fishing_art.rod_points(grip, 0.0, angle=fishing_art.cast_angle(0.25))[-1]
        self.assertLess(back[0], ready[0])

    def test_the_float_flies_from_the_tip_to_the_water(self):
        tip = (260, 200)
        self.assertEqual(fishing_art.cast_float_pos(tip, 0.0), tip)
        self.assertEqual(fishing_art.cast_float_pos(tip, 1.0), fishing_art.FLOAT_AT)
        middle = fishing_art.cast_float_pos(tip, 0.5)
        self.assertLess(middle[1], min(tip[1], fishing_art.FLOAT_AT[1]))  # it arcs up

    def test_every_moment_of_the_cast_and_the_hold_draws(self):
        surface = pygame.Surface((800, 600))
        for world in ("village", "field_east", "field_north"):
            for hour in (9, 22):
                scene = fishing_at(world, hour=hour, fish_bag={"crucian": 3})
                for step in range(12):
                    scene.cast_clock = CAST_TIME * step / 11
                    scene.clock += 0.4
                    scene.draw(surface)
                scene.casting = False
                for state in ("caught", "escaped"):
                    scene.round.state = state
                    for anim in (0.2, 1.0, CATCH_HOLD - 0.2, CATCH_HOLD + 1):
                        scene.anim = anim
                        scene.draw(surface)
                contest = fishing_at("village", contest=True)
                contest.casting = False
                contest.round.state, contest.anim = "caught", CATCH_HOLD - 0.2
                contest.draw(surface)


if __name__ == "__main__":
    unittest.main()
