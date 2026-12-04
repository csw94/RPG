"""Mira's garden by the apothecary: plant seeds, water once a day, harvest by quality (no drawing here).

A crop grows one step for every day that ends watered (rain waters for you). A dry day stops it
and costs quality: never missed ★★★, missed once ★★, more ★. Each star is one crop at harvest.
Ripe crops wait in the ground without water.
"""

import math

CROPS = {
    "turnip": {"name": "순무", "days": 1, "seed": 5, "price": 4,
               "colors": ((236, 232, 240), (180, 120, 200), (90, 150, 70)),
               "desc": "하루면 자라는 하얀 순무. 아삭하고 달다."},
    "carrot": {"name": "당근", "days": 2, "seed": 10, "price": 14,
               "colors": ((240, 140, 50), (252, 190, 110), (90, 150, 70)),
               "desc": "이틀 정성을 들이면 주황빛으로 여무는 당근."},
    "star_berry": {"name": "별딸기", "days": 3, "seed": 25, "price": 35,
                   "colors": ((220, 50, 70), (255, 140, 150), (90, 150, 70)),
                   "desc": "사흘 내내 돌봐야 별 모양 씨가 박히는 귀한 딸기."},
}
PLOTS = ((24, 18), (25, 18), (26, 18), (24, 19), (25, 19), (26, 19))  # village tiles
BAG_CAP = 99
DIRECTIONS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}


def empty_plot():
    return {"crop": None, "growth": 0, "missed": 0, "watered": False}


def load_plots(saved):
    """Plots from a save; anything unknown or broken becomes an empty plot."""
    plots = []
    saved = saved if isinstance(saved, list) else []
    for index in range(len(PLOTS)):
        raw = saved[index] if index < len(saved) and isinstance(saved[index], dict) else {}
        if raw.get("crop") in CROPS:
            plots.append({"crop": raw["crop"], "growth": max(0, int(raw.get("growth", 0))),
                          "missed": max(0, int(raw.get("missed", 0))), "watered": bool(raw.get("watered"))})
        else:
            plots.append(empty_plot())
    return plots


def load_bag(saved):
    return {key: min(BAG_CAP, int(value)) for key, value in (saved or {}).items()
            if key in CROPS and int(value) > 0}


def load_log(saved):
    return {key: max(1, min(3, int(value))) for key, value in (saved or {}).items()
            if key in CROPS and int(value) > 0}


# --- one plot -------------------------------------------------------------------------
def is_ripe(plot):
    return plot["crop"] is not None and plot["growth"] >= CROPS[plot["crop"]]["days"]


def stars(plot):
    return 3 if plot["missed"] == 0 else 2 if plot["missed"] == 1 else 1


def stage(plot):
    """0 seeds, 1 sprout, 2 leafy, 3 ripe (for the picture)."""
    if plot["crop"] is None:
        return None
    if is_ripe(plot):
        return 3
    return min(2, math.ceil(3 * plot["growth"] / CROPS[plot["crop"]]["days"]))


def status_text(plot, raining=False):
    if plot["crop"] is None:
        return "빈 밭"
    crop = CROPS[plot["crop"]]
    if is_ripe(plot):
        return f"{crop['name']} · 다 자람 ({'★' * stars(plot)})"
    water = "비가 물을 주는 중" if raining else ("오늘 물 줌" if plot["watered"] else "물이 필요해요")
    return f"{crop['name']} · {plot['growth']}/{crop['days']}일 · {water}"


# --- actions --------------------------------------------------------------------------
def plant(field, index, crop_id):
    """(ok, message): sow ``crop_id`` in an empty plot, paying for the seed."""
    plot = field.garden[index]
    crop = CROPS[crop_id]
    if plot["crop"] is not None:
        return False, "이미 무언가 자라고 있다."
    if field.gold < crop["seed"]:
        return False, f"씨앗값이 {crop['seed'] - field.gold}G 모자라다."
    field.gold -= crop["seed"]
    field.garden[index] = {**empty_plot(), "crop": crop_id}
    return True, f"{crop['name']} 씨앗을 심었다. ({crop['days']}일 동안 매일 물을 주자)"


def water(field):
    """Water every growing plot at once. Returns what happened, in words."""
    growing = [plot for plot in field.garden if plot["crop"] and not is_ripe(plot)]
    if not growing:
        return "물을 줄 작물이 없다."
    if getattr(field, "weather", "clear") == "rain":
        return "비가 내려 텃밭이 촉촉하다. 오늘은 물을 주지 않아도 된다."
    if all(plot["watered"] for plot in growing):
        return "오늘은 이미 물을 줬다. 내일 또 주자."
    for plot in growing:
        plot["watered"] = True
    return f"물뿌리개로 텃밭 {len(growing)}칸에 물을 줬다."


def harvest(field, index):
    """Pick a ripe crop: one per star (+ the green thumb). Returns the message, or "" if not ripe."""
    plot = field.garden[index]
    if not is_ripe(plot):
        return ""
    crop_id, quality = plot["crop"], stars(plot)
    amount = quality + int(field.accessory_info.get("harvest_bonus", 0))
    field.crop_bag[crop_id] = min(BAG_CAP, field.crop_bag.get(crop_id, 0) + amount)
    field.crop_log[crop_id] = max(field.crop_log.get(crop_id, 0), quality)
    field.garden[index] = empty_plot()
    return f"{'★' * quality} {CROPS[crop_id]['name']} {amount}개를 수확했다!"


def end_day(field):
    """Midnight: watered (or rained-on) crops grow a step, dry ones lose quality; the soil dries."""
    rained = getattr(field, "weather", "clear") == "rain"
    for plot in getattr(field, "garden", ()):
        if plot["crop"] is None:
            continue
        if not is_ripe(plot):
            if plot["watered"] or rained:
                plot["growth"] += 1
            else:
                plot["missed"] += 1
        plot["watered"] = False


def plot_ahead(field):
    """Index of the garden plot the hero faces, or None."""
    if getattr(field, "world", "") != "village":
        return None
    dx, dy = DIRECTIONS.get(field.facing, (0, 1))
    for reach in (0.75, 1.0):
        tile = (math.floor(field.player["x"] + dx * reach + 0.5), math.floor(field.player["y"] + dy * reach + 0.5))
        if tile in PLOTS:
            return PLOTS.index(tile)
    return None


def sale_value(bag):
    return sum(CROPS[crop]["price"] * count for crop, count in bag.items())
