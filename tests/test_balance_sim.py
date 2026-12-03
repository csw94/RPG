"""The balance simulator can fish and cook (--cook) like a player who eats before each boss."""

import importlib.util
import os
import random
import unittest
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

from gameplay.cooking import RECIPES, is_unlocked

SIM_PATH = Path(__file__).resolve().parents[1] / "tools" / "balance_sim.py"


def load_sim():
    spec = importlib.util.spec_from_file_location("balance_sim", SIM_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


sim = load_sim()


def new_hero(**state):
    from scenes.field_scene import FieldScene
    return FieldScene(sim.FakeGame(), {"world": "field_east", "x": 2, "y": 16, **state})


class FishingTests(unittest.TestCase):
    def test_fishing_only_where_the_hero_has_been(self):
        f = new_hero()
        sim.go_fishing(f, ("village", "field"), 30, random.Random(3))
        self.assertTrue(f.fish_bag)
        self.assertTrue(set(f.fish_bag) <= {"crucian", "golden_carp", "trout", "catfish", "star_salmon"})

    def test_catch_chance_favours_wide_zones(self):
        self.assertGreater(sim.catch_chance("crucian"), sim.catch_chance("star_salmon"))
        self.assertTrue(0 < sim.catch_chance("star_salmon") < 1)


class CookingTests(unittest.TestCase):
    def test_eats_the_best_dish_it_can_make(self):
        f = new_hero(gold=500, fish_bag={"crucian": 2, "catfish": 2})
        eaten = sim.cook_before_boss(f, "shrine_wind")
        self.assertEqual(eaten, "catfish_soup")
        self.assertEqual(f.meal["id"], "catfish_soup")

    def test_never_cooks_a_locked_or_unaffordable_dish(self):
        f = new_hero(gold=0, fish_bag={"crucian": 2})
        self.assertIsNone(sim.cook_before_boss(f, "shrine_wind"))
        f = new_hero(gold=500)
        self.assertIsNone(sim.cook_before_boss(f, "shrine_wind"))

    def test_prefers_a_dish_that_blocks_the_boss_status(self):
        f = new_hero(gold=500, ingredients={"fire_pepper": 2, "wolf_meat": 2})
        self.assertEqual(sim.cook_before_boss(f, "shrine_fire"), "pepper_stew")

    def test_score_covers_every_recipe(self):
        for recipe_id in RECIPES:
            self.assertGreater(sim.dish_score(recipe_id, "final_boss"), 0, recipe_id)


class PlaythroughTests(unittest.TestCase):
    def test_a_cooking_run_eats_before_bosses(self):
        sim.FULL_KIT = True
        report = {}
        log, _ = sim.playthrough(4, random.Random(5), report, cook=True)
        meals = [row[-1] for row in log]
        self.assertTrue(any(meals), log)
        hero = report["hero"]
        self.assertTrue(all(is_unlocked(hero, rid) for rid in hero.recipes_cooked))

    def test_without_cook_nobody_eats(self):
        report = {}
        log, _ = sim.playthrough(4, random.Random(5), report)
        self.assertFalse(any(row[-1] for row in log))


if __name__ == "__main__":
    unittest.main()
