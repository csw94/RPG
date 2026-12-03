"""Battle presentation: facing, hit effects, screen quake, HP trails, defeat fade, time-of-day backdrops."""

import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

from scenes.battle_scene import BattleScene
from scenes.field_scene import FieldScene
from utils import battle_art, battle_fx
from utils.pixel_art import hero_sprite


class FixedRng:
    def random(self):
        return 0.5

    def uniform(self, a, b):
        return (a + b) / 2


class FakeGame:
    colors = {"gold": (210, 166, 78), "cream": (242, 222, 177), "panel": (57, 43, 33),
              "ink": (25, 31, 28), "muted": (190, 170, 133), "red": (181, 68, 51),
              "green": (73, 139, 91), "blue": (92, 156, 205)}
    active_slot = 1

    def __init__(self, **state):
        self.field = FieldScene(self, {"world": "field_east", "x": 2, "y": 16, **state})

    def save_game(self):
        pass

    def finish_battle(self):
        pass

    def retry_battle(self, snapshot, enemy_id):
        pass

    def start_battle(self, enemy_id):
        pass

    def font(self, size):
        return pygame.font.Font(None, size)


def setUpModule():
    pygame.init()
    pygame.display.set_mode((1, 1))


def battle(enemy="goblin", **state):
    state.setdefault("hp", 100)
    scene = BattleScene(FakeGame(**state), enemy, rng=FixedRng())
    scene.sfx = lambda *args: None
    return scene


def brightness(surface, rect):
    return sum(pygame.transform.average_color(surface, rect)[:3])


class FacingTests(unittest.TestCase):
    def test_the_hero_faces_the_enemy(self):
        scene = battle()
        field = scene.game.field
        self.assertIs(scene.hero_image(), hero_sprite(field.weapon, field.armor, (80, 120), "right"))


class EffectTests(unittest.TestCase):
    def test_a_sword_hit_slashes_the_enemy(self):
        scene = battle()
        scene._start({"type": "damage", "target": "enemy", "amount": 12, "element": "none"})
        kinds = [fx.kind for fx in scene.fx.effects]
        self.assertIn("slash", kinds)
        self.assertTrue(scene.fx.particles)
        slash = next(fx for fx in scene.fx.effects if fx.kind == "slash")
        self.assertEqual(slash.x, battle_art.ENEMY_SPOT * 2)

    def test_skills_burst_in_their_element(self):
        for element in ("fire", "wind", "earth", "light", "dark"):
            scene = battle()
            scene._start({"type": "damage", "target": "enemy", "amount": 20, "element": element})
            self.assertIn(element, [fx.kind for fx in scene.fx.effects], element)

    def test_the_enemy_claws_the_hero(self):
        scene = battle()
        scene._start({"type": "damage", "target": "hero", "amount": 5, "element": "none"})
        self.assertIn("claw", [fx.kind for fx in scene.fx.effects])
        self.assertGreater(scene.hurt_flash, 0)

    def test_heal_guard_status_and_level_up_have_effects(self):
        cases = {"heal": {"type": "heal", "target": "hero", "amount": 10},
                 "guard": {"type": "guard", "target": "hero"},
                 "poison": {"type": "status", "target": "enemy", "status": "poison"},
                 "level_up": {"type": "level_up", "level": 2, "skills": []},
                 "charge": {"type": "skill", "actor": "hero", "skill": "x", "element": "fire"}}
        for kind, event in cases.items():
            scene = battle()
            scene._start(event)
            self.assertIn(kind, [fx.kind for fx in scene.fx.effects], kind)

    def test_effects_and_particles_fade_away(self):
        scene = battle()
        scene._start({"type": "damage", "target": "enemy", "amount": 12, "element": "fire", "crit": True})
        for _ in range(200):
            scene.fx.update(0.05)
        self.assertEqual(scene.fx.effects, [])
        self.assertEqual(scene.fx.particles, [])

    def test_crits_and_weak_spots_quake_the_screen(self):
        scene = battle()
        scene._start({"type": "damage", "target": "enemy", "amount": 12, "element": "none"})
        self.assertEqual(scene.quake, 0)
        scene._start({"type": "damage", "target": "enemy", "amount": 30, "element": "none", "crit": True})
        self.assertGreater(scene.quake, 0)
        scene.update(1.0)
        self.assertEqual(scene.quake, 0)


