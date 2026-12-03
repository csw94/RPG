"""Enemy ingredient drops and the special-effect dishes Rosa cooks from them."""

import os
import random
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

from gameplay.combat import BattleEngine
from gameplay.cooking import RECIPES, cook, effect_text
from gameplay.enemies import ENEMIES
from gameplay.ingredients import DROPS, INGREDIENTS, roll_drop
from gameplay.new_game_plus import new_game_plus_state
from scenes.cooking_scene import CookingScene
from scenes.field_scene import FieldScene
from scenes.status_scene import StatusScene
from scenes.village_scene import VillageScene

BOSSES = ("shrine_wind", "shrine_earth", "shrine_fire", "shrine_ice", "final_boss", "abyss_lord")


class FakeGame:
    active_slot = 1
    colors = {"gold": (210, 166, 78), "cream": (242, 222, 177), "panel": (57, 43, 33),
              "ink": (25, 31, 28), "muted": (190, 170, 133), "red": (181, 68, 51),
              "green": (73, 139, 91), "blue": (92, 156, 205)}

    def __init__(self):
        self.field = None
        self.scene = None
        self.scene_name = "field"
        self.shop = None
        self.saves = 0

    def save_game(self):
        self.saves += 1

    def open_shop(self, shop="logan"):
        self.shop = shop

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


class AlwaysDrop(random.Random):
    def random(self):
        return 0.0


class NeverDrop(random.Random):
    def random(self):
        return 0.99


def ingredient_recipes():
    return {rid: r for rid, r in RECIPES.items() if r.get("ingredients")}


class DataTests(unittest.TestCase):
    def test_ingredients_have_what_the_game_needs(self):
        self.assertGreaterEqual(len(INGREDIENTS), 6)
        for item_id, item in INGREDIENTS.items():
            for field in ("name", "price", "desc", "shape", "colors"):
                self.assertIn(field, item, item_id)

    def test_drops_come_from_ordinary_enemies_only(self):
        self.assertTrue(set(DROPS) <= set(ENEMIES))
        self.assertFalse(set(DROPS) & set(BOSSES))
        for enemy_id, (item_id, chance) in DROPS.items():
            self.assertIn(item_id, INGREDIENTS, enemy_id)
            self.assertTrue(0 < chance < 1, enemy_id)

    def test_every_ingredient_drops_somewhere_and_goes_into_a_dish(self):
        dropped = {item for item, _ in DROPS.values()}
        used = {item for recipe in RECIPES.values() for item in recipe.get("ingredients", {})}
        self.assertEqual(dropped, set(INGREDIENTS))
        self.assertEqual(used, set(INGREDIENTS))

    def test_ingredient_dishes_have_special_effects(self):
        self.assertGreaterEqual(len(ingredient_recipes()), 6)
        kinds = set()
        for recipe_id, recipe in ingredient_recipes().items():
            self.assertTrue(recipe.get("effects"), recipe_id)
            self.assertTrue(set(recipe["effects"]) <= {"start_heal", "victory_mp", "immune", "gold"}, recipe_id)
            kinds |= set(recipe["effects"])
            self.assertTrue(effect_text(recipe))
        self.assertEqual(kinds, {"start_heal", "victory_mp", "immune", "gold"})

    def test_roll_drop(self):
        enemy_id = next(iter(DROPS))
        self.assertEqual(roll_drop(enemy_id, AlwaysDrop()), DROPS[enemy_id][0])
        self.assertIsNone(roll_drop(enemy_id, NeverDrop()))
        self.assertIsNone(roll_drop("final_boss", AlwaysDrop()))


class DropTests(unittest.TestCase):
    def win(self, field, enemy_id, rng):
        field.atk = 999
        engine = BattleEngine(field, enemy_id, rng=rng)
        while engine.result is None:
            engine.act("attack")
        return engine

    def test_a_win_can_drop_an_ingredient(self):
        enemy_id = next(e for e in DROPS if e == "wolf") if "wolf" in DROPS else next(iter(DROPS))
        item_id = DROPS[enemy_id][0]
        _, field = hero()
        engine = self.win(field, enemy_id, AlwaysDrop())
        self.assertEqual(field.ingredients, {item_id: 1})
        self.assertTrue(any(INGREDIENTS[item_id]["name"] in e["text"] for e in engine.log))

    def test_no_drop_on_a_bad_roll(self):
        _, field = hero()
        self.win(field, next(iter(DROPS)), NeverDrop())
        self.assertEqual(field.ingredients, {})

    def test_ingredients_survive_a_save_but_not_new_game_plus(self):
        item_id = next(iter(INGREDIENTS))
        _, field = hero(ingredients={item_id: 3, "nope": 1})
        state = field.serialize()
        self.assertEqual(state["ingredients"], {item_id: 3})
        self.assertNotIn("ingredients", new_game_plus_state(state))


