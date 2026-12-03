"""Bram's fishing contest at the village pond: five casts, the hero's catch value against three rivals.

Fish caught in the contest are released: only the score counts, so the contest is no gold farm.
"""

import random

from gameplay.fishing import FISH, catch_chance, pick_fish

ENTRY_FEE = 20
CASTS = 5
POND = "village"
# skill scales a rival's chance to land what bites (1.0 = as good as a steady player).
RIVALS = (
    {"name": "꼬마 토미", "skill": 0.45, "line": "에이, 또 놓쳤다!"},
    {"name": "잡화상 로건", "skill": 0.7, "line": "장사 수완만큼 낚시도 하지."},
    {"name": "사냥꾼 하른", "skill": 0.95, "line": "물고기도 사냥감이지."},
)
# A steady player wins about half the time (2nd ~34%, 3rd ~13%), so prizes stay modest:
# about +22 G per contest after the fee, like one or two battles. The first win adds a keepsake.
PRIZES = {1: {"gold": 60}, 2: {"gold": 30}, 3: {"gold": 10}, 4: {}}
FIRST_WIN_BONUS = {"high_potions": 2}


def rival_casts(skill, rng=random):
    """A rival's whole contest decided up front: per cast the fish landed, or None."""
    casts = []
    for _ in range(CASTS):
        fish = pick_fish(POND, rng)
        casts.append(fish if rng.random() < catch_chance(fish) * skill else None)
    return casts


def rival_score(skill, rng=random):
    return sum(FISH[fish]["price"] for fish in rival_casts(skill, rng) if fish)


def place_of(score, rival_scores):
    """1-4; a tie goes to the hero."""
    return 1 + sum(1 for rival in rival_scores if rival > score)


def prize_text(place):
    prize = PRIZES[place]
    parts = [f"{prize['gold']}G"] if prize.get("gold") else []
    parts += ["고급 회복약"] if prize.get("high_potions") else []
    parts += ["회복약"] if prize.get("potions") else []
    return " + ".join(parts) or "없음"


def award(field, place, score):
    """Pay the prize for ``place`` and update the hero's contest records. True on a first win."""
    prize = dict(PRIZES[place])
    first_win = place == 1 and field.contest_wins == 0
    if first_win:
        for key, value in FIRST_WIN_BONUS.items():
            prize[key] = prize.get(key, 0) + value
    field.gold += prize.get("gold", 0)
    field.potions = min(10, field.potions + prize.get("potions", 0))
    field.high_potions = min(10, field.high_potions + prize.get("high_potions", 0))
    field.contest_best = max(field.contest_best, score)
    if place == 1:
        field.contest_wins += 1
    return first_win


class Contest:
    def __init__(self, rng=random):
        self.casts_left = CASTS
        self.score = 0
        self.catches = []  # fish ids landed (released afterwards)
        # Rivals' casts are rolled now and revealed one per hero cast, so the live board
        # and the final standings always agree.
        self.rival_casts = [rival_casts(rival["skill"], rng) for rival in RIVALS]

    @property
    def thrown(self):
        return CASTS - self.casts_left

    @property
    def finished(self):
        return self.casts_left <= 0

    def record(self, fish):
        """One cast ended: ``fish`` landed, or None if it got away."""
        self.casts_left -= 1
        if fish:
            self.catches.append(fish)
            self.score += FISH[fish]["price"]

    def last_catches(self):
        """[(rival name, fish or None)] for the cast just revealed."""
        if not self.thrown:
            return []
        return [(rival["name"], casts[self.thrown - 1]) for rival, casts in zip(RIVALS, self.rival_casts)]

    def board(self):
        """[(name, score so far, is_hero)] best first; the hero wins ties."""
        rows = [(rival["name"], sum(FISH[f]["price"] for f in casts[:self.thrown] if f), False)
                for rival, casts in zip(RIVALS, self.rival_casts)]
        rows.append(("나", self.score, True))
        return sorted(rows, key=lambda row: (-row[1], not row[2]))

    def standings(self):
        return self.board()
