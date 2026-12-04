r"""Simulate full playthroughs with BattleEngine to measure battle balance.

Usage (from the project root):
    .venv\Scripts\python.exe tools\balance_sim.py [battles_per_region] [runs] [--basic] [--plus] [--cook] [--farm] [--easy | --hard]

By default the player also spends spare gold at Bron's smithy and on mana potions, and
drinks a mana potion in boss fights when skills run dry. --basic restores the older,
gear-only shopping. --plus continues into a second cycle (new game plus) and reports it.
--cook also fishes after each region (at the waters reached so far), keeps the ingredients
enemies drop, and has Rosa cook the best known, affordable dish right before every boss.
--farm tends Mira's garden for FARM_DAYS days a region (sell the ripe crops and shop first, sow
with the gold left over, water every day, hand in her requests, sell what no dish needs) and fishes too, a third of the casts at night, claiming the fish dex
rewards; the best accessory owned (the dex charm, Mira's glove) is worn.
--easy / --hard play at that difficulty (gameplay/difficulty.py); the default is normal.

Each region: ~60% field fights, ~40% shrine-dungeon fights, then the shop, then the boss.
A simple player AI drinks potions when low and casts the best affordable attack skill.
Targets (v0.10.0): field fights 3-4 turns; bosses ~10-15 turns; with 4 fights per region
bosses are won ~85% of the time, with 5+ almost always.
"""
import os
import random
import statistics
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from gameplay.combat import SKILLS, BattleEngine
from gameplay.cooking import RECIPES, can_cook, cook
from gameplay import fish_dex, garden
from gameplay.equipment import ACCESSORIES
from gameplay.fishing import FISH, catch_chance, pick_fish
from gameplay.quests import GARDEN_CHAIN, QUESTS
from gameplay.world_data import FIELD_ROUTES
from scenes.field_scene import FieldScene
from scenes.dungeon_scene import SHRINE_DUNGEONS
from scenes.smithy_scene import MAX_UPGRADE, upgrade_cost
from gameplay.new_game_plus import new_game_plus_state

FULL_KIT = True  # smithy upgrades + mana potions (turned off by --basic)


class FakeGame:
    active_slot = 1

    def save_game(self):
        pass


def choose(engine, f):
    """Simple sensible player: potion when low, best affordable attack skill, else sword."""
    boss = engine.is_boss
    if f.hp < f.max_hp * (0.4 if boss else 0.3) and (f.potions or f.high_potions):
        return ("item", None)
    sword = f.attack_power - engine.enemy["defense"]

    def damage(s):
        return (f.attack_power + s["power"] - engine.enemy["defense"]) * engine._element_mult(s["element"])[0]

    # Skills that beat the sword clearly. Drink a mana potion in a boss fight when none of them is
    # affordable: an affordable skill no better than the sword must not hold the potion back.
    useful = [s for s in engine.available_skills() if s["kind"] == "attack" and damage(s) > sword * 1.15]
    if (FULL_KIT and boss and useful and f.mp < min(s["mp"] for s in useful)
            and f.item_count("mana_potion") and f.hp > f.max_hp * 0.5):
        return ("item", "mana_potion")
    heal = SKILLS["heal_light"]
    if f.hp < f.max_hp * 0.45 and heal["level"] <= f.level and f.mp >= heal["mp"]:
        return ("skill", "heal_light")
    best, best_dmg = None, sword
    for s in useful:
        if f.mp < s["mp"]:
            continue
        mult = engine._element_mult(s["element"])[0]
        # Save MP on easy fights unless it is a weakness hit.
        if not boss and mult <= 1 and engine.enemy_hp <= best_dmg * 1.2:
            continue
        if damage(s) > best_dmg * 1.15:
            best, best_dmg = s["id"], damage(s)
    return ("skill", best) if best else ("attack", None)


def fight(f, enemy, rng):
    e = BattleEngine(f, enemy, rng=rng)
    turns = 0
    while not e.result and turns < 60:
        action, skill = choose(e, f)
        e.act(action, skill)
        turns += 1
    return e.result, turns


