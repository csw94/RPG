"""Cooking at Rosa's inn: fish plus a small fee become a meal that boosts the next few battles.

Only one meal works at a time; eating another replaces it. Each battle that ends (won, lost
or fled) uses up one of its battles.
"""

# fish: {fish id: count}. fee: gold for Rosa's other ingredients. bonus: attack / defense
# (flat) and evasion (percent points).
RECIPES = {
    "crucian_stew": {"name": "붕어 조림", "fish": {"crucian": 2}, "fee": 10, "battles": 3,
                     "bonus": {"attack": 3}, "desc": "달짝지근한 간장 조림. 힘이 난다."},
    "salted_trout": {"name": "송어 소금구이", "fish": {"trout": 2}, "fee": 15, "battles": 3,
                     "bonus": {"defense": 4}, "desc": "굵은 소금을 뿌려 구운 송어. 든든하다."},
    "herb_bass": {"name": "이끼 농어 허브찜", "fish": {"moss_bass": 2}, "fee": 15, "battles": 3,
                  "bonus": {"evasion": 6}, "desc": "숲 허브 향이 몸을 가볍게 한다."},
    "smelt_fritters": {"name": "빙어 튀김", "fish": {"smelt": 3}, "fee": 20, "battles": 3,
                       "bonus": {"attack": 3, "defense": 3}, "desc": "바삭한 튀김 한 접시."},
    "catfish_soup": {"name": "메기 매운탕", "fish": {"catfish": 2}, "fee": 25, "battles": 4,
                     "bonus": {"attack": 5, "defense": 3}, "desc": "얼큰한 국물에 온몸이 뜨거워진다."},
    "minnow_skewers": {"name": "요정 피라미 꼬치", "fish": {"fairy_minnow": 2}, "fee": 30, "battles": 4,
                       "bonus": {"attack": 2, "evasion": 10}, "desc": "먹으면 발걸음이 반짝인다."},
    "golden_carp_feast": {"name": "금빛 잉어찜", "fish": {"golden_carp": 1, "crucian": 2}, "fee": 40,
                          "battles": 5, "bonus": {"attack": 6, "defense": 5},
                          "desc": "잔칫날에만 내놓는 마을의 자랑."},
    "frost_trout_steak": {"name": "서리 송어 스테이크", "fish": {"frost_trout": 1}, "fee": 40, "battles": 5,
                          "bonus": {"attack": 7, "defense": 4, "evasion": 4},
                          "desc": "차가운 살결이 입안에서 녹는다."},
    "star_salmon_course": {"name": "별빛 연어 정찬", "fish": {"star_salmon": 1, "trout": 1}, "fee": 60,
                           "battles": 6, "bonus": {"attack": 8, "defense": 6, "evasion": 6},
                           "desc": "로사가 평생 한 번 만들어 본다는 요리."},
    "moon_eel_grill": {"name": "달빛 장어구이", "fish": {"moon_eel": 1}, "fee": 30, "battles": 4,
                       "bonus": {"attack": 5, "evasion": 5}, "desc": "밤에만 맛볼 수 있는 기름진 장어구이."},
    "loach_soup": {"name": "등불 추어탕", "fish": {"lantern_loach": 2}, "fee": 25, "battles": 4,
                   "bonus": {"attack": 2, "defense": 5}, "desc": "속이 따끈해지는 밤참 국물."},
    # Dishes from enemy ingredients: special effects instead of stat boosts.
    "jelly_pudding": {"name": "슬라임 젤리 푸딩", "fish": {}, "ingredients": {"slime_jelly": 2}, "fee": 10,
                      "battles": 4, "bonus": {}, "effects": {"victory_mp": 3},
                      "desc": "말랑한 푸딩이 머리를 맑게 한다."},
    "wolf_stew": {"name": "늑대 고기 스튜", "fish": {}, "ingredients": {"wolf_meat": 2}, "fee": 20,
                  "battles": 4, "bonus": {}, "effects": {"start_heal": 25},
                  "desc": "뭉근히 끓인 스튜. 싸움 전에 기운이 돈다."},
    "mushroom_soup": {"name": "버섯 크림 수프", "fish": {}, "ingredients": {"mushroom_cap": 2}, "fee": 15,
                      "battles": 4, "bonus": {}, "effects": {"immune": "poison", "victory_mp": 2},
                      "desc": "독버섯으로 끓였는데 독에 강해진다니."},
    "spiced_fish_rice": {"name": "향신료 생선 볶음밥", "fish": {"crucian": 1}, "ingredients": {"spice_pouch": 2},
                         "fee": 20, "battles": 5, "bonus": {}, "effects": {"gold": 0.3},
                         "desc": "먹고 나면 이상하게 운이 좋아진다."},
    "bat_wing_crisps": {"name": "박쥐 날개 튀김", "fish": {}, "ingredients": {"bat_wing": 2}, "fee": 15,
                        "battles": 4, "bonus": {}, "effects": {"gold": 0.2, "victory_mp": 2},
                        "desc": "동굴 탐험가들의 야식."},
    "scorpion_skewers": {"name": "전갈 꼬리 꼬치", "fish": {}, "ingredients": {"scorpion_tail": 2}, "fee": 25,
                         "battles": 4, "bonus": {}, "effects": {"immune": "poison", "start_heal": 20},
                         "desc": "협곡 사람들의 보양식."},
    "pepper_stew": {"name": "용암 고추 찌개", "fish": {}, "ingredients": {"fire_pepper": 2}, "fee": 30,
                    "battles": 5, "bonus": {}, "effects": {"immune": "burn", "start_heal": 30},
                    "desc": "입안이 불타지만 불길은 무섭지 않다."},
    "frost_sorbet": {"name": "서리 결정 빙수", "fish": {}, "ingredients": {"frost_crystal": 2}, "fee": 30,
                     "battles": 5, "bonus": {}, "effects": {"immune": "stun", "victory_mp": 3},
                     "desc": "머리가 띵할 만큼 차가워서 얼어붙지 않는다."},
    # Garden dishes: crops from Mira's garden (gameplay/garden.py).
    "turnip_pickle": {"name": "순무 물김치", "fish": {}, "crops": {"turnip": 3}, "fee": 10,
                      "battles": 4, "bonus": {"defense": 4}, "effects": {"start_heal": 15},
                      "desc": "시원한 국물이 속을 든든하게 채운다."},
    "carrot_soup": {"name": "당근 포타주", "fish": {}, "crops": {"carrot": 2}, "fee": 15,
                    "battles": 4, "bonus": {"evasion": 6}, "effects": {"victory_mp": 3},
                    "desc": "부드럽고 달콤해서 몸이 가벼워진다."},
    "berry_tart": {"name": "별딸기 타르트", "fish": {}, "crops": {"star_berry": 2}, "fee": 30,
                   "battles": 6, "bonus": {"attack": 6, "defense": 4, "evasion": 4}, "effects": {},
                   "desc": "별 모양 씨가 반짝이는 미라의 자랑. 온몸에 힘이 넘친다."},
}

