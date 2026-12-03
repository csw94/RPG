"""Cooking at Rosa's inn: fish + a small fee become a meal that boosts the next few battles."""

import os
import random
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

from gameplay.achievements import ACHIEVEMENTS, check_achievements
from gameplay.combat import BattleEngine
from gameplay.cooking import RECIPES, can_cook, cook
from gameplay.fishing import FISH
from gameplay.new_game_plus import new_game_plus_state
from scenes.confirm_scene import ConfirmScene
from scenes.cooking_scene import CookingScene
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
        self.scene_name = "village_inn"
        self.saves = 0

    def save_game(self):
        self.saves += 1

    def font(self, size):
        return pygame.font.Font(None, size)


def setUpModule():
    pygame.init()


def key(k):
    return pygame.event.Event(pygame.KEYDOWN, key=k)


def hero(**state):
    game = FakeGame()
    game.field = game.scene = FieldScene(game, {"world": "field", "x": 6, "y": 9, **state})
    return game, game.field


def inn(**state):
    from scenes.house_scene import HouseInteriorScene

    game = FakeGame()
    room = HouseInteriorScene(game, {"world": "village_inn", "x": 12, "y": 7, **state})
    game.field = game.scene = room
    room.player.update(x=12.0, y=7.0)
    room._interact()
    while room.dialogue_lines:
        room._advance_dialogue()
    return game, room


class RecipeDataTests(unittest.TestCase):
    def test_every_recipe_is_cookable_from_real_fish(self):
        self.assertGreaterEqual(len(RECIPES), 6)
        for recipe_id, recipe in RECIPES.items():
            for field in ("name", "fish", "fee", "battles", "bonus", "desc"):
                self.assertIn(field, recipe, recipe_id)
            self.assertTrue(set(recipe["fish"]) <= set(FISH), recipe_id)
            self.assertTrue(set(recipe["bonus"]) <= {"attack", "defense", "evasion"}, recipe_id)
            self.assertTrue(2 <= recipe["battles"] <= 6, recipe_id)

    def test_every_fish_goes_into_some_recipe(self):
        used = {fish for recipe in RECIPES.values() for fish in recipe["fish"]}
        self.assertEqual(used, set(FISH))

    def test_rarer_fish_make_stronger_meals(self):
        def strength(recipe):
            return sum(recipe["bonus"].values()) * recipe["battles"]
        common = RECIPES[min(RECIPES, key=lambda r: sum(FISH[f]["price"] * n for f, n in RECIPES[r]["fish"].items()))]
        rare = RECIPES[max(RECIPES, key=lambda r: sum(FISH[f]["price"] * n for f, n in RECIPES[r]["fish"].items()))]
        self.assertGreater(strength(rare), strength(common))


