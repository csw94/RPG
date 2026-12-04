"""Fishing: which fish live where, and the cast → bite → reel rules (no drawing here)."""

import math
import random

# zone: width of the green zone on a 0-1 bar. speed: bar lengths per second the needle travels.
# weight: how often it bites, relative to the other fish of the same water.
FISH = {
    "crucian": {"name": "붕어", "worlds": ("village", "field", "field_east"), "price": 8,
                "zone": 0.32, "speed": 0.9, "weight": 50,
                "colors": ((150, 140, 92), (206, 196, 150), (110, 100, 64)),
                "desc": "어디서나 낚이는 순한 물고기."},
    "golden_carp": {"name": "금빛 잉어", "worlds": ("village",), "price": 60,
                    "zone": 0.14, "speed": 1.6, "weight": 8,
                    "colors": ((232, 170, 52), (250, 222, 128), (196, 110, 40)),
                    "desc": "분수 물을 먹고 자랐다는 마을 연못의 보물."},
    "trout": {"name": "송어", "worlds": ("field",), "price": 15,
              "zone": 0.27, "speed": 1.1, "weight": 35,
              "colors": ((122, 140, 120), (226, 170, 160), (86, 100, 84)),
              "desc": "옆구리에 분홍 띠가 있는 강물고기."},
    "catfish": {"name": "메기", "worlds": ("field", "field_east"), "price": 22,
                "zone": 0.23, "speed": 1.25, "weight": 20,
                "colors": ((92, 84, 76), (170, 160, 146), (60, 54, 50)),
                "desc": "수염으로 바닥을 더듬는 느긋한 물고기."},
    "star_salmon": {"name": "별빛 연어", "worlds": ("field",), "price": 90,
                    "zone": 0.12, "speed": 1.8, "weight": 5,
                    "colors": ((92, 120, 190), (220, 230, 250), (250, 220, 110)),
                    "desc": "비늘에 별빛이 맺힌다는 전설의 연어."},
    "moss_bass": {"name": "이끼 농어", "worlds": ("field_east",), "price": 18,
                  "zone": 0.25, "speed": 1.2, "weight": 30,
                  "colors": ((88, 128, 72), (190, 210, 150), (60, 92, 50)),
                  "desc": "숲 연못의 이끼를 닮은 초록 농어."},
    "fairy_minnow": {"name": "요정 피라미", "worlds": ("field_east",), "price": 45,
                     "zone": 0.15, "speed": 1.7, "weight": 9,
                     "colors": ((150, 210, 220), (240, 250, 250), (220, 150, 230)),
                     "desc": "반짝이며 튀어 오르는 아주 작은 물고기."},
    "smelt": {"name": "빙어", "worlds": ("field_north",), "price": 12,
              "zone": 0.29, "speed": 1.05, "weight": 45,
              "colors": ((176, 200, 214), (236, 244, 248), (130, 160, 180)),
              "desc": "얼음 구멍 아래에서 떼 지어 다닌다."},
    "frost_trout": {"name": "서리 송어", "worlds": ("field_north",), "price": 70,
                    "zone": 0.13, "speed": 1.7, "weight": 8,
                    "colors": ((120, 170, 220), (226, 240, 252), (70, 110, 170)),
                    "desc": "지느러미에 서리가 핀 고원의 송어."},
    # night: bites only at night (gameplay/daytime.py).
    "moon_eel": {"name": "달빛 뱀장어", "worlds": ("village", "field"), "price": 40, "night": True,
                 "zone": 0.17, "speed": 1.5, "weight": 14,
                 "colors": ((150, 160, 186), (226, 232, 246), (96, 104, 136)),
                 "desc": "밤이 되면 물가로 올라오는 은빛 뱀장어."},
    "lantern_loach": {"name": "등불 미꾸라지", "worlds": ("field_east", "field_north"), "price": 30, "night": True,
                      "zone": 0.2, "speed": 1.35, "weight": 16,
                      "colors": ((156, 120, 70), (252, 226, 130), (110, 84, 50)),
                      "desc": "배에서 등불 같은 빛을 내는 밤의 물고기."},
}

