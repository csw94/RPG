"""Scrolling top-down overworld with continuous movement and tile collision."""

import math
import random

import pygame

from scenes.base_scene import BaseScene
from settings import HEIGHT, TILE_SIZE, WIDTH
from utils import ui
from gameplay.save_migration import LAYOUT_VERSION
from utils.pixel_art import NPC_SIZE, hero_sprite, walk_frame, sprite, tile_noise, npc_sprite
from gameplay.enemies import ENEMIES
from gameplay import daytime
from gameplay.equipment import ACCESSORIES, ARMORS, CONSUMABLES, WEAPONS
from gameplay.difficulty import DIFFICULTIES, difficulty_of
from gameplay.quests import QUESTS, kill_quests
from gameplay.world_data import FIELD_ROUTES, SHRINES




# Dialogue typing speed in characters per second (None = whole line at once).
TEXT_SPEEDS = {"slow": 24, "normal": 60, "fast": 120, "instant": None}
ACTION_KEYS = (pygame.K_SPACE, pygame.K_RETURN, pygame.K_z)


class FieldScene(BaseScene):
    # The overworld is larger than the view; town and dungeon scenes override these.
    COLS, ROWS = 52, 31
    VIEW_HEIGHT = 512
    PLAYER_RADIUS = 0.25
    NPC_RADIUS = 0.70
    WALK_SPEED = 5.4  # map tiles per second

    def __init__(self, game, state=None):
        super().__init__(game)
        state = state or {}
        self.world = state.get("world", "field")
        self.route_data = FIELD_ROUTES.get(self.world)
        # One wandering NPC per route: Toby in the canyon, the hunter in the highlands.
        npc = (self.route_data or {}).get("npc")
        if not npc and self.route_data and self.route_data.get("toby"):
            npc = {"pos": self.route_data["toby"], "sprite": "merchant", "quest": "sq_goblin_hunt"}
        self.field_npc = npc
        self.toby_position = npc["pos"] if npc else ((7, 12) if self.world == "field" else None)
        self.player = {"x": float(state.get("x", 2)), "y": float(state.get("y", 2))}
        self.hp = int(state.get("hp", 100))
        self.max_hp = int(state.get("max_hp", 100))
        self.mp = int(state.get("mp", 10))
        self.max_mp = int(state.get("max_mp", 10))
        self.level = int(state.get("level", 1))
        self.xp = int(state.get("xp", 0))
        self.play_time = float(state.get("play_time", 0))
        self.cycle = max(1, int(state.get("cycle", 1)))  # new game plus round
        self.autosave_flash = 0.0  # seconds left to show the "자동 저장됨" notice
        from gameplay.achievements import ACHIEVEMENTS
        self.achievements = {a for a in state.get("achievements", ()) if a in ACHIEVEMENTS}
        self.achievement_toasts = []  # names waiting to be announced, shown one at a time
        self.toast_clock = 0.0
        self.difficulty = state.get("difficulty") if state.get("difficulty") in DIFFICULTIES else "normal"
        # Bestiary: enemy id -> times defeated (0 = met but not yet beaten).
        self.bestiary = {key: int(value) for key, value in (state.get("bestiary") or {}).items() if key in ENEMIES}
        saved_stats = state.get("stats") or {}
        self.stats = {key: int(saved_stats.get(key, 0)) for key in ("wins", "losses", "flees")}
        self.potions = int(state.get("potions", 0))
        self.high_potions = int(state.get("high_potions", 0))
        from gameplay.library import BOOKS
        self.books_read = {book for book in state.get("books_read", ()) if book in BOOKS}
        # Smithy upgrades: item id -> +level (1-3), kept per item.
        self.upgrades = {key: max(1, min(3, int(value))) for key, value in (state.get("upgrades") or {}).items()
                         if (key in WEAPONS or key in ARMORS) and int(value) > 0}
        # Newer consumables (mana potions, antidotes, elixirs); potions keep their own fields.
        self.items = {key: int(value) for key, value in (state.get("items") or {}).items()
                      if key in CONSUMABLES and "attr" not in CONSUMABLES[key] and int(value) > 0}
        # Fishing: fish carried until Logan buys them, and every fish ever landed.
        from gameplay.fishing import CREEL_CAP, FISH
        self.fish_bag = {key: min(CREEL_CAP, int(value)) for key, value in (state.get("fish_bag") or {}).items()
                         if key in FISH and int(value) > 0}
        self.fish_log = {key: int(value) for key, value in (state.get("fish_log") or {}).items()
                         if key in FISH and int(value) > 0}
        # Ingredients dropped by enemies, kept for Rosa's kitchen (or Logan).
        from gameplay.ingredients import BAG_CAP, INGREDIENTS
        self.ingredients = {key: min(BAG_CAP, int(value)) for key, value in (state.get("ingredients") or {}).items()
                            if key in INGREDIENTS and int(value) > 0}
        self.ingredient_log = {key for key in state.get("ingredient_log", ()) if key in INGREDIENTS}
        # Cooking: the meal now in effect (recipe id, battles left) and every dish ever cooked.
        from gameplay.cooking import RECIPES
        meal = state.get("meal") or {}
        self.meal = ({"id": meal["id"], "battles": int(meal.get("battles", 0))}
                     if meal.get("id") in RECIPES and int(meal.get("battles", 0)) > 0 else None)
        self.recipes_cooked = {key for key in state.get("recipes_cooked", ()) if key in RECIPES}
        self.hour = float(state.get("hour", daytime.START_HOUR)) % 24  # day / night (gameplay/daytime.py)
        self.day = int(state.get("day", 1))
        self.weather = state.get("weather", "clear") if state.get("weather") in daytime.WEATHERS else "clear"
        self.contest_best = int(state.get("contest_best", 0))  # Bram's fishing contest
        self.contest_wins = int(state.get("contest_wins", 0))
        # Mira's garden: the plots, crops carried, and the best quality ever picked of each crop.
        from gameplay import garden
        self.garden = garden.load_plots(state.get("garden"))
        self.crop_bag = garden.load_bag(state.get("crop_bag"))
        self.crop_log = garden.load_log(state.get("crop_log"))
        from gameplay.fish_dex import load_claimed
        self.dex_claimed = load_claimed(state.get("dex_claimed"))  # fish dex pages already paid
        # Recipes Rosa knows; older saves learn whatever their records already allow, silently.
        from gameplay.cooking import learn_recipes
        self.recipes_unlocked = {key for key in state.get("recipes_unlocked", ()) if key in RECIPES}
        learn_recipes(self)
        self.gold = int(state.get("gold", 0))
        self.atk = int(state.get("atk", 15))
        self.defense = int(state.get("defense", state.get("def", 5)))
        self.evasion_bonus = int(state.get("evasion_bonus", 0))
        self.quest_flags = {key: int(value) for key, value in state.get("quest_flags", {}).items()}
        for key in ("prologue_done", *SHRINES, "star_sword_awakened", "final_boss", "abyss_lord"):
            self.quest_flags.setdefault(key, 0)
        quest_targets = {quest_id: quest["target"] for quest_id, quest in QUESTS.items()}
        saved_quests = state.get("sub_quests", {})
        self.sub_quests = {
            quest_id: {"status": saved_quests.get(quest_id, {}).get("status", "NOT_STARTED"),
                       "progress": int(saved_quests.get(quest_id, {}).get("progress", 0)),
                       "target": target}
            for quest_id, target in quest_targets.items()
        }
        self.collected_herbs = {tuple(point) for point in state.get("collected_herbs", ())}
        self.weapon = state.get("weapon", "rusty_sword")
        self.armor = state.get("armor", "traveler_clothes")
        self.owned_weapons = list(state.get("owned_weapons", ["rusty_sword"]))
        self.owned_armors = list(state.get("owned_armors", ["traveler_clothes"]))
        self.accessory = state.get("accessory") if state.get("accessory") in ACCESSORIES else None
        self.owned_accessories = [a for a in state.get("owned_accessories", ()) if a in ACCESSORIES]
        if self.accessory and self.accessory not in self.owned_accessories:
            self.owned_accessories.append(self.accessory)
        self.quest_items = set(state.get("quest_items", ()))
        saved_opened = state.get("opened_by_world", {})
        self.opened_by_world = {
            world: {tuple(position) for position in positions}
            for world, positions in saved_opened.items()
        } if isinstance(saved_opened, dict) else {}
        if not self.opened_by_world and state.get("opened"):
            self.opened_by_world["field"] = {tuple(position) for position in state["opened"]}
        self.opened = self.opened_by_world.setdefault(self.world, set())
        self.message = "WASD \ub610\ub294 \ubc29\ud5a5\ud0a4\ub85c \uc774\ub3d9 \u00b7 \uc2a4\ud398\uc774\uc2a4\ub85c \uc0c1\ud638\uc791\uc6a9"
        self.facing = "down"
        self.walk_clock = 0.0
        self.portal_clock = 0.0
        self.input_locked = False  # a scripted scene (e.g. the opening) holds the hero still
        self.encounter_rate = 0.10
        self.enemy_pool = ("slime", "goblin")
        self.chests = {}
        self.trees = set()
        self.rocks = set()
        self.water = set()
        self.lava = set()
        self.ice = set()  # frozen lakes (Frost Highlands)
        self.bridge = set()
        self.path = set()
        self.solid_npcs = set()
        self.dialogue_lines = []
        self.dialogue_index = 0
        self.dialogue_action = None
        self.pending_dialogue = None
        self.pending_epilogue = False
        self.altar_positions = {}
        self.herb_positions = set()
        self.walls = set()
        self._build_map()
        if self.route_data:
            self.encounter_rate = self.route_data["encounter_rate"]
            self.enemy_pool = self.route_data["enemy_pool"]
            self.herb_positions = set(self.route_data["herbs"])
            self.message = f"{self.route_data['name']} · 제단 입구를 찾아보세요."
            if self.toby_position:
                self.solid_npcs.add(self.toby_position)
                self.walls.discard(self.toby_position)
        safe_spawns = {"field": (2, 2), "village": (15, 15), "dungeon": (3, 14)}
        safe_spawns.update({map_id: data["village_spawn"] for map_id, data in FIELD_ROUTES.items()})
        self.position_recovered = self._restore_player_position(safe_spawns.get(self.world, (2, 2)))
        if self.position_recovered:
            self.message = "\uc800\uc7a5\ub41c \uc704\uce58\uac00 \ub9c9\ud600 \uc788\uc5b4 \uc548\uc804\ud55c \uc7a5\uc18c\ub85c \uc774\ub3d9\ud588\uc2b5\ub2c8\ub2e4."

    def _build_map(self):
        self.walls = {
            (x, y) for x in range(self.COLS) for y in range(self.ROWS)
            if x == 0 or y == 0 or x == self.COLS - 1 or y == self.ROWS - 1
        }
        if self.route_data:
            self._build_route_map()
            return
        if self.world != "field":
            return

        # Hand-laid trails curve between the village gate, clearing and dungeon.
        self._add_path(((2, 2), (5, 3), (8, 5), (11, 5), (12, 3), (12, 1)), 0.9)
        self._add_path(((11, 5), (14, 7), (17, 9), (18, 12), (22, 13), (27, 15), (31, 18), (37, 19)), 1.1)
        self._add_path(((18, 12), (18, 8), (20, 6)), 0.75)
        self._add_path(((22, 13), (22, 17), (25, 20)), 0.8)
        self._add_path(((18, 12), (23, 9), (27, 6), (31, 5)), 0.9)
        self._add_path(((11, 5), (8, 8), (6, 13), (4, 17)), 0.9)
        self._add_path(((22, 17), (22, 21)), 0.9)
        self.altar_positions = {
            "shrine_wind": (31, 5),
            "shrine_earth": (4, 17),
            "shrine_fire": (22, 21),
        }

        # Small lake in the western glade and a winding river on the eastern edge.
        lake = {
            (5, 10), (6, 10), (7, 10), (4, 11), (5, 11), (6, 11), (7, 11), (8, 11),
            (4, 12), (5, 12), (6, 12), (7, 12), (8, 12), (5, 13), (6, 13), (7, 13),
        }
        river = set()
        for y in range(1, self.ROWS - 1):
            center = 34 + round(math.sin(y * 0.43) * 1.4)
            river.update((x, y) for x in range(center - 1, center + 2))
        self.water = (lake | river) - self.path
        self.bridge = {(x, y) for x in range(32, 37) for y in (18, 19)}
        self.water.difference_update(self.bridge)

        # Groves have soft, irregular outlines and leave room around trails and landmarks.
        rng = random.Random(73152)
        groves = (
            (2, 17, 8, 5), (14, 2, 6, 4), (23, 2, 7, 5),
            (27, 7, 5, 5), (36, 3, 3, 6), (2, 21, 5, 2),
            (25, 20, 7, 3), (36, 19, 3, 4), (9, 14, 4, 5),
        )
        landmarks = {(2, 2), (12, 1), (22, 13), (5, 4), (18, 6), (20, 12), (30, 20), *self.altar_positions.values()}
        for gx, gy, gw, gh in groves:
            for y in range(gy, min(gy + gh, self.ROWS - 1)):
                for x in range(gx, min(gx + gw, self.COLS - 1)):
                    if ((x - gx - gw / 2) / max(1, gw / 2)) ** 2 + ((y - gy - gh / 2) / max(1, gh / 2)) ** 2 > 1.25:
                        continue
                    if (x, y) in self.path or (x, y) in self.water or (x, y) in landmarks:
                        continue
                    if rng.random() > 0.76:
                        continue
                    self.trees.add((x, y))

        self.rocks = {(10, 10), (3, 15), (15, 14), (24, 8), (29, 17), (31, 21), (7, 18)}
        self.rocks = {p for p in self.rocks if p not in self.path and p not in self.water and p not in self.trees}
        self.walls.update(self.trees)
        self.walls.update(self.rocks)
        self.walls.update(self.water)
        self.walls.difference_update(self.bridge)
        self.chests = {(5, 4): "potion", (18, 6): "gold", (20, 12): "potion", (30, 20): "high_potion"}

    def _build_route_map(self):
        data = self.route_data
        self._add_path(data["path"], 1.05)
        landmarks = {data["village_portal"], data["dungeon_portal"], *data["herbs"], *data["chests"]}
        if self.toby_position:
            landmarks.add(self.toby_position)
        rng = random.Random({"field_east": 1103, "field_west": 2207, "field_south": 3301,
                             "field_north": 4409}[self.world])
        if data["theme"] == "forest":
            self.water = self._blob(11, 6, 3.2, 1.8, 1) | self._blob(40, 19, 3.4, 1.8, 2)
            self.water -= self.path | landmarks
            for gx, gy, gw, gh in data["groves"]:
                for ty in range(gy, min(gy + gh, self.ROWS - 1)):
                    for tx in range(gx, min(gx + gw, self.COLS - 1)):
                        if ((tx, ty) not in self.path and (tx, ty) not in landmarks
                                and (tx, ty) not in self.water and rng.random() < 0.42):
                            self.trees.add((tx, ty))
        elif data["theme"] == "snow":
            self.ice = (self._blob(38, 13, 4.2, 2.4, 41) | self._blob(8, 12, 3.0, 2.0, 42)
                        | self._blob(20, 26, 3.4, 1.6, 43))
            self.ice -= self.path | landmarks
            for gx, gy, gw, gh in data["groves"]:
                for ty in range(gy, min(gy + gh, self.ROWS - 1)):
                    for tx in range(gx, min(gx + gw, self.COLS - 1)):
                        if ((tx, ty) not in self.path and (tx, ty) not in landmarks
                                and (tx, ty) not in self.ice and rng.random() < 0.45):
                            self.trees.add((tx, ty))
            for cx, cy, rx, ry, seed in ((30, 6.5, 1.6, 1.1, 44), (46, 24, 1.5, 1.2, 45), (4, 4, 1.4, 1.2, 46),
                                         (17, 17, 1.3, 1.0, 47)):
                self.rocks |= {p for p in self._blob(cx, cy, rx, ry, seed) if tile_noise(*p, 48) < 0.75}
            self.rocks -= self.path | landmarks | self.ice | self.trees
        elif data["theme"] == "canyon":
            ridges = {(10, y) for y in range(3, 10)} | {(20, y) for y in range(17, 27)}
            ridges |= {(x, 4) for x in range(13, 23)} | {(x, 25) for x in range(31, 42)}
            ridges |= {(x, 6) for x in range(44, 50)} | {(8, y) for y in range(20, 28)}
            # Ridges get a ragged second row so they read as rock walls, not fences.
            self.rocks = set(ridges)
            for x, y in ridges:
                if tile_noise(x, y, 21) < 0.45:
                    self.rocks.add((x + 1, y) if tile_noise(x, y, 22) < 0.5 else (x, y + 1))
            for cx, cy, rx, ry, seed in ((29, 5.5, 1.8, 1.2, 8), (37, 8, 1.6, 1, 9), (46, 24.5, 1.8, 1.2, 10),
                                         (25, 21.5, 1.4, 1, 11), (4, 14, 1.5, 1.2, 12), (14, 27, 1.5, 1, 13),
                                         (40, 28, 1.5, 1, 14), (31, 9.5, 1.3, 1, 15)):
                self.rocks |= {p for p in self._blob(cx, cy, rx, ry, seed) if tile_noise(*p, 23) < 0.8}
            self.rocks -= self.path | landmarks
        else:
            # Laid out top-down: the village gate is at the top, the fire temple at the bottom.
            self.lava = (self._blob(9, 19, 3.8, 2.6, 3) | self._blob(34.5, 12, 4.4, 2.6, 4)
                         | self._blob(23.5, 25.4, 2.2, 1.1, 5) | self._blob(42, 24.5, 2.8, 2.2, 6)
                         | self._blob(7.5, 5.5, 2.4, 2.1, 7))
            self.lava -= self.path | landmarks
            self.rocks = {(x, 23) for x in range(6, 13)} | {(x, 7) for x in range(39, 48)}
            self.rocks |= {(39, 21), (40, 21), (45, 21), (46, 20), (27, 6), (28, 6), (11, 13), (12, 12)}
            self.rocks -= self.path | landmarks | self.lava
        self.walls.update(self.trees)
        self.walls.update(self.rocks)
        self.walls.update(self.water)
        self.walls.update(self.lava)
        self.walls.update(self.ice)
        self.chests = dict(data["chests"])
        self.herb_positions = set(data["herbs"])

    def _blob(self, cx, cy, rx, ry, seed):
        """Organic, wobbly ellipse of tiles for ponds, lava pools and boulder clusters."""
        rng = random.Random(seed)
        p1, p2 = rng.uniform(0, math.tau), rng.uniform(0, math.tau)
        tiles = set()
        for y in range(math.floor(cy - ry - 1), math.ceil(cy + ry + 2)):
            for x in range(math.floor(cx - rx - 1), math.ceil(cx + rx + 2)):
                if not (0 < x < self.COLS - 1 and 0 < y < self.ROWS - 1):
                    continue
                dx, dy = (x - cx) / rx, (y - cy) / ry
                angle = math.atan2(dy, dx)
                limit = 1 + 0.18 * math.sin(3 * angle + p1) + 0.1 * math.sin(5 * angle + p2)
                if math.hypot(dx, dy) <= limit:
                    tiles.add((x, y))
        return tiles

    def _add_path(self, points, radius):
        for start, end in zip(points, points[1:]):
            steps = max(abs(end[0] - start[0]), abs(end[1] - start[1]), 1) * 3
            for step in range(steps + 1):
                t = step / steps
                cx = start[0] + (end[0] - start[0]) * t
                cy = start[1] + (end[1] - start[1]) * t
                reach = math.ceil(radius)
                for y in range(round(cy) - reach, round(cy) + reach + 1):
                    for x in range(round(cx) - reach, round(cx) + reach + 1):
                        if (x - cx) ** 2 + (y - cy) ** 2 <= radius * radius + 0.4:
                            if 0 < x < self.COLS - 1 and 0 < y < self.ROWS - 1:
                                self.path.add((x, y))

    @property
    def theme(self):
        return self.route_data["theme"] if self.route_data else "forest"

    def ground_tile(self, tx, ty):
        prefix = {"canyon": "canyon", "volcanic": "ash", "snow": "snow"}.get(self.theme, "grass")
        return f"{prefix}_{int(tile_noise(tx, ty, 5) * 16)}"

    def tree_kind(self, position):
        x, y = position
        if self.theme == "snow":
            return "tree_snowpine"
        return ("tree_round", "tree_round", "tree_fruit", "tree_pine")[int(tile_noise(x, y, 31) * 4)]

    def rock_kind(self, position):
        x, y = position
        prefix = {"volcanic": "basalt", "canyon": "rock", "snow": "icerock"}.get(self.theme, "mossrock")
        return f"{prefix}_{(x * 7 + y * 5) % 3}"

    def field_decals(self):
        """Walkable ground details per theme, kept off everything the player interacts with."""
        if getattr(self, "_decals", None) is None:
            busy = (self.walls | self.path | set(self.chests) | self.herb_positions
                    | self.water | self.lava | self.ice | self.bridge | set(self.altar_positions.values()))
            if self.route_data:
                busy |= {self.route_data["village_portal"], self.route_data["dungeon_portal"]}
            if self.toby_position:
                busy.add(self.toby_position)
            names = {
                "forest": ("flower_patch", "tuft", "flower_patch_1", "tuft", "pebbles"),
                "canyon": ("dry_tuft", "dry_tuft", "dry_tuft"),
                "volcanic": ("ember", "ember", "pebbles"),
                "snow": ("pebbles", "dry_tuft", "pebbles"),
            }[self.theme]
            decals = {}
            for y in range(1, self.ROWS - 1):
                for x in range(1, self.COLS - 1):
                    if (x, y) in busy:
                        continue
                    if tile_noise(x, y, 11) < 0.09:
                        decals[(x, y)] = names[int(tile_noise(x, y, 12) * len(names))]
            self._decals = decals
        return self._decals

    def serialize(self):
        opened_by_world = {
            world: [list(position) for position in sorted(positions)]
            for world, positions in self.opened_by_world.items()
        }
        opened_by_world[self.world] = [list(position) for position in sorted(self.opened)]
        return {**self.player, "world": self.world, "layout_version": LAYOUT_VERSION,
                "play_time": round(self.play_time, 1), "stats": dict(self.stats), "difficulty": self.difficulty, "cycle": self.cycle,
                "bestiary": dict(self.bestiary), "achievements": sorted(self.achievements),
                "items": dict(self.items), "upgrades": dict(self.upgrades),
                "books_read": sorted(self.books_read),
                "fish_bag": dict(self.fish_bag), "fish_log": dict(self.fish_log),
                "ingredients": dict(self.ingredients), "ingredient_log": sorted(self.ingredient_log),
                "recipes_unlocked": sorted(self.recipes_unlocked),
                "contest_best": self.contest_best, "contest_wins": self.contest_wins,
                "garden": [dict(plot) for plot in self.garden], "crop_bag": dict(self.crop_bag),
                "crop_log": dict(self.crop_log), "dex_claimed": list(self.dex_claimed),
                "hour": round(self.hour, 3), "day": self.day, "weather": self.weather,
                "meal": dict(self.meal) if self.meal else None, "recipes_cooked": sorted(self.recipes_cooked),
                "hp": self.hp, "max_hp": self.max_hp,
                "mp": self.mp, "max_mp": self.max_mp, "level": self.level, "xp": self.xp,
                "potions": self.potions, "high_potions": self.high_potions, "gold": self.gold,
                "atk": self.atk, "defense": self.defense, "evasion_bonus": self.evasion_bonus,
                "quest_flags": self.quest_flags, "weapon": self.weapon,
                "armor": self.armor, "owned_weapons": self.owned_weapons,
                "owned_armors": self.owned_armors, "accessory": self.accessory,
                "owned_accessories": self.owned_accessories, "quest_items": sorted(self.quest_items),
                "sub_quests": self.sub_quests,
                "collected_herbs": [list(point) for point in sorted(self.collected_herbs)],
                "opened": sorted(self.opened),
                "opened_by_world": opened_by_world}

    # --- map page --------------------------------------------------------------------
    def map_markers(self):
        """(kind, (x, y)) points of interest for the map page."""
        markers = [("chest", p) for p in self.chests if p not in self.opened]
        if self.sub_quests["sq_moon_herb"]["status"] != "COMPLETED":
            markers += [("herb", p) for p in self.herb_positions if p not in self.collected_herbs]
        if self.route_data:
            markers += [("town", self.route_data["village_portal"]), ("dungeon", self.route_data["dungeon_portal"])]
        if self.toby_position:
            markers.append(("npc", self.toby_position))
        return markers

    # --- district keepers (inn, smithy, library, apothecary) ----------------------------
    RUMOURS = (
        "숲늑대는 불에 약하대요. 화염 참격이나 화염검을 써 보세요.",
        "바위 골렘은 단단하지만 바람에는 약하다더군요.",
        "서리 고원에 가려면 얼음 결계가 녹아야 해요. 제단 두 곳을 정화하면 된대요.",
        "얼음 슬라임에게 얼면 한 턴을 쉬게 돼요. 따뜻한 목도리가 있으면 괜찮다던데요.",
        "흑기사 말포스는 빛에 약하대요. 별빛의 검이라면...!",
        "미라의 물약 상점에서 해독제를 사 두면 독 때문에 고생할 일이 없죠.",
        "브론 아저씨가 장비를 두드려 주면 훨씬 튼튼해진대요.",
        "도서관에는 제단에 얽힌 옛 기록이 있다더군요.",
        "말포스를 쓰러뜨린 뒤 북쪽 제단에서 이상한 기운이 느껴진다는 소문이 있어요.",
    )

    def inn_price(self):
        return 10 + 2 * self.level

    def inn_rumour(self):
        return self.RUMOURS[int(self.play_time // 60) % len(self.RUMOURS)]

    def offer_inn_rest(self):
        from scenes.confirm_scene import ConfirmScene
        self.game.scene = ConfirmScene(self.game, self, f"하룻밤 묵을까요? ({self.inn_price()}G)",
                                       ["푹 자고 나면 HP와 MP가 모두 회복됩니다.",
                                        f"가진 금화: {self.gold}G"], self.rest_at_inn)
        self.game.scene_name = "confirm"

    def rest_at_inn(self):
        price = self.inn_price()
        if self.gold < price:
            self.show_dialogue([f"여관 주인 로사: 어머, 금화가 {price - self.gold}G 모자라네요. 다음에 또 와요!"])
            return
        self.gold -= price
        self.hp, self.mp = self.max_hp, self.max_mp
        daytime.sleep_until_morning(self)
        self.sfx("heal")
        self.game.save_game()
        self.show_dialogue(["포근한 이불 속에서 푹 잠들었다...", "HP와 MP가 모두 회복되었다. (저장 완료)"])

    def visit_keeper(self, name):
        """Talk to the keeper of a district building (now met inside it)."""
        north_open = sum(1 for key in SHRINES if self.quest_flags.get(key)) >= 2
        requests = {"inn": "sq_inn_stew", "smithy": "sq_smith_ore", "library": "sq_library"}
        quest_id = requests.get(name)
        if quest_id and self.quest_due(quest_id) and (name != "inn" or north_open):
            self._offer_sidequest(quest_id)
            return
        if name == "library":
            self.show_dialogue(["사서 에델: 쉿, 조용히 읽어 주세요. 오래된 기록들이 잠들어 있답니다."],
                               action="open_library")
            return
        if name == "inn":
            self.show_dialogue(["여관 주인 로사: 어서 와요, 졸린 곰 여관이에요!",
                                f"요즘 손님들 사이에 이런 소문이 돌아요. \"{self.inn_rumour()}\"",
                                "생선을 가져오면 든든한 요리도 해 드려요. 먹으면 몇 번의 싸움 동안 힘이 나죠!"],
                               action="inn_offer")
            return
        if name == "smithy":
            self.show_dialogue(["대장장이 브론: 흠, 좋은 장비로군. 더 단단하게 두드려 주지."], action="open_smithy")
            return
        if name == "apothecary":
            from gameplay.quests import GARDEN_CHAIN
            pending = next((q for q in GARDEN_CHAIN if self.sub_quests[q]["status"] != "COMPLETED"), None)
            if pending and (self.quest_due(pending) or self.sub_quests[pending]["status"] == "NOT_STARTED"):
                self._offer_sidequest(pending)
                return
            self.show_dialogue(["약사 미라: 어서 오세요! 오늘 끓인 물약이 아주 잘 됐어요.",
                                "가게 옆 텃밭은 마음껏 쓰세요. 물은 하루 한 번이면 충분해요!"],
                               action="open_apothecary")
            return

    # --- consumables -------------------------------------------------------------------
    def item_count(self, item_id):
        attr = CONSUMABLES[item_id].get("attr")
        return getattr(self, attr) if attr else self.items.get(item_id, 0)

    def item_cap(self, item_id):
        return CONSUMABLES[item_id].get("cap", 10)

    def add_item(self, item_id, amount=1):
        count = min(self.item_cap(item_id), self.item_count(item_id) + amount)
        attr = CONSUMABLES[item_id].get("attr")
        if attr:
            setattr(self, attr, count)
        else:
            self.items[item_id] = count

    def use_item_outside(self, item_id):
        """Use a consumable from the bag while exploring. Returns (used, message)."""
        info = CONSUMABLES[item_id]
        if self.item_count(item_id) <= 0:
            return False, f"{info['name']}이(가) 없습니다."
        wants_hp = bool(info.get("heal")) and self.hp < self.max_hp
        wants_mp = bool(info.get("mp")) and self.mp < self.max_mp
        if not (info.get("heal") or info.get("mp")):
            return False, f"{info['name']}은(는) 전투 중에만 효과가 있습니다."
        if not (wants_hp or wants_mp):
            return False, "HP와 MP가 이미 가득 찼습니다."
        self.take_item(item_id)
        healed = min(info.get("heal", 0), self.max_hp - self.hp)
        restored = min(info.get("mp", 0), self.max_mp - self.mp)
        self.hp += healed
        self.mp += restored
        self.sfx("heal")
        self.game.save_game()
        parts = ([f"HP +{healed}"] if healed else []) + ([f"MP +{restored}"] if restored else [])
        return True, f"{info['name']} 사용: " + ", ".join(parts)

    def add_fish(self, fish_id):
        """Keep a caught fish. Returns the recipes it unlocked."""
        from gameplay.cooking import learn_recipes
        from gameplay.fishing import CREEL_CAP
        self.fish_log[fish_id] = self.fish_log.get(fish_id, 0) + 1
        self.fish_bag[fish_id] = min(CREEL_CAP, self.fish_bag.get(fish_id, 0) + 1)
        return learn_recipes(self)

    def try_fishing(self):
        """Cast into the water the hero faces. Returns False when there is no water ahead."""
        from gameplay.fishing import spot_ahead
        if not spot_ahead(self):
            return False
        from scenes.fishing_scene import FishingScene
        self.sfx("confirm")
        self.game.scene, self.game.scene_name = FishingScene(self.game, self), "fishing"
        return True

    def unequip_accessory(self):
        self.accessory = None

    def take_item(self, item_id):
        if self.item_count(item_id) <= 0:
            return False
        attr = CONSUMABLES[item_id].get("attr")
        if attr:
            setattr(self, attr, getattr(self, attr) - 1)
        else:
            self.items[item_id] -= 1
            if not self.items[item_id]:
                del self.items[item_id]
        return True

    # --- equipment ---------------------------------------------------------------------
    @property
    def weapon_info(self):
        return WEAPONS.get(self.weapon, WEAPONS["rusty_sword"])

    @property
    def armor_info(self):
        return ARMORS.get(self.armor, ARMORS["traveler_clothes"])

    @property
    def accessory_info(self):
        return ACCESSORIES.get(self.accessory, {})

    @property
    def attack_power(self):
        from gameplay.cooking import meal_bonus
        return (self.atk + self.weapon_info["attack"] + self.accessory_info.get("attack", 0)
                + 3 * self.upgrades.get(self.weapon, 0) + meal_bonus(self, "attack"))

    @property
    def defense_power(self):
        from gameplay.cooking import meal_bonus
        return (self.defense + self.armor_info["defense"] + self.accessory_info.get("defense", 0)
                + 2 * self.upgrades.get(self.armor, 0) + meal_bonus(self, "defense"))

    @property
    def evasion(self):
        """Dodge chance in percent: the wind blessing, any accessory and the current meal."""
        from gameplay.cooking import meal_bonus
        return self.evasion_bonus + self.accessory_info.get("evasion", 0) + meal_bonus(self, "evasion")

    def finish_meal_battle(self):
        """A battle ended: the meal has one fewer battle left (and may wear off)."""
        if not self.meal:
            return
        self.meal["battles"] -= 1
        if self.meal["battles"] <= 0:
            from gameplay.cooking import RECIPES
            self.message = f"{RECIPES[self.meal['id']]['name']}의 식사 효과가 끝났습니다."
            self.meal = None

    @property
    def immunities(self):
        from gameplay.cooking import meal_effect
        immune = {info["immune"] for info in (self.armor_info, self.accessory_info) if info.get("immune")}
        return immune | ({meal_effect(self, "immune")} if meal_effect(self, "immune") else set())

    def equip(self, kind, item_id):
        """Wear an owned item; armor HP/MP bonuses move max HP/MP with it."""
        owned = {"weapon": self.owned_weapons, "armor": self.owned_armors,
                 "accessory": self.owned_accessories}[kind]
        if item_id not in owned:
            return False
        if kind == "armor":
            old, new = self.armor_info, ARMORS[item_id]
            hp_delta = new.get("health", 0) - old.get("health", 0)
            mp_delta = new.get("mp", 0) - old.get("mp", 0)
            self.max_hp = max(1, self.max_hp + hp_delta)
            self.max_mp = max(0, self.max_mp + mp_delta)
            self.hp = max(1, min(self.max_hp, self.hp + max(0, hp_delta)))
            self.mp = max(0, min(self.max_mp, self.mp + max(0, mp_delta)))
        setattr(self, kind, item_id)
        return True

    # --- typewriter dialogue -----------------------------------------------------------
    def _text_speed(self):
        settings = getattr(self.game, "settings", None) or {}
        return TEXT_SPEEDS.get(settings.get("text_speed", "normal"), TEXT_SPEEDS["normal"])

    def _current_line(self):
        if not self.dialogue_lines:
            return ""
        line = self.dialogue_lines[self.dialogue_index]
        key = (id(self.dialogue_lines), self.dialogue_index)
        if key != getattr(self, "_typed_key", None):
            self._typed_key, self.dialogue_chars = key, 0.0
        return line

    def visible_dialogue(self):
        line = self._current_line()
        return line if self._text_speed() is None else line[:int(self.dialogue_chars)]

    def dialogue_typing(self):
        line = self._current_line()
        return self._text_speed() is not None and int(self.dialogue_chars) < len(line)

    def _press_dialogue(self):
        """Action key during dialogue: finish the line being typed, otherwise go on."""
        if self.dialogue_typing():
            self.dialogue_chars = float(len(self._current_line()))
        else:
            self._advance_dialogue()

    def show_dialogue(self, lines, action=None):
        self.dialogue_lines = list(lines)
        self.dialogue_index = 0
        self.dialogue_action = action

    def _advance_dialogue(self):
        if not self.dialogue_lines:
            return
        self.sfx("talk")
        self.dialogue_index += 1
        if self.dialogue_index < len(self.dialogue_lines):
            return
        action = self.dialogue_action
        self.dialogue_lines = []
        self.dialogue_index = 0
        self.dialogue_action = None
        if action and action.startswith("accept_subquest:"):
            quest_id = action.split(":", 1)[1]
            self.sub_quests[quest_id]["status"] = "IN_PROGRESS"
            self.sync_quest_progress()
            self.game.save_game()
            return
        if action and action.startswith("complete_subquest:"):
            self._complete_sidequest(action.split(":", 1)[1])
            return
        if action == "offer_new_game_plus":
            from scenes.confirm_scene import ConfirmScene
            self.game.scene = ConfirmScene(
                self.game, self, f"새 여정 ({self.cycle + 1}회차)",
                ["레벨·장비·골드·도감·업적은 그대로 이어집니다.",
                 "제단과 부탁은 처음부터 다시, 적은 한층 강해집니다.",
                 "지금 세이브 슬롯에 덮어씁니다. 시작할까요?"],
                self.game.start_new_game_plus)
            self.game.scene_name = "confirm"
            return
        if action == "enter_abyss":
            from scenes.dungeon_scene import POSTGAME_DUNGEONS
            self.game.enter_world("shrine_abyss_1f", POSTGAME_DUNGEONS["shrine_abyss"]["spawn"])
        elif action == "open_shop":
            self.game.open_shop()
        elif action == "open_smithy":
            from scenes.smithy_scene import SmithyScene
            self.game.scene, self.game.scene_name = SmithyScene(self.game, self), "smithy"
        elif action == "open_library":
            from scenes.library_scene import LibraryScene
            self.game.scene, self.game.scene_name = LibraryScene(self.game, self), "library"
        elif action == "open_apothecary":
            self.game.open_shop("mira")
        elif action == "inn_offer":
            from scenes.cooking_scene import CookingScene
            self.game.scene, self.game.scene_name = CookingScene(self.game, self), "inn_counter"
        elif action == "final_boss":
            self.game.start_battle("final_boss")
        elif action == "epilogue":
            self.game.start_epilogue()
        elif action:
            self.dialogue_done(action)

    def dialogue_done(self, action):
        """Scene-specific dialogue endings (e.g. the village opening)."""

    def skip_cutscene(self):
        """Action key while a scripted scene holds the hero; scenes with cutscenes override it."""

    def sync_quest_progress(self):
        """Requests that count something the save already tracks (e.g. the bestiary)."""
        for quest_id, info in QUESTS.items():
            quest = self.sub_quests[quest_id]
            if quest["status"] != "IN_PROGRESS":
                continue
            if info.get("count") == "bestiary":
                quest["progress"] = min(quest["target"], len(self.bestiary))
            elif info.get("count") == "fish_species":
                quest["progress"] = min(quest["target"], len(self.fish_log))
            elif info.get("fish"):  # hand-in: counts what is in the bag right now
                quest["progress"] = min(quest["target"], self.fish_bag.get(info["fish"], 0))
            elif info.get("crop"):  # hand-in from the crop basket
                quest["progress"] = min(quest["target"], self.crop_bag.get(info["crop"], 0))
            elif info.get("crop_show"):  # "show me one": the best quality ever harvested
                quest["progress"] = int(self.crop_log.get(info["crop_show"], 0) >= info["stars"])

    def quest_due(self, quest_id):
        """True when the giver has something to say: an offer or a hand-in."""
        self.sync_quest_progress()
        quest = self.sub_quests[quest_id]
        return quest["status"] == "NOT_STARTED" or (quest["status"] == "IN_PROGRESS"
                                                   and quest["progress"] >= quest["target"])

    def _offer_sidequest(self, quest_id):
        """Offer, report on or hand in a request; texts and rewards come from QUESTS."""
        self.sync_quest_progress()
        quest, info = self.sub_quests[quest_id], QUESTS[quest_id]
        status, progress, target = quest["status"], quest["progress"], quest["target"]
        if status == "NOT_STARTED":
            self.show_dialogue(info["offer"], f"accept_subquest:{quest_id}")
        elif status == "IN_PROGRESS" and progress >= target:
            if not info.get("requires_item") or info["requires_item"] in self.quest_items:
                self.show_dialogue(info["done"], f"complete_subquest:{quest_id}")
            else:
                self.show_dialogue([f"진행 상황 {progress}/{target}. 목표를 마치고 다시 오게."])
        elif status == "IN_PROGRESS":
            self.show_dialogue([f"부탁한 일의 진행 상황은 {progress}/{target}이라네."])
        else:
            self.show_dialogue(["도와줘서 고맙네. 보답은 이미 전했어."])

    def _complete_sidequest(self, quest_id):
        quest, info = self.sub_quests[quest_id], QUESTS[quest_id]
        if quest["status"] != "IN_PROGRESS" or quest["progress"] < quest["target"]:
            return False
        if info.get("requires_item") and info["requires_item"] not in self.quest_items:
            return False
        if info.get("fish") and self.fish_bag.get(info["fish"], 0) < quest["target"]:
            return False  # sold or cooked since the progress was counted
        if info.get("crop") and self.crop_bag.get(info["crop"], 0) < quest["target"]:
            return False
        for kind, bag in (("fish", self.fish_bag), ("crop", self.crop_bag)):  # hand the catch over
            if info.get(kind):
                bag[info[kind]] -= quest["target"]
                if not bag[info[kind]]:
                    del bag[info[kind]]
        reward = info["reward"]
        self.gold += reward.get("gold", 0)
        self.potions = min(10, self.potions + reward.get("potions", 0))
        self.high_potions = min(10, self.high_potions + reward.get("high_potions", 0))
        self.atk += reward.get("atk", 0)
        self.defense += reward.get("defense", 0)
        if reward.get("quest_item"):
            self.quest_items.add(reward["quest_item"])
        accessory = reward.get("accessory")
        if accessory and accessory not in self.owned_accessories:
            self.owned_accessories.append(accessory)
        quest["status"] = "COMPLETED"
        self.game.save_game()
        return True

    def _interact_sidequest_npc(self, quest_id, position):
        x, y = self.player["x"], self.player["y"]
        if (x - position[0]) ** 2 + (y - position[1]) ** 2 > 1.2:
            return False
        self._offer_sidequest(quest_id)
        return True

    def clear_shrine(self, shrine_key):
        if shrine_key not in SHRINES:
            return False
        if self.quest_flags[shrine_key]:
            return False
        self.quest_flags[shrine_key] = 1
        # Levels carry general growth; each shrine adds only its own blessing.
        if shrine_key == "shrine_wind":
            self.evasion_bonus = 15
        elif shrine_key == "shrine_earth":
            self.max_hp += 40
            self.defense += 4
        elif shrine_key == "shrine_ice":
            self.max_mp += 12
            self.defense += 2
            self.mp = self.max_mp
        else:
            self.atk += 6
        self.hp = self.max_hp
        self.game.save_game()
        return True

    def check_fountain_awakening(self):
        if self.quest_flags["star_sword_awakened"]:
            return True  # also keeps older saves that awakened it with three seals
        if not all(self.quest_flags[key] for key in SHRINES):
            return False
        if not self.quest_flags["star_sword_awakened"]:
            self.quest_flags["star_sword_awakened"] = 1
            self.weapon = "star_sword"
            if "star_sword" not in self.owned_weapons:
                self.owned_weapons.append("star_sword")
            self.game.save_game()
        return True

    def gain_xp(self, amount):
        """Add experience; returns one ``{"level", "skills"}`` entry per level gained."""
        from gameplay.combat import LEVEL_GAINS, skills_for_level, xp_to_next

        self.xp += max(0, amount)
        ups = []
        while self.xp >= xp_to_next(self.level):
            self.xp -= xp_to_next(self.level)
            known = {skill["id"] for skill in skills_for_level(self.level)}
            self.level += 1
            for stat, gain in LEVEL_GAINS.items():
                setattr(self, stat, getattr(self, stat) + gain)
            self.hp, self.mp = self.max_hp, self.max_mp
            ups.append({"level": self.level,
                        "skills": [s["name"] for s in skills_for_level(self.level) if s["id"] not in known]})
        return ups

    def resolve_battle_victory(self, enemy_id, rng=None):
        from gameplay.cooking import meal_effect
        from gameplay.enemies import ENEMIES
        from gameplay.ingredients import BAG_CAP, INGREDIENTS, roll_drop

        enemy = ENEMIES[enemy_id]
        gold = round(enemy["gold"] * difficulty_of(self)["gold"] * (1 + meal_effect(self, "gold", 0.0)))
        self.gold += gold
        drop = roll_drop(enemy_id, rng or random)
        found = ""
        if drop:
            from gameplay.cooking import learn_recipes, learned_text
            self.ingredients[drop] = min(BAG_CAP, self.ingredients.get(drop, 0) + 1)
            self.ingredient_log.add(drop)
            learned = learn_recipes(self)
            found = f", {INGREDIENTS[drop]['name']}" + (f" · {learned_text(learned)}" if learned else "")
        if enemy["potion_drop"] and self.potions < 10:
            self.potions = min(10, self.potions + enemy["potion_drop"])
        if enemy_id in SHRINES:
            self.clear_shrine(enemy_id)
        for quest_id, target_enemy in kill_quests().items():
            quest = self.sub_quests[quest_id]
            if enemy_id == target_enemy and quest["status"] == "IN_PROGRESS":
                quest["progress"] = min(quest["target"], quest["progress"] + 1)
        if enemy_id == "abyss_lord":
            self.quest_flags["abyss_lord"] = 1
            if "abyss_crown" not in self.owned_accessories:
                self.owned_accessories.append("abyss_crown")
            self.game.save_game()
            return f"보상: 금화 {gold}G · 심연의 왕관"
        if enemy_id == "final_boss":
            self.quest_flags["final_boss"] = 1
            self.game.save_game()
            return "\uc5d4\ub529 \ud574\uae08 \u00b7 \uc655\uad6d \uae30\uc0ac \uc784\uba85"
        self.game.save_game()
        return (f"\ubcf4\uc0c1: \uae08\ud654 {gold}G" + (f", \ud68c\ubcf5\uc57d +{enemy['potion_drop']}" if enemy["potion_drop"] else "")
                + found)


    def _blocked(self, x, y):
        radius = self.PLAYER_RADIUS
        min_distance = radius + self.NPC_RADIUS
        for npc_x, npc_y in self.solid_npcs:
            if (x - npc_x) ** 2 + (y - npc_y) ** 2 < min_distance ** 2:
                return True
        for chest_x, chest_y in self.chests:
            if (x - chest_x) ** 2 + (y - chest_y) ** 2 < min_distance ** 2:
                return True
        for px, py in ((x - radius, y - radius), (x + radius, y - radius),
                       (x - radius, y + radius), (x + radius, y + radius)):
            tx, ty = math.floor(px + 0.5), math.floor(py + 0.5)
            if not (0 <= tx < self.COLS and 0 <= ty < self.ROWS) or (tx, ty) in self.walls:
                return True
        return False

    def _restore_player_position(self, fallback):
        if self._blocked(self.player["x"], self.player["y"]):
            self.player.update(x=float(fallback[0]), y=float(fallback[1]))
            return True
        return False

    def _camera(self):
        center_x = self.player["x"] * TILE_SIZE + TILE_SIZE / 2
        center_y = self.player["y"] * TILE_SIZE + TILE_SIZE / 2
        max_x = max(0, self.COLS * TILE_SIZE - WIDTH)
        max_y = max(0, self.ROWS * TILE_SIZE - self.VIEW_HEIGHT)
        return (max(0, min(max_x, center_x - WIDTH / 2)),
                max(0, min(max_y, center_y - self.VIEW_HEIGHT / 2)))

    @staticmethod
    def _key_direction(keys):
        dx = int(keys[pygame.K_RIGHT] or keys[pygame.K_d]) - int(keys[pygame.K_LEFT] or keys[pygame.K_a])
        dy = int(keys[pygame.K_DOWN] or keys[pygame.K_s]) - int(keys[pygame.K_UP] or keys[pygame.K_w])
        if dx and dy:
            dx *= 0.70710678
            dy *= 0.70710678
        return dx, dy

    def handle_events(self, events):
        for event in events:
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.game.save_game()
                    self.game.change_scene("title")
                elif event.key in ACTION_KEYS:
                    if self.dialogue_lines:
                        self._press_dialogue()
                    elif self.input_locked:
                        self.skip_cutscene()
                    else:
                        self._interact()
                elif self.input_locked and not self.dialogue_lines:
                    continue
                elif event.key in (pygame.K_i, pygame.K_TAB) and not self.dialogue_lines:
                    self.game.open_status()
                elif event.key == pygame.K_b and not self.dialogue_lines:
                    self.game.open_status("bag")
                elif event.key == pygame.K_o and not self.dialogue_lines:
                    self.game.open_settings()
                elif event.key == pygame.K_F5:
                    self.sfx("save")
                    self.game.save_game()
                    self.message = "\uc9c4\ud589 \uc0c1\ud669\uc744 \uc800\uc7a5\ud588\uc2b5\ub2c8\ub2e4."
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if pygame.Rect(686, 536, 92, 38).collidepoint(event.pos):
                    self.sfx("save")
                    self.game.save_game()
                    self.message = "\uc9c4\ud589 \uc0c1\ud669\uc744 \uc800\uc7a5\ud588\uc2b5\ub2c8\ub2e4."

    def _interact(self):
        px, py = self.player["x"], self.player["y"]
        quest = self.field_npc["quest"] if self.field_npc else "sq_goblin_hunt"
        if self.toby_position and self._interact_sidequest_npc(quest, self.toby_position):
            return
        nearest = min(self.chests, key=lambda p: (p[0] - px) ** 2 + (p[1] - py) ** 2, default=None)
        if nearest and (nearest[0] - px) ** 2 + (nearest[1] - py) ** 2 <= 1.15 and nearest not in self.opened:
            self._open_chest(nearest)
        elif self.world == "field" and self.altar_positions and min(
                (point[0] - px) ** 2 + (point[1] - py) ** 2 for point in self.altar_positions.values()) <= 1.35:
            altar = min(self.altar_positions, key=lambda key: (self.altar_positions[key][0] - px) ** 2 + (self.altar_positions[key][1] - py) ** 2)
            if self.quest_flags[altar]:
                self.message = "이 제단의 봉인석은 이미 정화되었습니다."
            else:
                dungeon_entries = {"shrine_wind": (3, 14), "shrine_earth": (12, 13),
                                   "shrine_fire": (21, 14)}
                self.game.enter_world(f"{altar}_1f", dungeon_entries[altar])
        elif self.route_data and self._near_point(self.route_data["dungeon_portal"], px, py, 1.25):
            self.game.enter_world(f"{self.route_data['shrine']}_1f", self.route_data["dungeon_spawn"])
        elif self.route_data and self._near_point(self.route_data["village_portal"], px, py, 1.25):
            self.game.enter_world(self.route_data.get("home", "village"), self.route_data["return_village"])
        elif self.herb_positions and any(
                point not in self.collected_herbs and (point[0] - px) ** 2 + (point[1] - py) ** 2 <= 1.2
                for point in self.herb_positions):
            herb = min((point for point in self.herb_positions if point not in self.collected_herbs),
                       key=lambda point: (point[0] - px) ** 2 + (point[1] - py) ** 2)
            quest = self.sub_quests["sq_moon_herb"]
            if quest["status"] == "IN_PROGRESS":
                self.collected_herbs.add(herb)
                quest["progress"] = min(quest["target"], quest["progress"] + 1)
                self.message = f"달빛 약초를 채집했습니다. {quest['progress']}/{quest['target']}"
                self.game.save_game()
            else:
                self.message = "달빛 약초입니다. 마르타의 부탁을 받고 채집할 수 있습니다."
        elif self.world == "field" and (px - 12) ** 2 + (py - 1) ** 2 <= 1.25:
            self.game.enter_world("village", (12, 14))
        elif self.try_fishing():
            pass
        else:
            self.message = "\uc8fc\ubcc0\uc5d0\ub294 \uc0c1\ud638\uc791\uc6a9\ud560 \ub300\uc0c1\uc774 \uc5c6\uc2b5\ub2c8\ub2e4."

    @staticmethod
    def _near_point(point, x, y, radius):
        return (point[0] - x) ** 2 + (point[1] - y) ** 2 <= radius ** 2

    def _open_chest(self, position):
        self.sfx("chest")
        self.opened.add(position)
        content = self.chests[position]
        if content.startswith("accessory:"):
            accessory = content.split(":", 1)[1]
            if accessory not in self.owned_accessories:
                self.owned_accessories.append(accessory)
            self.message = f"상자에서 {ACCESSORIES[accessory]['name']}을(를) 얻었습니다! 상점에서 장착할 수 있습니다."
        elif content == "potion":
            self.potions = min(10, self.potions + 1)
            self.message = "\uc0c1\uc790\ub97c \uc5f4\uc5b4 \ud3ec\uc158\uc744 \uc5bb\uc5c8\uc2b5\ub2c8\ub2e4!"
        elif self.chests[position] == "high_potion":
            self.high_potions = min(10, self.high_potions + 1)
            self.message = "\uc0c1\uc790\uc5d0\uc11c \uace0\uae09 \ud68c\ubcf5\uc57d\uc744 \uc5bb\uc5c8\uc2b5\ub2c8\ub2e4!"
        else:
            self.gain_xp(20)
            self.gold += 25
            self.message = "\uc0c1\uc790\uc5d0\uc11c \uae08\ud654\uc640 \uacbd\ud5d8\uce58 20\uc744 \uc5bb\uc5c8\uc2b5\ub2c8\ub2e4!"
        self.game.save_game()

    def update(self, dt):
        self.portal_clock += dt
        if self.dialogue_lines and self._text_speed():
            self._current_line()
            self.dialogue_chars += self._text_speed() * dt
        self.autosave_flash = max(0.0, self.autosave_flash - dt)
        if self.achievement_toasts:
            self.toast_clock += dt
            if self.toast_clock >= 3.0:
                self.achievement_toasts.pop(0)
                self.toast_clock = 0.0
        keys = pygame.key.get_pressed()
        dx, dy = (0, 0) if self.input_locked else self._key_direction(keys)
        moving = bool(dx or dy)
        if moving:
            self.facing = "right" if dx > 0.25 else "left" if dx < -0.25 else "down" if dy > 0 else "up"
            distance = self.WALK_SPEED * dt
            nx, ny = self.player["x"] + dx * distance, self.player["y"] + dy * distance
            moved = False
            # Axis-separated collision keeps movement smooth along walls and tree trunks.
            before = (self.player["x"], self.player["y"])
            if not self._blocked(nx, self.player["y"]):
                self.player["x"] = nx
                moved = True
            if not self._blocked(self.player["x"], ny):
                self.player["y"] = ny
                moved = True
            if moved and self.outdoors:  # walking outdoors moves the clock
                walked = abs(self.player["x"] - before[0]) + abs(self.player["y"] - before[1])
                daytime.advance(self, walked * daytime.HOURS_PER_TILE)
            if moved:
                self.walk_clock += dt * 8
            else:
                self.walk_clock = 0.0
            if moved and self.encounter_rate and random.random() < self.encounter_rate * dt:
                if self.outdoors:
                    daytime.after_battle(self)
                self.game.start_battle(random.choice(self.enemy_pool))
        else:
            self.walk_clock = 0.0

    def _draw_ground(self, surface, camera_x, camera_y):
        start_x = max(0, int(camera_x // TILE_SIZE))
        end_x = min(self.COLS, int((camera_x + WIDTH) // TILE_SIZE) + 2)
        start_y = max(0, int(camera_y // TILE_SIZE))
        end_y = min(self.ROWS, int((camera_y + self.VIEW_HEIGHT) // TILE_SIZE) + 2)
        for ty in range(start_y, end_y):
            for tx in range(start_x, end_x):
                position = (tx, ty)
                rect = pygame.Rect(round(tx * TILE_SIZE - camera_x), round(ty * TILE_SIZE - camera_y), TILE_SIZE, TILE_SIZE)
                surface.blit(sprite(self.ground_tile(tx, ty), (TILE_SIZE, TILE_SIZE)), rect)
                if position in self.ice:
                    near = lambda dx, dy: (tx + dx, ty + dy) in self.ice
                    mask = ((1 if near(0, -1) else 0) | (2 if near(1, 0) else 0) | (4 if near(0, 1) else 0)
                            | (8 if near(-1, 0) else 0) | (16 if near(1, -1) else 0) | (32 if near(1, 1) else 0)
                            | (64 if near(-1, 1) else 0) | (128 if near(-1, -1) else 0))
                    surface.blit(sprite(f"ice_edge_{mask}_{(tx + ty) % 2}", (TILE_SIZE, TILE_SIZE)), rect)
                if position in self.lava:
                    mask = ((1 if (tx, ty - 1) in self.lava else 0)
                            | (2 if (tx + 1, ty) in self.lava else 0)
                            | (4 if (tx, ty + 1) in self.lava else 0)
                            | (8 if (tx - 1, ty) in self.lava else 0)
                            | (16 if (tx + 1, ty - 1) in self.lava else 0)
                            | (32 if (tx + 1, ty + 1) in self.lava else 0)
                            | (64 if (tx - 1, ty + 1) in self.lava else 0)
                            | (128 if (tx - 1, ty - 1) in self.lava else 0))
                    surface.blit(sprite(f"lava_edge_{mask}_{(tx + ty + int(self.portal_clock * 2)) % 2}",
                                        (TILE_SIZE, TILE_SIZE)), rect)
                elif position in self.water:
                    mask = ((1 if (tx, ty - 1) in self.water else 0)
                            | (2 if (tx + 1, ty) in self.water else 0)
                            | (4 if (tx, ty + 1) in self.water else 0)
                            | (8 if (tx - 1, ty) in self.water else 0)
                            | (16 if (tx + 1, ty - 1) in self.water else 0)
                            | (32 if (tx + 1, ty + 1) in self.water else 0)
                            | (64 if (tx - 1, ty + 1) in self.water else 0)
                            | (128 if (tx - 1, ty - 1) in self.water else 0))
                    surface.blit(sprite(f"water_edge_{mask}_{(tx + ty) % 2}", (TILE_SIZE, TILE_SIZE)), rect)
                elif position in self.bridge:
                    pygame.draw.rect(surface, (111, 76, 48), rect)
                    pygame.draw.rect(surface, (178, 127, 75), rect.inflate(-5, -7))
                    pygame.draw.line(surface, (87, 58, 40), (rect.left + 3, rect.top + 8), (rect.right - 3, rect.top + 8), 2)
                    pygame.draw.line(surface, (87, 58, 40), (rect.left + 3, rect.bottom - 8), (rect.right - 3, rect.bottom - 8), 2)
                elif position in self.path:
                    mask = ((1 if (tx, ty - 1) in self.path else 0)
                            | (2 if (tx + 1, ty) in self.path else 0)
                            | (4 if (tx, ty + 1) in self.path else 0)
                            | (8 if (tx - 1, ty) in self.path else 0)
                            | (16 if (tx + 1, ty - 1) in self.path else 0)
                            | (32 if (tx + 1, ty + 1) in self.path else 0)
                            | (64 if (tx - 1, ty + 1) in self.path else 0)
                            | (128 if (tx - 1, ty - 1) in self.path else 0))
                    surface.blit(sprite(f"trail_{mask}_{(tx * 3 + ty) % 3}", (TILE_SIZE, TILE_SIZE)), rect)
                elif position in self.field_decals():
                    surface.blit(sprite(self.field_decals()[position], (TILE_SIZE, TILE_SIZE)), rect)

    PLACE_NAMES = {"village": "오크밸리 광장", "village_north_shrine": "북쪽 별빛 제단", "field": "오크밸리 들판"}

    @property
    def outdoors(self):
        return self.world in daytime.OUTDOORS

    def _draw_sky(self, surface):
        """Evening glow or night dark (with a little light around the hero), rain, and the clock."""
        if not self.outdoors:
            return
        view = (WIDTH, self.VIEW_HEIGHT)
        current = daytime.phase(self.hour)
        if current != "day":
            veil = pygame.Surface(view, pygame.SRCALPHA)
            veil.fill((255, 140, 60, 46) if current == "evening" else (14, 20, 60, 130))
            if current == "night":
                camera_x, camera_y = self._camera()
                center = (round((self.player["x"] + 0.5) * TILE_SIZE - camera_x),
                          round((self.player["y"] + 0.3) * TILE_SIZE - camera_y))
                for step in range(10):  # a soft lantern glow: lighter toward the hero
                    pygame.draw.circle(veil, (14, 20, 60, 126 - step * 9), center, 120 - step * 9)
            surface.blit(veil, (0, 0))
        if daytime.is_raining(self):
            snow = self.theme == "snow"
            rain = pygame.Surface(view, pygame.SRCALPHA)
            rain.fill((60, 70, 90, 30))
            for index in range(70):
                x = (index * 97 + self.portal_clock * (60 if snow else 260)) % (WIDTH + 40) - 20
                y = (index * 53 + self.portal_clock * (90 if snow else 520)) % self.VIEW_HEIGHT
                if snow:
                    pygame.draw.circle(rain, (245, 248, 255, 210), (round(x), round(y)), 2)
                else:
                    pygame.draw.line(rain, (190, 210, 240, 150), (x, y), (x - 4, y + 12), 1)
            surface.blit(rain, (0, 0))
        note = self.game.font(13).render(daytime.label(self).replace("비", "눈" if self.theme == "snow" else "비"),
                                         True, ui.INK)
        pill = note.get_rect(topleft=(18, 12)).inflate(16, 8)
        ui.frame(surface, pill, "parchment", border=3)
        surface.blit(note, note.get_rect(center=pill.center))

    def hud_title(self):
        if self.route_data:
            return self.route_data["name"]
        return self.PLACE_NAMES.get(self.world, f"슬롯 {self.game.active_slot}")

    def _draw_hud(self, surface, title=None):
        """Bottom status bar: wooden boards holding a parchment card with bars and gold."""
        ui.plank_strip(surface, (0, self.VIEW_HEIGHT, WIDTH, HEIGHT - self.VIEW_HEIGHT))
        body = ui.frame(surface, pygame.Rect(8, self.VIEW_HEIGHT + 6, 784, 76), "parchment")
        font = self.game.font
        name = f"{title or self.hud_title()}  ·  Lv.{self.level}"
        surface.blit(font(17).render(name, True, ui.INK), (body.x + 10, body.y + 5))
        stats_x = 330
        for index, (label, value, maximum, color) in enumerate((
                ("HP", self.hp, self.max_hp, (196, 72, 60)), ("MP", self.mp, self.max_mp, (70, 120, 190)))):
            x = stats_x + index * 150
            surface.blit(font(14).render(label, True, ui.INK_SOFT), (x, body.y + 7))
            ui.bar(surface, pygame.Rect(x + 24, body.y + 9, 90, 10), value, maximum, color)
            surface.blit(font(12).render(f"{value}/{maximum}", True, ui.INK_SOFT), (x + 24, body.y + 21))
        ui.coin(surface, (stats_x + 312, body.y + 15))
        surface.blit(font(15).render(f"{self.gold}", True, ui.INK), (stats_x + 324, body.y + 6))
        pygame.draw.line(surface, ui.PARCHMENT_SHADE, (body.x + 8, body.y + 36), (body.x + 660, body.y + 36))
        surface.blit(font(16).render(str(self.message), True, ui.INK_SOFT), (body.x + 10, body.y + 42))
        if self.achievement_toasts:
            banner = font(17).render(f"★ 업적 달성: {self.achievement_toasts[0]}", True, ui.INK)
            pill = banner.get_rect(midtop=(WIDTH // 2, 12)).inflate(28, 14)
            ui.frame(surface, pill, "parchment", True, border=4)
            surface.blit(banner, banner.get_rect(center=pill.center))
        if self.autosave_flash > 0:
            note = font(13).render("자동 저장됨", True, ui.INK)
            pill = note.get_rect(topright=(WIDTH - 12, 10)).inflate(16, 8)
            ui.frame(surface, pill, "parchment", border=3)
            surface.blit(note, note.get_rect(center=pill.center))
        hint = font(12).render("I 상태 · B 가방 · O 설정 · M 소리", True, ui.INK_SOFT)
        surface.blit(hint, hint.get_rect(topright=(676, body.y + 46)))
        self.button(surface, pygame.Rect(686, 536, 92, 38), "저장", False, 17)

    def _draw_dialogue(self, surface):
        if not self.dialogue_lines:
            return
        box = pygame.Rect(38, 385, 724, 116)
        body = ui.frame(surface, box, "parchment")
        line = self.visible_dialogue()
        words, rows, current = line.split(), [], ""
        for word in words:
            candidate = f"{current} {word}".strip()
            if self.game.font(18).size(candidate)[0] > body.width - 40 and current:
                rows.append(current)
                current = word
            else:
                current = candidate
        if current:
            rows.append(current)
        for index, row in enumerate(rows[:3]):
            surface.blit(self.game.font(18).render(row, True, ui.INK), (body.x + 16, body.y + 12 + index * 25))
        if not self.dialogue_typing():
            hint = self.game.font(14).render("SPACE  \ub2e4\uc74c \u25bc", True, ui.WOOD_DARK)
            surface.blit(hint, (body.right - hint.get_width() - 12, body.bottom - 22))


    def draw(self, surface):
        surface.fill(self.game.colors["ink"])
        camera_x, camera_y = self._camera()
        self._draw_ground(surface, camera_x, camera_y)

        start_x = max(0, int(camera_x // TILE_SIZE) - 1)
        end_x = min(self.COLS, int((camera_x + WIDTH) // TILE_SIZE) + 2)
        start_y = max(0, int(camera_y // TILE_SIZE) - 1)
        end_y = min(self.ROWS, int((camera_y + self.VIEW_HEIGHT) // TILE_SIZE) + 2)
        visible_objects = []
        visible_objects.extend((x, y, "tree") for x, y in self.trees)
        visible_objects.extend((x, y, "rock") for x, y in self.rocks)
        visible_objects.extend((x, y, "chest") for x, y in self.chests)
        visible_objects.extend((x, y, "moon_herb") for x, y in self.herb_positions
                               if (x, y) not in self.collected_herbs)
        if self.toby_position:
            visible_objects.append((*self.toby_position, "toby"))
        visible_objects.extend((x, y, key) for key, (x, y) in self.altar_positions.items())
        visible_objects.extend(((12, 1, "portal_town"),) if self.world == "field" else ())
        if self.route_data:
            visible_objects.extend((
                (*self.route_data["village_portal"], "portal_town"),
                (*self.route_data["dungeon_portal"], "portal_dungeon"),
            ))
        for x, y, kind in sorted(visible_objects, key=lambda obj: (obj[1], obj[0])):
            if not (start_x <= x < end_x and start_y <= y < end_y):
                continue
            sx, sy = round(x * TILE_SIZE - camera_x), round(y * TILE_SIZE - camera_y)
            if kind == "tree":
                surface.blit(sprite(self.tree_kind((x, y)), (48, 64)), (sx - 8, sy - 32))
            elif kind == "rock":
                surface.blit(sprite(self.rock_kind((x, y)), (TILE_SIZE, TILE_SIZE)), (sx, sy))
            elif kind == "chest":
                name = "chest_open" if (x, y) in self.opened else "chest"
                surface.blit(sprite(name, (TILE_SIZE, TILE_SIZE)), (sx, sy))
            elif kind in self.altar_positions:
                altar_name = kind.replace("shrine_", "altar_", 1)
                surface.blit(sprite(altar_name, (TILE_SIZE, TILE_SIZE)), (sx, sy))
            elif kind == "moon_herb":
                surface.blit(sprite("flower_yellow", (TILE_SIZE, TILE_SIZE)), (sx, sy))
            elif kind == "toby":
                surface.blit(sprite("shadow", (26, 10)), (sx + 3, sy + TILE_SIZE - 7))
                name = self.field_npc["sprite"] if self.field_npc else "merchant"
                surface.blit(npc_sprite(name, NPC_SIZE, self.portal_clock, 2), (sx, sy - 16))
            else:
                portal_name = "gate_arch" if kind == "portal_town" else f"portal_dungeon_{int(self.portal_clock * 3) % 2}"
                surface.blit(sprite(portal_name, (48, 64)), (sx - 8, sy - 32))

        foot_x = round(self.player["x"] * TILE_SIZE + TILE_SIZE / 2 - camera_x)
        foot_y = round((self.player["y"] + 1) * TILE_SIZE - camera_y)
        surface.blit(sprite("shadow", (26, 10)), (foot_x - 13, foot_y - 7))
        frame = walk_frame(self.walk_clock)
        surface.blit(hero_sprite(self.weapon, self.armor, (TILE_SIZE, TILE_SIZE + 16), self.facing, frame),
                     (foot_x - TILE_SIZE // 2, foot_y - TILE_SIZE - 16))
        for tx, ty in self.trees:
            if self.player["y"] < ty <= self.player["y"] + 1.2 and start_x <= tx < end_x and start_y <= ty < end_y:
                sx, sy = round(tx * TILE_SIZE - camera_x), round(ty * TILE_SIZE - camera_y)
                surface.blit(sprite(self.tree_kind((tx, ty)), (48, 64)), (sx - 8, sy - 32))

        # Keep quest herbs visible even when the player or a foreground canopy overlaps them.
        for hx, hy in self.herb_positions - self.collected_herbs:
            if start_x <= hx < end_x and start_y <= hy < end_y:
                sx, sy = round(hx * TILE_SIZE - camera_x), round(hy * TILE_SIZE - camera_y)
                pygame.draw.circle(surface, (245, 205, 84), (sx + TILE_SIZE // 2, sy + TILE_SIZE // 2), 13, 2)
                surface.blit(sprite("flower_yellow", (22, 22)), (sx + 5, sy + 5))

        self._draw_sky(surface)
        self._draw_dialogue(surface)
        self._draw_hud(surface)
