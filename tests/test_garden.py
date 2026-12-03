"""Mira's garden: plant, water daily (rain waters for you), harvest by quality, her requests, uses of crops."""

import os
import random
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

from gameplay import daytime, garden
from gameplay.achievements import ACHIEVEMENTS, check_achievements
from gameplay.cooking import RECIPES, can_cook, cook, is_unlocked, needs
from gameplay.equipment import ACCESSORIES
from gameplay.new_game_plus import new_game_plus_state
from gameplay.quests import GARDEN_CHAIN, QUESTS
from scenes.cooking_scene import CookingScene, tab_recipes
from scenes.village_scene import VillageScene


class FakeGame:
    active_slot = 1
    colors = {"gold": (210, 166, 78), "cream": (242, 222, 177), "panel": (57, 43, 33),
              "ink": (25, 31, 28), "muted": (190, 170, 133), "red": (181, 68, 51),
              "green": (73, 139, 91), "blue": (92, 156, 205)}

    def __init__(self):
        self.field = self.scene = None
        self.scene_name = "village"
        self.saves = 0
        self.shop = None

    def save_game(self):
        self.saves += 1

    def open_shop(self, shop="logan"):
        self.shop = shop

    def change_scene(self, name):
        self.scene_name = name

    def enter_world(self, world, spawn):
        self.scene_name = world

    def font(self, size):
        return pygame.font.Font(None, size)


def setUpModule():
    pygame.init()


def key(k):
    return pygame.event.Event(pygame.KEYDOWN, key=k)


def village(**state):
    game = FakeGame()
    scene = VillageScene(game, {"x": 15, "y": 15, **state})
    game.field = game.scene = scene
    return game, scene


def face_plot(scene, index):
    """Stand above the plot (or below it for the lower row) and face it."""
    px, py = garden.PLOTS[index]
    above = (px, py - 1) not in scene.walls
    y = py - 1 if above else py + 1
    scene.player.update(x=float(px), y=float(y))
    scene.facing = "down" if above else "up"


def end_days(field, days, rain=False):
    for _ in range(days):
        field.weather = "rain" if rain else "clear"
        daytime.advance(field, 24, rng=random.Random(0))


class Always(random.Random):
    def __init__(self, value):
        super().__init__(0)
        self.value = value

    def random(self):
        return self.value


class RuleTests(unittest.TestCase):
    def test_three_crops_of_rising_value(self):
        self.assertEqual(list(garden.CROPS), ["turnip", "carrot", "star_berry"])
        days = [crop["days"] for crop in garden.CROPS.values()]
        self.assertEqual(days, sorted(days))
        self.assertEqual(len(garden.PLOTS), 6)

    def test_plots_sit_on_the_village_garden(self):
        self.assertTrue(set(garden.PLOTS) <= set(VillageScene.GARDEN))

    def test_planting_costs_the_seed(self):
        _, field = village(gold=30)
        ok, _ = garden.plant(field, 0, "carrot")
        self.assertTrue(ok)
        self.assertEqual(field.gold, 30 - garden.CROPS["carrot"]["seed"])
        self.assertEqual(field.garden[0]["crop"], "carrot")
        ok, _ = garden.plant(field, 0, "turnip")  # taken
        self.assertFalse(ok)
        _, poor = village(gold=0)
        self.assertFalse(garden.plant(poor, 0, "turnip")[0])

    def test_watered_days_grow_the_crop(self):
        _, field = village(gold=50)
        garden.plant(field, 0, "carrot")
        garden.water(field)
        end_days(field, 1)
        self.assertEqual(field.garden[0]["growth"], 1)
        self.assertFalse(garden.is_ripe(field.garden[0]))
        garden.water(field)
        end_days(field, 1)
        self.assertTrue(garden.is_ripe(field.garden[0]))
        self.assertEqual(garden.stars(field.garden[0]), 3)

    def test_a_dry_day_stops_growth_and_costs_a_star(self):
        _, field = village(gold=50)
        garden.plant(field, 0, "turnip")
        end_days(field, 1)  # forgot to water
        self.assertEqual(field.garden[0]["growth"], 0)
        self.assertEqual(field.garden[0]["missed"], 1)
        garden.water(field)
        end_days(field, 1)
        self.assertTrue(garden.is_ripe(field.garden[0]))
        self.assertEqual(garden.stars(field.garden[0]), 2)
        _, lazy = village(gold=50)
        garden.plant(lazy, 0, "turnip")
        end_days(lazy, 3)
        garden.water(lazy)
        end_days(lazy, 1)
        self.assertEqual(garden.stars(lazy.garden[0]), 1)

    def test_rain_waters_the_garden(self):
        _, field = village(gold=50)
        garden.plant(field, 0, "turnip")
        end_days(field, 1, rain=True)
        self.assertTrue(garden.is_ripe(field.garden[0]))
        self.assertEqual(garden.stars(field.garden[0]), 3)

    def test_ripe_crops_wait_without_water(self):
        _, field = village(gold=50)
        garden.plant(field, 0, "turnip")
        garden.water(field)
        end_days(field, 4)
        self.assertEqual(garden.stars(field.garden[0]), 3)

    def test_one_watering_covers_every_plot(self):
        _, field = village(gold=100)
        for index in range(3):
            garden.plant(field, index, "turnip")
        self.assertIn("물", garden.water(field))
        self.assertTrue(all(field.garden[i]["watered"] for i in range(3)))

    def test_harvest_by_quality(self):
        _, field = village(gold=50)
        garden.plant(field, 0, "turnip")
        garden.water(field)
        end_days(field, 1)
        message = garden.harvest(field, 0)
        self.assertIn("★★★", message)
        self.assertEqual(field.crop_bag["turnip"], 3)
        self.assertEqual(field.crop_log["turnip"], 3)
        self.assertIsNone(field.garden[0]["crop"])

    def test_unripe_crops_cannot_be_picked(self):
        _, field = village(gold=50)
        garden.plant(field, 0, "star_berry")
        self.assertFalse(garden.harvest(field, 0))
        self.assertEqual(field.crop_bag, {})

    def test_green_thumb_adds_one(self):
        _, field = village(gold=50, accessory="green_thumb", owned_accessories=["green_thumb"])
        garden.plant(field, 0, "turnip")
        end_days(field, 1, rain=True)
        garden.harvest(field, 0)
        self.assertEqual(field.crop_bag["turnip"], 4)
        self.assertEqual(ACCESSORIES["green_thumb"]["harvest_bonus"], 1)

    def test_sale_value(self):
        self.assertEqual(garden.sale_value({"turnip": 2, "carrot": 1}),
                         2 * garden.CROPS["turnip"]["price"] + garden.CROPS["carrot"]["price"])


