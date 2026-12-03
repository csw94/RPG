"""Status screen (I / Tab): hero stats, gear, items, skills and quest progress."""

import pygame

from gameplay.combat import SKILLS, xp_to_next
from gameplay.combat import BOSS_PATTERNS
from gameplay.enemies import ENEMIES
from gameplay.equipment import ACCESSORIES, ARMORS, CONSUMABLES, LEGACY_IDS, POTION_CAP, WEAPONS
from gameplay.objectives import next_objective
from gameplay.quests import QUESTS
from scenes.base_scene import BaseScene
from utils import ui
from utils.pixel_art import fit_sprite, hero_sprite

QUEST_NAMES = {quest_id: quest["name"] for quest_id, quest in QUESTS.items()}
SEALS = (("shrine_wind", "바람의 제단"), ("shrine_earth", "대지의 폐광"), ("shrine_fire", "불꽃의 신전"),
         ("shrine_ice", "얼음 제단"))
ITEM_NAMES = {"broken_old_sword": "부러진 옛 검", "knights_crest": "기사단 휘장"}
TOGGLE_KEYS = (pygame.K_i, pygame.K_TAB)
PAGES = (("record", "기록"), ("map", "지도"), ("bestiary", "도감"), ("fishing", "낚시"), ("achievements", "업적"), ("bag", "가방"))
ITEM_DESCS = {"broken_old_sword": "서쪽 폐광에서 찾은 가렌의 옛 검. 가렌에게 돌려주자.",
              "knights_crest": "가렌이 물려준 기사단 휘장. 엔딩에서 빛을 발한다."}
BAG_ROWS_VISIBLE = 16
SECTIONS = (("consumable", "소모품"), ("food", "요리 재료"), ("weapon", "무기"), ("armor", "방어구"), ("accessory", "장신구"),
            ("key", "중요 물품"))
ELEMENT_NAMES = {"light": "빛", "wind": "바람", "earth": "대지", "fire": "불", "dark": "어둠"}
HERO_MARK = (255, 200, 40)
MAP_COLORS = {"ground": (118, 150, 92), "path": (204, 176, 124), "water": (88, 150, 200), "lava": (224, 112, 52), "ice": (150, 196, 230), "snow": (226, 232, 240),
              "tree": (58, 104, 64), "rock": (120, 116, 112), "wall": (62, 52, 58), "floor": (150, 138, 128)}
MARKER_STYLE = {  # colour, label for the legend
    "chest": ((236, 196, 84), "상자"), "herb": ((150, 230, 120), "약초"), "town": ((250, 250, 240), "마을"),
    "dungeon": ((170, 120, 255), "던전"), "gate": ((250, 250, 240), "출입구"), "door": ((214, 150, 96), "문"),
    "exit": ((250, 250, 240), "나가는 길"), "stairs": ((120, 200, 255), "계단"), "boss": ((240, 70, 70), "보스"),
    "npc": ((255, 170, 200), "주민"), "shop": ((236, 196, 84), "상점"), "fountain": ((120, 200, 255), "분수"),
    "altar": ((170, 120, 255), "제단"), "bed": ((150, 230, 120), "침대"),
}


