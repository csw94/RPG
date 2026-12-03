"""Achievements, judged from what a save already records (flags, stats, bestiary, gear)."""

from gameplay.enemies import ENEMIES
from gameplay.equipment import ACCESSORIES, ARMORS, LEGACY_IDS, WEAPONS
from gameplay.world_data import SHRINES


def gear_owned(field):
    owned = set(field.owned_weapons) | set(field.owned_armors) | set(field.owned_accessories)
    everything = (set(WEAPONS) | set(ARMORS) | set(ACCESSORIES)) - LEGACY_IDS
    return len(owned & everything), len(everything)


def _flags(field):
    return field.quest_flags


def _fish():
    from gameplay.fishing import FISH
    return FISH


def _angler_chain():
    from gameplay.quests import ANGLER_CHAIN
    return ANGLER_CHAIN


def _recipes():
    from gameplay.cooking import RECIPES
    return RECIPES


def _books():
    from gameplay.library import BOOKS
    return BOOKS


ACHIEVEMENTS = {
    "first_win": {"name": "첫 승리", "desc": "전투에서 처음 이겼다",
                  "check": lambda f: f.stats.get("wins", 0) >= 1},
    "hunter": {"name": "베테랑 사냥꾼", "desc": "전투에서 100번 이겼다",
               "check": lambda f: f.stats.get("wins", 0) >= 100},
    "first_seal": {"name": "첫 번째 인장", "desc": "제단 하나를 정화했다",
                   "check": lambda f: any(_flags(f).get(key) for key in SHRINES)},
    "all_seals": {"name": "네 개의 인장", "desc": "네 제단을 모두 정화했다",
                  "check": lambda f: all(_flags(f).get(key) for key in SHRINES)},
    "ending": {"name": "수호 기사", "desc": "흑기사 말포스를 물리쳤다",
               "check": lambda f: bool(_flags(f).get("final_boss"))},
    "abyss": {"name": "심연을 걷는 자", "desc": "심연의 군주 녹스를 물리쳤다",
              "check": lambda f: bool(_flags(f).get("abyss_lord"))},
    "helper": {"name": "마을의 해결사", "desc": "마을 부탁을 모두 들어주었다",
               "check": lambda f: all(q["status"] == "COMPLETED" for q in f.sub_quests.values())},
    "bestiary": {"name": "도감 완성", "desc": "모든 적을 만나 보았다",
                 "check": lambda f: set(ENEMIES) <= set(getattr(f, "bestiary", {}))},
    "collector": {"name": "수집가", "desc": "장비를 15가지 모았다",
                  "check": lambda f: gear_owned(f)[0] >= 15},
    "veteran": {"name": "숙련된 수호자", "desc": "레벨 10에 도달했다",
                "check": lambda f: f.level >= 10},
    "hard_ending": {"name": "강철 의지", "desc": "어려움 난이도로 엔딩을 보았다",
                    "check": lambda f: bool(_flags(f).get("final_boss")) and f.difficulty == "hard"},
    "speedrun": {"name": "별빛 질주", "desc": "1시간 안에 엔딩을 보았다",
                 "check": lambda f: bool(_flags(f).get("final_boss")) and f.play_time <= 3600},
    "rich": {"name": "오크밸리의 부자", "desc": "금화 1000G를 모았다",
             "check": lambda f: f.gold >= 1000},
    "scholar": {"name": "도서관의 학자", "desc": "도서관의 책을 모두 읽었다",
                "check": lambda f: set(_books()) <= set(getattr(f, "books_read", ()))},
    "angler": {"name": "강태공", "desc": "물고기를 10마리 낚았다",
               "check": lambda f: sum(getattr(f, "fish_log", {}).values()) >= 10},
    "fish_master": {"name": "물고기 박사", "desc": "모든 물고기를 낚아 보았다",
                    "check": lambda f: set(_fish()) <= set(getattr(f, "fish_log", {}))},
    "chef": {"name": "졸린 곰의 미식가", "desc": "로사의 요리를 모두 맛보았다",
             "check": lambda f: set(_recipes()) <= set(getattr(f, "recipes_cooked", ()))},
    "contest_champion": {"name": "연못의 챔피언", "desc": "낚시 대회에서 우승했다",
                         "check": lambda f: getattr(f, "contest_wins", 0) >= 1},
    "angler_apprentice": {"name": "명인의 제자", "desc": "브람의 부탁을 모두 들어줬다",
                          "check": lambda f: all(f.sub_quests.get(q, {}).get("status") == "COMPLETED"
                                                 for q in _angler_chain())},
    "night_angler": {"name": "밤낚시꾼", "desc": "밤에만 낚이는 물고기를 모두 낚았다",
                     "check": lambda f: all(fish in getattr(f, "fish_log", {})
                                            for fish, info in _fish().items() if info.get("night"))},
    "contest_regular": {"name": "대회 단골", "desc": "낚시 대회에서 3번 우승했다",
                        "check": lambda f: getattr(f, "contest_wins", 0) >= 3},
    "week_adventurer": {"name": "일주일 모험가", "desc": "모험 7일째를 맞이했다",
                        "check": lambda f: getattr(f, "day", 1) >= 7},
    "area_angler": {"name": "물가의 박사", "desc": "한 곳의 물고기 도감을 완성했다",
                    "check": lambda f: any(_dex().area_done(f, area) for area in _dex().AREAS)},
    "first_harvest": {"name": "첫 수확", "desc": "텃밭에서 처음으로 작물을 거뒀다",
                      "check": lambda f: bool(getattr(f, "crop_log", {}))},
    "master_gardener": {"name": "텃밭 명인", "desc": "모든 작물을 별 세 개로 길러 냈다",
                        "check": lambda f: all(getattr(f, "crop_log", {}).get(crop, 0) >= 3 for crop in _crops())},
    "ng_plus": {"name": "다시 별빛 아래", "desc": "2회차 모험을 시작했다",
                "check": lambda f: getattr(f, "cycle", 1) >= 2},
}


def _dex():
    from gameplay import fish_dex
    return fish_dex


def _crops():
    from gameplay.garden import CROPS
    return CROPS


def check_achievements(field):
    """Unlock every newly earned achievement; queue a notice for each. Returns new ids."""
    new = []
    for achievement_id, achievement in ACHIEVEMENTS.items():
        if achievement_id in field.achievements:
            continue
        if achievement["check"](field):
            field.achievements.add(achievement_id)
            field.achievement_toasts.append(achievement["name"])
            new.append(achievement_id)
    return new
