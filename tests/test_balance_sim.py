"""The balance simulator can fish and cook (--cook) like a player who eats before each boss."""

import importlib.util
import os
import random
import unittest
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

from gameplay import garden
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


class ChoiceTests(unittest.TestCase):
    def strong_hero_with(self, mp):
        f = new_hero(level=12, atk=70, mp=mp, max_mp=55, hp=300, max_hp=300, weapon="star_sword",
                     owned_weapons=["star_sword"])
        f.add_item("mana_potion")
        return f

    def test_drinks_mana_when_only_weak_skills_are_affordable(self):
        # Light bolt (3 MP) is affordable but no better than the sword; flame slash needs 6 MP.
        sim.FULL_KIT = True
        f = self.strong_hero_with(mp=5)
        engine = sim.BattleEngine(f, "shrine_ice", rng=random.Random(1))
        self.assertEqual(sim.choose(engine, f), ("item", "mana_potion"))

    def test_casts_the_useful_skill_when_it_can(self):
        f = self.strong_hero_with(mp=20)
        engine = sim.BattleEngine(f, "shrine_ice", rng=random.Random(1))
        self.assertEqual(sim.choose(engine, f)[0], "skill")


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


class FarmTests(unittest.TestCase):
    """--farm: Mira's garden for a couple of days a region, and the fish dex rewards."""

    def test_two_days_of_gardening_brings_in_crops(self):
        f = new_hero(gold=200)
        sim.tend_garden(f, 2)
        self.assertTrue(f.crop_log, "something was harvested")
        self.assertEqual(f.crop_log.get("turnip"), 3, "watered every day: three stars")

    def test_first_request_is_handed_in(self):
        f = new_hero(gold=200)
        sim.tend_garden(f, 2)
        self.assertGreaterEqual(sim.garden_stage(f), 1)
        self.assertEqual(f.potions, 2, "Mira's first reward: two potions")

    def test_the_whole_chain_earns_the_green_thumb(self):
        f = new_hero(gold=500)
        sim.tend_garden(f, 12)
        self.assertEqual(sim.garden_stage(f), 3)
        self.assertIn("green_thumb", f.owned_accessories)

    def test_shops_for_supplies_before_buying_seeds(self):
        sim.FULL_KIT = True
        f = new_hero(gold=200, potions=0)
        sim.farm_region(f, cook=False)
        self.assertEqual(f.potions, 4, "potions first, seeds with what is left")

    def test_keeps_seed_money_back(self):
        f = new_hero(gold=sim.GARDEN_RESERVE)
        sim.tend_garden(f, 1)
        self.assertGreaterEqual(f.gold, sim.GARDEN_RESERVE - 5, "at most the first turnip seed")

    def test_sells_crops_but_keeps_a_dish_worth_when_cooking(self):
        f = new_hero(gold=0, crop_bag={"turnip": 7, "carrot": 1})
        sim.sell_crops(f, keep_for_dishes=True)
        self.assertEqual(f.crop_bag, {"turnip": 3, "carrot": 1})
        self.assertEqual(f.gold, 4 * garden.CROPS["turnip"]["price"])
        sim.sell_crops(f, keep_for_dishes=False)
        self.assertEqual(f.crop_bag, {})

    def test_a_full_dex_earns_and_equips_the_charm(self):
        from gameplay.fishing import FISH
        f = new_hero(gold=0, fish_log={fish: 1 for fish in FISH})
        sim.claim_dex(f)
        self.assertEqual(f.accessory, "dex_charm")
        self.assertGreater(f.gold, 0)

    def test_the_charm_widens_the_catch(self):
        self.assertGreater(sim.catch_chance("star_salmon", zone_mult=1.2), sim.catch_chance("star_salmon"))

    def test_night_casts_can_land_night_fish(self):
        from gameplay.fishing import FISH
        f = new_hero()
        sim.go_fishing(f, ("village", "field", "field_east", "field_north"), 300, random.Random(2), night_share=0.5)
        night_only = {fish for fish, info in FISH.items() if info.get("night")}
        self.assertTrue(night_only & set(f.fish_log), "night fish caught")


class PlaythroughTests(unittest.TestCase):
    def test_a_farming_run_gardens_and_reports_accessories(self):
        sim.FULL_KIT = True
        report = {}
        log, _ = sim.playthrough(4, random.Random(5), report, cook=True, farm=True)
        hero = report["hero"]
        self.assertTrue(hero.crop_log)
        self.assertEqual(len(log[0]), 11, "rows carry the accessory worn")

    def test_plays_at_the_chosen_difficulty(self):
        report = {}
        sim.playthrough(4, random.Random(5), report, difficulty="hard")
        self.assertEqual(report["hero"].difficulty, "hard")
        report = {}
        sim.playthrough(4, random.Random(5), report)
        self.assertEqual(report["hero"].difficulty, "normal")

    def test_without_farm_the_garden_stays_empty(self):
        report = {}
        sim.playthrough(4, random.Random(5), report, cook=True)
        self.assertFalse(report["hero"].crop_log)

    def test_a_cooking_run_eats_before_bosses(self):
        sim.FULL_KIT = True
        report = {}
        log, _ = sim.playthrough(4, random.Random(5), report, cook=True)
        meals = [row[9] for row in log]
        self.assertTrue(any(meals), log)
        hero = report["hero"]
        self.assertTrue(all(is_unlocked(hero, rid) for rid in hero.recipes_cooked))

    def test_without_cook_nobody_eats(self):
        report = {}
        log, _ = sim.playthrough(4, random.Random(5), report)
        self.assertFalse(any(row[9] for row in log))


if __name__ == "__main__":
    unittest.main()