class SaveTests(unittest.TestCase):
    def test_the_garden_survives_a_save(self):
        _, field = village(gold=50)
        garden.plant(field, 2, "carrot")
        garden.water(field)
        field.crop_bag["turnip"] = 4
        field.crop_log["turnip"] = 2
        state = field.serialize()
        _, again = village(**state)
        self.assertEqual(again.garden[2]["crop"], "carrot")
        self.assertTrue(again.garden[2]["watered"])
        self.assertEqual(again.crop_bag, {"turnip": 4})
        self.assertEqual(again.crop_log, {"turnip": 2})

    def test_old_and_broken_saves_get_empty_plots(self):
        _, old = village()
        self.assertEqual(len(old.garden), len(garden.PLOTS))
        self.assertTrue(all(plot["crop"] is None for plot in old.garden))
        _, broken = village(garden=[{"crop": "pumpkin", "growth": 9}, "junk"], crop_bag={"pumpkin": 3, "carrot": -1})
        self.assertTrue(all(plot["crop"] is None for plot in broken.garden))
        self.assertEqual(broken.crop_bag, {})

    def test_new_game_plus_keeps_the_record_not_the_garden(self):
        state = new_game_plus_state({"crop_log": {"carrot": 3}, "crop_bag": {"carrot": 2},
                                     "garden": [{"crop": "carrot", "growth": 1}]})
        self.assertEqual(state["crop_log"], {"carrot": 3})
        self.assertNotIn("crop_bag", state)
        self.assertNotIn("garden", state)