BITE_WINDOW = 0.9          # seconds to strike once the float dips
WAIT_RANGE = (0.9, 2.6)    # seconds before a bite
CREEL_CAP = 99             # most of one kind the hero carries

DIRECTIONS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}


def fish_pool(world, night=False):
    """Fish that bite in ``world``; night-only fish join the pool at night."""
    return [fish_id for fish_id, fish in FISH.items()
            if world in fish["worlds"] and (night or not fish.get("night"))]


def pick_fish(world, rng=random, night=False, rain=False):
    from gameplay.daytime import RAIN_RARE_WEIGHT
    pool = fish_pool(world, night)
    weights = [FISH[f]["weight"] * (RAIN_RARE_WEIGHT if rain and FISH[f]["weight"] < 15 else 1) for f in pool]
    return rng.choices(pool, weights=weights)[0]


def catch_chance(fish_id, zone_mult=1.0):
    """How often a steady player lands a bite: near-certain for common fish, ~50% for the rarest.

    ``zone_mult`` widens the green zone the way an accessory's ``fishing_zone`` does.
    """
    return min(0.95, max(0.3, 0.25 + FISH[fish_id]["zone"] * zone_mult * 2.2))


def sale_value(bag):
    return sum(FISH[fish_id]["price"] * count for fish_id, count in bag.items() if fish_id in FISH)


def spot_ahead(field):
    """The water (or frozen lake) tile the hero faces, or None if there is no fish there."""
    if not fish_pool(field.world):
        return None
    dx, dy = DIRECTIONS.get(field.facing, (0, 1))
    waters = set(getattr(field, "water", ())) | set(getattr(field, "ice", ()))
    for reach in (0.75, 1.0):
        tile = (math.floor(field.player["x"] + dx * reach + 0.5),
                math.floor(field.player["y"] + dy * reach + 0.5))
        if tile in waters:
            return tile
    return None


class FishingRound:
    """One cast. States: wait → bite → reel → caught / escaped."""

    def __init__(self, fish, rng=random, zone_scale=1.0, wait_scale=1.0):
        info = FISH[fish]
        self.fish = fish
        self.state = "wait"
        self.reason = ""
        self.clock = 0.0
        self.wait = rng.uniform(*WAIT_RANGE) * wait_scale  # rain: bites come sooner
        self.zone = min(0.5, info["zone"] * zone_scale)  # e.g. the master's float widens it
        self.speed = info["speed"]
        self.zone_center = rng.uniform(self.zone / 2, 1 - self.zone / 2)
        self.needle = 0.0
        self.direction = 1

    @property
    def finished(self):
        return self.state in ("caught", "escaped")

    def update(self, dt):
        self.clock += dt
        if self.state == "wait" and self.clock >= self.wait:
            self.state, self.clock = "bite", 0.0
        elif self.state == "bite" and self.clock > BITE_WINDOW:
            self._escape("입질을 놓쳤습니다...")
        elif self.state == "reel":
            self.needle += self.direction * self.speed * dt
            if self.needle >= 1.0:
                self.needle, self.direction = 2.0 - self.needle, -1
            elif self.needle <= 0.0:
                self.needle, self.direction = -self.needle, 1
            self.needle = min(1.0, max(0.0, self.needle))

    def press(self):
        if self.state == "wait":
            self._escape("너무 성급했습니다! 물고기가 달아났습니다.")
        elif self.state == "bite":
            self.state, self.clock = "reel", 0.0
        elif self.state == "reel":
            if abs(self.needle - self.zone_center) <= self.zone / 2:
                self.state = "caught"
            else:
                self._escape("줄이 풀려 물고기가 달아났습니다.")

    def _escape(self, reason):
        self.state, self.reason = "escaped", reason
