"""Rosa's counter at the Sleepy Bear: rest for the night, or have a fish or ingredient dish cooked."""

import math

import pygame

from gameplay.cooking import RECIPES, bonus_text, can_cook, cook, effect_text, hints, is_unlocked, needs
from scenes.base_scene import BaseScene
from utils import dish_art, ui
from utils.fish_art import draw_fish, draw_ingredient

ROW_PITCH = 34  # 12 rows (rest + 11 fish dishes) above the message box
TABS = (("fish", "생선 요리"), ("ingredient", "재료 요리"), ("garden", "텃밭 요리"))
# The cooking show after an order: ingredients drop in, the pot boils, a puff of steam, the dish.
DROP_END, POOF_AT, REVEAL_AT, COOK_TIME = 0.75, 1.1, 1.3, 2.6
SHOW = pygame.Rect(170, 70, 460, 400)


def recipe_tab(recipe):
    return "garden" if recipe.get("crops") else "ingredient" if recipe.get("ingredients") else "fish"


def tab_recipes(tab):
    """Fish dishes boost stats; enemy-ingredient dishes have special effects; garden dishes use crops."""
    return [rid for rid, r in RECIPES.items() if recipe_tab(r) == tab]


class CookingScene(BaseScene):
    def __init__(self, game, field):
        super().__init__(game)
        self.field = field
        self.tab = "fish"
        self.rows = ["rest", *tab_recipes(self.tab)]
        self.index = 0  # resting stays the default, as before cooking existed
        self.message = "로사: 묵어 갈래요, 아니면 뭐 좀 만들어 줄까요?"
        self.clock = 0.0
        self.show = None  # {"id", "t", "items"} while Rosa cooks an order

    # --- input ------------------------------------------------------------------------
    def handle_events(self, events):
        for event in events:
            if self.show is not None:
                self._show_event(event)
                continue
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                    self._close()
                elif event.key in (pygame.K_UP, pygame.K_w, pygame.K_DOWN, pygame.K_s):
                    step = -1 if event.key in (pygame.K_UP, pygame.K_w) else 1
                    self.index = (self.index + step) % len(self.rows)
                    self.sfx("cursor")
                elif event.key in (pygame.K_LEFT, pygame.K_a, pygame.K_RIGHT, pygame.K_d):
                    self._switch_tab(-1 if event.key in (pygame.K_LEFT, pygame.K_a) else 1)
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_z):
                    self._choose()
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.close_rect().collidepoint(event.pos):
                    self._close()
                for (tab, _), rect in zip(TABS, self.tab_rects()):
                    if rect.collidepoint(event.pos) and tab != self.tab:
                        self._switch_tab(to=tab)
                        break
                for index, rect in enumerate(self.row_rects()):
                    if rect.collidepoint(event.pos):
                        if index == self.index:
                            self._choose()
                        else:
                            self.index = index
                            self.sfx("cursor")

    def _show_event(self, event):
        """During the cooking show: ESC still leaves, Enter/click skips to the dish, then closes it."""
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
            self._close()
        elif ((event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_z))
              or (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1)):
            if self.show["t"] < REVEAL_AT:
                self.show["t"] = REVEAL_AT
                self.sfx("chest")
            else:
                self.show = None

    def row_label(self, row):
        if row == "rest":
            return f"하룻밤 묵기  ·  {self.field.inn_price()}G"
        return RECIPES[row]["name"] if is_unlocked(self.field, row) else "???"

    def _switch_tab(self, step=1, to=None):
        names = [tab for tab, _ in TABS]
        self.tab = to or names[(names.index(self.tab) + step) % len(names)]
        self.rows = ["rest", *tab_recipes(self.tab)]
        self.index = min(self.index, len(self.rows) - 1)
        self.sfx("cursor")

    def _choose(self):
        row = self.rows[self.index]
        if row == "rest":
            self.field.offer_inn_rest()
            return
        going_in = [(bag, item) for bag, item, count, _ in needs(RECIPES[row]) for _ in range(count)][:5]
        cooked, message = cook(self.field, row)
        self.message = ("로사: " + message) if not cooked else message
        if cooked:
            self.sfx("heal")
            self.game.save_game()
            self.show = {"id": row, "t": 0.0, "items": going_in}
        else:
            self.sfx("miss")

    def _close(self):
        self.sfx("cursor")
        self.field.message = "로사: 또 와요!"
        self.game.scene, self.game.scene_name = self.field, self.field.world

    def update(self, dt):
        self.clock += dt
        if self.show is not None:
            before = self.show["t"]
            self.show["t"] += dt
            if before < REVEAL_AT <= self.show["t"]:
                self.sfx("chest")
            if self.show["t"] >= COOK_TIME:
                self.show = None

    # --- layout -----------------------------------------------------------------------
    @staticmethod
    def tab_rects():
        return [pygame.Rect(44 + index * 102, 72, 98, 30) for index in range(len(TABS))]

    def row_rects(self):
        return [pygame.Rect(44, 110 + index * ROW_PITCH, 300, ROW_PITCH - 4) for index in range(len(self.rows))]

    @staticmethod
    def close_rect():
        return pygame.Rect(620, 538, 140, 38)

    # --- drawing ----------------------------------------------------------------------
    def draw(self, surface):
        colors, field = self.game.colors, self.field
        ui.plank_strip(surface, (0, 0, surface.get_width(), surface.get_height()))
        ui.frame(surface, pygame.Rect(20, 14, 760, 512), "walnut", border=8)
        self.text(surface, "여관 「졸린 곰」 · 로사의 부엌", (230, 42), 24, colors["gold"], True)
        gold = self.text(surface, f"{field.gold} G", (700, 42), 18, colors["cream"], True)
        known = sum(is_unlocked(field, rid) for rid in RECIPES)
        self.text(surface, f"레시피 {known}/{len(RECIPES)} · 생선 {sum(field.fish_bag.values())} · "
                           f"재료 {sum(field.ingredients.values())} · 작물 {sum(field.crop_bag.values())}",
                  (608, 87), 13, colors["cream"], True)
        for (tab, label), rect in zip(TABS, self.tab_rects()):
            self.button(surface, rect, label, tab == self.tab, 15)
        ui.coin(surface, (gold.left - 14, gold.centery))
        for index, (row, rect) in enumerate(zip(self.rows, self.row_rects())):
            body = ui.frame(surface, rect, "parchment", index == self.index)
            label = self.row_label(row)
            soft = row != "rest" and not can_cook(field, row)[0]
            mark = "★" if row in field.recipes_cooked else ""
            text = self.game.font(15).render(label, True, ui.INK_SOFT if soft else ui.INK)
            surface.blit(text, text.get_rect(midleft=(body.x + 12, body.centery)))
            if mark:
                star = self.game.font(15).render(mark, True, (200, 150, 40))
                surface.blit(star, star.get_rect(midright=(body.right - 10, body.centery)))
        self._draw_detail(surface)
        ui.frame(surface, pygame.Rect(20, 532, 590, 52), "parchment")
        surface.blit(self.game.font(15).render(self.message, True, ui.INK), (34, 540))
        surface.blit(self.game.font(12).render("↑↓ 고르기 · ←→ 요리 종류 · Enter 주문 · ESC 나가기 · ★ 먹어 본 요리", True,
                                               ui.INK_SOFT), (34, 563))
        self.button(surface, self.close_rect(), "나가기", False, 17)
        if self.show is not None:
            self._draw_show(surface)

    def _ink(self, surface, value, pos, size, soft=False, color=None):
        image = self.game.font(size).render(str(value), True, color or (ui.INK_SOFT if soft else ui.INK))
        surface.blit(image, pos)
        return image.get_rect(topleft=pos)

    def _draw_detail(self, surface):
        field = self.field
        card = ui.frame(surface, pygame.Rect(360, 110, 396, 316), "parchment")
        x, y = card.x + 16, card.y + 12
        row = self.rows[self.index]
        if row == "rest":
            self._ink(surface, "하룻밤 묵기", (x, y), 20)
            self._ink(surface, f"{field.inn_price()}G · HP와 MP가 모두 회복됩니다.", (x, y + 34), 14, soft=True)
            self._ink(surface, "로사: 이불은 방금 햇볕에 말렸어요.", (x, y + 60), 14, soft=True)
        elif not is_unlocked(field, row):
            self._ink(surface, "??? (아직 모르는 요리)", (x, y), 20)
            self._ink(surface, "필요한 재료를 모두 한 번씩 구하면 로사가 떠올려요.", (x, y + 32), 13, soft=True)
            self._ink(surface, "힌트", (x, y + 66), 15)
            for index, line in enumerate(hints(field, row)):
                self._ink(surface, "· " + line, (x, y + 92 + index * 24), 13 if len(line) < 30 else 12,
                          soft=line.endswith("있음"))
        else:
            recipe = RECIPES[row]
            self._ink(surface, recipe["name"], (x, y), 20)
            self._ink(surface, recipe["desc"], (x, y + 30), 13, soft=True)
            effect = bonus_text(recipe["bonus"]) or effect_text(recipe)
            self._ink(surface, f"효과: {effect}", (x, y + 58), 15 if len(effect) < 26 else 13, color=(60, 110, 60))
            self._ink(surface, f"다음 전투 {recipe['battles']}번 동안 · 재료값 {recipe['fee']}G", (x, y + 82), 14)
            self._ink(surface, "필요한 재료", (x, y + 116), 14)
            for index, (bag, item, count, name) in enumerate(needs(recipe)):
                top = y + 140 + index * 42
                have = getattr(field, bag).get(item, 0)
                if bag == "fish_bag":
                    known = item in field.fish_log
                    draw_fish(surface, (x + 26, top + 16), item, 40, silhouette=not known)
                elif bag == "crop_bag":
                    from utils.garden_art import draw_crop
                    known = item in field.crop_log or item in field.crop_bag
                    draw_crop(surface, (x + 26, top + 16), item, 34, silhouette=not known)
                else:
                    known = True
                    draw_ingredient(surface, (x + 26, top + 16), item, 32)
                self._ink(surface, f"{name if known else '???'}  {have}/{count}", (x + 62, top + 6), 15,
                          color=(60, 110, 60) if have >= count else (170, 70, 50))
        if field.meal:
            self._ink(surface, "새 요리를 먹으면 지금 식사 효과는 바뀝니다", (x, card.bottom - 60), 12, soft=True)
        meal = field.meal
        current = (f"지금 식사: {RECIPES[meal['id']]['name']} · 전투 {meal['battles']}번 남음" if meal
                   else "지금 식사: 없음")
        pygame.draw.line(surface, ui.PARCHMENT_SHADE, (card.x + 10, card.bottom - 40), (card.right - 10, card.bottom - 40))
        self._ink(surface, current, (x, card.bottom - 30), 14, soft=not meal)
        self._draw_counter(surface, row)

    def _draw_counter(self, surface, row):
        """Rosa's stove and the counter, with the chosen dish (or a covered plate) waiting on it."""
        strip = pygame.Rect(360, 432, 396, 88)
        pygame.draw.rect(surface, (70, 50, 40), strip)
        pygame.draw.rect(surface, (52, 36, 30), (strip.x, strip.y, strip.width, 6))
        for x in (strip.x + 230, strip.x + 300):  # hanging ladle and pan
            pygame.draw.line(surface, (150, 150, 160), (x, strip.y + 4), (x, strip.y + 26), 2)
        pygame.draw.circle(surface, (150, 150, 160), (strip.x + 230, strip.y + 30), 5, 2)
        pygame.draw.circle(surface, (90, 86, 92), (strip.x + 300, strip.y + 34), 9)
        dish_art.draw_stove(surface, pygame.Rect(strip.x, strip.y + 4, 190, strip.height - 4), self.clock, 0.3)
        counter = pygame.Rect(strip.x + 200, strip.bottom - 20, strip.width - 204, 20)
        pygame.draw.rect(surface, ui.WOOD, counter)
        pygame.draw.rect(surface, ui.WOOD_LIGHT, (counter.x, counter.y, counter.width, 4))
        center = (counter.centerx + 20, counter.top - 22)
        if row == "rest":
            pillow = pygame.Rect(0, 0, 70, 30)
            pillow.midbottom = (center[0], counter.top + 2)
            pygame.draw.rect(surface, (34, 26, 24), pillow.inflate(4, 4), border_radius=12)
            pygame.draw.rect(surface, (240, 236, 226), pillow, border_radius=10)
            pygame.draw.line(surface, (120, 150, 200), (pillow.x + 8, pillow.centery), (pillow.right - 8, pillow.centery), 3)
        elif is_unlocked(self.field, row):
            dish_art.draw_dish(surface, center, row, 74, self.clock)
        else:
            dish_art.draw_cloche(surface, center, 70)

    def _draw_show(self, surface):
        """Rosa cooks the order: ingredients drop into the pot, it boils over, then the dish appears."""
        show, t = self.show, self.show["t"]
        veil = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        veil.fill((20, 12, 10, 170))
        surface.blit(veil, (0, 0))
        panel = ui.frame(surface, SHOW, "walnut", border=8)
        recipe = RECIPES[show["id"]]
        if t < REVEAL_AT:
            self.text(surface, f"로사가 {recipe['name']}을(를) 만드는 중...", (panel.centerx, panel.y + 30), 20,
                      self.game.colors["gold"], True)
            boil = 0.25 + 0.75 * min(1.0, t / POOF_AT)
            stove = pygame.Rect(0, 0, 300, 220)
            stove.midbottom = (panel.centerx, panel.bottom - 30)
            mouth = dish_art.draw_stove(surface, stove, self.clock, boil)
            for index, (bag, item) in enumerate(show["items"]):
                start = index * 0.1
                k = (t - start) / 0.35
                if not 0 <= k < 1:
                    continue
                sx = panel.x + 60 if index % 2 == 0 else panel.right - 60
                x = sx + (mouth[0] - sx) * k
                y = panel.y + 70 + (mouth[1] - panel.y - 70) * k - 90 * k * (1 - k)
                if bag == "fish_bag":
                    draw_fish(surface, (round(x), round(y)), item, 46, facing=1 if index % 2 == 0 else -1)
                elif bag == "crop_bag":
                    from utils.garden_art import draw_crop
                    draw_crop(surface, (round(x), round(y)), item, 40)
                else:
                    draw_ingredient(surface, (round(x), round(y)), item, 36)
            if t >= POOF_AT:  # a big puff of steam
                k = (t - POOF_AT) / (REVEAL_AT - POOF_AT)
                for index in range(7):
                    a = index * math.tau / 7
                    r = 30 + k * 90
                    pygame.draw.circle(surface, (246, 244, 238), (round(mouth[0] + math.cos(a) * r * 0.6),
                                                                 round(mouth[1] - 40 + math.sin(a) * r * 0.4)),
                                       round(30 + k * 40))
            return
        center = (panel.centerx, panel.y + 150)
        k = min(1.0, (t - REVEAL_AT) / 0.2)
        glow = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        for index in range(12):
            a = self.clock * 0.5 + index * math.pi / 6
            points = [center, (center[0] + math.cos(a) * 150, center[1] + math.sin(a) * 150),
                      (center[0] + math.cos(a + 0.16) * 150, center[1] + math.sin(a + 0.16) * 150)]
            pygame.draw.polygon(glow, (255, 196, 90, 46), points)
        pygame.draw.circle(glow, (255, 220, 140, 50), center, 90)
        surface.set_clip(pygame.Rect(panel.x + 12, panel.y + 12, panel.width - 24, 236))
        surface.blit(glow, (0, 0))
        surface.set_clip(None)
        size = round(150 * (0.6 + 0.4 * k))
        dish_art.draw_dish(surface, (center[0], center[1] + round(math.sin(self.clock * 3) * 3)), show["id"], size,
                           self.clock)
        for index in range(5):
            if math.sin(self.clock * 5 + index * 1.3) > 0.3:
                a = index * 1.26 + self.clock
                x, y = center[0] + math.cos(a) * 120, center[1] + math.sin(a) * 60
                pygame.draw.line(surface, (255, 246, 200), (x - 5, y), (x + 5, y), 2)
                pygame.draw.line(surface, (255, 246, 200), (x, y - 5), (x, y + 5), 2)
        self.text(surface, f"{recipe['name']} 완성!", (panel.centerx, panel.y + 270), 26, self.game.colors["gold"], True)
        effect = bonus_text(recipe["bonus"]) or effect_text(recipe)
        self.text(surface, f"{effect} · 다음 전투 {recipe['battles']}번", (panel.centerx, panel.y + 308), 16,
                  self.game.colors["cream"], True)
        self.text(surface, "Enter 확인", (panel.centerx, panel.bottom - 28), 14, self.game.colors["muted"], True)