STAT_NAMES = {"attack": "공격력", "defense": "방어력", "evasion": "회피"}


def bonus_text(bonus):
    return " · ".join(f"{STAT_NAMES[stat]} +{value}" + ("%" if stat == "evasion" else "")
                      for stat, value in bonus.items())


STATUS_NAMES = {"poison": "독", "burn": "화상", "stun": "빙결·기절"}


def effect_text(recipe):
    """Special effects of an ingredient dish, in words."""
    effects, parts = recipe.get("effects", {}), []
    if effects.get("start_heal"):
        parts.append(f"전투 시작 시 HP +{effects['start_heal']}")
    if effects.get("victory_mp"):
        parts.append(f"승리 시 MP +{effects['victory_mp']}")
    if effects.get("immune"):
        parts.append(f"{STATUS_NAMES[effects['immune']]} 면역")
    if effects.get("gold"):
        parts.append(f"얻는 골드 +{round(effects['gold'] * 100)}%")
    return " · ".join(parts)


def meal_text(recipe):
    return " · ".join(part for part in (bonus_text(recipe["bonus"]), effect_text(recipe)) if part)


def needs(recipe):
    """(bag attribute, item id, count, name) for everything a recipe takes."""
    from gameplay.fishing import FISH
    from gameplay.ingredients import INGREDIENTS

    rows = [("fish_bag", fish, count, FISH[fish]["name"]) for fish, count in recipe["fish"].items()]
    rows += [("ingredients", item, count, INGREDIENTS[item]["name"])
             for item, count in recipe.get("ingredients", {}).items()]
    if recipe.get("crops"):
        from gameplay.garden import CROPS
        rows += [("crop_bag", crop, count, CROPS[crop]["name"]) for crop, count in recipe["crops"].items()]
    return rows