def shop(f):
    if "steel_longsword" not in f.owned_weapons and f.weapon != "star_sword" and f.gold >= 120 + 60:
        f.gold -= 120; f.owned_weapons.append("steel_longsword"); f.weapon = "steel_longsword"
    if "knight_breastplate" not in f.owned_armors and f.gold >= 150 + 60:
        f.gold -= 150; f.owned_armors.append("knight_breastplate"); f.armor = "knight_breastplate"
        f.max_hp += 20; f.hp += 20
    while f.potions < 4 and f.gold >= 30:
        f.gold -= 30; f.potions += 1
    while f.high_potions < 2 and f.gold >= 120:
        f.gold -= 80; f.high_potions += 1
    if not FULL_KIT:
        return
    while f.item_count("mana_potion") < 3 and f.gold >= 50 + 80:
        f.gold -= 50; f.add_item("mana_potion")
    # Spend what is left at the smithy, cheapest upgrade first, keeping 80 G spare.
    while True:
        options = [(upgrade_cost(kind, f.upgrades.get(item, 0)), item) for kind, item in
                   (("weapon", f.weapon), ("armor", f.armor)) if f.upgrades.get(item, 0) < MAX_UPGRADE]
        if not options:
            break
        cost, item = min(options)
        if f.gold < cost + 80:
            break
        f.gold -= cost
        f.upgrades[item] = f.upgrades.get(item, 0) + 1


# --- fishing and cooking (--cook) -------------------------------------------------------
CASTS_PER_REGION = 20  # about two minutes at the water per region (a cast takes ~6 s)
BOSS_STATUS = {"shrine_fire": "burn", "shrine_ice": "stun"}  # statuses a boss inflicts


def go_fishing(f, worlds, casts, rng, night_share=0.0):
    zone = f.accessory_info.get("fishing_zone", 1.0)
    for _ in range(casts):
        fish = pick_fish(rng.choice(worlds), rng, night=rng.random() < night_share)
        if rng.random() < catch_chance(fish, zone_mult=zone):
            f.add_fish(fish)


def dish_score(recipe_id, boss):
    """How much a dish helps in the very next (boss) fight."""
    recipe = RECIPES[recipe_id]
    bonus, effects = recipe["bonus"], recipe.get("effects", {})
    score = 2 * bonus.get("attack", 0) + 1.5 * bonus.get("defense", 0) + 0.8 * bonus.get("evasion", 0)
    score += effects.get("start_heal", 0) / 5 + 0.7 * effects.get("victory_mp", 0) + 5 * effects.get("gold", 0)
    if effects.get("immune"):
        score += 6 if BOSS_STATUS.get(boss) == effects["immune"] else 0.5
    return score


def cook_before_boss(f, boss):
    """Eat the best dish Rosa knows and the hero can pay for. Returns its id, or None."""
    options = [rid for rid in RECIPES if can_cook(f, rid)[0]]
    if not options:
        return None
    best = max(options, key=lambda rid: dish_score(rid, boss))
    cook(f, best)
    return best


# --- Mira's garden and the fish dex (--farm) ---------------------------------------------
FARM_DAYS = 2  # days a region spent near the village garden
GARDEN_RESERVE = 30  # gold never spent on seeds (a request's seed is the exception)
NIGHT_SHARE = 1 / 3  # casts made after dark, when the night fish bite


def garden_stage(f):
    """How many of Mira's requests (GARDEN_CHAIN) are done."""
    return getattr(f, "sim_garden_stage", 0)


def _request_met(f, quest):
    if quest.get("crop"):
        return f.crop_bag.get(quest["crop"], 0) >= quest["target"]
    return f.crop_log.get(quest["crop_show"], 0) >= quest["stars"]


def _hand_in_requests(f):
    while garden_stage(f) < len(GARDEN_CHAIN):
        quest = QUESTS[GARDEN_CHAIN[garden_stage(f)]]
        if not _request_met(f, quest):
            return
        if quest.get("crop"):
            f.crop_bag[quest["crop"]] -= quest["target"]
            if not f.crop_bag[quest["crop"]]:
                del f.crop_bag[quest["crop"]]
        reward = quest["reward"]
        f.gold += reward.get("gold", 0)
        f.potions += reward.get("potions", 0)
        f.high_potions += reward.get("high_potions", 0)
        if reward.get("accessory") and reward["accessory"] not in f.owned_accessories:
            f.owned_accessories.append(reward["accessory"])
        f.sim_garden_stage = garden_stage(f) + 1


