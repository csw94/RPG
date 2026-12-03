"""Villager requests: one table holds the name, goal, dialogue and reward of every request.

Fields
  name           shown on the status screen
  target         how many things to gather/defeat
  kill           enemy id counted on each victory (None when progress comes from elsewhere,
                 e.g. picking moon herbs or finding the old sword)
  requires_item  quest item that must be in the bag to hand the request in
  offer / done   dialogue when offering / when handing in
  reward         gold, potions, high_potions, atk, defense, accessory, quest_item

Who gives each request (and when) stays in the scene that owns the NPC.
"""

QUESTS = {
    "sq_moon_herb": {
        "name": "달빛 약초", "target": 3, "kill": None,
        "offer": ["콜록콜록... 마물들 때문에 동쪽 숲길에 못 나간 지 오래라네.",
                  "반짝이는 달빛 약초 3송이만 구해다 주겠나?"],
        "done": ["오오, 이 은은한 향기! 고맙네 젊은이.", "특제 고급 회복약 두 병을 받아두게."],
        "reward": {"gold": 100, "high_potions": 2},
    },
    "sq_old_sword": {
        "name": "노기사의 검", "target": 1, "kill": None, "requires_item": "broken_old_sword",
        "offer": ["젊은 시절 서쪽 폐광에서 마물과 싸우다 내 검을 잃어버렸지...",
                  "폐광 1층 어딘가에 남아있을 텐데, 찾아줄 수 있겠나?"],
        "done": ["이 흠집... 틀림없는 내 검이야. 이제 미련을 놓을 수 있겠군.",
                 "현역 시절 휘장을 자네에게 물려주겠네."],
        "reward": {"atk": 4, "defense": 4, "quest_item": "knights_crest"},
    },
    "sq_goblin_hunt": {
        "name": "고블린 소탕", "target": 5, "kill": "goblin",
        "offer": ["이봐, 모험가! 협곡 길목에 고블린 척후병 놈들이 진을 치고 있어.",
                  "5마리만 혼내주면 두둑히 사례하지!"],
        "done": ["속이 다 시원하군! 약속한 보수야.", "로건 가게에서 장비를 맞추도록 해."],
        "reward": {"gold": 180, "potions": 3},
    },
    "sq_wolf_hunt": {
        "name": "숲의 사냥꾼", "target": 4, "kill": "wolf",
        "offer": ["광장 주민: 요즘 숲늑대들이 밤마다 울어서 잠을 못 자요...",
                  "동쪽 숲길의 숲늑대 4마리만 쫓아 주시면 할아버지의 부적을 드릴게요!"],
        "done": ["광장 주민: 어젯밤엔 푹 잤어요! 정말 고마워요.",
                 "할아버지의 늑대 송곳니 부적이에요. 급소가 잘 보인대요! (상점에서 장착)"],
        "reward": {"gold": 60, "accessory": "wolf_fang_charm"},
    },
    "sq_magma_ore": {
        "name": "용암석 수집", "target": 3, "kill": "magma_slime",
        "offer": ["로건: 아, 마침 잘 왔네! 남쪽 화산의 마그마 슬라임 몸속엔 좋은 용암석이 있지.",
                  "3마리만 잡아서 가져다주면 팔찌를 하나 만들어 주겠네."],
        "done": ["로건: 이 열기 좀 보게! 최고의 용암석이야.", "용암석 팔찌일세. 불길도 막아 주지. 노점에서 장착하게."],
        "reward": {"gold": 100, "accessory": "ember_bracelet"},
    },
    "sq_bat_hunt": {
        "name": "동굴 소탕", "target": 4, "kill": "bat",
        "offer": ["검을 찾아 준 자네라면 믿을 수 있지. 하나만 더 부탁하세.",
                  "바람의 제단 1층에 동굴 박쥐가 들끓어 순례자들이 못 들어간다네. 4마리만 잡아 주게."],
        "done": ["순례자들이 다시 제단을 찾는다는군. 역시 내가 사람 보는 눈은 있어.",
                 "기사단 시절의 수호자의 훈장일세. 자네가 지녀 주게."],
        "reward": {"accessory": "guardian_medal"},
    },
    "sq_frost_hunt": {
        "name": "고원의 정령", "target": 4, "kill": "frost_wisp",
        "offer": ["사냥꾼 하른: 쉿, 조용히... 서리 정령들이 사냥감을 전부 얼려 버렸다네.",
                  "정령 4마리만 흩어 주면, 얼음 속에서 캐낸 귀한 보석을 주지."],
        "done": ["사냥꾼 하른: 고원이 다시 숨을 쉬는군. 고맙네, 젊은이.",
                 "얼음 심장일세. 지니고 있으면 냉기가 몸을 얼리지 못하지. (상점에서 장착)"],
        "reward": {"gold": 120, "accessory": "frost_heart"},
    },
    # Requests from the new east and south districts.
    "sq_inn_stew": {
        "name": "서리 늑대 스튜", "target": 4, "kill": "snow_wolf",
        "offer": ["여관 주인 로사: 북쪽 길이 열렸다면서요? 서리 늑대 고기로 끓인 스튜가 일품이거든요.",
                  "서리 늑대 4마리만 잡아다 주면 손님들이 정말 좋아할 거예요!"],
        "done": ["여관 주인 로사: 냄새 좀 봐요! 오늘 밤은 손님이 가득하겠네요.", "고마워요. 고급 회복약이랑 수고비예요."],
        "reward": {"gold": 80, "high_potions": 2},
    },
    "sq_smith_ore": {
        "name": "전갈 껍질 망치", "target": 4, "kill": "scorpion",
        "offer": ["대장장이 브론: 붉은 전갈 껍질은 열에 강해서 망치 손잡이로 그만이지.",
                  "협곡의 붉은 전갈 4마리를 잡아 오면 자네 몫으로 반지를 하나 만들어 주겠네."],
        "done": ["대장장이 브론: 좋은 껍질이야! 약속대로 반지일세.", "대장장이 반지. 손이 단단해지는 느낌이 들 거야. (상점에서 장착)"],
        "reward": {"accessory": "smith_ring"},
    },
    "sq_library": {
        "name": "마물 기록", "target": 12, "kill": None, "count": "bestiary",
        "offer": ["사서 에델: 도서관의 마물 기록이 너무 오래되어 다시 정리하고 싶답니다.",
                  "모험하면서 서로 다른 마물 12종을 만나 보고 알려 주시겠어요? (도감에 기록됩니다)"],
        "done": ["사서 에델: 이렇게 꼼꼼한 기록이라니! 덕분에 도서관이 한결 풍성해졌어요.",
                 "제가 젊을 때 쓰던 현자의 안경이에요. 마력의 흐름이 잘 보인답니다. (상점에서 장착)"],
        "reward": {"accessory": "sage_glasses"},
    },
    # Old Bram the angler by the village pond: one request after another (ANGLER_CHAIN).
    # "fish": hand in that many of this fish from the bag; "count": "fish_species" counts the fishing log.
    "sq_angler_crucian": {
        "name": "연못의 손님", "target": 3, "kill": None, "fish": "crucian",
        "offer": ["낚시꾼 브람: 허허, 젊은이도 낚시를 하나? 이 연못 붕어 맛이 그만이라네.",
                  "붕어 3마리만 가져다주겠나? 오늘 저녁거리가 영 시원찮아서 말이야."],
        "done": ["낚시꾼 브람: 오오, 통통한 놈들이로군! 솜씨가 제법이야.", "얼마 안 되지만 받아 두게. 회복약도 챙겨 가고."],
        "reward": {"gold": 40, "potions": 2},
    },
    "sq_angler_carp": {
        "name": "금빛 전설", "target": 1, "kill": None, "fish": "golden_carp",
        "offer": ["낚시꾼 브람: 이 연못엔 분수 물을 먹고 자란 금빛 잉어가 산다네.",
                  "평생 한 번 손에 쥐어 보는 게 소원이야. 낚으면 꼭 보여 주게!"],
        "done": ["낚시꾼 브람: 이, 이 빛깔...! 살다 보니 이런 날이 오는군. 잘 보았네, 고맙네.",
                 "자, 약속한 사례일세. 고급 회복약도 하나 얹어 주지."],
        "reward": {"gold": 120, "high_potions": 1},
    },
    "sq_angler_master": {
        "name": "낚시 명인의 길", "target": 6, "kill": None, "count": "fish_species",
        "offer": ["낚시꾼 브람: 자네라면 내 뒤를 이을 만하군. 마지막 시험일세.",
                  "서로 다른 물고기 6종을 낚아 보게. 숲 연못, 서리 고원 얼음호수도 잊지 말고!"],
        "done": ["낚시꾼 브람: 여섯 종이라... 이제 자네가 명인일세!",
                 "내 평생의 보물, 명인의 찌를 주지. 달면 입질이 훨씬 잘 보일 걸세. (가방에서 장착)"],
        "reward": {"gold": 100, "accessory": "master_float"},
    },
    # Mira of the apothecary lends the garden beside her shop (GARDEN_CHAIN, gameplay/garden.py).
    # "crop": hand in that many from the crop basket; "crop_show"/"stars": show one of that quality.
    "sq_garden_turnip": {
        "name": "첫 수확", "target": 3, "kill": None, "crop": "turnip",
        "offer": ["약사 미라: 가게 옆 텃밭 보셨어요? 저 혼자 돌보기엔 너무 넓어서요.",
                  "빈 칸에 씨앗을 심고 하루 한 번 물을 주면 돼요. 순무 3개만 길러다 주실래요?"],
        "done": ["약사 미라: 와, 정말 길러 오셨네요! 이걸로 해독 물약을 달일 수 있겠어요.",
                 "고마워요. 사례금이랑 회복약 받으세요."],
        "reward": {"gold": 40, "potions": 2},
    },
    "sq_garden_carrot": {
        "name": "정성 가득 당근", "target": 1, "kill": None, "crop_show": "carrot", "stars": 3,
        "offer": ["약사 미라: 당근은 이틀 동안 하루도 거르지 않고 물을 줘야 제맛이 나요.",
                  "별 세 개짜리 당근을 길러서 보여 주세요. 비 오는 날은 하늘이 대신 물을 줘요!"],
        "done": ["약사 미라: 빛깔 좀 봐! 이 정도면 시장에 내놔도 1등이에요.",
                 "약속한 사례예요. 고급 회복약도 하나 챙겨 가세요."],
        "reward": {"gold": 100, "high_potions": 1},
    },
    "sq_garden_berry": {
        "name": "별빛 딸기", "target": 1, "kill": None, "crop_show": "star_berry", "stars": 3,
        "offer": ["약사 미라: 마지막 부탁이에요. 별딸기는 사흘 내내 돌봐야 해서 정말 어려워요.",
                  "별 세 개짜리 별딸기를 보면... 제 보물을 드릴게요."],
        "done": ["약사 미라: 씨앗마다 별이 반짝여요...! 당신은 진짜 텃밭 명인이에요.",
                 "할머니께 물려받은 초록 손 장갑이에요. 끼면 수확이 하나씩 늘어난답니다. (가방에서 장착)"],
        "reward": {"gold": 120, "accessory": "green_thumb"},
    },
    "sq_tomi": {
        "name": "토미의 모험", "target": 3, "kill": "mushroom",
        "offer": ["꼬마 토미: 형아(누나)! 동쪽 숲에 독버섯 요정이 나와서 친구들이 못 놀러 가요.",
                  "3마리만 혼내 주면 제 보물을 나눠 드릴게요!"],
        "done": ["꼬마 토미: 우와, 진짜 해냈어요?! 역시 수호 기사님이에요!", "제 보물이에요. 회복약 세 개랑... 용돈 50G!"],
        "reward": {"gold": 50, "potions": 3},
    },
}


ANGLER_CHAIN = ("sq_angler_crucian", "sq_angler_carp", "sq_angler_master")
GARDEN_CHAIN = ("sq_garden_turnip", "sq_garden_carrot", "sq_garden_berry")


def kill_quests():
    """{quest id: enemy id} for requests advanced by defeating enemies."""
    return {quest_id: quest["kill"] for quest_id, quest in QUESTS.items() if quest.get("kill")}
