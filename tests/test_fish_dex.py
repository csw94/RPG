"""Fish dex rewards: finishing a water's page pays out, all of them earns a charm; rare fish become trophies."""

import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

from gameplay import fish_dex
from gameplay.achievements import ACHIEVEMENTS
from gameplay.equipment import ACCESSORIES
from gameplay.fishing import FISH
from gameplay.new_game_plus import CARRIED
from scenes.field_scene import FieldScene
from scenes.house_scene import HouseInteriorScene


class FakeGame:
    active_slot = 1
    colors = {"gold": (210, 166, 78), "cream": (242, 222, 177), "panel": (57, 43, 33), "ink": (25, 31, 28),
              "muted": (190, 170, 133), "red": (181, 68, 51), "green": (73, 139, 91), "blue": (92, 156, 205)}
    scene_name = "village"

    def save_game(self):
        pass

    def font(self, size):
        return pygame.font.Font(None, size)


def setUpModule():
    pygame.init()
    pygame.display.set_mode((1, 1))


def field(**state):
    return FieldScene(FakeGame(), {"world": "village", "x": 15, "y": 15, **state})


class AreaTests(unittest.TestCase):
    def test_every_fish_lives_in_some_area(self):
        self.assertEqual(list(fish_dex.AREAS), ["village", "field", "field_east", "field_north"])
        for fish in FISH:
            self.assertTrue(any(fish in fish_dex.area_fish(area) for area in fish_dex.AREAS), fish)
        self.assertIn("moon_eel", fish_dex.area_fish("village"))  # night fish count too

    def test_progress(self):
        f = field(fish_log={"crucian": 2})
        self.assertEqual(fish_dex.progress(f, "village"), (1, len(fish_dex.area_fish("village"))))

    def test_finishing_an_area_pays_once(self):
        f = field(gold=0, fish_log={fish: 1 for fish in fish_dex.area_fish("village")})
        lines = fish_dex.claim(f)
        self.assertEqual(f.gold, fish_dex.AREAS["village"]["gold"])
        self.assertTrue(any(fish_dex.AREAS["village"]["name"] in line for line in lines))
        self.assertEqual(fish_dex.claim(f), [])
        self.assertEqual(f.gold, fish_dex.AREAS["village"]["gold"])

    def test_everything_earns_the_charm(self):
        f = field(fish_log={fish: 1 for fish in FISH})
        fish_dex.claim(f)
        self.assertEqual(set(f.dex_claimed), set(fish_dex.AREAS) | {"all"})
        self.assertIn("dex_charm", f.owned_accessories)
        self.assertIn("fishing_zone", ACCESSORIES["dex_charm"])

    def test_claims_are_saved_and_carried(self):
        f = field(fish_log={fish: 1 for fish in fish_dex.area_fish("village")})
        fish_dex.claim(f)
        again = field(**f.serialize())
        self.assertEqual(again.dex_claimed, ["village"])
        self.assertIn("dex_claimed", CARRIED)
        self.assertEqual(field(dex_claimed=["nowhere", "field"]).dex_claimed, ["field"])

    def test_achievement(self):
        f = field(fish_log={fish: 1 for fish in fish_dex.area_fish("field_north")})
        self.assertTrue(ACHIEVEMENTS["area_angler"]["check"](f))
        self.assertFalse(ACHIEVEMENTS["area_angler"]["check"](field()))


class CatchTests(unittest.TestCase):
    def test_the_last_fish_of_an_area_pays_in_the_fishing_scene(self):
        from scenes.fishing_scene import FishingScene
        game = FakeGame()
        rest = [fish for fish in fish_dex.area_fish("village") if fish != "golden_carp"]
        f = FieldScene(game, {"world": "village", "x": 15, "y": 15, "gold": 0, "fish_log": {x: 1 for x in rest}})
        game.field = f
        scene = FishingScene(game, f)
        scene.sfx = lambda *a: None
        scene.round.fish, scene.round.state = "golden_carp", "caught"
        scene.settle()
        self.assertEqual(f.gold, fish_dex.AREAS["village"]["gold"])
        self.assertIn("트로피", scene.message)  # golden carp is rare: up on the wall it goes


class TrophyTests(unittest.TestCase):
    def test_trophies_are_the_rare_fish_caught(self):
        self.assertEqual(set(fish_dex.TROPHY_FISH), {"golden_carp", "star_salmon", "fairy_minnow", "frost_trout"})
        f = field(fish_log={"golden_carp": 1, "crucian": 4})
        self.assertEqual(fish_dex.trophies(f), ["golden_carp"])

    def test_the_inn_room_shows_them(self):
        game = FakeGame()
        room = HouseInteriorScene(game, {"world": "village_inn", "x": 12, "y": 7,
                                         "fish_log": {fish: 1 for fish in fish_dex.TROPHY_FISH}})
        game.field = game.scene = room
        room.draw(pygame.Surface((800, 600)))
        room.player.update(x=float(fish_dex.TROPHY_SPOT[0]), y=float(fish_dex.TROPHY_SPOT[1]))
        room.facing = "up"
        room._interact()
        self.assertTrue(any("트로피" in line for line in room.dialogue_lines))

    def test_an_empty_wall_says_so(self):
        game = FakeGame()
        room = HouseInteriorScene(game, {"world": "village_inn", "x": 12, "y": 7})
        game.field = game.scene = room
        room.player.update(x=float(fish_dex.TROPHY_SPOT[0]), y=float(fish_dex.TROPHY_SPOT[1]))
        room.facing = "up"
        room._interact()
        self.assertTrue(room.dialogue_lines)


if __name__ == "__main__":
    unittest.main()