class CookTests(unittest.TestCase):
    def recipe(self):
        return next(iter(RECIPES))

    def stock(self, recipe_id):
        return dict(RECIPES[recipe_id]["fish"])

    def test_cooking_takes_fish_and_fee_and_serves_the_meal(self):
        recipe_id = self.recipe()
        recipe = RECIPES[recipe_id]
        _, field = hero(fish_bag=self.stock(recipe_id), gold=100)
        ok, message = cook(field, recipe_id)
        self.assertTrue(ok, message)
        self.assertEqual(field.fish_bag, {})
        self.assertEqual(field.gold, 100 - recipe["fee"])
        self.assertEqual(field.meal, {"id": recipe_id, "battles": recipe["battles"]})
        self.assertIn(recipe_id, field.recipes_cooked)

    def test_missing_fish_or_gold_refuses(self):
        recipe_id = self.recipe()
        _, field = hero(gold=100)
        ok, message = can_cook(field, recipe_id)
        self.assertFalse(ok)
        self.assertIn("모자라", message)
        _, broke = hero(fish_bag=self.stock(recipe_id), gold=0)
        self.assertFalse(can_cook(broke, recipe_id)[0])
        self.assertFalse(cook(broke, recipe_id)[0])
        self.assertEqual(broke.fish_bag, self.stock(recipe_id))

    def test_meal_raises_stats(self):
        recipe_id = max(RECIPES, key=lambda r: len(RECIPES[r]["bonus"]))
        bonus = RECIPES[recipe_id]["bonus"]
        _, plain = hero()
        _, fed = hero(meal={"id": recipe_id, "battles": 3})
        self.assertEqual(fed.attack_power, plain.attack_power + bonus.get("attack", 0))
        self.assertEqual(fed.defense_power, plain.defense_power + bonus.get("defense", 0))
        self.assertEqual(fed.evasion, plain.evasion + bonus.get("evasion", 0))

    def test_a_new_meal_replaces_the_old_one(self):
        first, second = list(RECIPES)[:2]
        stock = self.stock(second)
        _, field = hero(fish_bag=stock, gold=500, meal={"id": first, "battles": 1})
        ok, message = cook(field, second)
        self.assertTrue(ok)
        self.assertEqual(field.meal["id"], second)

    def test_meal_wears_off_after_its_battles(self):
        recipe_id = self.recipe()
        _, field = hero(meal={"id": recipe_id, "battles": 2})
        field.finish_meal_battle()
        self.assertEqual(field.meal["battles"], 1)
        field.finish_meal_battle()
        self.assertIsNone(field.meal)
        self.assertIn("식사", field.message)
        field.finish_meal_battle()  # nothing to wear off: no error
        self.assertIsNone(field.meal)

    def test_a_won_battle_uses_up_one_meal_charge(self):
        recipe_id = self.recipe()
        _, field = hero(meal={"id": recipe_id, "battles": 3}, atk=999)
        engine = BattleEngine(field, "slime", rng=random.Random(1))
        while engine.result is None:
            engine.act("attack")
        self.assertEqual(engine.result, "win")
        self.assertEqual(field.meal["battles"], 2)

    def test_meal_and_record_survive_a_save(self):
        recipe_id = self.recipe()
        _, field = hero(meal={"id": recipe_id, "battles": 2}, recipes_cooked=[recipe_id, "nope"])
        state = field.serialize()
        self.assertEqual(state["meal"], {"id": recipe_id, "battles": 2})
        self.assertEqual(state["recipes_cooked"], [recipe_id])
        _, bad = hero(meal={"id": "nope", "battles": 2})
        self.assertIsNone(bad.meal)

    def test_new_game_plus_keeps_the_recipe_record_not_the_meal(self):
        recipe_id = self.recipe()
        state = new_game_plus_state({"recipes_cooked": [recipe_id], "meal": {"id": recipe_id, "battles": 2}})
        self.assertEqual(state["recipes_cooked"], [recipe_id])
        self.assertNotIn("meal", state)


class InnKitchenTests(unittest.TestCase):
    def test_rosa_opens_the_counter_with_rest_first(self):
        game, room = inn(gold=200)
        self.assertIsInstance(game.scene, CookingScene)
        game.scene.handle_events([key(pygame.K_RETURN)])
        self.assertIsInstance(game.scene, ConfirmScene)

    def test_cook_from_the_counter(self):
        recipe_id = next(iter(RECIPES))
        game, room = inn(gold=200, fish_bag=dict(RECIPES[recipe_id]["fish"]))
        kitchen = game.scene
        kitchen.handle_events([key(pygame.K_DOWN), key(pygame.K_RETURN)])
        self.assertEqual(room.meal["id"], recipe_id)
        self.assertGreaterEqual(game.saves, 1)
        kitchen.handle_events([key(pygame.K_ESCAPE)])
        self.assertIs(game.scene, room)

    def test_counter_draws(self):
        recipe_id = next(iter(RECIPES))
        game, room = inn(gold=200, meal={"id": recipe_id, "battles": 2}, recipes_cooked=[recipe_id])
        surface = pygame.Surface((800, 600))
        game.scene.draw(surface)
        for _ in RECIPES:
            game.scene.handle_events([key(pygame.K_DOWN)])
            game.scene.draw(surface)


class RecordTests(unittest.TestCase):
    def test_chef_achievement(self):
        self.assertIn("chef", ACHIEVEMENTS)
        _, field = hero(recipes_cooked=list(RECIPES))
        self.assertIn("chef", check_achievements(field))

    def test_achievement_cells_stay_above_the_close_button(self):
        game, field = hero()
        status = StatusScene(game, page="achievements")
        cells = status.achievement_cells()
        self.assertEqual(len(cells), len(ACHIEVEMENTS))
        self.assertTrue(all(cell.bottom < status.close_rect().top for cell in cells))
        status.draw(pygame.Surface((800, 600)))

    def test_record_page_shows_the_meal(self):
        recipe_id = next(iter(RECIPES))
        game, field = hero(meal={"id": recipe_id, "battles": 2})
        StatusScene(game).draw(pygame.Surface((800, 600)))


if __name__ == "__main__":
    unittest.main()