def _crop_to_plant(f, request_planted):
    """The wanted request's crop first (one plot), then the best gold per day the purse allows."""
    if garden_stage(f) < len(GARDEN_CHAIN) and not request_planted:
        quest = QUESTS[GARDEN_CHAIN[garden_stage(f)]]
        crop = quest.get("crop") or quest["crop_show"]
        if f.gold >= garden.CROPS[crop]["seed"]:
            return crop, True
    by_profit = sorted(garden.CROPS, key=lambda c: (3 * garden.CROPS[c]["price"] - garden.CROPS[c]["seed"])
                       / garden.CROPS[c]["days"], reverse=True)
    for crop in by_profit:
        if f.gold - garden.CROPS[crop]["seed"] >= GARDEN_RESERVE:
            return crop, False
    return None, False


def _harvest_all(f):
    for index, plot in enumerate(f.garden):
        if garden.is_ripe(plot):
            garden.harvest(f, index)
    _hand_in_requests(f)


def tend_garden(f, days):
    """Each day: pick what is ripe, hand in requests, sow the empty plots, water, sleep."""
    for _ in range(days):
        _harvest_all(f)
        wanted = garden_stage(f) < len(GARDEN_CHAIN) and QUESTS[GARDEN_CHAIN[garden_stage(f)]]
        wanted_crop = wanted and (wanted.get("crop") or wanted["crop_show"])
        request_planted = any(plot["crop"] == wanted_crop for plot in f.garden)
        for index, plot in enumerate(f.garden):
            if plot["crop"] is None:
                crop, for_request = _crop_to_plant(f, request_planted)
                if crop is None:
                    break
                garden.plant(f, index, crop)
                request_planted = request_planted or for_request
        garden.water(f)
        garden.end_day(f)
    _harvest_all(f)


def sell_crops(f, keep_for_dishes):
    """Sell the crop basket to Logan, keeping enough for each garden dish when cooking."""
    keep = {}
    if keep_for_dishes:
        for recipe in RECIPES.values():
            for crop, count in recipe.get("crops", {}).items():
                keep[crop] = max(keep.get(crop, 0), count)
    sold = {crop: count - min(count, keep.get(crop, 0)) for crop, count in f.crop_bag.items()}
    f.gold += garden.sale_value(sold)
    f.crop_bag = {crop: count - sold[crop] for crop, count in f.crop_bag.items() if count - sold[crop]}


def wear_best_accessory(f):
    def worth(acc):
        info = ACCESSORIES[acc]
        return info.get("attack", 0) * 2 + info.get("defense", 0) * 1.5 + info.get("evasion", 0) * 0.8
    if f.owned_accessories:
        best = max(f.owned_accessories, key=worth)
        if f.accessory is None or worth(best) > worth(f.accessory):
            f.accessory = best


def claim_dex(f):
    fish_dex.claim(f)
    wear_best_accessory(f)


def farm_region(f, cook):
    """Pick and sell what has ripened, shop for supplies, then sow with the gold left over."""
    _harvest_all(f)
    sell_crops(f, keep_for_dishes=cook)
    shop(f)
    tend_garden(f, FARM_DAYS)
    sell_crops(f, keep_for_dishes=cook)
    wear_best_accessory(f)


# The north (Frost Highlands) opens after two shrines, so it comes third here.
REGIONS = (("field_east", "shrine_wind"), ("field_west", "shrine_earth"), ("field_north", "shrine_ice"),
           ("field_south", "shrine_fire"))