class EffectTests(unittest.TestCase):
    def recipe_with(self, effect):
        return next(rid for rid, r in RECIPES.items() if effect in r.get("effects", {}))

    def test_start_heal_at_the_start_of_a_battle(self):
        recipe_id = self.recipe_with("start_heal")
        amount = RECIPES[recipe_id]["effects"]["start_heal"]
        _, field = hero(hp=10, max_hp=200, meal={"id": recipe_id, "battles": 2})
        engine = BattleEngine(field, "slime", rng=random.Random(1))
        self.assertEqual(field.hp, 10 + amount)
        self.assertTrue(engine.opening)

    def test_victory_mp(self):
        recipe_id = self.recipe_with("victory_mp")
        extra = RECIPES[recipe_id]["effects"]["victory_mp"]
        _, plain = hero(mp=0, max_mp=99, atk=999)
        _, fed = hero(mp=0, max_mp=99, atk=999, meal={"id": recipe_id, "battles": 1})
        for field in (plain, fed):
            engine = BattleEngine(field, "slime", rng=random.Random(2))
            while engine.result is None:
                engine.act("attack")
        self.assertEqual(fed.mp, plain.mp + extra)
        self.assertIsNone(fed.meal)  # its last battle: the bonus still counted before it wore off

    def test_immunity(self):
        recipe_id = self.recipe_with("immune")
        status = RECIPES[recipe_id]["effects"]["immune"]
        _, field = hero(meal={"id": recipe_id, "battles": 2})
        self.assertIn(status, field.immunities)

    def test_gold_bonus(self):
        recipe_id = self.recipe_with("gold")
        _, plain = hero()
        _, fed = hero(meal={"id": recipe_id, "battles": 2})
        plain.resolve_battle_victory("bandit", rng=NeverDrop())
        fed.resolve_battle_victory("bandit", rng=NeverDrop())
        self.assertGreater(fed.gold, plain.gold)

    def test_cooking_uses_ingredients_and_fish(self):
        recipe_id = next(rid for rid, r in ingredient_recipes().items() if r["fish"]) \
            if any(r["fish"] for r in ingredient_recipes().values()) else next(iter(ingredient_recipes()))
        recipe = RECIPES[recipe_id]
        _, field = hero(gold=500, ingredients=dict(recipe["ingredients"]), fish_bag=dict(recipe["fish"]))
        ok, message = cook(field, recipe_id)
        self.assertTrue(ok, message)
        self.assertEqual(field.ingredients, {})
        self.assertEqual(field.fish_bag, {})


class ScreenTests(unittest.TestCase):
    def test_kitchen_has_a_tab_for_ingredient_dishes(self):
        game, field = hero(gold=500)
        kitchen = CookingScene(game, field)
        fish_rows = list(kitchen.rows)
        kitchen.handle_events([key(pygame.K_RIGHT)])
        self.assertEqual(kitchen.rows[0], "rest")
        self.assertTrue(set(kitchen.rows[1:]) <= set(ingredient_recipes()))
        self.assertNotEqual(fish_rows, kitchen.rows)
        surface = pygame.Surface((800, 600))
        for _ in kitchen.rows:
            kitchen.draw(surface)
            kitchen.handle_events([key(pygame.K_DOWN)])

    def test_bag_lists_ingredients(self):
        item_id = next(iter(INGREDIENTS))
        game, field = hero(ingredients={item_id: 2}, fish_bag={"crucian": 1})
        status = StatusScene(game, page="bag")
        labels = [row["label"] for row in status.bag_rows()]
        self.assertTrue(any(INGREDIENTS[item_id]["name"] in label for label in labels))
        self.assertTrue(any("붕어" in label for label in labels))
        status.bag_index = next(i for i, r in enumerate(status.bag_rows()) if r["kind"] == "food")
        status._use_bag_row()
        self.assertIn("로사", status.bag_message)
        status.draw(pygame.Surface((800, 600)))

    def test_logan_buys_ingredients_too(self):
        from gameplay.ingredients import sale_value as ingredient_value
        item_id = next(iter(INGREDIENTS))
        game = FakeGame()
        scene = VillageScene(game, {"world": "village", "x": 15, "y": 15, "gold": 0,
                                    "ingredients": {item_id: 2}})
        game.field = game.scene = scene
        scene.player.update(x=float(scene.LOGAN[0]), y=float(scene.LOGAN[1] + 1))
        scene._interact()
        while scene.dialogue_lines:
            scene._advance_dialogue()
        game.scene.handle_events([key(pygame.K_LEFT), key(pygame.K_RETURN)])  # 예
        self.assertEqual(scene.gold, ingredient_value({item_id: 2}))
        self.assertEqual(scene.ingredients, {})
        self.assertEqual(game.shop, "logan")


if __name__ == "__main__":
    unittest.main()
