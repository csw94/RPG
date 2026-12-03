"""The fishing screen: cast, wait for the float to dip, strike, then stop the needle in the green zone."""

import math
import random

import pygame

from gameplay import daytime
from gameplay.fishing import BITE_WINDOW, FISH, FishingRound, pick_fish
from scenes.base_scene import BaseScene
from utils import fishing_art as art
from utils import ui
from utils.fish_art import OUTLINE, draw_fish
from utils.fishing_art import CARD_END, FLOAT_AT, JUMP_TIME, RELEASE, WATERLINE
from utils.pixel_art import hero_sprite

ACTION_KEYS = (pygame.K_SPACE, pygame.K_RETURN, pygame.K_z)
BACK_KEYS = (pygame.K_ESCAPE, pygame.K_BACKSPACE)
BAR = pygame.Rect(150, 452, 500, 26)
CAST_TIME = 0.8     # seconds of the casting swing before the float lands and the round starts
CATCH_HOLD = 2.45   # after a catch: the leap, the card, the fish into the bucket, then a new cast
ESCAPE_HOLD = 1.4   # after a miss: ripples, then a new cast


class FishingScene(BaseScene):
    def __init__(self, game, field, rng=random, contest=False):
        super().__init__(game)
        self.field = field
        self.rng = rng
        self.clock = 0.0
        self.anim = 0.0  # seconds since the round last changed state (drives splashes and the leap)
        self._seen = None
        self.new_catch = False
        self.round = None
        self.casting = False
        self.cast_clock = 0.0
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
        self.anim, self._seen, self.new_catch = 0.0, self.round.state, False
        self.casting, self.cast_clock, self._plopped = True, 0.0, False
        self.sfx("cast")
        self.message = "찌를 던졌습니다... 찌가 움직이면 바로 스페이스!"

    @property
    def in_cast(self):
        """The casting swing is playing (the round has not started yet)."""
        return self.casting and self.round.state == "wait"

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
        if self.in_cast:  # the float is still in the air
            return
        if self.round.finished:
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
            self.new_catch = first
            learned = self.field.add_fish(self.round.fish)
            self.sfx("chest")
            self.message = f"{fish['name']}을(를) 낚았습니다! ({fish['price']}G)" + ("  · 새로운 물고기!" if first else "")
            if learned:
                self.message += f"  · {learned_text(learned)}"
            from gameplay import fish_dex
            if first and self.round.fish in fish_dex.TROPHY_FISH:
                self.message += "  · 여관 방 벽에 트로피를 걸었다!"
            rewards = fish_dex.claim(self.field)
            if rewards:
                self.message += "  · " + " · ".join(rewards)
            self.game.save_game()
        else:
            self.sfx("miss")
            self.message = self.round.reason

    def _draw_message(self, surface, width=590):
        """The message line, shrunk to fit; a long one breaks at its '·' parts onto two lines."""
        for size in (18, 16):
            image = self.game.font(size).render(self.message, True, ui.INK)
            if image.get_width() <= width:
                surface.blit(image, (36, 522))
                return
        parts, lines = self.message.split("  · "), ["", ""]
        for part in parts:
            row = 0 if not lines[1] and self.game.font(14).size((lines[0] + "  · " + part).strip(" ·"))[0] <= width else 1
            lines[row] = (lines[row] + "  · " + part) if lines[row] else part
        for row, text in enumerate(lines):
            surface.blit(self.game.font(14).render(text, True, ui.INK), (36, 514 + row * 18))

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
        self.anim += dt
        if self.in_cast:
            self.cast_clock += dt
            if not self._plopped and self.cast_clock >= CAST_TIME * 0.95:
                self._plopped = True
                self.sfx("plop")
            if self.cast_clock < CAST_TIME:
                return
            dt, self.casting = self.cast_clock - CAST_TIME, False  # the rest of this frame goes to the round
        self.casting = False
        before = self.round.state
        self.round.update(dt)
        if before == "wait" and self.round.state == "bite":
            self.sfx("talk")
            self.message = "입질이다! 지금 스페이스!"
        if self.round.state != self._seen:
            self._seen, self.anim = self.round.state, 0.0
        self.settle()
        hold = CATCH_HOLD if self.round.state == "caught" else ESCAPE_HOLD
        if self.round.finished and self.settled and self.standings is None and self.anim >= hold:
            self.cast()  # caught or not, the line goes straight back in

    @staticmethod
    def close_rect():
        return pygame.Rect(660, 540, 120, 36)

    # --- drawing ----------------------------------------------------------------------
    def draw(self, surface):
        colors = self.game.colors
        world, phase = self.field.world, daytime.phase(self.field.hour)
        width = surface.get_width()
        surface.blit(art.backdrop(world, phase, self.raining), (0, 0))
        art.draw_ambient(surface, world, phase, self.raining, self.clock)
        pygame.draw.rect(surface, ui.WOOD_DARK, (0, 500, width, 100))
        hero = hero_sprite(self.field.weapon, self.field.armor, (96, 144), "right")
        hero_rect = hero.get_rect(midbottom=(170 + self._lean(), WATERLINE + 46))
        if not self.contest:
            art.draw_bucket_fish(surface, sum(self.field.fish_bag.values()))
        self._draw_water_side(surface, phase)
        surface.blit(hero, hero_rect)
        self._draw_rod_and_line(surface, hero_rect)
        if self.raining:  # rain (snow over the frozen lake) across the whole scene
            art.draw_weather(surface, self.frozen, self.clock)
        self._draw_round(surface, colors)
        ui.frame(surface, pygame.Rect(20, 508, 620, 76), "parchment")
        self._draw_message(surface)
        leave_key = "ESC 기권" if self.contest else "ESC 그만하기"
        if self.standings is not None:
            hint = "Space 돌아가기"
        elif self.in_cast:
            hint = f"찌를 던지는 중... · {leave_key}"
        elif self.round.finished:
            hint = f"곧 다시 던집니다 · Space 바로 던지기 · {leave_key}"
        else:
            hint = f"Space 낚아채기 · {leave_key}"
        surface.blit(self.game.font(14).render(hint, True, ui.INK_SOFT), (36, 554))
        leave = "돌아가기" if self.standings is not None else "기권" if self.contest else "그만하기"
        self.button(surface, self.close_rect(), leave, False, 17)
        if self.contest:
            self._draw_contest(surface)
        else:
            label = self.game.font(16).render(f"가방 속 물고기 {sum(self.field.fish_bag.values())}마리", True, ui.INK)
            chip = ui.frame(surface, label.get_rect(topright=(784, 12)).inflate(20, 10), "parchment")
            surface.blit(label, label.get_rect(center=chip.center))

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

    def _water_color(self, phase):
        info = art.place(self.field.world)
        light = art.LIGHT[phase] if not self.raining else tuple(a * b // 255 for a, b in zip(art.LIGHT[phase], art.RAIN_LIGHT))
        base = info["water"] if not self.frozen else art.mix(info["water"], info["deep"], 0.2)
        return tuple(a * b // 255 for a, b in zip(art.mix(base, info["deep"], 0.2), light))

    def _cast_t(self):
        return min(1.0, self.cast_clock / CAST_TIME)

    def _lean(self):
        """The hero rocks back on the wind-up and forward on the throw."""
        if not self.in_cast:
            return 0
        t = self._cast_t()
        if t < art.WIND_UP:
            return round(-6 * t / art.WIND_UP)
        if t < RELEASE:
            return round(-6 + 14 * (t - art.WIND_UP) / (RELEASE - art.WIND_UP))
        return round(8 * (1 - (t - RELEASE) / (1 - RELEASE)))

    def _draw_water_side(self, surface, phase):
        """Ripples, splashes and the fish under the water, drawn before the hero and the rod."""
        state, pos = self.round.state, self._float_pos()
        ring = art.mix(self._water_color(phase), (255, 255, 255), 0.45)
        if self.in_cast:
            return
        if state == "wait":
            landed = self.anim - CAST_TIME
            if 0 <= landed < 0.5:  # the float has just plopped in
                art.draw_splash(surface, FLOAT_AT, landed / 0.5, drops=6)
            art.draw_ripples(surface, pos, self.clock, 1, 1.8, 26, ring)
        elif state == "bite":
            art.draw_ripples(surface, pos, self.clock, 3, 0.6, 30, ring)
            art.draw_splash(surface, pos, (self.anim * 3) % 1)
        elif state == "reel":
            art.draw_fish_shadow(surface, (pos[0] + round(math.sin(self.clock * 2.3) * 26), pos[1] + 26),
                                 self.round.fish, self.clock)
            art.draw_ripples(surface, pos, self.clock, 3, 0.5, 34, ring)
            art.draw_splash(surface, pos, (self.anim * 2.4) % 1, drops=5)
        elif state == "caught":
            art.draw_splash(surface, FLOAT_AT, self.anim / JUMP_TIME, drops=10)
            if self.anim < JUMP_TIME * 2:
                art.draw_ripples(surface, FLOAT_AT, self.anim, 2, 1.2, 40, ring)
            if self.contest:  # released: back into the water with a splash
                art.draw_splash(surface, FLOAT_AT, (self.anim - CATCH_HOLD + 0.05) / 0.4, drops=8)
        elif state == "escaped":
            art.draw_ripples(surface, pos, self.clock, 3, 1.4, 40, ring)
            art.draw_splash(surface, pos, self.anim / 0.7)

    def _draw_rod_and_line(self, surface, hero_rect):
        state = self.round.state
        grip = (hero_rect.right - 22, hero_rect.centery + 8)
        phase = daytime.phase(self.field.hour)
        if self.in_cast:
            t = self._cast_t()
            whip = -0.35 if art.WIND_UP <= t < RELEASE + 0.1 else 0.1
            tip = art.draw_rod(surface, grip, whip, angle=art.cast_angle(t))
            if t < RELEASE:  # the float dangles from the tip until it is let go
                bob = (tip[0] + 4, tip[1] + 16)
                art.draw_line(surface, tip, bob, 0)
                art.draw_float(surface, bob, None)
            else:
                flying = art.cast_float_pos(tip, (t - RELEASE) / (1 - RELEASE))
                art.draw_line(surface, tip, flying, 4)
                art.draw_float(surface, flying, None)
            return
        bend = art.ROD_BEND[state]
        if state == "reel":
            bend += 0.15 * math.sin(self.clock * 9)
        elif state == "bite":
            bend += 0.1 * math.sin(self.clock * 30)
        elif state == "caught" and self.anim < JUMP_TIME:
            bend = 0.55
        tip = art.draw_rod(surface, grip, bend)
        if state in ("wait", "bite", "reel"):
            sag = art.LINE_SAG[state] + (2 * math.sin(self.clock * 40) if state == "reel" else 0)
            art.draw_line(surface, tip, self._float_pos(), sag)
            art.draw_float(surface, self._float_pos(), self._water_color(phase))
        elif state == "caught" and self.anim < JUMP_TIME:
            fish = art.jump_pos(FLOAT_AT, self.anim / JUMP_TIME)
            art.draw_line(surface, tip, fish, 0)
            draw_fish(surface, fish, self.round.fish, 56, facing=-1)
        elif state == "caught" and self.anim >= CARD_END:  # into the bucket, or back to the water
            t = min(1.0, (self.anim - CARD_END) / (CATCH_HOLD - CARD_END))
            end = FLOAT_AT if self.contest else (art.BUCKET[0], art.BUCKET[1] - 40)
            if t < 1:
                pos = art.arc_pos((400, 176), end, t, 90)
                draw_fish(surface, pos, self.round.fish, round(64 - 30 * t), facing=1 if self.contest else -1)
        elif state == "escaped":  # the line snapped: a slack end dangling from the tip
            art.draw_line(surface, tip, (tip[0] + 46, WATERLINE + 4), art.LINE_SAG["escaped"])

    def _draw_round(self, surface, colors):
        state = self.round.state
        fx, fy = self._float_pos()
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
            art.draw_bar(surface, BAR, self.round, self.clock)
        if state == "caught" and JUMP_TIME <= self.anim < CARD_END:
            self._draw_catch_card(surface)

    def _draw_catch_card(self, surface):
        card = ui.frame(surface, pygame.Rect(250, 110, 300, 170), "parchment")
        fish = FISH[self.round.fish]
        stars = art.rarity(self.round.fish)
        center = (card.centerx, card.y + 64)
        surface.set_clip(card.inflate(-8, -8))
        art.draw_light_rays(surface, center, self.clock, 58 + stars * 8)
        surface.set_clip(None)
        bob = round(math.sin(self.clock * 3) * 3)
        draw_fish(surface, (center[0], center[1] + bob), self.round.fish, 120)
        if stars == 3:  # rare fish sparkle
            for index in range(4):
                a = self.clock * 1.5 + index * math.pi / 2
                x, y = center[0] + math.cos(a) * 70, center[1] + math.sin(a) * 26
                if math.sin(self.clock * 6 + index) > 0:
                    pygame.draw.line(surface, (255, 250, 210), (x - 4, y), (x + 4, y), 2)
                    pygame.draw.line(surface, (255, 250, 210), (x, y - 4), (x, y + 4), 2)
        for index in range(3):
            art.draw_star(surface, (card.right - 50 + index * 17, card.y + 18), 7, index < stars)
        if self.new_catch:
            badge = pygame.Rect(card.x + 10, card.y + 9, 46, 20)
            pygame.draw.rect(surface, OUTLINE, badge.inflate(4, 4), border_radius=6)
            pygame.draw.rect(surface, (226, 84, 70), badge, border_radius=5)
            label = self.game.font(13).render("NEW", True, (255, 248, 230))
            surface.blit(label, label.get_rect(center=badge.center))
        name = self.game.font(22).render(fish["name"], True, ui.INK)
        surface.blit(name, name.get_rect(center=(card.centerx, card.y + 122)))
        price = self.game.font(15).render(f"{fish['price']}G · 로건에게 팔 수 있다", True, ui.INK_SOFT)
        surface.blit(price, price.get_rect(center=(card.centerx, card.y + 148)))
