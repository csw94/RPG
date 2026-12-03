"""Day, night and weather: time passes as the hero walks, fights and fishes outdoors; rest at the inn wakes at dawn."""

import os
import random
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

from gameplay import daytime
from gameplay.cooking import RECIPES, hints
from gameplay.fishing import FISH, FishingRound, fish_pool, pick_fish
from gameplay.new_game_plus import new_game_plus_state
from scenes.field_scene import FieldScene
from scenes.fishing_scene import FishingScene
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
        self.scene_name = "field"
        self.battles = []

    def save_game(self):
        pass

    def open_shop(self, shop="logan"):
        pass

    def start_battle(self, enemy):
        self.battles.append(enemy)

    def font(self, size):
        return pygame.font.Font(None, size)


def setUpModule():
    pygame.init()


def hero(world="field", **state):
    game = FakeGame()
    cls = VillageScene if world == "village" else FieldScene
    spot = {"village": (15, 15), "field": (6, 9)}.get(world, (6, 9))
    game.field = game.scene = cls(game, {"world": world, "x": spot[0], "y": spot[1], **state})
    return game, game.field


class Always(random.Random):
    def __init__(self, value):
        super().__init__(0)
        self.value = value

    def random(self):
        return self.value


class ClockRuleTests(unittest.TestCase):
    def test_phases(self):
        self.assertEqual(daytime.phase(8), "day")
        self.assertEqual(daytime.phase(18), "evening")
        self.assertEqual(daytime.phase(22), "night")
        self.assertEqual(daytime.phase(3), "night")
        self.assertEqual(daytime.phase(6), "day")

    def test_a_new_hero_starts_on_a_clear_morning(self):
        _, field = hero()
        self.assertEqual((field.hour, field.day, field.weather), (daytime.START_HOUR, 1, "clear"))

    def test_midnight_starts_a_new_day_with_new_weather(self):
        _, field = hero(hour=23.5)
        daytime.advance(field, 1.0, Always(0.0))  # 0.0 rolls rain
        self.assertEqual(field.day, 2)
        self.assertAlmostEqual(field.hour, 0.5)
        self.assertEqual(field.weather, "rain")
        daytime.advance(field, 2.0, Always(0.0))  # same day: the weather holds
        self.assertEqual(field.day, 2)

    def test_label(self):
        _, field = hero(hour=21.2, day=3, weather="rain")
        text = daytime.label(field)
        for part in ("3일째", "밤", "9시", "비"):
            self.assertIn(part, text)


class PassingTimeTests(unittest.TestCase):
    def walk(self, field, seconds):
        held = {pygame.K_RIGHT}
        original = pygame.key.get_pressed
        pygame.key.get_pressed = lambda: type("Keys", (), {"__getitem__": lambda s, k: k in held})()
        try:
            field.encounter_rate = 0
            for _ in range(int(seconds * 20)):
                field.update(0.05)
        finally:
            pygame.key.get_pressed = original

    def test_walking_outdoors_moves_the_clock(self):
        _, field = hero()
        start_x, start_hour = field.player["x"], field.hour
        self.walk(field, 1.0)
        walked = field.player["x"] - start_x
        self.assertGreater(walked, 0)
        self.assertAlmostEqual(field.hour - start_hour, walked * daytime.HOURS_PER_TILE, places=3)

    def test_standing_still_stops_the_clock(self):
        _, field = hero()
        for _ in range(40):
            field.update(0.05)
        self.assertEqual(field.hour, daytime.START_HOUR)

    def test_battles_take_time(self):
        game, field = hero()
        before = field.hour
        daytime.after_battle(field)
        self.assertAlmostEqual(field.hour - before, daytime.HOURS_PER_BATTLE)

    def test_every_cast_takes_time(self):
        game, field = hero()
        field.facing = "down"
        field.try_fishing()
        fishing = game.scene
        fishing.round.state = "escaped"
        fishing.round.reason = "놓쳤다"
        fishing.settle()
        self.assertAlmostEqual(field.hour - daytime.START_HOUR, daytime.HOURS_PER_CAST)

    def test_inn_rest_wakes_at_dawn_of_the_next_day(self):
        _, field = hero("village", hour=22.0, gold=100)
        field.rest_at_inn()
        self.assertEqual((field.hour, field.day), (daytime.WAKE_HOUR, 2))
        _, late = hero("village", hour=2.0, day=4, gold=100)  # already past midnight
        late.rest_at_inn()
        self.assertEqual((late.hour, late.day), (daytime.WAKE_HOUR, 4))

    def test_clock_survives_saves_but_not_new_game_plus(self):
        _, field = hero(hour=19.5, day=5, weather="rain")
        state = field.serialize()
        self.assertEqual((state["hour"], state["day"], state["weather"]), (19.5, 5, "rain"))
        self.assertNotIn("hour", new_game_plus_state(state))


class NightFishTests(unittest.TestCase):
    def test_night_fish_only_bite_at_night(self):
        night_fish = {f for f, info in FISH.items() if info.get("night")}
        self.assertEqual(len(night_fish), 2)
        for world in ("village", "field", "field_east", "field_north"):
            self.assertFalse(night_fish & set(fish_pool(world)), world)
        self.assertEqual(night_fish, {f for w in ("village", "field", "field_east", "field_north")
                                      for f in fish_pool(w, night=True)} & night_fish)

    def test_every_night_fish_has_a_dish_and_a_hint(self):
        _, field = hero()
        for fish_id in (f for f, info in FISH.items() if info.get("night")):
            recipe = next(r for r, info in RECIPES.items() if fish_id in info["fish"])
            self.assertIn("밤", " ".join(hints(field, recipe)))

    def test_rain_makes_rare_fish_bite_more(self):
        rare = "golden_carp"
        dry = sum(pick_fish("village", random.Random(s)) == rare for s in range(2000))
        wet = sum(pick_fish("village", random.Random(s), rain=True) == rare for s in range(2000))
        self.assertGreater(wet, dry)

    def test_rain_brings_bites_sooner(self):
        slow = FishingRound("crucian", random.Random(2))
        quick = FishingRound("crucian", random.Random(2), wait_scale=daytime.RAIN_WAIT)
        self.assertLess(quick.wait, slow.wait)

    def test_fishing_scene_uses_the_hour_and_weather(self):
        game, field = hero(hour=23.0, weather="rain")
        field.facing = "down"
        scene = FishingScene(game, field, rng=random.Random(1))
        self.assertTrue(scene.night)
        self.assertTrue(scene.raining)
        seen = set()
        for _ in range(300):
            scene.cast()
            seen.add(scene.round.fish)
        self.assertIn("moon_eel", seen)


class DrawTests(unittest.TestCase):
    def test_scenes_draw_in_every_phase_and_weather(self):
        surface = pygame.Surface((800, 600))
        for hour in (8, 18, 23):
            for weather in daytime.WEATHERS:
                for world in ("village", "field", "field_north"):
                    game, field = hero(world, hour=hour, weather=weather)
                    field.draw(surface)
                    field.facing = "down"
                    FishingScene(game, field).draw(surface)

    def test_fishing_page_fits_every_fish(self):
        game, field = hero(fish_log={f: 1 for f in FISH})
        page = StatusScene(game, page="fishing")
        cells = page.fishing_cells(len(FISH))
        self.assertEqual(len(cells), len(FISH))
        self.assertTrue(all(cell.bottom <= 492 and cell.right <= 764 for cell in cells))
        page.draw(pygame.Surface((800, 600)))


if __name__ == "__main__":
    unittest.main()
