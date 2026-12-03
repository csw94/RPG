"""Fish dex rewards (no drawing here).

Each fishing water has a page in the dex. Catching every fish of a water (night fish included)
pays its reward once; finishing every page earns the dex charm. The first catch of a rare
(3-star) fish puts a trophy on the wall of the hero's room at Rosa's inn.
"""

from gameplay.fishing import FISH

AREAS = {  # world -> page name and reward
    "village": {"name": "마을 연못", "gold": 60},
    "field": {"name": "숲길 냇물", "gold": 120},
    "field_east": {"name": "협곡 연못", "gold": 120},
    "field_north": {"name": "서리 호수", "gold": 150},
}
ALL_REWARD = {"gold": 200, "accessory": "dex_charm"}
TROPHY_FISH = tuple(fish for fish, info in FISH.items() if info["weight"] < 10)  # rarity 3
TROPHY_SPOT = (12, 3)  # stand here in the inn and face the wall


def area_fish(area):
    return [fish for fish, info in FISH.items() if area in info["worlds"]]


def progress(field, area):
    fish = area_fish(area)
    log = getattr(field, "fish_log", {})
    return sum(1 for f in fish if f in log), len(fish)


def area_done(field, area):
    caught, total = progress(field, area)
    return caught == total


def load_claimed(saved):
    keys = set(AREAS) | {"all"}
    return [key for key in (saved or []) if key in keys]


def claim(field):
    """Pay every page finished since last time. Returns a line per reward."""
    lines = []
    for area, info in AREAS.items():
        if area not in field.dex_claimed and area_done(field, area):
            field.dex_claimed.append(area)
            field.gold += info["gold"]
            lines.append(f"도감 「{info['name']}」 완성! 보상 {info['gold']}G")
    if "all" not in field.dex_claimed and all(area in field.dex_claimed for area in AREAS):
        field.dex_claimed.append("all")
        field.gold += ALL_REWARD["gold"]
        if ALL_REWARD["accessory"] not in field.owned_accessories:
            field.owned_accessories.append(ALL_REWARD["accessory"])
        lines.append(f"물고기 도감 완성! {ALL_REWARD['gold']}G와 비늘 부적을 얻었다 (가방에서 장착)")
    return lines


def trophies(field):
    log = getattr(field, "fish_log", {})
    return [fish for fish in TROPHY_FISH if fish in log]
