"""Bram's fishing contest at the village pond: five casts, three rivals, prizes by place."""

import os
import random
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

from gameplay.achievements import ACHIEVEMENTS, check_achievements
from gameplay.contest import CASTS, ENTRY_FEE, PRIZES, RIVALS, Contest, award, place_of, rival_score
from gameplay.fishing import FISH
from scenes.confirm_scene import ConfirmScene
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
        self.scene_name = "village"
        self.saves = 0

    def save_game(self):
        self.saves += 1

    def open_shop(self, shop="logan"):
        pass

    def font(self, size):
        return pygame.font.Font(None, size)


def setUpModule():
    pygame.init()


def key(k):
    return pygame.event.Event(pygame.KEYDOWN, key=k)


DONE_FIRST = {"sq_angler_crucian": {"status": "COMPLETED", "progress": 3}}


def village(**state):
    game = FakeGame()
    scene = VillageScene(game, {"world": "village", "x": 15, "y": 15, **state})
    game.field = game.scene = scene
    return game, scene


def talk_to_bram(scene):
    ax, ay = scene.RESIDENTS["angler"]["pos"]
    scene.player.update(x=float(ax + 1), y=float(ay))
    scene._interact()
    while scene.dialogue_lines:
        scene._advance_dialogue()


def say_yes(game):
    game.scene.handle_events([key(pygame.K_LEFT), key(pygame.K_RETURN)])


def land(fishing, fish):
    """Play one cast to the end as a catch of ``fish``."""
    fishing.round.fish = fish
    fishing.round.state = "caught"
    fishing.settle()


def miss(fishing):
    fishing.round.state = "escaped"
    fishing.round.reason = "놓쳤다"
    fishing.settle()


class RuleTests(unittest.TestCase):
    def test_three_rivals_of_rising_skill(self):
        self.assertEqual(len(RIVALS), 3)
        skills = [rival["skill"] for rival in RIVALS]
        self.assertEqual(skills, sorted(skills))
        rng = random.Random(1)
        averages = [sum(rival_score(r["skill"], rng) for _ in range(300)) / 300 for r in RIVALS]
        self.assertEqual(averages, sorted(averages))

    def test_rival_scores_are_sums_of_village_fish(self):
        prices = {FISH[f]["price"] for f in FISH if "village" in FISH[f]["worlds"]}
        for seed in range(30):
            score = rival_score(0.9, random.Random(seed))
            self.assertGreaterEqual(score, 0)
            self.assertLessEqual(score, CASTS * max(prices))

    def test_places_and_ties_favour_the_hero(self):
        self.assertEqual(place_of(50, [10, 20, 30]), 1)
        self.assertEqual(place_of(30, [10, 30, 40]), 2)
        self.assertEqual(place_of(0, [10, 20, 30]), 4)

    def test_contest_counts_casts_and_points(self):
        contest = Contest()
        contest.record("crucian")
        contest.record(None)
        self.assertEqual(contest.score, FISH["crucian"]["price"])
        self.assertEqual(contest.casts_left, CASTS - 2)
        self.assertFalse(contest.finished)
        for _ in range(CASTS - 2):
            contest.record(None)
        self.assertTrue(contest.finished)

    def test_rivals_reveal_one_cast_at_a_time(self):
        contest = Contest(random.Random(3))
        self.assertTrue(all(score == 0 for _, score, hero in contest.board() if not hero))
        totals = {rival["name"]: sum(FISH[f]["price"] for f in casts if f)
                  for rival, casts in zip(RIVALS, contest.rival_casts)}
        contest.record("crucian")
        for (rival, casts) in zip(RIVALS, contest.rival_casts):
            shown = dict((name, score) for name, score, _ in contest.board())[rival["name"]]
            self.assertEqual(shown, FISH[casts[0]]["price"] if casts[0] else 0)
        self.assertEqual(len(contest.last_catches()), len(RIVALS))
        for _ in range(CASTS - 1):
            contest.record(None)
        final = {name: score for name, score, hero in contest.standings() if not hero}
        self.assertEqual(final, totals)  # the live board and the result agree

    def test_board_is_sorted_with_hero_first_on_ties(self):
        contest = Contest(random.Random(3))
        rows = contest.board()
        self.assertEqual([score for _, score, _ in rows], sorted((s for _, s, _ in rows), reverse=True))
        self.assertTrue(rows[0][2])  # everyone on 0: the hero leads the tie

    def test_award_pays_prizes_and_keeps_records(self):
        _, field = village(gold=0)
        self.assertTrue(award(field, 1, 120))  # first win: the keepsake comes too
        self.assertEqual(field.gold, PRIZES[1].get("gold", 0))
        self.assertEqual(field.high_potions, 2)
        self.assertFalse(award(field, 1, 90))
        self.assertEqual(field.high_potions, 2)
        self.assertEqual(field.contest_wins, 2)
        self.assertEqual(field.contest_best, 120)
        award(field, 3, 40)
        self.assertEqual(field.contest_best, 120)
        self.assertEqual(field.contest_wins, 2)


