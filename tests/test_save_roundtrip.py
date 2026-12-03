"""Everything added lately (fishing, cooking, contest, day/night) survives save → load, and old saves still load."""

import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

from db.save_manager import SaveManager
from gameplay.new_game_plus import new_game_plus_state
from scenes.field_scene import FieldScene
from scenes.village_scene import VillageScene


class FakeGame:
    active_slot = 1
    colors = {}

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


RICH = {
    "fish_bag": {"crucian": 3, "moon_eel": 1}, "fish_log": {"crucian": 5, "moon_eel": 1, "golden_carp": 1},
    "ingredients": {"wolf_meat": 2}, "ingredient_log": ["wolf_meat", "slime_jelly"],
    "meal": {"id": "crucian_stew", "battles": 2}, "recipes_cooked": ["crucian_stew"],
    "contest_best": 120, "contest_wins": 2,
    "hour": 21.25, "day": 4, "weather": "rain",
    "accessory": "master_float", "owned_accessories": ["master_float"],
    "sub_quests": {"sq_angler_crucian": {"status": "COMPLETED", "progress": 3},
                   "sq_angler_carp": {"status": "IN_PROGRESS", "progress": 0}},
}

# What a save from before fishing (v0.24 era) looked like: none of the newer keys.
OLD = {"world": "village", "x": 15, "y": 15, "level": 3, "xp": 10, "gold": 55, "potions": 2,
       "weapon": "rusty_sword", "armor": "leather_tunic", "play_time": 600.0}


def scene_for(state):
    cls = VillageScene if state["world"] == "village" else FieldScene
    return cls(FakeGame(), state)


class RoundTripTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)  # sqlite may hold the file on Windows
        self.saves = SaveManager(Path(self.tmp.name) / "saves.db")

    def tearDown(self):
        self.tmp.cleanup()

    def round_trip(self, state):
        first = scene_for(state).serialize()
        self.saves.save(first, 1)
        loaded = self.saves.load(1)
        second = scene_for(loaded).serialize()
        return first, second

    def test_new_systems_survive_save_and_load(self):
        for world, spot in (("village", (15, 15)), ("field", (6, 9)), ("field_north", (6, 9))):
            first, second = self.round_trip({"world": world, "x": spot[0], "y": spot[1], **RICH})
            for key in RICH:
                self.assertEqual(first[key], second[key], (world, key))
            self.assertEqual(second["hour"], 21.25)
            self.assertEqual(second["fish_bag"], {"crucian": 3, "moon_eel": 1})

    def test_an_old_save_loads_with_sensible_defaults(self):
        first, second = self.round_trip(OLD)
        self.assertEqual(first, second)
        self.assertEqual((second["hour"], second["day"], second["weather"]), (8.0, 1, "clear"))
        self.assertEqual((second["contest_best"], second["contest_wins"]), (0, 0))
        self.assertEqual(second["fish_bag"], {})
        self.assertIsNone(second["meal"])

    def test_bad_values_are_cleaned(self):
        state = {**OLD, "weather": "meteor", "hour": 30.0, "fish_bag": {"crucian": 2, "kraken": 9}}
        _, second = self.round_trip(state)
        self.assertEqual(second["weather"], "clear")
        self.assertTrue(0 <= second["hour"] < 24)
        self.assertNotIn("kraken", second["fish_bag"])

    def test_new_game_plus_keeps_records_and_resets_the_day(self):
        state = scene_for({"world": "village", "x": 15, "y": 15, **RICH}).serialize()
        carried = new_game_plus_state(state)
        self.assertEqual((carried["contest_best"], carried["contest_wins"]), (120, 2))
        self.assertEqual(carried["fish_log"], state["fish_log"])
        fresh = scene_for(carried).serialize()
        self.assertEqual((fresh["hour"], fresh["day"]), (8.0, 1))
        self.assertEqual(fresh["fish_bag"], {})


if __name__ == "__main__":
    unittest.main()