def playthrough(per_region, rng, report, field=None, cook=False, farm=False, difficulty="normal"):
    """Log rows: (boss, level, atk, def, max hp, result, turns, field turns, hp before, meal eaten,
    accessory worn)."""
    f = field or FieldScene(FakeGame(), {"world": "field_east", "x": 2, "y": 16, "difficulty": difficulty})
    if field is None:
        f.gold = 0
    deaths = 0
    log = []
    waters = ["village", "field"]
    for field, boss in REGIONS:
        pool = FIELD_ROUTES[field]["enemy_pool"]
        turns = []
        for i in range(per_region):
            enemy = rng.choice(pool) if i < per_region * 0.6 else rng.choice(SHRINE_DUNGEONS[boss]["monsters"])
            res, t = fight(f, enemy, rng)
            turns.append(t)
            if res == "lose":
                deaths += 1
        if field == "field_west":
            f.gold += 180  # goblin quest
        if field == "field_east":
            f.gold += 100  # herb quest
        if farm:
            farm_region(f, cook)
        shop(f)
        meal = None
        if cook or farm:
            if field in ("field_east", "field_north"):
                waters.append(field)
            go_fishing(f, waters, CASTS_PER_REGION, rng, night_share=NIGHT_SHARE if farm else 0.0)
            if farm:
                claim_dex(f)
        if cook:
            meal = cook_before_boss(f, boss)
        hp_before = f.hp
        atk, dfn = f.attack_power, f.defense_power  # with the meal, as the boss fight sees them
        res, t = fight(f, boss, rng)
        log.append((boss, f.level, atk, dfn, f.max_hp, res, t,
                    statistics.mean(turns) if turns else 0, hp_before, meal, f.accessory))
        if res == "lose":
            deaths += 1
            f.hp = f.max_hp
            res, t = fight(f, boss, rng)
            if res != "win":
                f.quest_flags[boss] = 1
                f.clear_shrine(boss)
    f.check_fountain_awakening()
    f.hp, f.mp = f.max_hp, f.max_mp
    if farm:
        farm_region(f, cook)
    shop(f)
    meal = None
    if cook or farm:
        go_fishing(f, waters, CASTS_PER_REGION, rng, night_share=NIGHT_SHARE if farm else 0.0)
        if farm:
            claim_dex(f)
    if cook:
        meal = cook_before_boss(f, "final_boss")
    atk, dfn = f.attack_power, f.defense_power
    res, t = fight(f, "final_boss", rng)
    log.append(("final_boss", f.level, atk, dfn, f.max_hp, res, t, 0, f.hp, meal, f.accessory))
    if res == "win":
        f.quest_flags["final_boss"] = 1
    report["hero"] = f
    return log, deaths


def main():
    global FULL_KIT
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    FULL_KIT = "--basic" not in sys.argv
    plus = "--plus" in sys.argv
    cooking = "--cook" in sys.argv
    farming = "--farm" in sys.argv
    level = "hard" if "--hard" in sys.argv else "easy" if "--easy" in sys.argv else "normal"
    per = int(args[0]) if len(args) > 0 else 5
    runs = int(args[1]) if len(args) > 1 else 200
    rng = random.Random(7)
    results = {}
    deaths = []
    for _ in range(runs):
        report = {}
        log, d = playthrough(per, rng, report, cook=cooking, farm=farming, difficulty=level)
        if plus:
            second = FieldScene(FakeGame(), new_game_plus_state(report["hero"].serialize()))
            log2, d2 = playthrough(per, rng, {}, field=second, cook=cooking, farm=farming)
            log += [("2:" + row[0],) + tuple(row[1:]) for row in log2]
            d += d2
        deaths.append(d)
        for row in log:
            results.setdefault(row[0], []).append(row)
    kit = "full kit (smithy + mana potions)" if FULL_KIT else "basic kit"
    kit += " + cooking" if cooking else ""
    kit += f", difficulty={level}" if level != "normal" else ""
    kit += f" + garden {FARM_DAYS} days/region & fish dex" if farming else ""
    print(f"battles per region={per}, runs={runs}, {kit}, avg deaths/run={statistics.mean(deaths):.2f}")
    print("boss          lvl  atk  def  maxhp  win%  turns  field-turns" + ("  fed%  top dish" if cooking else "")
          + ("  charm%  glove%" if farming else ""))
    for boss, rows in results.items():
        win = sum(r[5] == "win" for r in rows) / len(rows) * 100
        print(f"{boss:13s} {statistics.mean(r[1] for r in rows):4.1f} {statistics.mean(r[2] for r in rows):4.0f} "
              f"{statistics.mean(r[3] for r in rows):4.0f} {statistics.mean(r[4] for r in rows):6.0f} {win:5.0f} "
              f"{statistics.mean(r[6] for r in rows):6.1f} {statistics.mean(r[7] for r in rows):6.1f}", end="")
        if cooking:
            meals = [r[9] for r in rows if r[9]]
            top = max(set(meals), key=meals.count) if meals else "-"
            print(f"  {len(meals) / len(rows) * 100:4.0f}  {RECIPES[top]['name'] if meals else top}", end="")
        if farming:
            worn = [r[10] for r in rows]
            print(f"  {worn.count('dex_charm') / len(rows) * 100:6.0f}  "
                  f"{worn.count('green_thumb') / len(rows) * 100:6.0f}", end="")
        print()


if __name__ == "__main__":
    main()
