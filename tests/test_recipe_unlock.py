"""Recipes unlock once every fish and ingredient they need has been obtained at least once."""

import os
import random
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

from gameplay.cooking import RECIPES, STARTER_RECIPES, can_cook, hints, is_unlocked, learn_recipes
from gameplay.ingredients import DROPS
from gameplay.new_game_plus import new_game_plus_state
from scenes.cooking_scene import CookingScene
from scenes.field_scene import FieldScene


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


class AlwaysDrop(random.Random):
    def random(self):
        return 0.0


def setUpModule():
    pygame.init()


def key(k):
    return pygame.event.Event(pygame.KEYDOWN, key=k)


def hero(**state):
    game = FakeGame()
    game.field = game.scene = FieldScene(game, {"world": "field", "x": 6, "y": 9, **state})
    return game, game.field


class UnlockRuleTests(unittest.TestCase):
    def test_a_new_hero_knows_only_the_starters(self):
        _, field = hero()
        self.assertTrue(STARTER_RECIPES)
        self.assertEqual(field.recipes_unlocked, set(STARTER_RECIPES))
        locked = next(r for r in RECIPES if r not in STARTER_RECIPES)
        self.assertFalse(is_unlocked(field, locked))

    def test_knowing_every_ingredient_unlocks_the_recipe(self):
        _, field = hero(fish_log={"catfish": 1})
        self.assertIn("catfish_soup", field.recipes_unlocked)
        _, half = hero(fish_log={"star_salmon": 1})
        self.assertNotIn("star_salmon_course", half.recipes_unlocked)  # still needs a trout

    def test_old_saves_keep_what_they_cooked_and_carried(self):
        _, field = hero(recipes_cooked=["star_salmon_course"], ingredients={"wolf_meat": 1})
        self.assertIn("star_salmon_course", field.recipes_unlocked)
        self.assertIn("wolf_stew", field.recipes_unlocked)

    def test_locked_recipes_cannot_be_cooked(self):
        _, field = hero(gold=500)
        locked = "star_salmon_course"
        ok, message = can_cook(field, locked)
        self.assertFalse(ok)
        self.assertIn("모르는", message)

    def test_hints_say_where_to_look(self):
        _, field = hero()
        text = " ".join(hints(field, "wolf_stew"))
        self.assertIn("숲늑대", text)
        text = " ".join(hints(field, "frost_trout_steak"))
        self.assertIn("서리 고원", text)
        self.assertNotIn("서리 송어", text)  # an uncaught fish keeps its name hidden

    def test_learn_recipes_reports_each_once(self):
        _, field = hero()
        field.fish_log["moss_bass"] = 1
        self.assertEqual(learn_recipes(field), ["herb_bass"])
        self.assertEqual(learn_recipes(field), [])


class AnnouncementTests(unittest.TestCase):
    def test_a_catch_announces_new_recipes(self):
        _, field = hero()
        learned = field.add_fish("trout")
        self.assertEqual(learned, ["salted_trout"])  # salted trout needs only trout
        self.assertIn("salted_trout", field.recipes_unlocked)
        self.assertEqual(field.add_fish("trout"), [])  # announced once

    def test_fishing_scene_mentions_the_new_recipe(self):
        game, field = hero()
        field.facing = "down"
        field.try_fishing()
        fishing = game.scene
        fishing.round.fish = "catfish"
        fishing.round.state = "caught"
        fishing.settle()
        self.assertIn("새 레시피", fishing.message)
        self.assertIn(RECIPES["catfish_soup"]["name"], fishing.message)

    def test_a_drop_announces_new_recipes(self):
        _, field = hero()
        reward = field.resolve_battle_victory("wolf", rng=AlwaysDrop())
        self.assertIn("wolf_meat", field.ingredient_log)
        self.assertIn("새 레시피", reward)
        self.assertIn(RECIPES["wolf_stew"]["name"], reward)

    def test_drop_log_survives_saves_and_new_game_plus(self):
        _, field = hero(ingredient_log=["wolf_meat", "nope"])
        state = field.serialize()
        self.assertEqual(state["ingredient_log"], ["wolf_meat"])
        self.assertIn("wolf_stew", state["recipes_unlocked"])
        carried = new_game_plus_state(state)
        self.assertEqual(carried["ingredient_log"], ["wolf_meat"])
        self.assertIn("wolf_stew", carried["recipes_unlocked"])


class KitchenTests(unittest.TestCase):
    def test_locked_rows_are_hidden_and_explain_themselves(self):
        game, field = hero(gold=500)
        kitchen = CookingScene(game, field)
        locked = next(i for i, r in enumerate(kitchen.rows) if r != "rest" and not is_unlocked(field, r))
        self.assertEqual(kitchen.row_label(kitchen.rows[locked]), "???")
        kitchen.index = locked
        kitchen.handle_events([key(pygame.K_RETURN)])
        self.assertIn("모르는", kitchen.message)
        self.assertIsNone(field.meal)
        kitchen.draw(pygame.Surface((800, 600)))


if __name__ == "__main__":
    unittest.main()