class PopupTests(unittest.TestCase):
    def test_numbers_pop_big_then_settle(self):
        self.assertGreater(battle_fx.popup_scale(0.0), 1.2)
        self.assertAlmostEqual(battle_fx.popup_scale(0.5), 1.0, places=2)


class BarTrailTests(unittest.TestCase):
    def test_lost_hp_lingers_then_drains(self):
        scene = battle()
        start = scene.shown_enemy_hp
        scene._start({"type": "damage", "target": "enemy", "amount": 10, "element": "none"})
        self.assertEqual(scene.shown_enemy_hp, start - 10)
        self.assertEqual(scene.trail["enemy"], start)
        scene.update(0.1)
        self.assertGreater(scene.trail["enemy"], scene.shown_enemy_hp)
        scene.update(2.0)
        self.assertEqual(scene.trail["enemy"], scene.shown_enemy_hp)

    def test_hero_bar_follows_the_playback(self):
        scene = battle(hp=100)
        scene.handle_events([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)])  # attack
        self.assertEqual(scene.shown_hero_hp, 100)  # the enemy has not hit back on screen yet
        for _ in range(400):
            scene.update(0.05)
        self.assertEqual(scene.shown_hero_hp, scene.game.field.hp)


class DefeatTests(unittest.TestCase):
    def test_the_enemy_fades_out_when_beaten(self):
        scene = battle()
        self.assertEqual(scene.enemy_alpha(), 255)
        scene._start({"type": "defeat", "target": "enemy", "text": "격파!"})
        scene.update(0.5)
        self.assertLess(scene.enemy_alpha(), 255)
        self.assertTrue(scene.fx.particles)


class BackdropTests(unittest.TestCase):
    def test_outdoor_backdrops_follow_the_time_of_day(self):
        sky = pygame.Rect(0, 0, 800, 200)
        for kind in ("forest", "snow", "canyon"):
            day = battle_art.backdrop(kind, "day")
            night = battle_art.backdrop(kind, "night")
            self.assertLess(brightness(night, sky), brightness(day, sky), kind)
            self.assertIs(day, battle_art.backdrop(kind))

    def test_dungeons_look_the_same_at_any_hour(self):
        self.assertIs(battle_art.backdrop("dungeon_fire", "night"), battle_art.backdrop("dungeon_fire", "day"))

    def test_the_scene_uses_the_hour_and_weather(self):
        scene = battle(hour=23.0, weather="rain")
        self.assertEqual(scene.phase, "night")
        self.assertTrue(scene.raining)


class DrawTests(unittest.TestCase):
    def test_every_kind_and_effect_draws(self):
        surface = pygame.Surface((800, 600))
        events = [{"type": "damage", "target": "enemy", "amount": 9, "element": e, "crit": e == "fire"}
                  for e in ("none", "fire", "wind", "earth", "light", "dark")]
        events += [{"type": "damage", "target": "hero", "amount": 4, "element": "none"},
                   {"type": "heal", "target": "hero", "amount": 10}, {"type": "guard", "target": "hero"},
                   {"type": "status", "target": "hero", "status": "burn"},
                   {"type": "miss", "target": "hero"}, {"type": "level_up", "level": 3, "skills": []},
                   {"type": "skill", "actor": "hero", "skill": "x", "element": "wind"},
                   {"type": "defeat", "target": "enemy", "text": "!"}]
        for kind in battle_art.KINDS:
            for hour in (9, 18, 23):
                scene = battle(hour=float(hour), weather="rain" if hour == 18 else "clear")
                scene.kind = kind
                for event in events:
                    scene._start(event)
                    for _ in range(3):
                        scene.update(0.07)
                        scene.draw(surface)


if __name__ == "__main__":
    unittest.main()
