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
}

STAT_NAMES = {"attack": "공격력", "defense": "방어력", "evasion": "회피"}


def bonus_text(bonus):
    return " · ".join(f"{STAT_NAMES[stat]} +{value}" + ("%" if stat == "evasion" else "")
                      for stat, value in bonus.items())


def can_cook(field, recipe_id):
    """(True, "") when the hero has the fish and the fee, else (False, Rosa's reason)."""
    from gameplay.fishing import FISH

    recipe = RECIPES[recipe_id]
    missing = [f"{FISH[fish]['name']} {count - field.fish_bag.get(fish, 0)}마리"
               for fish, count in recipe["fish"].items() if field.fish_bag.get(fish, 0) < count]
    if missing:
        return False, "생선이 모자라요: " + ", ".join(missing)
    if field.gold < recipe["fee"]:
        return False, f"재료값이 {recipe['fee'] - field.gold}G 모자라요."
    return True, ""


def cook(field, recipe_id):
    """Spend the fish and fee and serve the meal. Returns (cooked, message)."""
    ok, reason = can_cook(field, recipe_id)
    if not ok:
        return False, reason
    recipe = RECIPES[recipe_id]
    for fish, count in recipe["fish"].items():
        field.fish_bag[fish] -= count
        if not field.fish_bag[fish]:
            del field.fish_bag[fish]
    field.gold -= recipe["fee"]
    field.meal = {"id": recipe_id, "battles": recipe["battles"]}
    field.recipes_cooked.add(recipe_id)
    return True, f"{recipe['name']} 완성! 전투 {recipe['battles']}번 동안 {bonus_text(recipe['bonus'])}"


def meal_bonus(field, stat):
    meal = getattr(field, "meal", None)
    return RECIPES[meal["id"]]["bonus"].get(stat, 0) if meal else 0