class StatusScene(BaseScene):
    def __init__(self, game, page="record"):
        super().__init__(game)
        self.field = game.field
        self.page = page
        self.clock = 0.0
        self.bag_scroll = 0
        self.bag_message = "↑↓ 고르기 · Enter 사용/장착"
        rows = self.bag_rows()
        self.bag_index = next((i for i, row in enumerate(rows) if row["kind"] not in ("header", "empty")), 0)

    # --- content ----------------------------------------------------------------------
    def skill_rows(self):
        return [{**skill, "learned": skill["level"] <= self.field.level} for skill in SKILLS.values()]

    def quest_rows(self):
        self.field.sync_quest_progress()
        rows = []
        for quest_id, name in QUEST_NAMES.items():
            quest = self.field.sub_quests[quest_id]
            status = quest["status"]
            if status == "COMPLETED":
                text = "완료"
            elif status == "NOT_STARTED":
                text = "미수락"
            elif quest["progress"] >= quest["target"]:
                text = f"{quest['progress']}/{quest['target']} · 보고하기"
            else:
                text = f"진행 중 {quest['progress']}/{quest['target']}"
            rows.append((name, text))
        return rows

    def seal_rows(self):
        return [(name, bool(self.field.quest_flags.get(flag))) for flag, name in SEALS]

    # --- input ------------------------------------------------------------------------
    def handle_events(self, events):
        for event in events:
            if event.type == pygame.KEYDOWN and event.key in (*TOGGLE_KEYS, pygame.K_ESCAPE):
                self._close()
            elif event.type == pygame.KEYDOWN and self.page == "bag" and event.key in (
                    pygame.K_UP, pygame.K_w, pygame.K_DOWN, pygame.K_s):
                self._move_bag(-1 if event.key in (pygame.K_UP, pygame.K_w) else 1)
            elif event.type == pygame.KEYDOWN and self.page == "bag" and event.key in (
                    pygame.K_RETURN, pygame.K_SPACE, pygame.K_z):
                self._use_bag_row()
            elif event.type == pygame.KEYDOWN and event.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_a, pygame.K_d):
                step = -1 if event.key in (pygame.K_LEFT, pygame.K_a) else 1
                order = [page for page, _ in PAGES]
                self.page = order[(order.index(self.page) + step) % len(order)]
                self.sfx("cursor")
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.close_rect().collidepoint(event.pos):
                    self._close()

    def _close(self):
        self.game.scene_name = self.field.world
        self.game.scene = self.field

    def update(self, dt):
        self.clock += dt

    @staticmethod
    def close_rect():
        return pygame.Rect(330, 526, 140, 34)

    # --- drawing ----------------------------------------------------------------------
    def draw(self, surface):
        ui.plank_strip(surface, (0, 0, surface.get_width(), surface.get_height()))
        ui.frame(surface, pygame.Rect(20, 14, 760, 572), "walnut", border=8)
        if self.page == "map":
            self._draw_map(surface)
        elif self.page == "bestiary":
            self._draw_bestiary(surface)
        elif self.page == "fishing":
            self._draw_fishing(surface)
        elif self.page == "achievements":
            self._draw_achievements(surface)
        elif self.page == "bag":
            self._draw_bag(surface)
        else:
            self._draw_record(surface)
        for index, (page, label) in enumerate(PAGES):
            self.button(surface, pygame.Rect(392 + index * 63, 28, 58, 30), label, page == self.page, 14)
        self.button(surface, self.close_rect(), "닫기", False, 18)
        self.text(surface, "←→ 페이지 · I / Tab / ESC 닫기", (400, 570), 13,
                  self.game.colors["muted"], True)

    # --- bag page ----------------------------------------------------------------------
    def bag_rows(self):
        """Everything carried, grouped under section headers (empty sections say so)."""
        f = self.field
        groups = {
            "consumable": [{"kind": "consumable", "id": item_id, "label": f"{info['name']} ×{f.item_count(item_id)}"}
                           for item_id, info in CONSUMABLES.items() if f.item_count(item_id) > 0],
            "weapon": [{"kind": "weapon", "id": item_id, "equipped": item_id == f.weapon,
                        "label": WEAPONS[item_id]["name"] + (f" +{f.upgrades[item_id]}" if f.upgrades.get(item_id) else "")}
                       for item_id in f.owned_weapons if item_id in WEAPONS],
            "armor": [{"kind": "armor", "id": item_id, "equipped": item_id == f.armor,
                       "label": ARMORS[item_id]["name"] + (f" +{f.upgrades[item_id]}" if f.upgrades.get(item_id) else "")}
                      for item_id in f.owned_armors if item_id in ARMORS],
            "accessory": [{"kind": "accessory", "id": item_id, "equipped": item_id == f.accessory,
                           "label": ACCESSORIES[item_id]["name"]}
                          for item_id in f.owned_accessories if item_id in ACCESSORIES],
            "key": [{"kind": "key", "id": item_id, "label": ITEM_NAMES.get(item_id, item_id)}
                    for item_id in sorted(f.quest_items)],
            "food": self._food_rows(),
        }
        rows = []
        for kind, title in SECTIONS:
            rows.append({"kind": "header", "label": title})
            rows.extend(groups[kind] or [{"kind": "empty", "label": "  (없음)"}])
        return rows

    def _food_rows(self):
        from gameplay.fishing import FISH
        from gameplay.ingredients import INGREDIENTS
        f = self.field
        rows = [{"kind": "food", "id": fish, "source": "fish", "label": f"{FISH[fish]['name']} ×{count}"}
                for fish, count in getattr(f, "fish_bag", {}).items()]
        rows += [{"kind": "food", "id": item, "source": "ingredient", "label": f"{INGREDIENTS[item]['name']} ×{count}"}
                 for item, count in getattr(f, "ingredients", {}).items()]
        from gameplay.garden import CROPS
        rows += [{"kind": "food", "id": crop, "source": "crop", "label": f"{CROPS[crop]['name']} ×{count}"}
                 for crop, count in getattr(f, "crop_bag", {}).items()]
        return rows

    def visible_range(self):
        return self.bag_scroll, self.bag_scroll + BAG_ROWS_VISIBLE

    def _move_bag(self, step):
        rows = self.bag_rows()
        index = self.bag_index
        for _ in range(len(rows)):
            index = (index + step) % len(rows)
            if rows[index]["kind"] not in ("header", "empty"):
                break
        self.bag_index = index
        if self.bag_index < self.bag_scroll:
            self.bag_scroll = max(0, self.bag_index - 1)
        elif self.bag_index >= self.bag_scroll + BAG_ROWS_VISIBLE:
            self.bag_scroll = self.bag_index - BAG_ROWS_VISIBLE + 1
        self.sfx("cursor")

    def _use_bag_row(self):
        rows = self.bag_rows()
        if not rows or self.bag_index >= len(rows):
            return
        row, f = rows[self.bag_index], self.field
        if row["kind"] == "consumable":
            used, self.bag_message = f.use_item_outside(row["id"])
            if not used:
                self.sfx("cursor")
            self._clamp_bag()
        elif row["kind"] == "food":
            self.bag_message = "요리 재료입니다. 여관 로사에게 가져가면 요리해 주고, 로건은 사 줍니다."
            self.sfx("cursor")
        elif row["kind"] in ("weapon", "armor"):
            if row.get("equipped"):
                self.bag_message = "이미 장착 중입니다."
                return
            f.equip(row["kind"], row["id"])
            self.sfx("confirm")
            self.bag_message = f"{row['label']}을(를) 장착했습니다."
            self.game.save_game()
        elif row["kind"] == "accessory":
            if row.get("equipped"):
                f.unequip_accessory()
                self.bag_message = f"{row['label']}을(를) 뺐습니다."
            else:
                f.equip("accessory", row["id"])
                self.bag_message = f"{row['label']}을(를) 장착했습니다."
            self.sfx("confirm")
            self.game.save_game()
        else:
            self.bag_message = "중요한 물건이다. 소중히 간직하자."

    def _clamp_bag(self):
        """After a consumable runs out its row vanishes: keep the cursor on a real row."""
        rows = self.bag_rows()
        self.bag_index = min(self.bag_index, len(rows) - 1)
        if rows[self.bag_index]["kind"] in ("header", "empty"):
            self._move_bag(1)

    def _bag_details(self, row):
        f = self.field
        kind, item_id = row["kind"], row.get("id")
        if kind == "consumable":
            info = CONSUMABLES[item_id]
            return info["name"], [info["desc"], f"보유 {f.item_count(item_id)} / {f.item_cap(item_id)}"], "Enter: 사용"
        if kind == "weapon":
            info = WEAPONS[item_id]
            level = f.upgrades.get(item_id, 0)
            lines = [info.get("desc", ""), f"공격력 +{info['attack'] + 3 * level}" + (f" (강화 +{level})" if level else "")]
            return info["name"], lines, "장착 중" if row.get("equipped") else "Enter: 장착"
        if kind == "armor":
            info = ARMORS[item_id]
            level = f.upgrades.get(item_id, 0)
            stats = f"방어력 +{info['defense'] + 2 * level}" + (f", HP +{info['health']}" if info.get("health") else "") \
                + (f", MP +{info['mp']}" if info.get("mp") else "")
            lines = [info.get("desc", ""), stats + (f" (강화 +{level})" if level else "")]
            return info["name"], lines, "장착 중" if row.get("equipped") else "Enter: 장착"
        if kind == "food":
            from gameplay.fishing import FISH
            from gameplay.ingredients import INGREDIENTS
            from gameplay.garden import CROPS
            info = {"fish": FISH, "crop": CROPS}.get(row["source"], INGREDIENTS)[item_id]
            return info["name"], [info["desc"], f"로건에게 팔면 {info['price']}G"], "여관 로사의 요리 재료"
        if kind == "accessory":
            info = ACCESSORIES[item_id]
            return info["name"], [info["desc"]], "장착 중 · Enter: 빼기" if row.get("equipped") else "Enter: 장착"
        return ITEM_NAMES.get(item_id, item_id), [ITEM_DESCS.get(item_id, "")], ""

    def _draw_bag(self, surface):
        colors = self.game.colors
        self.text(surface, "가방", (210, 44), 28, colors["gold"], True)
        listing = ui.frame(surface, pygame.Rect(40, 76, 330, 440), "parchment")
        rows = self.bag_rows()
        first, last = self.visible_range()
        for slot, index in enumerate(range(first, min(last, len(rows)))):
            row = rows[index]
            y = listing.y + 8 + slot * 26
            if row["kind"] == "header":
                self._ink(surface, row["label"], (listing.x + 10, y + 2), 15)
                pygame.draw.line(surface, ui.PARCHMENT_SHADE, (listing.x + 90, y + 13), (listing.right - 10, y + 13), 2)
                continue
            if index == self.bag_index:
                pygame.draw.rect(surface, (226, 200, 140), (listing.x + 4, y, listing.width - 8, 24), border_radius=4)
            label = row["label"] + ("  [장착]" if row.get("equipped") else "")
            self._ink(surface, label, (listing.x + 22, y + 4), 14, soft=row["kind"] == "empty")
        if len(rows) > BAG_ROWS_VISIBLE:
            self.text(surface, f"{first + 1}-{min(last, len(rows))} / {len(rows)}  ↑↓ 스크롤",
                      (listing.centerx, listing.bottom + 16), 12, self.game.colors["muted"], True)
        detail = ui.frame(surface, pygame.Rect(386, 76, 374, 440), "parchment")
        row = rows[self.bag_index] if rows else {"kind": "empty"}
        if row["kind"] not in ("header", "empty"):
            name, lines, action = self._bag_details(row)
            self._ink(surface, name, (detail.x + 16, detail.y + 14), 20)
            y = detail.y + 54
            for line in lines:
                for chunk in self._wrap(line, 15, detail.width - 32):
                    self._ink(surface, chunk, (detail.x + 16, y), 15, soft=True)
                    y += 24
            if action:
                self._ink(surface, action, (detail.x + 16, detail.bottom - 70), 15)
        for index, chunk in enumerate(self._wrap(self.bag_message, 14, detail.width - 32)[:2]):
            self._ink(surface, chunk, (detail.x + 16, detail.bottom - 42 + index * 18), 14)

    def _wrap(self, text, size, width):
        words, rows, current = str(text).split(), [], ""
        for word in words:
            candidate = f"{current} {word}".strip()
            if self.game.font(size).size(candidate)[0] > width and current:
                rows.append(current)
                current = word
            else:
                current = candidate
        if current:
            rows.append(current)
        return rows

    # --- achievements page ------------------------------------------------------------
    @staticmethod
    def achievement_cells():
        """Three columns; rows get shorter as achievements are added so they stay above 닫기."""
        from gameplay.achievements import ACHIEVEMENTS
        rows = -(-len(ACHIEVEMENTS) // 3)
        pitch = min(82, (520 - 98) // rows)
        return [pygame.Rect(40 + (i % 3) * 242, 98 + (i // 3) * pitch, 236, pitch - 6)
                for i in range(len(ACHIEVEMENTS))]

    def _draw_achievements(self, surface):
        from gameplay.achievements import ACHIEVEMENTS
        colors, unlocked = self.game.colors, self.field.achievements
        self.text(surface, "업적", (210, 44), 28, colors["gold"], True)
        self.text(surface, f"달성 {len(unlocked)}/{len(ACHIEVEMENTS)}", (400, 80), 15, colors["cream"], True)
        for (achievement_id, achievement), cell in zip(ACHIEVEMENTS.items(), self.achievement_cells()):
            done = achievement_id in unlocked
            body = ui.frame(surface, cell, "parchment", done)
            star = self.game.font(22).render("★" if done else "·", True, (200, 150, 40) if done else ui.INK_SOFT)
            surface.blit(star, star.get_rect(center=(body.x + 18, body.centery)))
            self._ink(surface, achievement["name"], (body.x + 36, body.centery - 20), 15, soft=not done)
            self._ink(surface, achievement["desc"], (body.x + 36, body.centery + 4), 12, soft=True)

    # --- bestiary page ----------------------------------------------------------------
    def bestiary_rows(self):
        """Every enemy; its ingredient drop is named once it has been beaten at least once."""
        from gameplay.ingredients import DROPS
        book = getattr(self.field, "bestiary", {})
        return [{"id": enemy_id, "seen": enemy_id in book, "defeats": book.get(enemy_id, 0),
                 "drop": DROPS[enemy_id][0] if enemy_id in DROPS else None,
                 "drop_known": enemy_id in DROPS and book.get(enemy_id, 0) > 0,
                 "boss": enemy["pattern"] in BOSS_PATTERNS, **{k: enemy[k] for k in ("name", "sprite", "weak")}}
                for enemy_id, enemy in ENEMIES.items()]

    @staticmethod
    def bestiary_cells():
        cols, width, height = 6, 118, 100
        return [pygame.Rect(46 + (i % cols) * (width + 2), 98 + (i // cols) * (height + 4), width, height)
                for i in range(len(ENEMIES))]

    def gear_collection(self):
        f = self.field
        owned = set(f.owned_weapons) | set(f.owned_armors) | set(f.owned_accessories)
        everything = (set(WEAPONS) | set(ARMORS) | set(ACCESSORIES)) - LEGACY_IDS
        return len(owned & everything), len(everything)

    def _draw_bestiary(self, surface):
        colors = self.game.colors
        rows = self.bestiary_rows()
        seen = sum(row["seen"] for row in rows)
        owned, total = self.gear_collection()
        self.text(surface, "도감", (210, 44), 28, colors["gold"], True)
        self.text(surface, f"만난 적 {seen}/{len(rows)}  ·  모은 장비 {owned}/{total}", (400, 80), 15,
                  colors["cream"], True)
        for row, cell in zip(rows, self.bestiary_cells()):
            body = ui.frame(surface, cell, "parchment")
            image = fit_sprite(row["sprite"], (44, 40))
            if not row["seen"]:
                image = image.copy()
                image.fill((0, 0, 0, 255), special_flags=pygame.BLEND_RGB_MULT)
                image.fill((72, 62, 60, 0), special_flags=pygame.BLEND_RGB_ADD)  # one flat silhouette tone
            surface.blit(image, image.get_rect(midbottom=(body.centerx, body.y + 44)))
            name = row["name"] if row["seen"] else "???"
            color = (150, 96, 40) if row["boss"] and row["seen"] else ui.INK
            label = self.game.font(12).render(name, True, color)
            surface.blit(label, label.get_rect(midtop=(body.centerx, body.y + 46)))
            if row["seen"]:
                weak = "·".join(ELEMENT_NAMES.get(e, e) for e in row["weak"]) or "없음"
                detail = self.game.font(11).render(f"약점 {weak} · 처치 {row['defeats']}", True, ui.INK_SOFT)
                surface.blit(detail, detail.get_rect(midtop=(body.centerx, body.y + 62)))
                if row["drop"]:
                    self._draw_drop(surface, body, row)

    def _draw_drop(self, surface, body, row):
        """Third line of a bestiary cell: the ingredient it drops (??? until it is beaten)."""
        from gameplay.ingredients import INGREDIENTS
        from utils.fish_art import draw_ingredient
        name = INGREDIENTS[row["drop"]]["name"] if row["drop_known"] else "???"
        label = self.game.font(11).render(f"재료 {name}", True, (120, 84, 40) if row["drop_known"] else ui.INK_SOFT)
        rect = label.get_rect(midtop=(body.centerx + (8 if row["drop_known"] else 0), body.y + 77))
        surface.blit(label, rect)
        if row["drop_known"]:
            draw_ingredient(surface, (rect.left - 10, rect.centery), row["drop"], 14)

    # --- fishing page ----------------------------------------------------------------
    def fishing_rows(self):
        from gameplay.fishing import FISH
        log, bag = getattr(self.field, "fish_log", {}), getattr(self.field, "fish_bag", {})
        return [{"id": fish_id, "caught": fish_id in log, "count": log.get(fish_id, 0),
                 "carried": bag.get(fish_id, 0), "night": bool(fish.get("night")),
                 **{k: fish[k] for k in ("name", "price", "desc")}}
                for fish_id, fish in FISH.items()]

    @staticmethod
    def fishing_cells(count):
        """3 columns while they fit in three rows, else 4 narrower columns."""
        cols = 3 if count <= 9 else 4
        width = (716 - (cols - 1) * 4) // cols
        rows = -(-count // cols)
        height = min(122, (388 - (rows - 1) * 4) // rows)
        return [pygame.Rect(46 + (i % cols) * (width + 4), 102 + (i // cols) * (height + 4), width, height)
                for i in range(count)]

    def _draw_fishing(self, surface):
        from utils.fish_art import draw_fish
        from gameplay.fishing import sale_value
        colors = self.game.colors
        rows = self.fishing_rows()
        caught = sum(row["caught"] for row in rows)
        total = sum(row["count"] for row in rows)
        carried = getattr(self.field, "fish_bag", {})
        self.text(surface, "낚시", (210, 44), 28, colors["gold"], True)
        self.text(surface, f"낚은 종류 {caught}/{len(rows)}  ·  모두 {total}마리  ·  가진 물고기 "
                           f"{sum(carried.values())}마리 ({sale_value(carried)}G)", (400, 82), 15, colors["cream"], True)
        for row, cell in zip(rows, self.fishing_cells(len(rows))):
            body = ui.frame(surface, cell, "parchment")
            narrow = cell.width < 200
            fish_size, text_x = (40, body.x + 70) if narrow else (56, body.x + 92)
            draw_fish(surface, (body.x + (34 if narrow else 46), body.y + 30), row["id"], fish_size,
                      silhouette=not row["caught"])
            self._ink(surface, row["name"] if row["caught"] else "???", (text_x, body.y + 12), 15 if narrow else 16,
                      soft=not row["caught"])
            if row["night"] and not row["caught"]:
                self._ink(surface, "밤에만 낚임", (text_x, body.y + 34), 12, soft=True)
            if row["caught"]:
                night = " · 밤" if row["night"] else ""
                self._ink(surface, f"{row['price']}G · 낚음 {row['count']}{night}", (text_x, body.y + 34), 12, soft=True)
                for line, text in enumerate(self._wrap(row["desc"], 12, body.width - 24)):
                    self._ink(surface, text, (body.x + 12, body.y + 66 + line * 18), 12, soft=True)
                if row["carried"]:
                    self._ink(surface, f"가방에 {row['carried']}마리", (body.x + 12, body.bottom - 22), 12)
        from gameplay import fish_dex
        pages = " · ".join(f"{info['name']} {'완성' if fish_dex.area_done(self.field, area) else '%d/%d' % fish_dex.progress(self.field, area)}"
                           for area, info in fish_dex.AREAS.items())
        self.text(surface, "도감: " + pages, (400, 484), 13, colors["gold"], True)
        best, wins = getattr(self.field, "contest_best", 0), getattr(self.field, "contest_wins", 0)
        footer = f"낚시 대회 최고 {best}점 · 우승 {wins}회" if best else "마을 연못의 낚시꾼 브람이 낚시 대회를 엽니다"
        self.text(surface, footer + " · 물고기는 잡화상 로건이 사 줍니다", (400, 502), 13, colors["muted"], True)

    # --- map page ---------------------------------------------------------------------
    def map_rect(self):
        f = self.field
        cell = max(4, min(720 // f.COLS, 400 // f.ROWS))
        width, height = f.COLS * cell, f.ROWS * cell
        return pygame.Rect(400 - width // 2, 74 + (400 - height) // 2, width, height)

    def _tile_color(self, x, y):
        f = self.field
        indoor = hasattr(f, "floor_tile") or hasattr(f, "ROOM")
        if (x, y) in getattr(f, "lava", ()):
            return MAP_COLORS["lava"]
        if (x, y) in getattr(f, "water", ()):
            return MAP_COLORS["water"]
        if (x, y) in getattr(f, "ice", ()):
            return MAP_COLORS["ice"]
        if (x, y) in getattr(f, "trees", ()):
            return MAP_COLORS["tree"]
        if (x, y) in getattr(f, "rocks", ()):
            return MAP_COLORS["rock"]
        if (x, y) in f.walls:
            return MAP_COLORS["wall"]
        if (x, y) in getattr(f, "path", ()):
            return MAP_COLORS["path"]
        if indoor:
            return MAP_COLORS["floor"]
        return MAP_COLORS["snow"] if getattr(f, "theme", "") == "snow" else MAP_COLORS["ground"]

    def _draw_map(self, surface):
        f, colors = self.field, self.game.colors
        self.text(surface, f"지도 · {f.hud_title()}", (230, 44), 24, colors["gold"], True)
        rect = self.map_rect()
        cell = rect.width // f.COLS
        ui.frame(surface, rect.inflate(16, 16), "walnut")
        for y in range(f.ROWS):
            for x in range(f.COLS):
                surface.fill(self._tile_color(x, y), (rect.x + x * cell, rect.y + y * cell, cell, cell))
        kinds = []
        for kind, (x, y) in f.map_markers():
            color, _label = MARKER_STYLE.get(kind, ((255, 255, 255), kind))
            center = (rect.x + x * cell + cell // 2, rect.y + y * cell + cell // 2)
            radius = max(3, cell // 2)
            pygame.draw.circle(surface, ui.OUTLINE, center, radius + 1)
            pygame.draw.circle(surface, color, center, radius)
            if kind not in kinds:
                kinds.append(kind)
        # The hero blinks so it stands out from the markers.
        px = rect.x + int(f.player["x"] * cell) + cell // 2
        py = rect.y + int(f.player["y"] * cell) + cell // 2
        if int(self.clock * 3) % 2 == 0:
            size = max(4, cell // 2 + 2)
            pygame.draw.circle(surface, ui.OUTLINE, (px, py), size + 3)
            pygame.draw.circle(surface, HERO_MARK, (px, py), size + 2)
            pygame.draw.circle(surface, (255, 255, 255), (px, py), size - 1)
        legend = [("나", HERO_MARK)] + [(MARKER_STYLE[k][1], MARKER_STYLE[k][0]) for k in kinds if k in MARKER_STYLE]
        x = 400 - sum(self.game.font(13).size(label)[0] + 26 for label, _ in legend) // 2
        for label, color in legend:
            pygame.draw.circle(surface, ui.OUTLINE, (x + 6, 490), 6)
            pygame.draw.circle(surface, color, (x + 6, 490), 5)
            image = self.game.font(13).render(label, True, colors["cream"])
            surface.blit(image, (x + 15, 482))
            x += image.get_width() + 26
        self.text(surface, "다음 목표: " + next_objective(f), (400, 514), 15, colors["gold"], True)

    # --- record page ------------------------------------------------------------------
    def _draw_record(self, surface):
        f, colors = self.field, self.game.colors
        title = "수호자의 기록" + (f" · {f.cycle}회차" if f.cycle > 1 else "")
        self.text(surface, title, (230, 44), 26, colors["gold"], True)

        # Left: portrait and core stats.
        card = ui.frame(surface, pygame.Rect(40, 72, 230, 444), "parchment")
        hero = hero_sprite(f.weapon, f.armor, (96, 144))
        surface.blit(hero, (card.centerx - 48, card.y + 10))
        y = card.y + 162
        self._ink(surface, f"Lv.{f.level}", (card.x + 12, y), 20)
        need = xp_to_next(f.level)
        self._ink(surface, f"EXP {f.xp}/{need}", (card.right - 12, y + 3), 14, right=True)
        ui.bar(surface, pygame.Rect(card.x + 12, y + 26, card.width - 24, 8), f.xp, need, (214, 172, 88))
        y += 44
        for label, value, maximum, color in (("HP", f.hp, f.max_hp, (196, 72, 60)),
                                             ("MP", f.mp, f.max_mp, (70, 120, 190))):
            self._ink(surface, label, (card.x + 12, y), 15)
            self._ink(surface, f"{value}/{maximum}", (card.right - 12, y), 15, right=True)
            ui.bar(surface, pygame.Rect(card.x + 12, y + 20, card.width - 24, 10), value, maximum, color)
            y += 38
        weapon, armor, accessory = f.weapon_info, f.armor_info, f.accessory_info
        attack_detail = f"기본 {f.atk} + 무기 {weapon['attack'] + 3 * f.upgrades.get(f.weapon, 0)}"
        if accessory.get("attack"):
            attack_detail += f" + 장신구 {accessory['attack']}"
        defense_detail = f"기본 {f.defense} + 방어구 {armor['defense'] + 2 * f.upgrades.get(f.armor, 0)}"
        if accessory.get("defense"):
            defense_detail += f" + 장신구 {accessory['defense']}"
        from gameplay.cooking import meal_bonus
        if meal_bonus(f, "attack"):
            attack_detail += f" + 식사 {meal_bonus(f, 'attack')}"
        if meal_bonus(f, "defense"):
            defense_detail += f" + 식사 {meal_bonus(f, 'defense')}"
        for label, total, detail in (("공격력", f.attack_power, attack_detail),
                                     ("방어력", f.defense_power, defense_detail)):
            self._ink(surface, label, (card.x + 12, y), 15)
            self._ink(surface, str(total), (card.right - 12, y), 17, right=True)
            self._ink(surface, detail, (card.x + 12, y + 19), 12, soft=True)
            y += 42
        if f.evasion:
            self._ink(surface, f"회피 {f.evasion}%", (card.x + 12, y), 13, soft=True)
            y += 20
        if getattr(f, "meal", None):
            from gameplay.cooking import RECIPES, meal_text
            recipe = RECIPES[f.meal["id"]]
            self._ink(surface, f"식사: {recipe['name']} (전투 {f.meal['battles']}번 남음)", (card.x + 12, y), 12)
            for index, chunk in enumerate(self._wrap(meal_text(recipe), 12, card.width - 24)[:2]):
                self._ink(surface, chunk, (card.x + 12, y + 16 + index * 15), 12, soft=True)

        # Right top: gear and items.
        gear = ui.frame(surface, pygame.Rect(286, 72, 474, 124), "parchment")
        self._ink(surface, "장비 · 소지품", (gear.x + 12, gear.y + 6), 16)
        forged = lambda item_id: f" +{f.upgrades[item_id]}" if f.upgrades.get(item_id) else ""
        self._ink(surface, f"무기  {weapon['name']}{forged(f.weapon)} ({weapon['desc'] if weapon.get('element') else '공격 +' + str(weapon['attack'])})",
                  (gear.x + 12, gear.y + 28), 13)
        self._ink(surface, f"방어구  {armor['name']}{forged(f.armor)} (방어 +{armor['defense']})", (gear.x + 12, gear.y + 45), 13)
        self._ink(surface, "장신구  " + (f"{accessory['name']} ({accessory['desc']})" if accessory else "없음"),
                  (gear.x + 12, gear.y + 62), 13, soft=not accessory)
        ui.coin(surface, (gear.right - 90, gear.y + 15))
        self._ink(surface, f"{f.gold} G", (gear.right - 12, gear.y + 7), 16, right=True)
        self._ink(surface, f"회복약(소) {f.potions}/{POTION_CAP}   고급 회복약 {f.high_potions}/{POTION_CAP}",
                  (gear.x + 12, gear.y + 80), 13)
        items = [ITEM_NAMES.get(item, item) for item in sorted(f.quest_items)]
        self._ink(surface, "중요 물품  " + (", ".join(items) if items else "없음"), (gear.x + 12, gear.y + 97),
                  13, soft=not items)

        # Right middle: skills.
        skills = ui.frame(surface, pygame.Rect(286, 204, 474, 146), "parchment")
        self._ink(surface, "기술", (skills.x + 12, skills.y + 6), 16)
        for index, skill in enumerate(self.skill_rows()):
            col, row = index % 3, index // 3
            x, y = skills.x + 12 + col * 152, skills.y + 28 + row * 38
            if skill["learned"]:
                self._ink(surface, f"{skill['name']}  {skill['mp']}MP", (x, y), 14)
                self._ink(surface, skill["desc"], (x, y + 18), 12, soft=True)
            else:
                self._ink(surface, f"??? (Lv.{skill['level']}에 습득)", (x, y), 14, soft=True)

        # Right bottom: seals and side quests.
        quests = ui.frame(surface, pygame.Rect(286, 358, 474, 158), "parchment")
        self._ink(surface, "제단의 인장", (quests.x + 12, quests.y + 6), 16)
        for index, (name, done) in enumerate(self.seal_rows()):
            x = quests.x + 12 + index * 114
            box = pygame.Rect(x, quests.y + 32, 14, 14)
            pygame.draw.rect(surface, ui.INK_SOFT, box, 2)
            if done:
                pygame.draw.rect(surface, (214, 172, 88), box.inflate(-6, -6))
            self._ink(surface, name, (x + 20, quests.y + 31), 13, soft=not done)
        self._ink(surface, "마을 사람들의 부탁", (quests.x + 12, quests.y + 54), 15)
        for index, (name, text) in enumerate(self.quest_rows()):
            col, row = divmod(index, 6)  # 3 columns x 6 rows fit 18 requests
            x, y = quests.x + 10 + col * 153, quests.y + 70 + row * 13
            self._ink(surface, name, (x, y), 11)
            short = text.replace("진행 중 ", "").replace(" · 보고하기", " 보고")
            self._ink(surface, short, (x + 146, y), 11, right=True, soft=text == "미수락")


    def _ink(self, surface, value, pos, size, right=False, soft=False):
        image = self.game.font(size).render(str(value), True, ui.INK_SOFT if soft else ui.INK)
        rect = image.get_rect(topright=pos) if right else image.get_rect(topleft=pos)
        surface.blit(image, rect)
        return rect