class VillageTests(unittest.TestCase):
    def test_space_on_an_empty_plot_opens_the_seed_menu(self):
        from scenes.garden_scene import GardenScene
        game, scene = village(gold=50)
        face_plot(scene, 0)
        scene._interact()
        self.assertIsInstance(game.scene, GardenScene)
        game.scene.handle_events([key(pygame.K_RETURN)])  # the first seed
        self.assertIs(game.scene, scene)
        self.assertEqual(scene.garden[0]["crop"], "turnip")

    def test_the_lower_row_is_reachable_too(self):
        game, scene = village(gold=50)
        face_plot(scene, 5)
        self.assertEqual(garden.plot_ahead(scene), 5)

    def test_space_on_a_growing_plot_waters_and_on_a_ripe_one_harvests(self):
        game, scene = village(gold=50)
        garden.plant(scene, 0, "turnip")
        face_plot(scene, 0)
        scene._interact()
        self.assertTrue(scene.garden[0]["watered"])
        end_days(scene, 1)
        scene._interact()
        self.assertEqual(scene.crop_bag["turnip"], 3)

    def test_the_village_draws_every_stage(self):
        surface = pygame.Surface((800, 600))
        _, scene = village(gold=200, hour=23.0)
        for index, crop in enumerate(["turnip", "carrot", "star_berry", "carrot", "star_berry", "turnip"]):
            garden.plant(scene, index, crop)
        for day in range(4):
            face_plot(scene, 0)
            scene.update(0.05)
            scene.draw(surface)
            if day % 2 == 0:
                garden.water(scene)
            end_days(scene, 1)

    def test_garden_menu_draws(self):
        from scenes.garden_scene import GardenScene
        game, scene = village(gold=5)
        menu = GardenScene(game, scene, 0)
        surface = pygame.Surface((800, 600))
        for _ in range(4):
            menu.draw(surface)
            menu.handle_events([key(pygame.K_DOWN)])
        menu.handle_events([key(pygame.K_ESCAPE)])
        self.assertIs(game.scene, scene)


class MiraTests(unittest.TestCase):
    def test_three_requests_in_order(self):
        self.assertEqual(len(GARDEN_CHAIN), 3)
        self.assertEqual(QUESTS[GARDEN_CHAIN[-1]]["reward"]["accessory"], "green_thumb")

    def test_first_request_takes_three_turnips(self):
        _, field = village(crop_bag={"turnip": 5})
        first = GARDEN_CHAIN[0]
        field.sub_quests[first]["status"] = "IN_PROGRESS"
        self.assertTrue(field.quest_due(first))
        self.assertTrue(field._complete_sidequest(first))
        self.assertEqual(field.crop_bag["turnip"], 2)

    def test_quality_requests_check_the_best_harvest(self):
        _, field = village(crop_log={"carrot": 2})
        second = GARDEN_CHAIN[1]
        field.sub_quests[second]["status"] = "IN_PROGRESS"
        self.assertFalse(field.quest_due(second))
        field.crop_log["carrot"] = 3
        self.assertTrue(field.quest_due(second))

    def test_mira_asks_before_opening_her_shop(self):
        _, field = village()
        field.visit_keeper("apothecary")
        self.assertEqual(field.dialogue_action, f"accept_subquest:{GARDEN_CHAIN[0]}")


class CropUseTests(unittest.TestCase):
    def test_garden_dishes(self):
        dishes = tab_recipes("garden")
        self.assertEqual(len(dishes), 3)
        for recipe_id in dishes:
            self.assertTrue(RECIPES[recipe_id]["crops"])
            self.assertIn("crop_bag", [bag for bag, *_ in needs(RECIPES[recipe_id])])
        self.assertFalse(set(dishes) & set(tab_recipes("fish")) | set(dishes) & set(tab_recipes("ingredient")))

    def test_cook_with_crops(self):
        recipe_id = tab_recipes("garden")[0]
        crops = dict(RECIPES[recipe_id]["crops"])
        _, field = village(gold=200, crop_bag=dict(crops), **{"fish_bag": dict(RECIPES[recipe_id]["fish"])})
        self.assertTrue(is_unlocked(field, recipe_id))
        self.assertTrue(can_cook(field, recipe_id)[0])
        self.assertTrue(cook(field, recipe_id)[0])
        self.assertEqual(sum(field.crop_bag.values()), 0)

    def test_kitchen_has_a_garden_tab(self):
        game, field = village(gold=200)
        kitchen = CookingScene(game, field)
        surface = pygame.Surface((800, 600))
        for _ in range(3):
            kitchen.draw(surface)
            kitchen.handle_events([key(pygame.K_RIGHT)])
        self.assertEqual(kitchen.tab, "fish")

    def test_logan_buys_crops(self):
        game, field = village(crop_bag={"carrot": 2}, gold=0)
        field._offer_fish_sale()
        game.scene._decide(True)
        self.assertEqual(field.gold, 2 * garden.CROPS["carrot"]["price"])
        self.assertEqual(field.crop_bag, {})


class AchievementTests(unittest.TestCase):
    def test_first_harvest_and_master_gardener(self):
        self.assertIn("first_harvest", ACHIEVEMENTS)
        self.assertIn("master_gardener", ACHIEVEMENTS)
        _, field = village(crop_log={"turnip": 1})
        self.assertIn("first_harvest", check_achievements(field))
        field.crop_log = {crop: 3 for crop in garden.CROPS}
        self.assertIn("master_gardener", check_achievements(field))


if __name__ == "__main__":
    unittest.main()
