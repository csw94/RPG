"""Old Bram the angler by the village pond: three requests in a row, ending with the master's float."""

import os
import random
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

from gameplay.equipment import ACCESSORIES
from gameplay.fishing import FISH, FishingRound
from gameplay.quests import ANGLER_CHAIN, QUESTS
from scenes.status_scene import StatusScene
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

    def save_game(self):
        pass

    def open_shop(self, shop="logan"):
        pass

    def font(self, size):
        return pygame.font.Font(None, size)


def setUpModule():
    pygame.init()


def village(**state):
    game = FakeGame()
    scene = VillageScene(game, {"world": "village", "x": 15, "y": 15, **state})
    game.field = game.scene = scene
    return game, scene


def talk_to_angler(scene):
    ax, ay = scene.RESIDENTS["angler"]["pos"]
    scene.player.update(x=float(ax + 1), y=float(ay))
    scene._interact()
    lines = list(scene.dialogue_lines)
    while scene.dialogue_lines:
        scene._advance_dialogue()
    return lines


def status(scene, quest_id):
    return scene.sub_quests[quest_id]["status"]


class DataTests(unittest.TestCase):
    def test_three_requests_in_a_chain(self):
        self.assertEqual(len(ANGLER_CHAIN), 3)
        for quest_id in ANGLER_CHAIN:
            self.assertIn(quest_id, QUESTS)
        first, second, third = (QUESTS[q] for q in ANGLER_CHAIN)
        self.assertEqual(first["fish"], "crucian")
        self.assertEqual(second["fish"], "golden_carp")
        self.assertEqual(third["count"], "fish_species")
        self.assertEqual(third["reward"]["accessory"], "master_float")
        self.assertIn("master_float", ACCESSORIES)

    def test_angler_stands_by_the_pond_on_dry_land(self):
        _, scene = village()
        pos = scene.RESIDENTS["angler"]["pos"]
        self.assertNotIn(pos, scene.water)
        self.assertTrue(any(abs(pos[0] - wx) + abs(pos[1] - wy) == 1 for wx, wy in scene.water))
        self.assertIn(pos, scene.solid_npcs)
        self.assertFalse(scene._blocked(pos[0] + 1.0, float(pos[1])))  # room to stand and talk


class ChainTests(unittest.TestCase):
    def test_full_chain(self):
        first, second, third = ANGLER_CHAIN
        _, scene = village(gold=0)
        talk_to_angler(scene)
        self.assertEqual(status(scene, first), "IN_PROGRESS")
        self.assertEqual(status(scene, second), "NOT_STARTED")

        scene.fish_bag["crucian"] = 4
        talk_to_angler(scene)
        self.assertEqual(status(scene, first), "COMPLETED")
        self.assertEqual(scene.fish_bag["crucian"], 1)  # three were handed over
        self.assertGreater(scene.gold, 0)

        talk_to_angler(scene)  # the next request follows straight on
        self.assertEqual(status(scene, second), "IN_PROGRESS")
        scene.fish_bag["golden_carp"] = 1
        talk_to_angler(scene)
        self.assertEqual(status(scene, second), "COMPLETED")
        self.assertNotIn("golden_carp", scene.fish_bag)

        talk_to_angler(scene)
        self.assertEqual(status(scene, third), "IN_PROGRESS")
        scene.fish_log.update({fish: 1 for fish in list(FISH)[:6]})
        talk_to_angler(scene)
        self.assertEqual(status(scene, third), "COMPLETED")
        self.assertIn("master_float", scene.owned_accessories)
        talk_to_angler(scene)  # with every request done, Bram offers his fishing contest
        from scenes.confirm_scene import ConfirmScene
        self.assertIsInstance(scene.game.scene, ConfirmScene)

    def test_hand_in_progress_follows_the_bag(self):
        first = ANGLER_CHAIN[0]
        _, scene = village()
        talk_to_angler(scene)
        scene.fish_bag["crucian"] = 2
        scene.sync_quest_progress()
        self.assertEqual(scene.sub_quests[first]["progress"], 2)
        scene.fish_bag.pop("crucian")  # sold or cooked: the count drops again
        scene.sync_quest_progress()
        self.assertEqual(scene.sub_quests[first]["progress"], 0)

    def test_not_enough_fish_means_no_hand_in(self):
        first = ANGLER_CHAIN[0]
        _, scene = village()
        talk_to_angler(scene)
        scene.fish_bag["crucian"] = 2
        talk_to_angler(scene)
        self.assertEqual(status(scene, first), "IN_PROGRESS")
        self.assertEqual(scene.fish_bag["crucian"], 2)


class FloatTests(unittest.TestCase):
    def test_the_float_widens_the_green_zone(self):
        plain = FishingRound("star_salmon", random.Random(1))
        helped = FishingRound("star_salmon", random.Random(1), zone_scale=ACCESSORIES["master_float"]["fishing_zone"])
        self.assertGreater(helped.zone, plain.zone)
        self.assertLessEqual(helped.zone_center + helped.zone / 2, 1.0)

    def test_fishing_scene_uses_the_equipped_float(self):
        from scenes.field_scene import FieldScene
        game = FakeGame()
        field = FieldScene(game, {"world": "field", "x": 6, "y": 9, "accessory": "master_float",
                                  "owned_accessories": ["master_float"]})
        field.facing = "down"
        game.field = game.scene = field
        field.try_fishing()
        fish = game.scene.round.fish
        self.assertAlmostEqual(game.scene.round.zone,
                               min(0.5, FISH[fish]["zone"] * ACCESSORIES["master_float"]["fishing_zone"]))


class ScreenTests(unittest.TestCase):
    def test_record_page_lists_every_request(self):
        game, scene = village()
        page = StatusScene(game)
        self.assertEqual(len(page.quest_rows()), len(QUESTS))
        page.draw(pygame.Surface((800, 600)))


if __name__ == "__main__":
    unittest.main()