# --- unlocking ------------------------------------------------------------------------
# Rosa knows these from the start; every other dish comes to her once the hero has held
# each fish and ingredient it needs at least once.
STARTER_RECIPES = ("crucian_stew", "jelly_pudding")
FISHING_PLACES = {"village": "마을 연못", "field": "첫 들판의 호수와 강", "field_east": "바람 부는 숲길의 연못",
                  "field_north": "서리 고원의 얼음호수"}


def known_items(field):
    """Every fish and ingredient the hero has ever had (records plus what is in the bag now)."""
    return (set(getattr(field, "fish_log", {})) | set(getattr(field, "fish_bag", {}))
            | set(getattr(field, "ingredient_log", ())) | set(getattr(field, "ingredients", {}))
            | set(getattr(field, "crop_log", {})) | set(getattr(field, "crop_bag", {})))


def is_unlocked(field, recipe_id):
    if recipe_id in STARTER_RECIPES or recipe_id in getattr(field, "recipes_unlocked", ())             or recipe_id in getattr(field, "recipes_cooked", ()):
        return True
    known = known_items(field)
    return all(item in known for _, item, _, _ in needs(RECIPES[recipe_id]))


def learn_recipes(field):
    """Add newly unlocked recipes to ``field.recipes_unlocked``; returns their ids (in menu order)."""
    new = [rid for rid in RECIPES if rid not in field.recipes_unlocked and is_unlocked(field, rid)]
    field.recipes_unlocked.update(new)
    return new


def learned_text(recipe_ids):
    return "새 레시피: " + ", ".join(RECIPES[rid]["name"] for rid in recipe_ids) if recipe_ids else ""


def hints(field, recipe_id):
    """Where to find each fish / ingredient of a locked recipe that the hero has never had."""
    from gameplay.enemies import ENEMIES
    from gameplay.fishing import FISH
    from gameplay.ingredients import DROPS

    known, lines = known_items(field), []
    for bag, item, _, name in needs(RECIPES[recipe_id]):
        if item in known:
            lines.append(f"{name}: 구해 본 적 있음")
        elif bag == "crop_bag":
            lines.append("???: 미라네 물약 상점 옆 텃밭에서 기르는 작물")
        elif bag == "fish_bag":
            places = " · ".join(FISHING_PLACES[world] for world in FISH[item]["worlds"])
            when = "밤에만 " if FISH[item].get("night") else ""
            lines.append(f"???: {places}에서 {when}낚이는 물고기")
        else:
            droppers = " · ".join(ENEMIES[enemy]["name"] for enemy, (drop, _) in DROPS.items() if drop == item)
            lines.append(f"???: {droppers}이(가) 떨어뜨리는 재료")
    return lines


def can_cook(field, recipe_id):
    """(True, "") when the hero has the fish, ingredients and fee, else (False, Rosa's reason)."""
    if not is_unlocked(field, recipe_id):
        return False, "아직 모르는 요리예요. 재료를 모두 구해 오면 떠올릴 수 있을 거예요."
    recipe = RECIPES[recipe_id]
    missing = [f"{name} {count - getattr(field, bag).get(item, 0)}개"
               for bag, item, count, name in needs(recipe) if getattr(field, bag).get(item, 0) < count]
    if missing:
        return False, "재료가 모자라요: " + ", ".join(missing)
    if field.gold < recipe["fee"]:
        return False, f"재료값이 {recipe['fee'] - field.gold}G 모자라요."
    return True, ""


def cook(field, recipe_id):
    """Spend the fish and fee and serve the meal. Returns (cooked, message)."""
    ok, reason = can_cook(field, recipe_id)
    if not ok:
        return False, reason
    recipe = RECIPES[recipe_id]
    for bag_name, item, count, _ in needs(recipe):
        bag = getattr(field, bag_name)
        bag[item] -= count
        if not bag[item]:
            del bag[item]
    field.gold -= recipe["fee"]
    field.meal = {"id": recipe_id, "battles": recipe["battles"]}
    field.recipes_cooked.add(recipe_id)
    return True, f"{recipe['name']} 완성! 전투 {recipe['battles']}번 동안 {meal_text(recipe)}"


def meal_bonus(field, stat):
    meal = getattr(field, "meal", None)
    return RECIPES[meal["id"]]["bonus"].get(stat, 0) if meal else 0


def meal_effect(field, effect, default=0):
    meal = getattr(field, "meal", None)
    return RECIPES[meal["id"]].get("effects", {}).get(effect, default) if meal else default
