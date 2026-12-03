"""The village keeps hours: shops shut at night, Tomi goes home, Bram fishes on with night talk."""

import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

from gameplay import daytime
from scenes.confirm_scene import ConfirmScene
from scenes.village_scene import VillageScene


class FakeGame:
    active_slot = 1
    colors = {"gold": (210, 166, 78), "cream": (242, 222, 177), "panel": (57, 43, 33),
              "ink": (25, 31, 28), "muted": (190, 170, 133), "red": (181, 68, 51),
              "green": (73, 139, 91), "blue": (92, 156, 205)}

    def __init__(self):
        self.field = None
        self.scene = None
        self.scene_name = "village"
        self.entered = []
        self.shops = []

    def save_game(self):
        pass

    def open_shop(self, shop="logan"):
        self.shops.append(shop)

    def enter_world(self, world, position):
        self.entered.append(world)

    def font(self, size):
        return pygame.font.Font(None, size)


def setUpModule():
    pygame.init()


NIGHT, DAY = 22.0, 10.0


def village(hour, **state):
    game = FakeGame()
    scene = VillageScene(game, {"world": "village", "x": 15, "y": 15, "hour": hour, **state})
    game.field = game.scene = scene
    scene.update(0.0)
    return game, scene


def stand_at(scene, spot, dx=0.0, dy=1.0):
    scene.player.update(x=float(spot[0] + dx), y=float(spot[1] + dy))


def talk(scene):
    scene._interact()
    lines = list(scene.dialogue_lines)
    while scene.dialogue_lines:
        scene._advance_dialogue()
    return lines


class ScheduleRuleTests(unittest.TestCase):
    def test_shops_close_at_night_only(self):
        _, day = village(DAY)
        _, night = village(NIGHT)
        self.assertTrue(daytime.shops_open(day))
        self.assertFalse(daytime.shops_open(night))
        _, evening = village(18.5)
        self.assertTrue(daytime.shops_open(evening))

    def test_the_inn_never_closes(self):
        self.assertNotIn("village_inn", daytime.CLOSED_AT_NIGHT)
        self.assertIn("village_smithy", daytime.CLOSED_AT_NIGHT)


class DoorTests(unittest.TestCase):
    def door(self, scene, key):
        return scene.DISTRICT[key]["door"]

    def test_closed_doors_at_night(self):
        for key in ("smithy", "library", "apothecary"):
            game, scene = village(NIGHT)
            stand_at(scene, self.door(scene, key))
            lines = talk(scene)
            self.assertEqual(game.entered, [], key)
            self.assertIn("잠겨", " ".join(lines), key)

    def test_inn_open_at_night_and_shops_by_day(self):
        game, scene = village(NIGHT)
        stand_at(scene, self.door(scene, "inn"))
        talk(scene)
        self.assertEqual(game.entered, ["village_inn"])
        game, scene = village(DAY)
        stand_at(scene, self.door(scene, "smithy"))
        talk(scene)
        self.assertEqual(game.entered, ["village_smithy"])


class LoganTests(unittest.TestCase):
    def test_stall_is_shut_at_night(self):
        game, scene = village(NIGHT)
        stand_at(scene, scene.LOGAN)
        lines = talk(scene)
        self.assertIn("아침", " ".join(lines))
        self.assertEqual(game.shops, [])
        self.assertNotIsInstance(game.scene, ConfirmScene)

    def test_stall_opens_by_day(self):
        game, scene = village(DAY)
        stand_at(scene, scene.LOGAN)
        talk(scene)
        self.assertTrue(game.shops or isinstance(game.scene, ConfirmScene))


class ResidentTests(unittest.TestCase):
    def test_tomi_goes_home_at_night(self):
        _, scene = village(NIGHT)
        tomi = scene.RESIDENTS["tomi"]["pos"]
        self.assertNotIn("tomi", scene._residents())
        self.assertNotIn(tomi, scene.solid_npcs)  # nobody to bump into
        scene.hour = DAY
        scene.update(0.0)
        self.assertIn("tomi", scene._residents())
        self.assertIn(tomi, scene.solid_npcs)

    def test_bram_talks_about_the_night_then_offers_the_contest(self):
        done_chain = {q: {"status": "COMPLETED"} for q in ("sq_angler_crucian", "sq_angler_carp", "sq_angler_master")}
        game, scene = village(NIGHT, sub_quests=done_chain)
        stand_at(scene, scene.RESIDENTS["angler"]["pos"], dx=1.0, dy=0.0)
        lines = talk(scene)
        self.assertIn("뱀장어", " ".join(lines))
        self.assertIsInstance(game.scene, ConfirmScene)

    def test_bram_still_takes_hand_ins_at_night(self):
        game, scene = village(NIGHT, fish_bag={"crucian": 3},
                              sub_quests={"sq_angler_crucian": {"status": "IN_PROGRESS", "progress": 0}})
        stand_at(scene, scene.RESIDENTS["angler"]["pos"], dx=1.0, dy=0.0)
        talk(scene)
        self.assertEqual(scene.sub_quests["sq_angler_crucian"]["status"], "COMPLETED")

    def test_villager_has_night_lines(self):
        _, scene = village(NIGHT, sub_quests={"sq_wolf_hunt": {"status": "COMPLETED"}})
        stand_at(scene, scene.VILLAGER)
        lines = talk(scene)
        self.assertIn("밤", " ".join(lines))

    def test_draws_by_night(self):
        _, scene = village(NIGHT)
        scene.draw(pygame.Surface((800, 600)))


if __name__ == "__main__":
    unittest.main()
