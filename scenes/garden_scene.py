"""Pick a seed for an empty plot in Mira's garden (opened by facing the plot and pressing Space)."""

import pygame

from gameplay import garden
from scenes.base_scene import BaseScene
from utils import ui
from utils.garden_art import draw_crop


class GardenScene(BaseScene):
    def __init__(self, game, field, plot_index):
        super().__init__(game)
        self.field = field
        self.back_name = game.scene_name
        self.plot_index = plot_index
        self.crops = list(garden.CROPS)
        self.index = 0

    def handle_events(self, events):
        for event in events:
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                    self._close("씨앗을 심지 않았다.")
                elif event.key in (pygame.K_UP, pygame.K_w, pygame.K_DOWN, pygame.K_s):
                    step = -1 if event.key in (pygame.K_UP, pygame.K_w) else 1
                    self.index = (self.index + step) % len(self.crops)
                    self.sfx("cursor")
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_z):
                    self._plant()
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for index, rect in enumerate(self.row_rects()):
                    if rect.collidepoint(event.pos):
                        if index == self.index:
                            self._plant()
                        else:
                            self.index = index

    def _plant(self):
        ok, message = garden.plant(self.field, self.plot_index, self.crops[self.index])
        self.sfx("confirm" if ok else "miss")
        if ok:
            self.game.save_game()
        self._close(message)

    def _close(self, message):
        self.field.message = message
        self.game.scene, self.game.scene_name = self.field, self.back_name

    def update(self, dt):
        pass

    @staticmethod
    def row_rects():
        return [pygame.Rect(196, 226 + index * 64, 408, 56) for index in range(len(garden.CROPS))]

    def draw(self, surface):
        self.field.draw(surface)
        veil = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        veil.fill((10, 8, 16, 150))
        surface.blit(veil, (0, 0))
        card = ui.frame(surface, pygame.Rect(170, 140, 460, 340), "parchment")
        title = self.game.font(22).render(f"텃밭 {self.plot_index + 1}번 칸 · 무엇을 심을까?", True, ui.INK)
        surface.blit(title, title.get_rect(midtop=(card.centerx, card.y + 14)))
        hint = self.game.font(13).render("매일 한 번 물을 주세요(비 오는 날은 자동). 거르지 않으면 ★★★ = 3개 수확!",
                                         True, ui.INK_SOFT)
        surface.blit(hint, hint.get_rect(midtop=(card.centerx, card.y + 48)))
        for index, (crop_id, rect) in enumerate(zip(self.crops, self.row_rects())):
            crop = garden.CROPS[crop_id]
            row = ui.frame(surface, rect, "parchment", index == self.index)
            draw_crop(surface, (row.x + 30, row.centery), crop_id, 34)
            name = self.game.font(18).render(crop["name"], True, ui.INK)
            surface.blit(name, (row.x + 60, row.y + 6))
            detail = f"{crop['days']}일 · 씨앗 {crop['seed']}G · 1개 {crop['price']}G에 판매"
            color = ui.INK_SOFT if self.field.gold >= crop["seed"] else (170, 70, 50)
            surface.blit(self.game.font(13).render(detail, True, color), (row.x + 60, row.y + 32))
        footer = self.game.font(13).render(f"가진 돈 {self.field.gold}G · ↑↓ 고르기 · Enter 심기 · ESC 취소",
                                           True, ui.INK_SOFT)
        surface.blit(footer, footer.get_rect(midbottom=(card.centerx, card.bottom - 10)))
