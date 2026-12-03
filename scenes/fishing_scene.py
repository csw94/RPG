"""The fishing screen: cast, wait for the float to dip, strike, then stop the needle in the green zone."""

import math
import random

import pygame

from gameplay import daytime
from gameplay.fishing import BITE_WINDOW, FISH, FishingRound, pick_fish
from scenes.base_scene import BaseScene
from utils import ui
from utils.fish_art import OUTLINE, draw_fish
from utils.pixel_art import hero_sprite

ACTION_KEYS = (pygame.K_SPACE, pygame.K_RETURN, pygame.K_z)
BACK_KEYS = (pygame.K_ESCAPE, pygame.K_BACKSPACE)
BAR = pygame.Rect(150, 452, 500, 26)
FLOAT_AT = (520, 330)
WATERLINE = 300
PALETTES = {  # sky, water, shore
    "village": ((150, 200, 232), (72, 136, 186), (110, 150, 84)),
    "field": ((156, 206, 236), (66, 128, 180), (104, 146, 80)),
    "field_east": ((140, 190, 200), (56, 116, 140), (78, 122, 68)),
    "field_north": ((196, 214, 232), (120, 170, 210), (232, 238, 246)),
}


class FishingScene(BaseScene):
    def __init__(self, game, field, rng=random, contest=False):
        super().__init__(game)
        self.field = field
        self.rng = rng
        self.clock = 0.0
        self.round = None
        self.settled = False
        self.message = ""
        # Bram's contest: a fixed number of casts, catches released, then the standings.
        from gameplay.contest import Contest
        self.contest = Contest(rng) if contest else None
        self.rival_news = ""  # what the rivals landed on the last cast
        self.standings = None
        self.place = None
        self.cast()

    @property
    def frozen(self):
        return self.field.world == "field_north"

    @property
    def night(self):
        return daytime.is_night(self.field)

    @property
    def raining(self):
        return daytime.is_raining(self.field)

    def cast(self):
        fish = pick_fish(self.field.world, self.rng, night=self.night, rain=self.raining)
        self.round = FishingRound(fish, self.rng,
                                  zone_scale=self.field.accessory_info.get("fishing_zone", 1.0),
                                  wait_scale=daytime.RAIN_WAIT if self.raining else 1.0)
        self.settled = False
        self.message = "찌를 던졌습니다... 찌가 움직이면 바로 스페이스!"

    # --- input ------------------------------------------------------------------------
    def handle_events(self, events):
        for event in events:
            pressed = event.type == pygame.KEYDOWN and event.key in ACTION_KEYS
            clicked = event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
            if event.type == pygame.KEYDOWN and event.key in BACK_KEYS:
                self._close()
            elif clicked and self.close_rect().collidepoint(event.pos):
                self._close()
            elif pressed or clicked:
                self._press()

    def _press(self):
        if self.standings is not None:  # results are up: back to the village
            self._close()
            return
        if self.round.finished:
            self.sfx("cursor")
            self.cast()
            return
        before = self.round.state
        self.round.press()
        if before == "bite" and self.round.state == "reel":
            self.sfx("hit")
            self.message = "걸렸다! 바늘이 초록 칸에 왔을 때 스페이스!"
        self.settle()

    def settle(self):
        """Book the result of a finished cast exactly once."""
        if not self.round.finished or self.settled:
            return
        self.settled = True
        daytime.advance(self.field, daytime.HOURS_PER_CAST)
        if self.contest:
            self._settle_contest()
            return
        if self.round.state == "caught":
            fish = FISH[self.round.fish]
            from gameplay.cooking import learned_text
            first = self.round.fish not in self.field.fish_log
            learned = self.field.add_fish(self.round.fish)
            self.sfx("chest")
            self.message = f"{fish['name']}을(를) 낚았습니다! ({fish['price']}G)" + ("  · 새로운 물고기!" if first else "")
            if learned:
                self.message += f"  · {learned_text(learned)}"
            self.game.save_game()
        else:
            self.sfx("miss")
            self.message = self.round.reason

    def _settle_contest(self):
        """A contest cast: score it (the fish goes back), and post the standings after the last one."""
        caught = self.round.fish if self.round.state == "caught" else None
        self.contest.record(caught)
        news = [f"{name.split()[-1]} {FISH[fish]['name']}" for name, fish in self.contest.last_catches() if fish]
        self.rival_news = "라이벌: " + (", ".join(news) if news else "모두 허탕")
        if caught:
            self.sfx("chest")
            self.message = f"{FISH[caught]['name']}! +{FISH[caught]['price']}점 (놓아주었습니다)"
        else:
            self.sfx("miss")
            self.message = self.round.reason
        if not self.contest.finished:
            self.message += f"  · 남은 기회 {self.contest.casts_left}번"
            return
        from gameplay.contest import award, prize_text
        self.standings = self.contest.standings()
        self.place = next(index for index, row in enumerate(self.standings, 1) if row[2])
        first_win = award(self.field, self.place, self.contest.score)
        self.sfx("victory" if self.place == 1 else "confirm")
        self.message = f"대회 종료! {self.place}등 · 상품 {prize_text(self.place)}"
        if first_win:
            self.message += " · 첫 우승 기념 고급 회복약 2개!"
        self.game.save_game()

    def _close(self):
        self.sfx("cursor")
        if self.contest and self.standings is None:
            self.field.message = "낚시 대회를 기권했습니다. 참가비는 돌려받지 못합니다."
        elif self.contest:
            self.field.message = f"낚시 대회 {self.place}등! 브람: 다음에도 또 오게."
        else:
            self.field.message = "낚싯대를 거뒀습니다."
        self.game.scene, self.game.scene_name = self.field, self.field.world

    def update(self, dt):
        self.clock += dt
        before = self.round.state
        self.round.update(dt)
        if before == "wait" and self.round.state == "bite":
            self.sfx("talk")
            self.message = "입질이다! 지금 스페이스!"
        self.settle()

    @staticmethod
    def close_rect():
        return pygame.Rect(660, 540, 120, 36)

    # --- drawing ----------------------------------------------------------------------
    def draw(self, surface):
        colors = self.game.colors
        sky, water, shore = PALETTES.get(self.field.world, PALETTES["field"])
        dusk = {"day": 0.0, "evening": 0.3, "night": 0.62}[daytime.phase(self.field.hour)]
        night_tint = (24, 28, 70) if dusk > 0.5 else (230, 120, 70)
        sky, water, shore = (tuple(round(c + (t - c) * dusk) for c, t in zip(color, night_tint))
                             for color in (sky, water, shore))
        width = surface.get_width()
        surface.fill(sky)
        far = tuple(max(0, c - 40) for c in shore) if not self.frozen else (176, 196, 214)
        pygame.draw.rect(surface, far, (0, WATERLINE - 14, width, 14))
        for x in range(300, width + 30, 34):  # a far tree line across the water
            top = WATERLINE - 30 - (x * 7) % 13
            pygame.draw.ellipse(surface, far, (x - 20, top, 40, 34))
        pygame.draw.rect(surface, water, (0, WATERLINE, width, 200))
        for row in range(6):  # drifting ripple lines
            y = WATERLINE + 20 + row * 30
            offset = (self.clock * (14 + row * 3)) % 80
            light = tuple(min(255, c + 34) for c in water)
            for x in range(-80, width, 80):
                pygame.draw.line(surface, light, (x + offset, y), (x + offset + 26, y), 2)
        if self.frozen:  # a hole cut in the frozen lake
            pygame.draw.rect(surface, (214, 230, 244), (0, WATERLINE, width, 200))
            hole = pygame.Rect(0, 0, 150, 56)
            hole.center = (FLOAT_AT[0], FLOAT_AT[1] + 6)
            pygame.draw.ellipse(surface, water, hole)
            pygame.draw.ellipse(surface, (150, 186, 214), hole, 4)
        bank = [(0, WATERLINE - 10), (250, WATERLINE - 10), (300, WATERLINE + 60), (300, 500), (0, 500)]
        pygame.draw.polygon(surface, shore, bank)
        pygame.draw.polygon(surface, OUTLINE, bank, 3)
        pygame.draw.rect(surface, ui.WOOD_DARK, (0, 500, width, 100))
        hero = hero_sprite(self.field.weapon, self.field.armor, (96, 144), "right")
        hero_rect = hero.get_rect(midbottom=(170, WATERLINE + 46))
        surface.blit(hero, hero_rect)
        self._draw_line(surface, hero_rect)
        if self.raining:  # rain (snow over the frozen lake) across the whole scene
            for index in range(80):
                x = (index * 97 + self.clock * (60 if self.frozen else 260)) % (width + 40) - 20
                y = (index * 53 + self.clock * (90 if self.frozen else 520)) % 500
                if self.frozen:
                    pygame.draw.circle(surface, (245, 248, 255), (round(x), round(y)), 2)
                else:
                    pygame.draw.line(surface, (190, 210, 240), (x, y), (x - 4, y + 12), 1)
        self._draw_round(surface, colors)
        ui.frame(surface, pygame.Rect(20, 508, 620, 76), "parchment")
        surface.blit(self.game.font(18).render(self.message, True, ui.INK), (36, 522))
        if self.standings is not None:
            hint = "Space 돌아가기"
        elif self.contest:
            hint = ("Space 다음 찌 던지기" if self.round.finished else "Space 낚아채기") + " · ESC 기권"
        else:
            hint = "Space 다시 던지기 · ESC 그만하기" if self.round.finished else "Space 낚아채기 · ESC 그만하기"
        surface.blit(self.game.font(14).render(hint, True, ui.INK_SOFT), (36, 554))
        leave = "돌아가기" if self.standings is not None else "기권" if self.contest else "그만하기"
        self.button(surface, self.close_rect(), leave, False, 17)
        if self.contest:
            self._draw_contest(surface)
        else:
            self.text(surface, f"가방 속 물고기 {sum(self.field.fish_bag.values())}마리", (690, 24), 16, OUTLINE, True)

    def _draw_contest(self, surface):
        from gameplay.contest import CASTS
        if self.standings is not None:
            self._draw_results(surface)
            return
        board = ui.frame(surface, pygame.Rect(506, 12, 280, 168), "parchment")
        thrown = self.contest.thrown
        surface.blit(self.game.font(17).render(f"낚시 대회  {thrown}/{CASTS}번째", True, ui.INK), (board.x + 12, board.y + 6))
        for index, (name, score, hero) in enumerate(self.contest.board()):
            y = board.y + 34 + index * 21
            color = (60, 110, 60) if hero else ui.INK
            surface.blit(self.game.font(15).render(f"{index + 1}. {name}", True, color), (board.x + 12, y))
            points = self.game.font(15).render(f"{score}점", True, color)
            surface.blit(points, points.get_rect(topright=(board.right - 12, y)))
        font, lines = self.game.font(13), [""]
        for part in self.rival_news.split(", ") if self.rival_news else ():  # wrap at commas
            joined = f"{lines[-1]}, {part}" if lines[-1] else part
            if lines[-1] and font.size(joined)[0] > board.width - 24:
                lines.append(part)
            else:
                lines[-1] = joined
        for row, line in enumerate(lines):
            surface.blit(font.render(line, True, ui.INK_SOFT), (board.x + 12, board.y + 122 + row * 18))

    def _draw_results(self, surface):
        card = ui.frame(surface, pygame.Rect(230, 90, 340, 220), "parchment", True)
        title = self.game.font(22).render("대회 결과", True, ui.INK)
        surface.blit(title, title.get_rect(midtop=(card.centerx, card.y + 10)))
        for index, (name, score, hero) in enumerate(self.standings):
            y = card.y + 50 + index * 36
            color = (150, 96, 40) if hero else ui.INK
            label = f"{index + 1}등  {name}"
            surface.blit(self.game.font(18).render(label, True, color), (card.x + 30, y))
            points = self.game.font(18).render(f"{score}점", True, color)
            surface.blit(points, points.get_rect(topright=(card.right - 30, y)))
            if index < 3:
                pygame.draw.circle(surface, ((236, 196, 84), (196, 200, 210), (196, 130, 80))[index],
                                   (card.x + 18, y + 10), 7)
                pygame.draw.circle(surface, OUTLINE, (card.x + 18, y + 10), 7, 2)

    def _float_pos(self):
        state = self.round.state
        x, y = FLOAT_AT
        if state == "wait":
            y += math.sin(self.clock * 3) * 2
        elif state == "bite":
            y += 6 + math.sin(self.clock * 30) * 4
        elif state == "reel":
            x += math.sin(self.clock * 9) * 10
            y += 8
        return round(x), round(y)

    def _draw_line(self, surface, hero_rect):
        tip = (hero_rect.right + 40, hero_rect.top + 10)
        pygame.draw.line(surface, (120, 84, 50), (hero_rect.right - 18, hero_rect.centery + 6), tip, 4)
        if self.round.state != "caught":
            pygame.draw.line(surface, (236, 236, 236), tip, self._float_pos(), 1)

    def _draw_round(self, surface, colors):
        state = self.round.state
        fx, fy = self._float_pos()
        if state in ("wait", "bite", "reel"):
            pygame.draw.circle(surface, (236, 72, 60), (fx, fy - 3), 8)
            pygame.draw.circle(surface, (250, 250, 240), (fx, fy + 4), 8, draw_top_left=True,
                               draw_top_right=False, draw_bottom_left=True, draw_bottom_right=True)
            pygame.draw.circle(surface, OUTLINE, (fx, fy), 9, 2)
        if state == "bite":
            left = max(0.0, 1 - self.round.clock / BITE_WINDOW)
            bounce = round(abs(math.sin(self.clock * 12)) * 4)
            mark = pygame.Rect(0, 0, 12, 26)
            mark.midbottom = (fx, fy - 30 - bounce)
            dot = pygame.Rect(0, 0, 12, 10)
            dot.midtop = (fx, mark.bottom + 3)
            for part in (mark, dot):
                pygame.draw.rect(surface, OUTLINE, part.inflate(6, 6), border_radius=5)
                pygame.draw.rect(surface, (250, 220, 80), part, border_radius=3)
            pygame.draw.rect(surface, OUTLINE, (fx - 30, fy + 18, 60, 6))
            pygame.draw.rect(surface, (250, 220, 80), (fx - 29, fy + 19, round(58 * left), 4))
        if state == "reel":
            self._draw_bar(surface)
        if state == "caught":
            card = ui.frame(surface, pygame.Rect(250, 110, 300, 170), "parchment")
            fish = FISH[self.round.fish]
            draw_fish(surface, (card.centerx, card.y + 66), self.round.fish, 120)
            name = self.game.font(22).render(fish["name"], True, ui.INK)
            surface.blit(name, name.get_rect(center=(card.centerx, card.y + 122)))
            price = self.game.font(15).render(f"{fish['price']}G · 로건에게 팔 수 있다", True, ui.INK_SOFT)
            surface.blit(price, price.get_rect(center=(card.centerx, card.y + 148)))
        if state == "escaped":
            for ring in range(3):
                radius = 14 + ring * 12 + round((self.clock * 20) % 12)
                pygame.draw.ellipse(surface, (220, 236, 250), (fx - radius, fy - radius // 3, radius * 2,
                                                               radius * 2 // 3), 1)

    def _draw_bar(self, surface):
        r = self.round
        pygame.draw.rect(surface, OUTLINE, BAR.inflate(6, 6), border_radius=6)
        pygame.draw.rect(surface, (238, 226, 196), BAR, border_radius=4)
        zone = pygame.Rect(0, BAR.y, round(BAR.width * r.zone), BAR.height)
        zone.centerx = BAR.x + round(BAR.width * r.zone_center)
        pygame.draw.rect(surface, (96, 176, 96), zone)
        pygame.draw.rect(surface, (60, 130, 66), zone, 2)
        x = BAR.x + round(BAR.width * r.needle)
        pygame.draw.polygon(surface, OUTLINE, [(x - 8, BAR.y - 14), (x + 8, BAR.y - 14), (x, BAR.y - 2)])
        pygame.draw.line(surface, OUTLINE, (x, BAR.y - 2), (x, BAR.bottom + 4), 3)
