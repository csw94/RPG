"""Fishing: face water (or a frozen lake), cast, strike on the bite and stop the needle in the zone."""

import os
import random
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

from gameplay.achievements import ACHIEVEMENTS, check_achievements
from gameplay.fishing import (BITE_WINDOW, FISH, FishingRound, fish_pool, pick_fish, sale_value,
                              spot_ahead)
from gameplay.new_game_plus import new_game_plus_state
from scenes.field_scene import FieldScene
from scenes.fishing_scene import FishingScene
from scenes.status_scene import PAGES, StatusScene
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
        self.shop = None
        self.saves = 0

    def save_game(self):
        self.saves += 1

    def open_shop(self, shop="logan"):
        self.shop = shop

    def change_scene(self, name):
        self.scene_name = name

    def font(self, size):
        return pygame.font.Font(None, size)


def setUpModule():
    pygame.init()


def key(k):
    return pygame.event.Event(pygame.KEYDOWN, key=k)


def at(world, x, y, facing, **state):
    game = FakeGame()
    cls = VillageScene if world == "village" else FieldScene
    scene = cls(game, {"world": world, "x": x, "y": y, **state})
    scene.player.update(x=float(x), y=float(y))
    scene.facing = facing
    game.field = game.scene = scene
    game.scene_name = world
    return game, scene


def finish_dialogue(scene):
    while scene.dialogue_lines:
        scene._advance_dialogue()


class FishDataTests(unittest.TestCase):
    def test_every_fish_has_what_the_game_needs(self):
        self.assertGreaterEqual(len(FISH), 8)
        for fish_id, fish in FISH.items():
            for field in ("name", "worlds", "price", "zone", "speed", "weight", "colors", "desc"):
                self.assertIn(field, fish, fish_id)
            self.assertTrue(0.08 <= fish["zone"] <= 0.4, fish_id)
            self.assertGreater(fish["price"], 0)

    def test_each_fishing_world_has_a_common_and_a_rare_fish(self):
        for world in ("village", "field", "field_east", "field_north"):
            pool = fish_pool(world)
            self.assertGreaterEqual(len(pool), 2, world)
            prices = [FISH[f]["price"] for f in pool]
            self.assertGreater(max(prices), 3 * min(prices), world)

    def test_rare_fish_are_harder_to_land(self):
        cheap = min(FISH.values(), key=lambda f: f["price"])
        dear = max(FISH.values(), key=lambda f: f["price"])
        self.assertLess(dear["zone"], cheap["zone"])
        self.assertGreater(dear["speed"], cheap["speed"])

    def test_pick_fish_follows_weights(self):
        rng = random.Random(4)
        picks = [pick_fish("village", rng) for _ in range(400)]
        common, rare = sorted(fish_pool("village"), key=lambda f: -FISH[f]["weight"])[:2]
        self.assertGreater(picks.count(common), picks.count(rare))
        self.assertTrue(set(picks) <= set(fish_pool("village")))

    def test_sale_value_adds_up_the_creel(self):
        a, b = list(FISH)[:2]
        self.assertEqual(sale_value({a: 2, b: 1}), FISH[a]["price"] * 2 + FISH[b]["price"])


class FishingRoundTests(unittest.TestCase):
    def round(self, fish_id=None):
        fish_id = fish_id or next(iter(FISH))
        return FishingRound(fish_id, random.Random(1))

    def test_pressing_before_the_bite_scares_the_fish(self):
        game = self.round()
        game.update(0.2)
        game.press()
        self.assertEqual(game.state, "escaped")
        self.assertIn("성급", game.reason)

    def test_missing_the_bite_window_lets_it_go(self):
        game = self.round()
        game.update(game.wait + 0.01)
        self.assertEqual(game.state, "bite")
        game.update(BITE_WINDOW + 0.01)
        self.assertEqual(game.state, "escaped")

    def test_strike_then_stop_in_the_zone_catches(self):
        game = self.round()
        game.update(game.wait + 0.01)
        game.press()
        self.assertEqual(game.state, "reel")
        game.needle = game.zone_center
        game.press()
        self.assertEqual(game.state, "caught")

    def test_stopping_outside_the_zone_loses_it(self):
        game = self.round()
        game.update(game.wait + 0.01)
        game.press()
        game.needle = (game.zone_center + 0.5) % 1.0
        game.press()
        self.assertEqual(game.state, "escaped")

    def test_needle_bounces_between_the_ends(self):
        game = self.round()
        game.update(game.wait + 0.01)
        game.press()
        for _ in range(300):
            game.update(1 / 60)
            self.assertTrue(0.0 <= game.needle <= 1.0)

    def test_zone_stays_on_the_bar(self):
        for seed in range(50):
            game = FishingRound(max(FISH, key=lambda f: FISH[f]["zone"]), random.Random(seed))
            self.assertGreaterEqual(game.zone_center - game.zone / 2, 0.0)
            self.assertLessEqual(game.zone_center + game.zone / 2, 1.0)


class SpotTests(unittest.TestCase):
    def test_village_pond(self):
        _, scene = at("village", 5, 15, "down")
        self.assertTrue(spot_ahead(scene))

    def test_field_lake_and_frozen_lake(self):
        _, scene = at("field", 6, 9, "down")
        self.assertTrue(spot_ahead(scene))
        _, north = at("field_north", 0, 0, "right")
        ix, iy = min(north.ice)
        north.player.update(x=float(ix - 1), y=float(iy))
        self.assertTrue(spot_ahead(north))

    def test_dry_land_is_not_a_spot(self):
        _, scene = at("field", 6, 9, "up")
        self.assertFalse(spot_ahead(scene))

    def test_lava_is_not_a_spot(self):
        _, scene = at("field_south", 0, 0, "right")
        lx, ly = min(scene.lava)
        scene.player.update(x=float(lx - 1), y=float(ly))
        self.assertFalse(spot_ahead(scene))


