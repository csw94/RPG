"""Rosa's kitchen art: a plate for every dish, the stove, and the cooking show after an order."""

import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

from gameplay.cooking import RECIPES
from scenes.cooking_scene import COOK_TIME, REVEAL_AT, CookingScene
from scenes.house_scene import HouseInteriorScene
from utils import dish_art


class FakeGame:
    active_slot = 1
    colors = {"gold": (210, 166, 78), "cream": (242, 222, 177), "panel": (57, 43, 33),
              "ink": (25, 31, 28), "muted": (190, 170, 133), "red": (181, 68, 51),
              "green": (73, 139, 91), "blue": (92, 156, 205)}
    scene_name = "village_inn"

    def __init__(self):
        self.saves = 0

    def save_game(self):
        self.saves += 1

    def font(self, size):
        return pygame.font.Font(None, size)


def setUpModule():
    pygame.init()


def key(k):
    return pygame.event.Event(pygame.KEYDOWN, key=k)


def kitchen(**state):
    game = FakeGame()
    room = HouseInteriorScene(game, {"world": "village_inn", "x": 12, "y": 7, **state})
    game.field = game.scene = room
    room.player.update(x=12.0, y=7.0)
    room._interact()
    while room.dialogue_lines:
        room._advance_dialogue()
    scene = game.scene
    self_check = isinstance(scene, CookingScene)
    assert self_check
    scene.sfx = lambda *args: None
    return game, room, scene


def order_first_dish(**extra):
    recipe_id = next(iter(RECIPES))
    game, room, scene = kitchen(gold=300, fish_bag=dict(RECIPES[recipe_id]["fish"]), **extra)
    scene.handle_events([key(pygame.K_DOWN), key(pygame.K_RETURN)])
    return game, room, scene, recipe_id


class DishArtTests(unittest.TestCase):
    def test_every_recipe_has_a_plate(self):
        for recipe_id in RECIPES:
            self.assertIn(dish_art.style(recipe_id), dish_art.STYLES, recipe_id)
            surface = pygame.Surface((120, 120))
            surface.fill((0, 0, 0))
            dish_art.draw_dish(surface, (60, 60), recipe_id, 100)
            colored = pygame.mask.from_threshold(surface, (0, 0, 0), (1, 1, 1, 255))
            self.assertLess(colored.count(), 120 * 120 - 1500, recipe_id)  # something was painted

    def test_dishes_look_different(self):
        images = set()
        for recipe_id in RECIPES:
            surface = pygame.Surface((100, 100))
            dish_art.draw_dish(surface, (50, 50), recipe_id, 90)
            images.add(pygame.image.tobytes(surface, "RGB"))
        self.assertGreaterEqual(len(images), len(RECIPES) - 2)

    def test_stove_and_cloche_draw(self):
        surface = pygame.Surface((400, 120))
        for clock in (0.0, 0.7, 1.9):
            dish_art.draw_stove(surface, pygame.Rect(0, 0, 400, 120), clock, boil=clock / 2)
        dish_art.draw_cloche(surface, (60, 60), 90)


class CookingShowTests(unittest.TestCase):
    def test_an_order_starts_the_show(self):
        game, room, scene, recipe_id = order_first_dish()
        self.assertEqual(room.meal["id"], recipe_id)
        self.assertIsNotNone(scene.show)
        self.assertEqual(scene.show["id"], recipe_id)
        self.assertTrue(scene.show["items"])  # what went into the pot

    def test_the_show_ends_by_itself(self):
        _, _, scene, _ = order_first_dish()
        scene.update(COOK_TIME / 2)
        self.assertIsNotNone(scene.show)
        scene.update(COOK_TIME)
        self.assertIsNone(scene.show)

    def test_enter_skips_to_the_dish_then_closes_without_cooking_again(self):
        game, room, scene, recipe_id = order_first_dish()
        gold, saves = room.gold, game.saves
        scene.handle_events([key(pygame.K_RETURN)])
        self.assertGreaterEqual(scene.show["t"], REVEAL_AT)
        scene.handle_events([key(pygame.K_RETURN)])
        self.assertIsNone(scene.show)
        self.assertEqual(room.gold, gold)
        self.assertEqual(game.saves, saves)

    def test_arrows_wait_during_the_show(self):
        _, _, scene, _ = order_first_dish()
        index = scene.index
        scene.handle_events([key(pygame.K_DOWN)])
        self.assertEqual(scene.index, index)

    def test_escape_still_leaves_the_kitchen(self):
        game, room, scene, _ = order_first_dish()
        scene.handle_events([key(pygame.K_ESCAPE)])
        self.assertIs(game.scene, room)

    def test_a_failed_order_has_no_show(self):
        _, _, scene = kitchen(gold=0)
        scene.handle_events([key(pygame.K_DOWN), key(pygame.K_RETURN)])
        self.assertIsNone(scene.show)

    def test_every_moment_draws(self):
        surface = pygame.Surface((800, 600))
        _, _, scene, _ = order_first_dish()
        for step in range(30):
            scene.update(COOK_TIME / 28)
            scene.draw(surface)
        _, _, scene = kitchen(gold=300, recipes_cooked=list(RECIPES), fish_log={})
        for tab in range(2):
            for _ in scene.rows:
                scene.handle_events([key(pygame.K_DOWN)])
                scene.update(0.1)
                scene.draw(surface)
            scene.handle_events([key(pygame.K_RIGHT)])


if __name__ == "__main__":
    unittest.main()