class EntryTests(unittest.TestCase):
    def test_contest_opens_after_the_first_request(self):
        game, scene = village(gold=100)
        talk_to_bram(scene)  # first request is offered instead
        self.assertNotIsInstance(game.scene, ConfirmScene)
        game, scene = village(gold=100, sub_quests=DONE_FIRST)
        talk_to_bram(scene)
        # The carp request is offered first, then the contest on the next talk.
        talk_to_bram(scene)
        self.assertIsInstance(game.scene, ConfirmScene)
        self.assertIn(str(ENTRY_FEE), game.scene.title)

    def test_entering_pays_the_fee_and_starts_the_contest(self):
        game, scene = village(gold=100, sub_quests={**DONE_FIRST, "sq_angler_carp": {"status": "IN_PROGRESS"}})
        talk_to_bram(scene)
        say_yes(game)
        self.assertEqual(scene.gold, 100 - ENTRY_FEE)
        self.assertIsInstance(game.scene, FishingScene)
        self.assertIsNotNone(game.scene.contest)

    def test_no_money_no_entry(self):
        game, scene = village(gold=5, sub_quests={**DONE_FIRST, "sq_angler_carp": {"status": "IN_PROGRESS"}})
        talk_to_bram(scene)
        say_yes(game)
        self.assertNotIsInstance(game.scene, FishingScene)
        self.assertEqual(scene.gold, 5)


class ContestSceneTests(unittest.TestCase):
    def start(self, **state):
        game, scene = village(gold=100, sub_quests={**DONE_FIRST, "sq_angler_carp": {"status": "IN_PROGRESS"}},
                              **state)
        talk_to_bram(scene)
        say_yes(game)
        return game, scene, game.scene

    def test_catches_are_released_and_scored(self):
        game, scene, fishing = self.start()
        land(fishing, "golden_carp")
        self.assertEqual(fishing.contest.score, FISH["golden_carp"]["price"])
        self.assertNotIn("golden_carp", scene.fish_bag)
        self.assertNotIn("golden_carp", scene.fish_log)

    def test_five_casts_then_results(self):
        game, scene, fishing = self.start()
        for _ in range(CASTS):
            land(fishing, "golden_carp")
            if not fishing.contest.finished:
                fishing.handle_events([key(pygame.K_SPACE)])  # next cast
        self.assertTrue(fishing.contest.finished)
        self.assertIsNotNone(fishing.standings)
        self.assertEqual(len(fishing.standings), 4)
        self.assertEqual(fishing.place, 1)  # 300 points beats any rival
        self.assertEqual(scene.contest_wins, 1)
        self.assertIn("contest_champion", check_achievements(scene))
        fishing.draw(pygame.Surface((800, 600)))
        fishing.handle_events([key(pygame.K_SPACE)])  # leave after the results
        self.assertIs(game.scene, scene)

    def test_escape_forfeits(self):
        game, scene, fishing = self.start()
        fishing.handle_events([key(pygame.K_ESCAPE)])
        self.assertIs(game.scene, scene)
        self.assertIn("기권", scene.message)
        self.assertEqual(scene.contest_wins, 0)

    def test_draws_mid_contest(self):
        game, scene, fishing = self.start()
        miss(fishing)
        fishing.draw(pygame.Surface((800, 600)))

    def test_message_mentions_rival_catches(self):
        game, scene, fishing = self.start()
        miss(fishing)
        caught = [(name, fish) for name, fish in fishing.contest.last_catches() if fish]
        for name, fish in caught:
            self.assertIn(FISH[fish]["name"], fishing.rival_news)


class RecordTests(unittest.TestCase):
    def test_records_survive_a_save(self):
        _, scene = village(contest_best=88, contest_wins=2)
        state = scene.serialize()
        self.assertEqual((state["contest_best"], state["contest_wins"]), (88, 2))

    def test_champion_achievement(self):
        self.assertIn("contest_champion", ACHIEVEMENTS)

    def test_fishing_page_shows_the_record(self):
        game, scene = village(contest_best=88, contest_wins=2)
        StatusScene(game, page="fishing").draw(pygame.Surface((800, 600)))


if __name__ == "__main__":
    unittest.main()
