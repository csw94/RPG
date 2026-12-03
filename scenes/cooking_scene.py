"""Rosa's counter at the Sleepy Bear: rest for the night, or have a fish dish cooked."""

import pygame

from gameplay.cooking import RECIPES, bonus_text, can_cook, cook
from gameplay.fishing import FISH
from scenes.base_scene import BaseScene
from utils import ui
from utils.fish_art import draw_fish

ROW_PITCH = 40


class CookingScene(BaseScene):
    def __init__(self, game, field):
        super().__init__(game)
        self.field = field
        self.rows = ["rest", *RECIPES]
        self.index = 0  # resting stays the default, as before cooking existed
        self.message = "로사: 묵어 갈래요, 아니면 뭐 좀 만들어 줄까요?"

    # --- input ------------------------------------------------------------------------
    def handle_events(self, events):
        for event in events:
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                    self._close()
                elif event.key in (pygame.K_UP, pygame.K_w, pygame.K_DOWN, pygame.K_s):
                    step = -1 if event.key in (pygame.K_UP, pygame.K_w) else 1
                    self.index = (self.index + step) % len(self.rows)
                    self.sfx("cursor")
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_z):
                    self._choose()
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.close_rect().collidepoint(event.pos):
                    self._close()
                for index, rect in enumerate(self.row_rects()):
                    if rect.collidepoint(event.pos):
                        if index == self.index:
                            self._choose()
                        else:
                            self.index = index
                            self.sfx("cursor")

    def _choose(self):
        row = self.rows[self.index]
        if row == "rest":
            self.field.offer_inn_rest()
            return
        cooked, message = cook(self.field, row)
        self.message = ("로사: " + message) if not cooked else message
        if cooked:
            self.sfx("heal")
            self.game.save_game()
        else:
            self.sfx("miss")

    def _close(self):
        self.sfx("cursor")
        self.field.message = "로사: 또 와요!"
        self.game.scene, self.game.scene_name = self.field, self.field.world

    def update(self, dt):
        pass

    # --- layout -----------------------------------------------------------------------
    def row_rects(self):
        return [pygame.Rect(44, 96 + index * ROW_PITCH, 300, ROW_PITCH - 4) for index in range(len(self.rows))]

    @staticmethod
    def close_rect():
        return pygame.Rect(620, 538, 140, 38)

    # --- drawing ----------------------------------------------------------------------
    def draw(self, surface):
        colors, field = self.game.colors, self.field
        ui.plank_strip(surface, (0, 0, surface.get_width(), surface.get_height()))
        ui.frame(surface, pygame.Rect(20, 14, 760, 512), "walnut", border=8)
        self.text(surface, "여관 「졸린 곰」 · 로사의 부엌", (230, 50), 24, colors["gold"], True)
        gold = self.text(surface, f"{field.gold} G", (700, 50), 18, colors["cream"], True)
        ui.coin(surface, (gold.left - 14, gold.centery))
        for index, (row, rect) in enumerate(zip(self.rows, self.row_rects())):
            body = ui.frame(surface, rect, "parchment", index == self.index)
            if row == "rest":
                label, soft, mark = f"하룻밤 묵기  ·  {field.inn_price()}G", False, ""
            else:
                recipe = RECIPES[row]
                label, soft = recipe["name"], not can_cook(field, row)[0]
                mark = "★" if row in field.recipes_cooked else ""
            surface.blit(self.game.font(15).render(label, True, ui.INK_SOFT if soft else ui.INK),
                         (body.x + 12, body.y + 8))
            if mark:
                star = self.game.font(15).render(mark, True, (200, 150, 40))
                surface.blit(star, star.get_rect(midright=(body.right - 10, body.centery)))
        self._draw_detail(surface)
        ui.frame(surface, pygame.Rect(20, 532, 590, 52), "parchment")
        surface.blit(self.game.font(15).render(self.message, True, ui.INK), (34, 540))
        surface.blit(self.game.font(12).render("↑↓ 고르기 · Enter 주문 · ESC 나가기 · ★ 먹어 본 요리", True,
                                               ui.INK_SOFT), (34, 563))
        self.button(surface, self.close_rect(), "나가기", False, 17)

    def _ink(self, surface, value, pos, size, soft=False, color=None):
        image = self.game.font(size).render(str(value), True, color or (ui.INK_SOFT if soft else ui.INK))
        surface.blit(image, pos)
        return image.get_rect(topleft=pos)

    def _draw_detail(self, surface):
        field = self.field
        card = ui.frame(surface, pygame.Rect(360, 96, 396, 300), "parchment")
        x, y = card.x + 16, card.y + 12
        row = self.rows[self.index]
        if row == "rest":
            self._ink(surface, "하룻밤 묵기", (x, y), 20)
            self._ink(surface, f"{field.inn_price()}G · HP와 MP가 모두 회복됩니다.", (x, y + 34), 14, soft=True)
            self._ink(surface, "로사: 이불은 방금 햇볕에 말렸어요.", (x, y + 60), 14, soft=True)
        else:
            recipe = RECIPES[row]
            self._ink(surface, recipe["name"], (x, y), 20)
            self._ink(surface, recipe["desc"], (x, y + 30), 13, soft=True)
            self._ink(surface, f"효과: {bonus_text(recipe['bonus'])}", (x, y + 58), 15, color=(60, 110, 60))
            self._ink(surface, f"다음 전투 {recipe['battles']}번 동안 · 재료값 {recipe['fee']}G", (x, y + 82), 14)
            self._ink(surface, "필요한 생선", (x, y + 116), 14)
            for index, (fish, count) in enumerate(recipe["fish"].items()):
                top = y + 140 + index * 42
                have = field.fish_bag.get(fish, 0)
                draw_fish(surface, (x + 26, top + 16), fish, 40, silhouette=fish not in field.fish_log)
                name = FISH[fish]["name"] if fish in field.fish_log else "???"
                enough = have >= count
                self._ink(surface, f"{name}  {have}/{count}", (x + 62, top + 6), 15,
                          color=(60, 110, 60) if enough else (170, 70, 50))
        meal = field.meal
        current = (f"지금 식사: {RECIPES[meal['id']]['name']} · 전투 {meal['battles']}번 남음" if meal
                   else "지금 식사: 없음")
        pygame.draw.line(surface, ui.PARCHMENT_SHADE, (card.x + 10, card.bottom - 40), (card.right - 10, card.bottom - 40))
        self._ink(surface, current, (x, card.bottom - 30), 14, soft=not meal)
        bag = sum(field.fish_bag.values())
        self.text(surface, f"가방 속 생선 {bag}마리 · 새 요리를 먹으면 지금 식사 효과는 바뀝니다", (558, 420), 13,
                  self.game.colors["muted"], True)