class FieldFishingTests(unittest.TestCase):
    def test_space_at_the_water_opens_the_fishing_scene(self):
        game, scene = at("field", 6, 9, "down")
        scene._interact()
        self.assertIsInstance(game.scene, FishingScene)
        self.assertEqual(game.scene_name, "fishing")
        self.assertIn(game.scene.round.fish, fish_pool("field"))

    def test_space_at_the_village_pond_opens_the_fishing_scene(self):
        game, scene = at("village", 5, 15, "down")
        scene._interact()
        self.assertIsInstance(game.scene, FishingScene)

    def test_a_catch_goes_into_the_creel_and_the_log(self):
        game, scene = at("field", 6, 9, "down")
        scene._interact()
        fishing = game.scene
        fish = fishing.round.fish
        fishing.round.state = "caught"
        fishing.settle()
        self.assertEqual(scene.fish_bag[fish], 1)
        self.assertEqual(scene.fish_log[fish], 1)
        self.assertGreaterEqual(game.saves, 1)
        fishing.settle()  # settling twice must not count twice
        self.assertEqual(scene.fish_log[fish], 1)

    def test_escape_and_cast_again(self):
        game, scene = at("field", 6, 9, "down")
        scene._interact()
        fishing = game.scene
        fishing.round.state = "escaped"
        fishing.settle()
        fishing.handle_events([key(pygame.K_SPACE)])
        self.assertEqual(fishing.round.state, "wait")
        fishing.handle_events([key(pygame.K_ESCAPE)])
        self.assertIs(game.scene, scene)
        self.assertEqual(game.scene_name, "field")

    def test_fish_survive_a_save(self):
        _, scene = at("field", 6, 9, "down", fish_bag={"crucian": 3, "nope": 2}, fish_log={"crucian": 5})
        state = scene.serialize()
        self.assertEqual(state["fish_bag"], {"crucian": 3})
        self.assertEqual(state["fish_log"], {"crucian": 5})

    def test_new_game_plus_keeps_the_log_not_the_creel(self):
        state = new_game_plus_state({"fish_log": {"crucian": 4}, "fish_bag": {"crucian": 2}})
        self.assertEqual(state["fish_log"], {"crucian": 4})
        self.assertNotIn("fish_bag", state)

    def test_creel_is_capped(self):
        _, scene = at("field", 6, 9, "down", fish_bag={"crucian": 99})
        scene.add_fish("crucian")
        self.assertEqual(scene.fish_bag["crucian"], 99)
        self.assertEqual(scene.fish_log["crucian"], 1)


class LoganBuysFishTests(unittest.TestCase):
    def talk_to_logan(self, **state):
        game, scene = at("village", 15, 15, "down", **state)
        scene.player.update(x=float(scene.LOGAN[0]), y=float(scene.LOGAN[1] + 1))
        scene._interact()
        finish_dialogue(scene)
        return game, scene

    def test_logan_asks_then_buys_the_whole_creel(self):
        from scenes.confirm_scene import ConfirmScene
        bag = {"crucian": 2, "golden_carp": 1}
        game, scene = self.talk_to_logan(fish_bag=dict(bag), gold=10)
        self.assertIsInstance(game.scene, ConfirmScene)
        self.assertIn(str(sale_value(bag)), game.scene.title + " ".join(game.scene.lines))
        game.scene.handle_events([key(pygame.K_LEFT), key(pygame.K_RETURN)])  # 예
        self.assertEqual(scene.gold, 10 + sale_value(bag))
        self.assertEqual(scene.fish_bag, {})
        self.assertEqual(game.shop, "logan")

    def test_saying_no_keeps_the_fish_for_cooking(self):
        bag = {"crucian": 2}
        game, scene = self.talk_to_logan(fish_bag=dict(bag), gold=10)
        game.scene.handle_events([key(pygame.K_RETURN)])  # 아니오 is the default
        self.assertEqual(scene.fish_bag, bag)
        self.assertEqual(scene.gold, 10)
        self.assertEqual(game.shop, "logan")

    def test_no_fish_goes_straight_to_the_shop(self):
        game, scene = self.talk_to_logan(gold=10)
        self.assertEqual(game.shop, "logan")


class RecordTests(unittest.TestCase):
    def test_status_has_a_fishing_page(self):
        self.assertIn("fishing", [page for page, _ in PAGES])
        game, scene = at("field", 6, 9, "down", fish_log={"crucian": 2})
        status = StatusScene(game, page="fishing")
        rows = status.fishing_rows()
        self.assertEqual(len(rows), len(FISH))
        self.assertTrue(next(r for r in rows if r["id"] == "crucian")["caught"])
        status.draw(pygame.Surface((800, 600)))

    def test_fishing_achievements(self):
        self.assertIn("angler", ACHIEVEMENTS)
        self.assertIn("fish_master", ACHIEVEMENTS)
        _, scene = at("field", 6, 9, "down", fish_log={fish: 2 for fish in FISH})
        new = check_achievements(scene)
        self.assertIn("angler", new)
        self.assertIn("fish_master", new)

    def test_fishing_scene_draws_in_every_state(self):
        game, scene = at("field", 6, 9, "down")
        scene._interact()
        fishing = game.scene
        surface = pygame.Surface((800, 600))
        for state in ("wait", "bite", "reel", "caught", "escaped"):
            fishing.round.state = state
            fishing.draw(surface)
            fishing.update(1 / 60)


if __name__ == "__main__":
    unittest.main()
