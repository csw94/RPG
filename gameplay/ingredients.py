"""Cooking ingredients that ordinary enemies drop after a won battle (bosses drop none)."""

import random

# shape / colors: how utils/fish_art.draw_ingredient paints the icon (main, light, dark).
INGREDIENTS = {
    "slime_jelly": {"name": "슬라임 젤리", "price": 5, "shape": "blob",
                    "colors": ((110, 196, 96), (186, 236, 160), (60, 130, 60)),
                    "desc": "탱글탱글한 초록 젤리. 달콤하다."},
    "wolf_meat": {"name": "늑대 고기", "price": 10, "shape": "meat",
                  "colors": ((196, 88, 80), (240, 200, 190), (130, 50, 50)),
                  "desc": "질기지만 푹 끓이면 든든하다."},
    "mushroom_cap": {"name": "독버섯 갓", "price": 8, "shape": "cap",
                     "colors": ((176, 80, 160), (246, 226, 210), (110, 50, 110)),
                     "desc": "잘 익히면 독이 빠지고 고소해진다."},
    "spice_pouch": {"name": "향신료 주머니", "price": 12, "shape": "pouch",
                    "colors": ((176, 132, 80), (230, 200, 140), (110, 80, 44)),
                    "desc": "고블린과 도적이 아껴 두던 향신료."},
    "scorpion_tail": {"name": "전갈 꼬리", "price": 14, "shape": "tail",
                      "colors": ((206, 92, 52), (246, 170, 110), (130, 54, 30)),
                      "desc": "독침을 떼어 내면 새우 맛이 난다."},
    "bat_wing": {"name": "박쥐 날개", "price": 9, "shape": "wing",
                 "colors": ((110, 92, 130), (170, 150, 190), (64, 52, 80)),
                 "desc": "바삭하게 튀기면 의외로 별미."},
    "fire_pepper": {"name": "용암 고추", "price": 16, "shape": "pepper",
                    "colors": ((226, 66, 40), (252, 170, 80), (70, 130, 60)),
                    "desc": "화산 기슭에서만 자라는 불같은 고추."},
    "frost_crystal": {"name": "서리 결정", "price": 16, "shape": "crystal",
                      "colors": ((150, 206, 240), (236, 248, 255), (90, 150, 200)),
                      "desc": "녹지 않는 얼음 조각. 시원한 단맛."},
}

DROP_CHANCE = 0.35
DROPS = {  # enemy id -> (ingredient, chance)
    "slime": ("slime_jelly", DROP_CHANCE), "void_slime": ("slime_jelly", DROP_CHANCE),
    "wolf": ("wolf_meat", DROP_CHANCE), "snow_wolf": ("wolf_meat", DROP_CHANCE),
    "shadow_wolf": ("wolf_meat", DROP_CHANCE),
    "mushroom": ("mushroom_cap", DROP_CHANCE),
    "goblin": ("spice_pouch", DROP_CHANCE), "bandit": ("spice_pouch", DROP_CHANCE),
    "scorpion": ("scorpion_tail", DROP_CHANCE),
    "bat": ("bat_wing", DROP_CHANCE),
    "salamander": ("fire_pepper", DROP_CHANCE), "magma_slime": ("fire_pepper", DROP_CHANCE),
    "ice_slime": ("frost_crystal", DROP_CHANCE), "frost_wisp": ("frost_crystal", DROP_CHANCE),
}
BAG_CAP = 99


def roll_drop(enemy_id, rng=random):
    """The ingredient a beaten enemy leaves behind, or None."""
    drop = DROPS.get(enemy_id)
    if drop and rng.random() < drop[1]:
        return drop[0]
    return None


def sale_value(bag):
    return sum(INGREDIENTS[item]["price"] * count for item, count in bag.items() if item in INGREDIENTS)
