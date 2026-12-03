"""The Oak Valley plaza: chief's hall, Marta's cottage, Garen's quarters and Logan's stall."""

import math

import pygame
from scenes.field_scene import FieldScene
from gameplay import daytime, garden
from gameplay.intro import DOOR_LINES, LEAD_MESSAGE, LINES as INTRO_LINES, ChiefCallIntro
from gameplay.world_data import FIELD_ROUTES, SHRINES
from settings import TILE_SIZE, WIDTH
from utils.house_art import HOUSE_STYLES, paint_house
from utils.pixel_art import NPC_SIZE, PALETTE, hero_sprite, sprite, walk_frame, tile_noise, npc_sprite

OUTLINE = PALETTE["outline"]
# The chief's hall paints its own roof; every other building is built from parts (utils.house_art).
# (base, row line, shingle seam, bright eave)
ROOFS = {
    "chief": ((160, 76, 62), (196, 106, 80), (122, 56, 50), (226, 140, 102)),
}

# Layout v4: where each part-built house is drawn (top-left tile of its canvas). Small houses
# are 5 tiles wide, big ones 7, and they sit off-grid so the town is not a mirror image.
PLACES = {
    "herb_cottage": (3, 3),       # Marta, tucked up by the north-west orchard
    "knight_quarters": (22, 5),   # Garen, a step lower than the chief's hall
    "inn": (31, 2),               # the big two-storey inn on the east road
    "smithy": (37, 12),           # Bron's forge off a side lane
    "library": (3, 19),           # past the pond
    "apothecary": (27, 21),       # by the vegetable garden
}


