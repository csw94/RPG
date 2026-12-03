"""Achievements for the newer systems: Bram's requests, night fishing, the contest and the calendar."""

import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

from gameplay.achievements import ACHIEVEMENTS, check_achievements
from gameplay.fishing import FISH
from gameplay.quests import ANGLER_CHAIN
from scenes.field_scene import FieldScene
from scenes.status_scene import StatusScene


class FakeGame:
    active_slot = 1
    colors = {"gold": (210, 166, 78), "cream": (242, 222, 177), "panel": (57, 43, 33),
              "ink": (25, 31, 28), "muted": (190, 170, 133), "red": (181, 68, 51),
              "green": (73, 139, 91), "blue": (92, 156, 205)}

    def __init__(self):
        self.field = None
        self.scene = None
        self.scene_name = "field"

    def save_game(self):
        pass

    def font(self, size):
        return pygame.font.Font(None, size)


def setUpModule():
    pygame.init()


def hero(**state):
    game = FakeGame()
    game.field = game.scene = FieldScene(game, {"world": "field", "x": 6, "y": 9, **state})
    return game, game.field


NEW = ("angler_apprentice", "night_angler", "contest_regular", "week_adventurer")
NIGHT_FISH = [f for f, info in FISH.items() if info.get("night")]


class NewAchievementTests(unittest.TestCase):
    def test_they_exist(self):
        for key in NEW:
            self.assertIn(key, ACHIEVEMENTS)
            self.assertTrue(ACHIEVEMENTS[key]["name"] and ACHIEVEMENTS[key]["desc"])

    def test_a_fresh_hero_has_none_of_them(self):
        _, field = hero()
        self.assertFalse(set(NEW) & set(check_achievements(field)))

    def test_bram_apprentice(self):
        done = {q: {"status": "COMPLETED"} for q in ANGLER_CHAIN}
        _, field = hero(sub_quests={**done, ANGLER_CHAIN[-1]: {"status": "IN_PROGRESS"}})
        self.assertNotIn("angler_apprentice", check_achievements(field))
        _, field = hero(sub_quests=done)
        self.assertIn("angler_apprentice", check_achievements(field))

    def test_night_angler_needs_every_night_fish(self):
        _, field = hero(fish_log={NIGHT_FISH[0]: 1})
        self.assertNotIn("night_angler", check_achievements(field))
        _, field = hero(fish_log={f: 1 for f in NIGHT_FISH})
        self.assertIn("night_angler", check_achievements(field))

    def test_contest_regular(self):
        _, field = hero(contest_wins=2)
        self.assertNotIn("contest_regular", check_achievements(field))
        _, field = hero(contest_wins=3)
        self.assertIn("contest_regular", check_achievements(field))

    def test_a_week_of_days(self):
        _, field = hero(day=6)
        self.assertNotIn("week_adventurer", check_achievements(field))
        _, field = hero(day=7)
        self.assertIn("week_adventurer", check_achievements(field))

    def test_achievement_page_still_fits(self):
        game, field = hero()
        field.achievements = set(ACHIEVEMENTS)
        cells = StatusScene.achievement_cells()
        self.assertEqual(len(cells), len(ACHIEVEMENTS))
        self.assertTrue(all(cell.bottom <= 520 and cell.height >= 40 for cell in cells))
        StatusScene(game, page="achievements").draw(pygame.Surface((800, 600)))


if __name__ == "__main__":
    unittest.main()