def house_plot(key):
    """(footprint, door) of a house: the solid wall tiles (x, y, w, h) and the door tile below."""
    tx, ty = PLACES[key]
    width = HOUSE_STYLES[key]["width"]
    return (tx + 1, ty + 1, width - 2, 4), (tx + width // 2, ty + 5)


def _district(key, title, world, sign):
    footprint, door = house_plot(key)
    return {"title": title, "footprint": footprint, "door": door, "world": world, "sign": sign}


class VillageScene(FieldScene):
    # The map is 44x30 tiles. The 32x21 village of v0.7-v0.20 keeps its coordinates in the
    # top-left; the east district (inn, smithy) and the south district (library, apothecary,
    # park) were added around it. Inside, the original 25x16 plaza ("core") is still shifted
    # by CORE_OFFSET.
    COLS, ROWS = 44, 30
    CORE_OFFSET = (3, 2)
    VILLAGER = (10, 10)
    CHIEF = (15, 9)
    FOUNTAIN = (15, 13)
    GATE = (15, 29)
    FIELD_GATES = {"field_west": (0, 10), "field_east": (43, 10), "field_south": (15, 29),
                   "village_north_shrine": (15, 0)}
    # Districts: each keeper waits inside their building (HouseInteriorScene).
    DISTRICT = {
        "inn": _district("inn", "여관 「졸린 곰」", "village_inn", "bed"),
        "smithy": _district("smithy", "브론의 대장간", "village_smithy", "anvil"),
        "library": _district("library", "별빛 도서관", "village_library", "book"),
        "apothecary": _district("apothecary", "미라의 물약 상점", "village_apothecary", "flask"),
    }
    RESIDENTS = {
        "tomi": {"pos": (35, 24), "sprite": "child",
                 "lines": ["꼬마 토미: 나도 크면 수호 기사가 될 거예요! 이 나무 칼 보이죠?",
                           "도서관 할머니가 그러는데, 적마다 약한 속성이 있대요!"]},
        "angler": {"pos": (8, 17), "sprite": "angler",
                   "lines": ["낚시꾼 브람: 오늘은 물이 맑구먼. 찌가 흔들리면 망설이지 말고 낚아채게!",
                             "명인의 찌를 단 자네라면 별빛 연어도 문제없을 걸세."],
                   "night_lines": ["낚시꾼 브람: 쉿... 밤이 깊으면 달빛 뱀장어가 물가로 올라온다네.",
                                   "숲길 연못이나 서리 고원에선 등불 미꾸라지가 빛을 낸다지. 밤낚시도 해 보게!"]},
    }
    VILLAGER_NIGHT = ["광장 주민: 밤엔 가게가 다 문을 닫아요. 여관 로사네만 밤새 불이 켜져 있죠.",
                      "여관에서 하룻밤 자고 나면 아침이에요. 낚시꾼 브람 할아버지는 밤에도 연못가에 계시고요."]
    QUEST_HOUSE_DOOR = house_plot("herb_cottage")[1]
    KNIGHT_HOUSE_DOOR = house_plot("knight_quarters")[1]
    # Solid footprint of each plaza building (x, y, w, h); a 3-4 tile alley runs between them.
    BUILDINGS = {"herb_cottage": house_plot("herb_cottage")[0], "chief_hall": (11, 4, 9, 5),
                 "knight_quarters": house_plot("knight_quarters")[0]}
    LOGAN = (19, 12)
    LOGAN_CRATES = ((18, 12), (20, 12))
    START = (15, 15)
    SHRINE_SPAWN = (15, 17)
    SHRINE_RETURN = (15, 1)
    HOUSE_EXITS = {"village_house_1": (QUEST_HOUSE_DOOR[0], QUEST_HOUSE_DOOR[1] + 1),
                   "village_house_2": (KNIGHT_HOUSE_DOOR[0], KNIGHT_HOUSE_DOOR[1] + 1),
                   "village_chief_house": (15, 9),
                   **{place["world"]: place["door"] for place in DISTRICT.values()}}
    GARDEN = tuple((x, y) for x in range(24, 29) for y in (18, 19))

    def __init__(self, game, state=None):
        state = dict(state or {})
        state["world"] = "village"
        super().__init__(game, state)
        self.world = "village"
        self.encounter_rate = 0
        self.message = "광장 중앙 촌장 집과 북쪽 제단 길을 살펴보세요."
        self.chests = {}
        self._static = None
        self._decals = None
        ox, oy = self.CORE_OFFSET
        self.walls = {
            (x, y) for x in range(self.COLS) for y in range(self.ROWS)
            if (x in (0, self.COLS - 1) or y in (0, self.ROWS - 1))
            and (x, y) not in self.FIELD_GATES.values()
        }
        # Buildings (core layout, shifted into the bigger map).
        for bx, by, bw, bh in [*self.BUILDINGS.values(), *(p["footprint"] for p in self.DISTRICT.values())]:
            self.walls.update((x, y) for x in range(bx, bx + bw) for y in range(by, by + bh))
        core_trees = {
            (2, 11), (3, 11), (4, 12), (6, 12), (7, 13), (3, 14),
            (21, 11), (22, 11), (20, 12), (22, 13), (19, 14),
            (9, 13), (15, 13),
        }
        outskirts = {
            (2, 2), (4, 1), (1, 4), (1, 7),                    # orchard (north-west)
            (27, 1), (29, 2), (30, 4), (29, 6), (30, 8),       # pines (north-east)
            (1, 13), (2, 15), (29, 13), (30, 15), (28, 17),    # flanks
            (11, 19), (20, 19), (30, 19),                      # south hedge line
            (41, 2), (42, 5), (39, 8), (42, 15), (33, 18), (42, 18),           # east district
            (35, 14), (34, 16), (32, 12),                                      # copse by the smithy lane
            (1, 23), (2, 27), (12, 23), (18, 24), (23, 22), (21, 25), (25, 24),  # south district
            (40, 22), (41, 25), (37, 27), (20, 28), (9, 28), (34, 21),
        }
        self.water = ({(x, 16) for x in range(3, 7)} | {(x, 17) for x in range(2, 8)}
                      | {(x, 18) for x in range(3, 7)})
        self.trees = ({(x + ox, y + oy) for x, y in core_trees} | outskirts) - self.water - self.road_tiles()
        # Keep trees off the houses' pictures, their doors and the spots outside them.
        houses = [self._house_rect(key) for key in PLACES]
        clear = {self.QUEST_HOUSE_DOOR, self.KNIGHT_HOUSE_DOOR, *self.HOUSE_EXITS.values()}
        self.trees = {(tx, ty) for tx, ty in self.trees if (tx, ty) not in clear
                      and pygame.Rect(tx * TILE_SIZE - 8, ty * TILE_SIZE - 32, 48, 64).collidelist(houses) < 0}
        self.solid_npcs = {self.VILLAGER, self.LOGAN, *(r["pos"] for r in self.RESIDENTS.values())}
        self.walls.update(self.LOGAN_CRATES)
        self.walls.update(self.trees)
        self.walls.update(self.water)
        self.walls.update(self.GARDEN)
        self.walls.add(self.FOUNTAIN)
        self.walls.difference_update({self.GATE, self.VILLAGER, self.CHIEF})
        self.position_recovered = self._restore_player_position(self.START) or self.position_recovered
        if self.position_recovered:
            self.message = "저장 위치를 마을 입구로 복구했습니다."
        # The opening plays once on a brand-new game ("intro_seen" is only written by new_game);
        # until the hero meets the chief, Tomi then waits by the hall's door.
        flags = self.quest_flags
        self.intro = None
        if "intro_seen" in flags and not flags["prologue_done"]:
            self.intro = ChiefCallIntro(waiting=bool(flags["intro_seen"]))
            self.solid_npcs.discard(self.RESIDENTS["tomi"]["pos"])
            self.input_locked = self.intro.locks_player
            self.message = LEAD_MESSAGE if flags["intro_seen"] else ""

    def update(self, dt):
        tomi = self.RESIDENTS["tomi"]["pos"]  # Tomi only blocks the way while he is out
        if "tomi" in self._residents():
            self.solid_npcs.add(tomi)
        else:
            self.solid_npcs.discard(tomi)
        if self.intro:
            if self.intro.update(dt) == "talk":
                self._start_intro_talk()
            self.input_locked = self.intro.locks_player
        super().update(dt)

    def _start_intro_talk(self):
        self.facing = "left"  # turn towards Tomi
        self.walk_clock = 0.0
        self.show_dialogue(INTRO_LINES, action="intro_lead")

    def skip_cutscene(self):
        if self.intro and self.intro.skip() == "talk":
            self._start_intro_talk()

    def dialogue_done(self, action):
        if action == "logan_fish":
            self._offer_fish_sale()
        elif action == "angler_contest":
            self._offer_contest()
        elif action == "intro_lead" and self.intro:
            self.intro.finish_talk()
            self.quest_flags["intro_seen"] = 1
            self.input_locked = False
            self.message = LEAD_MESSAGE
            self.game.save_game()

    def map_markers(self):
        markers = [("gate", p) for p in self.FIELD_GATES.values()]
        markers += [("door", p) for p in (self.QUEST_HOUSE_DOOR, self.KNIGHT_HOUSE_DOOR, self.CHIEF)]
        markers += [("shop", self.LOGAN), ("fountain", self.FOUNTAIN), ("npc", self.VILLAGER)]
        markers += [("door", place["door"]) for place in self.DISTRICT.values()]
        markers += [("npc", resident["pos"]) for resident in self.RESIDENTS.values()]
        return markers

    def _interact(self):
        x, y = self.player["x"], self.player["y"]
        near = lambda target, radius=1.0: (x - target[0]) ** 2 + (y - target[1]) ** 2 <= radius ** 2
        plot = garden.plot_ahead(self)
        if self.intro and near(self.intro.tomi, 1.2):
            self.show_dialogue(DOOR_LINES)
        elif plot is not None:
            self._interact_plot(plot)
        elif near(self.QUEST_HOUSE_DOOR):
            self.game.enter_world("village_house_1", (12, 12))
        elif near(self.KNIGHT_HOUSE_DOOR):
            self.game.enter_world("village_house_2", (12, 12))
        elif near(self.LOGAN, 1.4):
            if daytime.shops_open(self):
                self._interact_logan()
            else:
                self.show_dialogue(["로건의 노점이 비어 있다. 팻말이 걸려 있다: 「해가 뜨면 다시 엽니다 - 로건」",
                                    "(여관 「졸린 곰」에서 하룻밤 묵으면 아침이 됩니다)"])
        elif any(near(place["door"], 1.2) for place in self.DISTRICT.values()):
            place = min(self.DISTRICT.values(), key=lambda p: (p["door"][0] - x) ** 2 + (p["door"][1] - y) ** 2)
            if place["world"] in daytime.CLOSED_AT_NIGHT and not daytime.shops_open(self):
                self.show_dialogue([f"{place['title']}: 문이 잠겨 있다. 아침에 다시 오자.",
                                    "(여관 「졸린 곰」은 밤에도 열려 있습니다)"])
            else:
                self.game.enter_world(place["world"], (12, 12))
        elif any(near(resident["pos"], 1.2) for resident in self._residents().values()):
            residents = self._residents()
            name = min(residents, key=lambda key: (residents[key]["pos"][0] - x) ** 2
                       + (residents[key]["pos"][1] - y) ** 2)
            if name == "tomi" and self.sub_quests["sq_tomi"]["status"] != "COMPLETED":
                self._offer_sidequest("sq_tomi")
            elif name == "angler":
                self._interact_angler()
            else:
                self.show_dialogue(self.RESIDENTS[name]["lines"])
        elif any(near(gate) for gate in self.FIELD_GATES.values()):
            route_id, gate = min(self.FIELD_GATES.items(),
                                 key=lambda item: (item[1][0] - x) ** 2 + (item[1][1] - y) ** 2)
            spawn = FIELD_ROUTES[route_id]["village_spawn"] if route_id in FIELD_ROUTES else self.SHRINE_SPAWN
            self.game.enter_world(route_id, spawn)
        elif near(self.CHIEF):
            self.game.enter_world("village_chief_house", (12, 12))
        elif near(self.FOUNTAIN, 1.2):
            if self.quest_flags["final_boss"]:
                self.show_dialogue([
                    "별빛 분수가 다시 안전한 빛을 내뿜는다.",
                    "그날의 축제를 다시 떠올려 본다...",
                ], action="epilogue")
            elif self.quest_flags["star_sword_awakened"]:
                self.show_dialogue([
                    "\ud558\ud558\ud558! \uc218\uace0\ud588\ub2e4, \uc560\uc1a1\uc774. \ub124\uac00 \ubaa8\uc544\uc900 \ub124 \uac1c\uc758 \uc778\uc7a5, \ub9c8\uc655\ub2d8\uaed8 \ubc14\uce58\ub3c4\ub85d \ud558\uc9c0!",
                    "\ud751\uae30\uc0ac \ub9d0\ud3ec\uc2a4\uac00 \ubcc4\ube5b \ubd84\uc218 \uc55e\uc5d0 \ubaa8\uc2b5\uc744 \ub4dc\ub7ec\ub0c8\ub2e4!",
                ], action="final_boss")
            elif self.check_fountain_awakening():
                self.show_dialogue([
                    "\ub124 \uc778\uc7a5\uc774 \ubd84\uc218\uc5d0 \ubaa8\uc774\uc790 \ubcc4\ube5b\uc758 \uac80\uc774 \uae68\uc5b4\ub0ac\ub2e4!",
                    "\uac80\uc744 \ub4e4\uace0 \ub2e4\uc2dc \ubd84\uc218\ub85c \uc640\uc11c \ub9c8\uc655\uad70\uc744 \ub9c9\uc544\ub77c!",
                ])
            else:
                self.show_dialogue(["\ubd84\uc218\uc758 \ube5b\uc774 \uc57d\ud574\uc84c\ub2e4. \ub3d9\u00b7\uc11c\u00b7\ub0a8\u00b7\ubd81 \ub124 \uc81c\ub2e8\uc758 \uc778\uc7a5\uc744 \ubaa8\ub450 \ubaa8\uc544\uc57c \ud55c\ub2e4."])
        elif near(self.VILLAGER):
            if self.sub_quests["sq_wolf_hunt"]["status"] != "COMPLETED":
                self._offer_sidequest("sq_wolf_hunt")
            elif daytime.is_night(self):
                self.show_dialogue(self.VILLAGER_NIGHT)
            elif self.quest_flags["final_boss"]:
                self.show_dialogue(["광장 주민: 수호 기사님! 아이들이 모두 기사님 흉내를 내며 놀아요."])
            else:
                self.show_dialogue(["광장 주민: 동쪽 숲길이 가장 순해요. 서쪽 협곡과 남쪽 화산은 조심하세요.",
                                    "지치면 마르타 할머니 오두막 침대에서 쉬어 가세요. 공짜랍니다!"])
        elif self.try_fishing():
            pass
        else:
            self.message = "\uc8fc\ubcc0\uc5d0\ub294 \uc0c1\ud638\uc791\uc6a9\ud560 \ub300\uc0c1\uc774 \uc5c6\uc2b5\ub2c8\ub2e4."

    def _interact_plot(self, index):
        """Mira's garden: sow an empty plot, pick a ripe one, otherwise water the whole garden."""
        plot = self.garden[index]
        if plot["crop"] is None:
            from scenes.garden_scene import GardenScene
            self.sfx("cursor")
            self.game.scene = GardenScene(self.game, self, index)
            return
        if garden.is_ripe(plot):
            self.message = garden.harvest(self, index)
            self.sfx("chest")
        else:
            self.message = f"{garden.water(self)}  ({garden.status_text(plot, daytime.is_raining(self))})"
            self.sfx("heal" if plot["watered"] else "cursor")
        self.game.save_game()

    def _interact_angler(self):
        """Bram's requests come one after another; small talk once all three are done."""
        from gameplay.quests import ANGLER_CHAIN
        pending = next((q for q in ANGLER_CHAIN if self.sub_quests[q]["status"] != "COMPLETED"), None)
        contest_open = self.sub_quests[ANGLER_CHAIN[0]]["status"] == "COMPLETED"
        if pending and (self.quest_due(pending) or not contest_open):
            self._offer_sidequest(pending)
        elif daytime.is_night(self):  # a word about night fishing, then the contest
            self.show_dialogue(self.RESIDENTS["angler"]["night_lines"], action="angler_contest")
        else:
            self._offer_contest()

    def _offer_contest(self):
        """Bram's contest: pay the fee, five casts at the pond against three rivals."""
        from gameplay.contest import CASTS, ENTRY_FEE, RIVALS, prize_text
        from scenes.confirm_scene import ConfirmScene
        from scenes.fishing_scene import FishingScene

        def enter():
            if self.gold < ENTRY_FEE:
                self.show_dialogue([f"낚시꾼 브람: 참가비 {ENTRY_FEE}G가 모자라구먼. 다음에 오게."])
                return
            self.gold -= ENTRY_FEE
            self.game.scene, self.game.scene_name = FishingScene(self.game, self, contest=True), "fishing"

        rivals = " · ".join(rival["name"] for rival in RIVALS)
        record = f"내 최고 기록 {self.contest_best}점 · 우승 {self.contest_wins}회" if self.contest_best else "아직 참가한 적 없음"
        self.game.scene = ConfirmScene(self.game, self, f"낚시 대회에 나갈까요? (참가비 {ENTRY_FEE}G)",
                                       [f"찌를 {CASTS}번 던져 낚은 물고기 값의 합으로 겨룹니다. (물고기는 놓아줌)",
                                        f"상대: {rivals}",
                                        f"1등 {prize_text(1)} · 2등 {prize_text(2)} · 3등 {prize_text(3)}",
                                        record], enter)
        self.game.scene_name = "confirm"

    def _residents(self):
        """Residents at their usual spots; Tomi is away while the opening has him at the chief's."""
        if self.intro or daytime.is_night(self):  # at night Tomi has gone home to bed
            return {key: r for key, r in self.RESIDENTS.items() if key != "tomi"}
        return self.RESIDENTS

    def _interact_logan(self):
        ore = self.sub_quests["sq_magma_ore"]
        cleared_any = any(self.quest_flags[key] for key in SHRINES)
        # Logan only asks once the hero has proven themselves at a shrine; until then he just sells.
        offer = ore["status"] == "NOT_STARTED" and cleared_any
        report = ore["status"] == "IN_PROGRESS" and ore["progress"] >= ore["target"]
        if offer or report:
            self._offer_sidequest("sq_magma_ore")
            return
        cleared = sum(self.quest_flags[key] for key in SHRINES)
        if self.quest_flags["final_boss"]:
            advice = "별빛의 검이라니... 대장장이 평생 이런 검은 처음 보네. 뭐든 골라 보게!"
        elif self.quest_flags["star_sword_awakened"] or cleared == len(SHRINES):
            advice = "흑기사와 싸우기 전에 고급 회복약을 넉넉히 챙기게. 녀석의 암흑 베기는 아프다네."
        elif cleared:
            advice = "바위 골렘은 단단하니 좋은 무기를, 화염 리자드맨은 화력이 세니 갑옷을 챙기게."
        else:
            advice = "처음이라면 동쪽 숲길부터 가 보게. 슬라임 정도는 녹슨 검으로도 충분하지."
        lines = ["어서 오게! 잡화상 로건일세.", advice]
        goods = self.fish_bag or self.ingredients or self.crop_bag
        if goods:
            lines.insert(1, "오, 쓸 만한 재료를 들고 왔군! 팔 생각이면 내가 사 주지.")
        self.show_dialogue(lines, action="logan_fish" if goods else "open_shop")

    def _offer_fish_sale(self):
        """Logan asks before buying the catch and the loot: anything kept can go to Rosa's kitchen."""
        from gameplay.fishing import sale_value as fish_value
        from gameplay.ingredients import sale_value as ingredient_value
        from scenes.confirm_scene import ConfirmScene

        fish, items = sum(self.fish_bag.values()), sum(self.ingredients.values())
        crops = sum(self.crop_bag.values())
        earned = fish_value(self.fish_bag) + ingredient_value(self.ingredients) + garden.sale_value(self.crop_bag)
        what = " · ".join(part for part in ((f"물고기 {fish}마리" if fish else ""),
                                            (f"재료 {items}개" if items else ""),
                                            (f"작물 {crops}개" if crops else "")) if part)

        def sell():
            self.gold += earned
            self.fish_bag.clear()
            self.ingredients.clear()
            self.crop_bag.clear()
            self.sfx("coin")
            self.game.save_game()
            self.game.open_shop("logan")

        self.game.scene = ConfirmScene(self.game, self, f"{what}를 {earned}G에 팔까요?",
                                       ["팔지 않은 생선·재료·작물은 여관 로사에게 가져가 요리할 수 있습니다.",
                                        "어느 쪽이든 고르고 나면 상점이 열립니다."],
                                       sell, on_no=lambda: self.game.open_shop("logan"))
        self.game.scene_name = "confirm"

    @staticmethod
    def _draw_shingles(surface, points, bounds, colors):
        pygame.draw.polygon(surface, colors[0], points)
        pygame.draw.polygon(surface, OUTLINE, points, 3)
        left, top, width, height = bounds
        for row in range(9, height - 4, 10):
            half = width * (row / height) / 2
            center = left + width / 2
            pygame.draw.line(surface, colors[1], (round(center - half), top + row),
                             (round(center + half), top + row), 2)
            step = 11
            for index, px in enumerate(range(round(center - half + 4), round(center + half), step)):
                offset = 5 if (row // 10) % 2 else 0
                pygame.draw.line(surface, colors[2], (px + offset, top + row - 7),
                                 (px + offset, top + row - 1), 1)

    @staticmethod
    def _draw_window(surface, rect, flower_box=False):
        pygame.draw.rect(surface, OUTLINE, rect.inflate(6, 6))
        pygame.draw.rect(surface, (93, 151, 163), rect)
        pygame.draw.rect(surface, (211, 177, 115), rect, 3)
        pygame.draw.line(surface, (235, 205, 150), rect.midtop, rect.midbottom, 2)
        pygame.draw.line(surface, (235, 205, 150), rect.midleft, rect.midright, 2)
        if flower_box:
            box = pygame.Rect(rect.x - 2, rect.bottom + 2, rect.width + 4, 6)
            pygame.draw.rect(surface, (105, 60, 39), box)
            pygame.draw.line(surface, (74, 112, 55), (box.x + 5, box.y), (box.x + 7, box.y - 5), 2)
            pygame.draw.line(surface, (177, 76, 63), (box.centerx, box.y), (box.centerx + 2, box.y - 5), 2)
            pygame.draw.line(surface, (237, 187, 92), (box.right - 5, box.y), (box.right - 7, box.y - 4), 2)

    def _draw_sign(self, surface, place):
        """A hanging wooden sign with a little picture of what is sold or offered."""
        t = TILE_SIZE
        bx, by, bw, _bh = place["footprint"]
        x, y = (bx + bw) * t - 4, by * t + 70
        pygame.draw.line(surface, OUTLINE, (x - 4, y - 10), (x + 22, y - 10), 3)
        board = pygame.Rect(x, y - 6, 22, 18)
        pygame.draw.rect(surface, OUTLINE, board.inflate(2, 2))
        pygame.draw.rect(surface, (196, 150, 96), board)
        cx, cy = board.center
        kind = place["sign"]
        if kind == "bed":
            pygame.draw.rect(surface, (120, 70, 50), (cx - 7, cy, 14, 4))
            pygame.draw.rect(surface, (240, 236, 220), (cx - 6, cy - 3, 5, 3))
        elif kind == "anvil":
            pygame.draw.rect(surface, (70, 72, 80), (cx - 7, cy - 3, 14, 4))
            pygame.draw.rect(surface, (70, 72, 80), (cx - 3, cy + 1, 6, 4))
        elif kind == "book":
            pygame.draw.rect(surface, (60, 80, 150), (cx - 7, cy - 5, 14, 10))
            pygame.draw.line(surface, (236, 226, 200), (cx, cy - 5), (cx, cy + 4), 2)
        else:  # flask
            pygame.draw.circle(surface, (110, 220, 150), (cx, cy + 2), 5)
            pygame.draw.rect(surface, (220, 236, 240), (cx - 2, cy - 6, 4, 5))

    @staticmethod
    def _house_rect(key):
        """Where a house's picture lands: its painted canvas, scaled to 80% about the centre."""
        tile_x, tile_y = PLACES[key]
        bounds = pygame.Rect(tile_x * TILE_SIZE - 10, tile_y * TILE_SIZE - 10,
                             HOUSE_STYLES[key]["width"] * TILE_SIZE + 24, 214)
        size = (round(bounds.width * 0.8), round(bounds.height * 0.8))
        return pygame.Rect(round(bounds.centerx - size[0] / 2), round(bounds.centery - size[1] / 2), *size)

    def _draw_house(self, surface, key):
        """Paint one building from its parts (utils.house_art) and scale it down to 80%."""
        style = HOUSE_STYLES[key]
        layer = pygame.Surface((style["width"] * TILE_SIZE + 24, 214), pygame.SRCALPHA)
        paint_house(layer, 10, 10, style)
        target = self._house_rect(key)
        surface.blit(pygame.transform.smoothscale(layer, target.size), target)
    def road_tiles(self):
        road = {(15, y) for y in range(9, 18)}                     # plaza: chief's door down past the fountain
        road.update((x, 10) for x in range(0, 13))                  # west road to the west gate
        road.update({(13, 11), (14, 11), (16, 11), (17, 11), (18, 11)})
        road.update((x, 10) for x in range(19, self.COLS))          # east road to the east gate
        road.update((10, y) for y in range(3, 12))                  # north-west lane up to the shrine path
        road.update((x, 3) for x in range(10, 16))
        road.update((15, y) for y in range(0, 3))
        road.update({(21, 11), (21, 12), (21, 13), (22, 13)})        # round Logan's stall
        road.add(self.HOUSE_EXITS["village_house_1"])                # Marta's step
        inn_x, inn_y = self.DISTRICT["inn"]["door"]
        road.update((inn_x, y) for y in range(inn_y + 1, 10))       # inn porch down to the road
        smithy_x, smithy_y = self.DISTRICT["smithy"]["door"]
        road.update((36, y) for y in range(11, smithy_y + 2))       # smithy side lane
        road.update((x, smithy_y + 1) for x in range(37, smithy_x + 1))
        road.update((15, y) for y in range(18, self.ROWS))          # south road to the south gate
        road.update((x, 18) for x in range(9, 24))
        lib_x, lib_y = self.DISTRICT["library"]["door"]
        road.update((lib_x, y) for y in range(lib_y + 1, 27))
        road.update((x, 27) for x in range(3, 40))                  # south high street
        return road
    def ground_decals(self):
        """Walkable, purely visual ground details: flowers and pebbles off the road."""
        if self._decals is None:
            road = self.road_tiles()
            blocked = (self.walls | road | set(self.trees) | self.water | self.solid_npcs
                       | {self.FOUNTAIN, self.VILLAGER, self.LOGAN})
            decals = {}
            for y in range(1, self.ROWS - 1):
                for x in range(1, self.COLS - 1):
                    if (x, y) in blocked:
                        continue
                    roll = tile_noise(x, y, 51)
                    if roll < 0.08:
                        decals[(x, y)] = "flower_patch" if roll < 0.04 else "flower_patch_1"
                    elif roll < 0.11:
                        decals[(x, y)] = "pebbles"
            self._decals = decals
        return self._decals

    def _draw_border(self, surface, x, y, rect):
        if y in (0, self.ROWS - 1):
            surface.blit(sprite("fence", (TILE_SIZE, TILE_SIZE)), rect)
        else:
            surface.blit(sprite("fence_v", (TILE_SIZE, TILE_SIZE)), rect)

    def _draw_shadow(self, surface, center_x, bottom_y, width=26):
        surface.blit(sprite("shadow", (width, 10)), (round(center_x - width / 2), round(bottom_y - 7)))

    def _mask(self, tiles, x, y):
        return ((1 if (x, y - 1) in tiles else 0) | (2 if (x + 1, y) in tiles else 0)
                | (4 if (x, y + 1) in tiles else 0) | (8 if (x - 1, y) in tiles else 0)
                | (16 if (x + 1, y - 1) in tiles else 0) | (32 if (x + 1, y + 1) in tiles else 0)
                | (64 if (x - 1, y + 1) in tiles else 0) | (128 if (x - 1, y - 1) in tiles else 0))

    def _paint_static(self):
        """Everything that never moves, painted once into a map-sized layer."""
        t = TILE_SIZE
        layer = pygame.Surface((self.COLS * t, self.ROWS * t))
        road, decals = self.road_tiles(), self.ground_decals()
        for y in range(self.ROWS):
            for x in range(self.COLS):
                rect = pygame.Rect(x * t, y * t, t, t)
                layer.blit(sprite(self.ground_tile(x, y), (t, t)), rect)
                if (x, y) in self.water:
                    layer.blit(sprite(f"water_edge_{self._mask(self.water, x, y)}_{(x + y) % 2}", (t, t)), rect)
                elif (x, y) in road:
                    layer.blit(sprite(f"trail_{self._mask(road, x, y)}_{(x + y) % 3}", (t, t)), rect)
                elif (x, y) in self.GARDEN:
                    layer.blit(sprite("crops", (t, t)), rect)
                elif (x, y) in decals:
                    layer.blit(sprite(decals[(x, y)], (t, t)), rect)
                if (x in (0, self.COLS - 1) or y in (0, self.ROWS - 1)) and (x, y) not in road:
                    self._draw_border(layer, x, y, rect)
        for tx, ty in sorted(self.trees, key=lambda p: p[1]):
            layer.blit(sprite(self.tree_kind((tx, ty)), (48, 64)), (tx * t - 8, ty * t - 32))
        # The plaza buildings keep their hand-painted core coordinates.
        ox, oy = self.CORE_OFFSET
        for key in sorted(PLACES, key=lambda k: PLACES[k][1]):
            self._draw_house(layer, key)
        for place in self.DISTRICT.values():
            self._draw_sign(layer, place)
        core = layer.subsurface(pygame.Rect(ox * t, oy * t, 25 * t, 16 * t))
        self._draw_chief_house(core)
        self._draw_logan_stall(core)
        fx, fy = self.FOUNTAIN
        self._draw_shadow(layer, fx * t + t / 2, (fy + 1) * t, 40)
        layer.blit(sprite("star_fountain", (48, 64)), (fx * t - 8, fy * t - 32))
        for gx, gy in self.FIELD_GATES.values():
            draw_x = min(max(gx, 1), self.COLS - 2)
            draw_y = min(max(gy, 1), self.ROWS - 1)
            layer.blit(sprite("gate_arch", (48, 64)), (draw_x * t - 8, draw_y * t - 32))
        return layer

    def draw(self, surface):
        t = TILE_SIZE
        if self._static is None:
            self._static = self._paint_static()
        cam_x, cam_y = (round(v) for v in self._camera())
        surface.fill((0, 0, 0), (0, 0, WIDTH, self.VIEW_HEIGHT))
        surface.blit(self._static, (0, 0), pygame.Rect(cam_x, cam_y, WIDTH, self.VIEW_HEIGHT))
        self._draw_garden(surface, cam_x, cam_y)
        people = [(self.VILLAGER, "townsfolk")]
        if daytime.shops_open(self):  # Logan packs up at night
            people.append((self.LOGAN, "shopkeeper"))
        people += [(resident["pos"], resident["sprite"]) for resident in self._residents().values()]
        if self.intro:
            people.append((self.intro.tomi, "child"))
        for position, sprite_name in people:
            sx, sy = round(position[0] * t - cam_x), round(position[1] * t - cam_y)
            self._draw_shadow(surface, sx + t / 2, sy + t)
            hop = 0
            if self.intro and position is self.intro.tomi:
                hop = round(abs(math.sin(self.portal_clock * 14)) * 4) if self.intro.walking else 0
                if self.intro.phase == "wait":  # bounce on the spot to catch the eye
                    hop = round(max(0.0, math.sin(self.portal_clock * 6)) * 3)
            surface.blit(npc_sprite(sprite_name, NPC_SIZE, self.portal_clock, round(position[0])),
                         (sx, sy - 16 - hop))
        px = round(self.player["x"] * t + t / 2) - cam_x
        py = round((self.player["y"] + 1) * t) - cam_y
        self._draw_shadow(surface, px, py)
        surface.blit(hero_sprite(self.weapon, self.armor, (t, t + 16),
                                 self.facing, walk_frame(self.walk_clock)),
                     (px - t // 2, py - t - 16))
        for tx, ty in self.trees:
            if self.player["y"] < ty <= self.player["y"] + 1.2:
                surface.blit(sprite(self.tree_kind((tx, ty)), (48, 64)), (tx * t - 8 - cam_x, ty * t - 32 - cam_y))
        if self.intro and self.intro.phase in ("lead", "wait"):
            self._draw_door_beacon(surface, cam_x, cam_y)
        if self.intro and self.intro.fade > 0:
            veil = pygame.Surface((WIDTH, self.VIEW_HEIGHT), pygame.SRCALPHA)
            veil.fill((0, 0, 0, round(255 * self.intro.fade)))
            surface.blit(veil, (0, 0))
        self._draw_sky(surface)
        self._draw_dialogue(surface)
        self._draw_hud(surface)

    def _draw_garden(self, surface, cam_x, cam_y):
        """The hero's plots in Mira's garden: wet or dry soil, the crop's stage, hints over each plot."""
        from utils.garden_art import draw_ripe_sparkle, draw_thirsty, plot_tile
        t = TILE_SIZE
        raining = daytime.is_raining(self)
        for (gx, gy), plot in zip(garden.PLOTS, self.garden):
            rect = pygame.Rect(gx * t - cam_x, gy * t - cam_y, t, t)
            if not rect.colliderect((0, 0, WIDTH, self.VIEW_HEIGHT)):
                continue
            surface.blit(plot_tile(plot["crop"], garden.stage(plot), plot["watered"] or raining, t), rect)
            if garden.is_ripe(plot):
                draw_ripe_sparkle(surface, rect, self.portal_clock)
        thirsty = any(p["crop"] and not garden.is_ripe(p) and not p["watered"] for p in self.garden)
        if thirsty and not raining:  # one drop over the garden: it still needs today's water
            mx, my = garden.PLOTS[1]
            draw_thirsty(surface, pygame.Rect(mx * t - cam_x, my * t - cam_y, t, t), self.portal_clock)

    def _draw_door_beacon(self, surface, cam_x, cam_y):
        """A bobbing "!" bubble over the chief's door while Tomi is leading the way."""
        t = TILE_SIZE
        bob = round(math.sin(self.portal_clock * 4) * 3)
        cx = round(self.CHIEF[0] * t + t / 2 - cam_x)
        top = round(self.CHIEF[1] * t - 34 - cam_y + bob)
        bubble = pygame.Rect(cx - 9, top, 18, 22)
        pygame.draw.rect(surface, OUTLINE, bubble.inflate(4, 4), border_radius=7)
        pygame.draw.rect(surface, (255, 236, 160), bubble, border_radius=6)
        pygame.draw.polygon(surface, OUTLINE, [(cx - 4, bubble.bottom + 1), (cx + 4, bubble.bottom + 1), (cx, bubble.bottom + 7)])
        pygame.draw.rect(surface, (200, 72, 52), (cx - 2, top + 4, 4, 9))
        pygame.draw.rect(surface, (200, 72, 52), (cx - 2, top + 15, 4, 3))

    def _draw_chief_house(self, surface):
        """Paint the chief's hall: steep red tile roof, half-timbered gable, striped awning and planters."""
        left, right = 8 * TILE_SIZE, 17 * TILE_SIZE
        cx = (left + right) // 2
        ground = 7 * TILE_SIZE  # The door tile (12, 7) sits just below the front step.
        eaves = ground - 78
        outline = OUTLINE
        roof_base, roof_line, roof_seam, roof_eave = ROOFS["chief"]

        # Chimney behind the left roof slope.
        pygame.draw.rect(surface, outline, (left + 42, eaves - 66, 26, 52))
        pygame.draw.rect(surface, (128, 98, 82), (left + 46, eaves - 62, 18, 46))
        for brick_y in range(eaves - 56, eaves - 18, 10):
            pygame.draw.line(surface, (88, 66, 56), (left + 46, brick_y), (left + 63, brick_y), 2)

        # Stone foundation and plastered ground floor framed by dark timber.
        pygame.draw.rect(surface, (70, 60, 54), (left + 10, ground - 22, right - left - 20, 22))
        for index, stone_x in enumerate(range(left + 12, right - 14, 17)):
            pygame.draw.rect(surface, (138, 124, 108) if index % 2 else (118, 106, 94),
                             (stone_x, ground - 19 + (index % 2) * 2, 14, 7))
            pygame.draw.rect(surface, (108, 97, 86), (stone_x + 6, ground - 9, 13, 6))
        wall = pygame.Rect(left + 16, eaves - 4, right - left - 32, ground - 22 - eaves + 4)
        pygame.draw.rect(surface, outline, wall.inflate(6, 2))
        pygame.draw.rect(surface, (214, 199, 168), wall)
        for beam_x in (wall.left + 4, wall.left + 64, wall.right - 70, wall.right - 10):
            pygame.draw.rect(surface, (92, 60, 43), (beam_x, wall.top, 6, wall.height))
        pygame.draw.rect(surface, (92, 60, 43), (wall.left, wall.top + 4, wall.width, 6))
        for wx in (wall.left + 20, wall.right - 54):
            self._draw_window(surface, pygame.Rect(wx, wall.top + 18, 28, 24), flower_box=True)

        # Wide main roof: a trapezoid of red-brown shingles with a bright eave line.
        ridge = eaves - 60
        roof = [(left - 6, eaves + 6), (left + 54, ridge), (right - 54, ridge), (right + 6, eaves + 6)]
        pygame.draw.polygon(surface, roof_base, roof)
        for row, ry in enumerate(range(ridge + 8, eaves + 4, 9)):
            t = (ry - ridge) / (eaves + 6 - ridge)
            x0, x1 = left + 54 - 60 * t, right - 54 + 60 * t
            pygame.draw.line(surface, roof_line, (round(x0), ry), (round(x1), ry), 2)
            for sx in range(round(x0) + (6 if row % 2 else 0), round(x1), 12):
                pygame.draw.line(surface, roof_seam, (sx, ry - 7), (sx, ry - 1), 1)
        pygame.draw.polygon(surface, outline, roof, 3)
        pygame.draw.line(surface, roof_eave, (left - 2, eaves + 4), (right + 2, eaves + 4), 3)

        # Front cross gable rising above the ridge, with a half-timbered plaster face.
        apex_y = ridge - 22
        gable = [(cx - 76, eaves + 14), (cx, apex_y), (cx + 76, eaves + 14)]
        face = [(cx - 50, eaves + 2), (cx, apex_y + 26), (cx + 50, eaves + 2)]
        self._draw_shingles(surface, gable, (cx - 76, apex_y, 152, eaves + 14 - apex_y),
                            (roof_base, roof_line, roof_seam))
        pygame.draw.polygon(surface, (226, 212, 182), face)
        pygame.draw.polygon(surface, (92, 60, 43), face, 4)
        pygame.draw.line(surface, (92, 60, 43), (cx, apex_y + 28), (cx, eaves + 2), 4)
        pygame.draw.line(surface, (92, 60, 43), (cx - 30, eaves + 2), (cx, apex_y + 44), 3)
        pygame.draw.line(surface, (92, 60, 43), (cx + 30, eaves + 2), (cx, apex_y + 44), 3)
        self._draw_window(surface, pygame.Rect(cx - 9, apex_y + 50, 18, 16))

        # Hanging vines spilling over the eaves.
        for vx in (left + 22, left + 40, right - 44, right - 26):
            for step in range(4):
                pygame.draw.circle(surface, (64, 108, 58) if step % 2 else (86, 136, 70),
                                   (vx + (step % 2) * 3, eaves + 8 + step * 5), 5)
            pygame.draw.circle(surface, (214, 96, 104), (vx + 2, eaves + 12), 2)

        # Dark recessed door under a white-and-grey striped awning.
        door = pygame.Rect(cx - 18, ground - 62, 36, 42)
        pygame.draw.rect(surface, outline, door.inflate(10, 6))
        pygame.draw.rect(surface, (62, 44, 40), door)
        pygame.draw.rect(surface, (98, 66, 48), door.inflate(-8, -6))
        pygame.draw.line(surface, (62, 44, 40), (cx, door.top + 3), (cx, door.bottom - 3), 2)
        pygame.draw.circle(surface, self.game.colors["gold"], (cx + 10, door.centery + 2), 2)
        awning_top, awning_bottom = door.top - 22, door.top - 4
        stripes = 8
        for index in range(stripes):
            tx0 = cx - 34 + index * 68 / stripes
            bx0 = cx - 42 + index * 84 / stripes
            poly = [(tx0, awning_top), (tx0 + 68 / stripes, awning_top),
                    (bx0 + 84 / stripes, awning_bottom), (bx0, awning_bottom)]
            pygame.draw.polygon(surface, (236, 232, 220) if index % 2 == 0 else (150, 154, 156), poly)
            pygame.draw.circle(surface, (236, 232, 220) if index % 2 == 0 else (150, 154, 156),
                               (round(bx0 + 42 / stripes), awning_bottom), round(42 / stripes))
        pygame.draw.line(surface, outline, (cx - 35, awning_top), (cx + 35, awning_top), 2)

        # Wooden steps, planters and a lantern flank the entrance.
        pygame.draw.rect(surface, (88, 58, 40), (cx - 26, ground - 20, 52, 10))
        pygame.draw.rect(surface, (128, 86, 54), (cx - 24, ground - 19, 48, 4))
        pygame.draw.rect(surface, (88, 58, 40), (cx - 30, ground - 10, 60, 10))
        pygame.draw.rect(surface, (128, 86, 54), (cx - 28, ground - 9, 56, 4))
        for px in (cx - 54, cx + 40):
            pygame.draw.rect(surface, (96, 62, 44), (px, ground - 18, 16, 16))
            for bx, by, color in ((3, -20, (70, 120, 62)), (11, -22, (88, 140, 72)), (7, -27, (70, 120, 62))):
                pygame.draw.circle(surface, color, (px + bx, ground + by), 7)
            for fx, fy, color in ((4, -24, (235, 194, 88)), (11, -28, (214, 96, 104)), (8, -18, (238, 230, 210))):
                pygame.draw.circle(surface, color, (px + fx, ground + fy), 2)
        lamp_x = cx + 62
        pygame.draw.line(surface, (46, 40, 38), (lamp_x, ground - 2), (lamp_x, ground - 46), 3)
        pygame.draw.rect(surface, (46, 40, 38), (lamp_x - 6, ground - 56, 12, 12))
        pygame.draw.rect(surface, (247, 205, 112), (lamp_x - 3, ground - 53, 6, 7))

    def _draw_logan_stall(self, surface):
        """Logan's open-air stall: crates of goods beside him and a striped canopy overhead."""
        t = TILE_SIZE
        left, right = 15 * t - 2, 18 * t + 2
        top = 10 * t - 26
        for post_x in (left + 4, right - 8):
            pygame.draw.rect(surface, (74, 50, 36), (post_x, top, 5, t + 30))
        ox, oy = self.CORE_OFFSET
        for cx, cy in ((x - ox, y - oy) for x, y in self.LOGAN_CRATES):
            box = pygame.Rect(cx * t + 2, cy * t + 8, t - 4, t - 8)
            pygame.draw.rect(surface, OUTLINE, box.inflate(2, 2))
            pygame.draw.rect(surface, (152, 102, 60), box)
            pygame.draw.line(surface, (104, 68, 44), box.topleft, box.bottomright, 2)
            pygame.draw.line(surface, (104, 68, 44), box.topright, box.bottomleft, 2)
        sword_x = 17 * t + 8
        pygame.draw.line(surface, (196, 204, 206), (sword_x, 10 * t - 8), (sword_x + 14, 10 * t + 10), 3)
        pygame.draw.line(surface, (150, 108, 60), (sword_x - 2, 10 * t + 4), (sword_x + 6, 10 * t - 2), 3)
        for index, color in enumerate(((206, 62, 62), (74, 120, 214), (206, 62, 62))):
            pygame.draw.rect(surface, (52, 46, 44), (15 * t + 6 + index * 8, 10 * t + 1, 7, 9))
            pygame.draw.rect(surface, color, (15 * t + 7 + index * 8, 10 * t + 4, 5, 5))
        stripes = 8
        width = (right - left) / stripes
        for index in range(stripes):
            x0 = left + index * width
            color = ROOFS["chief"][1] if index % 2 == 0 else (240, 228, 200)
            pygame.draw.polygon(surface, color, [(x0 + 4, top - 14), (x0 + width + 4, top - 14),
                                                 (x0 + width, top + 4), (x0, top + 4)])
            pygame.draw.circle(surface, color, (round(x0 + width / 2), top + 4), round(width / 2))
        pygame.draw.line(surface, OUTLINE, (left + 4, top - 14), (right + 4, top - 14), 2)
