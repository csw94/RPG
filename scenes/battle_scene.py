"""Turn-based encounters: menus on top of ``gameplay.combat.BattleEngine``.

The engine resolves a whole round at once and returns events; this scene plays them back
one by one (lunges, hit shake, floating numbers) and only then hands control back.
"""

import math

import pygame

from gameplay import daytime
from gameplay.combat import STATUS_NAMES, BattleEngine
from scenes.base_scene import BaseScene
from utils import battle_art, battle_fx, ui
from utils.pixel_art import enemy_idle, hero_sprite

PACE = 0.7  # every beat of a battle plays at 70% of its original length (v0.39: snappier fights)
EVENT_TIME = {kind: round(seconds * PACE, 3) for kind, seconds in {
    "damage": 0.55, "heal": 0.5, "miss": 0.45, "status": 0.55, "status_tick": 0.5,
    "level_up": 1.0, "xp": 0.8, "defeat": 0.7, "lose": 0.9, "skill": 0.45,
    "attack": 0.32, "stunned": 0.6, "guard": 0.5, "phase": 1.4}.items()}
ELEMENT_COLORS = {"light": (255, 236, 150), "wind": (150, 230, 190), "earth": (214, 170, 110),
                  "fire": (255, 140, 70), "dark": (170, 120, 220), "none": (255, 255, 255)}
STATUS_COLORS = {"poison": (150, 96, 190), "burn": (230, 110, 54), "stun": (230, 200, 90)}


class BattleScene(BaseScene):
    ACTIONS = ("공격", "스킬", "아이템", "도망")

    def __init__(self, game, enemy_type="slime", rng=None):
        super().__init__(game)
        # The state right before the fight, so a defeat can be retried from here.
        self.snapshot = game.field.serialize()
        self.defeat_choice = 0        # 0 retry, 1 back to the village
        self.engine = BattleEngine(game.field, enemy_type, rng=rng)
        self.enemy = self.engine.enemy
        self.selected = 0
        self.skill_index = 0
        self.item_index = 0
        self.mode = "menu"            # menu | skills | playing | done
        self.queue = []
        self.current = None
        self.event_timer = 0.0
        self.popups = []              # dicts: text, color, x, y, age
        self.shake = {"hero": 0.0, "enemy": 0.0}
        self.lunge = {"hero": 0.0, "enemy": 0.0}
        self.shown_enemy_hp = self.engine.enemy_hp
        self.lines = [f"{self.enemy['name']}이(가) 나타났다!", *self.engine.opening]
        self.done_timer = 0.0
        self.clock = 0.0              # drives the enemy's idle animation
        self.flash = 0.0              # full-screen flash when the final boss awakens
        self.kind = self.backdrop_kind()  # fixed: losing moves the hero to the village mid-fight
        self.phase = daytime.phase(getattr(game.field, "hour", daytime.START_HOUR))
        self.raining = getattr(game.field, "weather", "clear") == "rain"
        self.fx = battle_fx.Effects()
        self.quake = 0.0              # whole-arena shake on crits and weak spots
        self.hurt_flash = 0.0         # the hero blinks red when hit
        self.defeat_clock = None      # seconds into the enemy's defeat fade
        self.shown_hero_hp = game.field.hp
        self.trail = {"hero": float(game.field.hp), "enemy": float(self.shown_enemy_hp)}  # lagging HP bars
        self.trail_wait = {"hero": 0.0, "enemy": 0.0}
        self.sfx("encounter")

    # --- compatibility helpers ------------------------------------------------------
    @property
    def message(self):
        return self.lines[-1] if self.lines else ""

    @property
    def done(self):
        return self.mode == "done"

    def skill_list(self):
        return self.engine.available_skills()

    def item_list(self):
        """(id, info, count) for every consumable the hero carries."""
        from gameplay.equipment import CONSUMABLES

        field = self.game.field
        return [(item_id, info, field.item_count(item_id)) for item_id, info in CONSUMABLES.items()
                if field.item_count(item_id) > 0]

    # --- input ----------------------------------------------------------------------
    def handle_events(self, events):
        for event in events:
            if event.type == pygame.KEYDOWN:
                self._key(event.key)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self._click(event.pos)

    def _key(self, key):
        confirm = key in (pygame.K_RETURN, pygame.K_SPACE)
        back = key in (pygame.K_ESCAPE, pygame.K_BACKSPACE, pygame.K_x)
        step = -1 if key in (pygame.K_LEFT, pygame.K_a, pygame.K_UP, pygame.K_w) else \
            1 if key in (pygame.K_RIGHT, pygame.K_d, pygame.K_DOWN, pygame.K_s) else 0
        if self.mode == "done":
            if self.engine.result == "lose" and step:
                self.defeat_choice = (self.defeat_choice + step) % 2
                self.sfx("cursor")
            elif confirm:
                self._leave()
        elif self.mode == "playing":
            if confirm:
                self.event_timer = 0  # skip ahead
        elif self.mode == "items":
            items = self.item_list()
            if back or not items:
                self.mode = "menu"
                self.sfx("cursor")
            elif step:
                self.item_index = (self.item_index + step) % len(items)
                self.sfx("cursor")
            elif confirm:
                self._run("item", items[self.item_index][0])
        elif self.mode == "skills":
            skills = self.skill_list()
            if back:
                self.mode = "menu"
                self.sfx("cursor")
            elif step:
                self.skill_index = (self.skill_index + step) % len(skills)
                self.sfx("cursor")
            elif confirm:
                self._run("skill", skills[self.skill_index]["id"])
        else:
            if step:
                self.selected = (self.selected + step) % 4
                self.sfx("cursor")
            elif confirm:
                self._choose()

    def _click(self, pos):
        if self.mode == "done":
            if self.engine.result == "lose":
                for index, rect in enumerate(self._defeat_buttons()):
                    if rect.collidepoint(pos):
                        self.defeat_choice = index
                        self._leave()
                return
            self._leave()
        elif self.mode == "items":
            for index, rect in enumerate(self._grid_buttons(len(self.item_list()))):
                if rect.collidepoint(pos):
                    self.item_index = index
                    self._run("item", self.item_list()[index][0])
                    return
        elif self.mode == "skills":
            for index, rect in enumerate(self._skill_buttons()):
                if rect.collidepoint(pos):
                    self.skill_index = index
                    self._run("skill", self.skill_list()[index]["id"])
                    return
        elif self.mode == "menu":
            for index, rect in enumerate(self._buttons()):
                if rect.collidepoint(pos):
                    self.selected = index
                    self._choose()

    def _leave(self):
        if self.engine.result == "lose" and self.defeat_choice == 0:
            self.sfx("confirm")
            self.game.retry_battle(self.snapshot, self.enemy["id"])
        else:
            self.game.finish_battle()

    def _choose(self):
        if self.selected == 2:
            if not self.item_list():
                self.lines = (self.lines + ["사용할 아이템이 없습니다."])[-3:]
                self.sfx("cursor")
                return
            self.sfx("confirm")
            self.mode = "items"
            self.item_index = 0
            return
        if self.selected == 1:
            self.sfx("confirm")
            self.mode = "skills"
            self.skill_index = min(self.skill_index, len(self.skill_list()) - 1)
            return
        self._run(("attack", None, "item", "flee")[self.selected])

    def _run(self, action, skill_id=None):
        self.sfx("confirm")
        self.shown_hero_hp = self.game.field.hp  # the bar follows the playback, not the result
        events = self.engine.act(action, skill_id)
        self.game.save_game()
        self.queue = list(events)
        self.current = None
        self.event_timer = 0
        self.mode = "playing"

    # --- playback -------------------------------------------------------------------
    @property
    def music_track(self):
        """Overrides the scene music: the final boss's second phase has its own theme."""
        return "final" if self.engine.phase == 2 else None

    def update(self, dt):
        self.clock += dt
        self.flash = max(0.0, self.flash - dt)
        for side in self.shake:
            self.shake[side] = max(0.0, self.shake[side] - dt)
            self.lunge[side] = max(0.0, self.lunge[side] - dt)
        for popup in self.popups:
            popup["age"] += dt
        self.popups = [p for p in self.popups if p["age"] < 1.0]
        self.fx.update(dt)
        self.quake = max(0.0, self.quake - dt)
        self.hurt_flash = max(0.0, self.hurt_flash - dt)
        if self.defeat_clock is not None:
            self.defeat_clock += dt
        self._drain_trails(dt)
        if self.mode == "playing":
            self.event_timer -= dt
            while self.event_timer <= 0:
                if not self.queue:
                    self._finish_round()
                    break
                self._start(self.queue.pop(0))
        elif self.mode == "done":
            self.done_timer += dt

    def _start(self, event):
        self.current = event
        self.event_timer = EVENT_TIME.get(event["type"], 0.4)
        if event.get("text"):
            self.lines = (self.lines + [event["text"]])[-3:]
        kind, target = event["type"], event.get("target")
        self._cue(event)
        x = {"hero": battle_art.HERO_SPOT * 2, "enemy": battle_art.ENEMY_SPOT * 2}.get(target, 400)
        self._effects(event, x)
        if kind in ("attack", "skill"):
            self.lunge[event["actor"]] = 0.25
        elif kind in ("damage", "status_tick"):
            self.shake[target] = 0.35
            if target == "hero":
                self._hit_bar("hero", -event["amount"])
            if event.get("weak"):
                label, color = f"{event['amount']} 약점!", (255, 214, 90)
            elif event.get("crit"):
                label, color = f"{event['amount']}!!", (255, 120, 90)
            elif kind == "status_tick":
                label, color = str(event["amount"]), STATUS_COLORS[event["status"]]
            else:
                label, color = str(event["amount"]), ELEMENT_COLORS.get(event.get("element"), (255, 255, 255))
            self._popup(label, color, x, big=bool(event.get("crit") or event.get("weak")))
            if target == "enemy":
                self.trail_wait["enemy"] = 0.2
                self.shown_enemy_hp = max(0, self.shown_enemy_hp - event["amount"])
        elif kind == "heal":
            self._popup(f"+{event['amount']}", (130, 230, 140), x)
            if target == "hero":
                self._hit_bar("hero", event["amount"])
            if target == "enemy":
                self.shown_enemy_hp = min(self.engine.enemy_max_hp, self.shown_enemy_hp + event["amount"])
        elif kind == "miss":
            self._popup("MISS", (200, 210, 230), x)
        elif kind == "status":
            self._popup(STATUS_NAMES[event["status"]], STATUS_COLORS[event["status"]], x)
        elif kind == "level_up":
            self._popup(f"LEVEL {event['level']}!", (255, 222, 110), battle_art.HERO_SPOT * 2)
        elif kind == "phase":
            self.flash = 0.7
            self.shake["hero"] = self.shake["enemy"] = 0.7
            self._popup("각성!", (196, 140, 255), x)

    def _cue(self, event):
        kind, target = event["type"], event.get("target")
        if kind == "damage":
            name = "hurt" if target == "hero" else "crit" if event.get("crit") else "weak" if event.get("weak") else "hit"
        else:
            name = {"skill": "skill", "heal": "heal", "miss": "miss", "status": "status", "stunned": "status",
                    "status_tick": "hurt", "guard": "guard", "level_up": "level_up", "defeat": "victory",
                    "lose": "defeat", "flee": "flee", "phase": "phase"}.get(kind)
        if name:
            self.sfx(name)

    def _effects(self, event, x):
        """Hit sparks, spell bursts and status flourishes for one playback event."""
        kind, target = event["type"], event.get("target")
        y = battle_fx.BODY
        if kind == "damage":
            element = event.get("element") or "none"
            big = event.get("crit") or event.get("weak")
            if target == "enemy":
                self.fx.add(element if element in battle_fx.ELEMENTS else "slash", x, y)
            else:
                self.fx.add("claw", x, y)
                self.hurt_flash = 0.3
            self.fx.add("impact", x, y)
            self.fx.sparks(x, y, battle_fx.COLORS.get(element, (255, 255, 255)), 16 if big else 8)
            if big:
                self.quake = 0.35
        elif kind == "status_tick":
            self.fx.add(event["status"], x, y)
        elif kind == "heal":
            self.fx.add("heal", x, y)
        elif kind == "guard":
            self.fx.add("guard", battle_fx.HERO_X, y)
        elif kind == "status":
            self.fx.add(event["status"], x, y)
        elif kind == "level_up":
            self.fx.add("level_up", battle_fx.HERO_X, y)
        elif kind == "skill" and event.get("actor") == "hero":
            self.fx.add("charge", battle_fx.HERO_X, y, battle_fx.COLORS.get(event.get("element"), None))
        elif kind == "miss":
            self.fx.add("miss", x, y)
        elif kind == "defeat":
            self.defeat_clock = 0.0
            self.fx.shatter(battle_fx.ENEMY_X, y, ((255, 255, 255), (255, 236, 170), (220, 220, 240)))
        elif kind == "phase":
            self.quake = 0.7

    def _hit_bar(self, side, change):
        if side == "hero":
            self.shown_hero_hp = max(0, min(self.game.field.max_hp, self.shown_hero_hp + change))
            if change < 0:
                self.trail_wait["hero"] = 0.2

    def _drain_trails(self, dt):
        """The white 'lost HP' strip waits a moment, then slides down to the real value."""
        maxima = {"hero": self.game.field.max_hp, "enemy": self.engine.enemy_max_hp}
        values = {"hero": self.shown_hero_hp, "enemy": self.shown_enemy_hp}
        for side in self.trail:
            if self.trail[side] <= values[side]:
                self.trail[side] = float(values[side])
                continue
            step = dt
            if self.trail_wait[side] > 0:
                self.trail_wait[side] -= dt
                if self.trail_wait[side] > 0:
                    continue
                step, self.trail_wait[side] = -self.trail_wait[side], 0.0
            self.trail[side] = max(float(values[side]), self.trail[side] - max(1, maxima[side]) * 1.8 * step)

    def enemy_alpha(self):
        """255 while fighting; fades to 0 as the enemy is defeated."""
        if self.defeat_clock is None:
            return 255
        return max(0, round(255 * (1 - self.defeat_clock / EVENT_TIME["defeat"])))

    def hero_image(self):
        field = self.game.field
        return hero_sprite(field.weapon, field.armor, (80, 120), "right")

    def _popup(self, text, color, x, big=False):
        self.popups.append({"text": text, "color": color, "x": x, "y": 186 - 30 * len(self.popups), "age": 0.0,
                            "big": big})

    def _finish_round(self):
        self.current = None
        self.shown_enemy_hp = max(0, self.engine.enemy_hp)
        self.shown_hero_hp = self.game.field.hp
        self.mode = "done" if self.engine.result else "menu"

    # --- scene picking (used by draw and tests) ----------------------------------------
    def backdrop_kind(self):
        """Fight where you stand: dungeon style, route theme, or the village square."""
        field = self.game.field
        shrine = getattr(field, "shrine_key", None)
        if shrine:
            return f"dungeon_{shrine.replace('shrine_', '')}"
        if getattr(field, "world", "") == "village":
            return "village"
        return getattr(field, "theme", "forest")

    # --- drawing --------------------------------------------------------------------
    def _buttons(self):
        return [pygame.Rect(104 + (i % 2) * 310, 446 + (i // 2) * 56, 280, 46) for i in range(4)]

    def _defeat_buttons(self):
        return [pygame.Rect(250 + i * 160, 470, 140, 44) for i in range(2)]

    @staticmethod
    def _grid_buttons(count):
        return [pygame.Rect(26 + (i % 4) * 188, 446 + (i // 4) * 56, 180, 46) for i in range(count)]

    def _skill_buttons(self):
        return [pygame.Rect(26 + (i % 4) * 188, 446 + (i // 4) * 56, 180, 46)
                for i in range(len(self.skill_list()))]

    def _offset(self, side, direction):
        shake = self.shake[side]
        dx = int(6 * (1 if int(shake * 40) % 2 else -1)) if shake else 0
        lunge = self.lunge[side]
        dx += int(direction * 28 * (lunge / 0.25) * (1 - lunge / 0.25) * 4) if lunge else 0
        return dx

    def draw(self, surface):
        q = self.quake
        offset = (round(6 * math.sin(self.clock * 70) * q / 0.35), round(4 * math.cos(self.clock * 55) * q / 0.35)) if q else (0, 0)
        ox, oy = offset
        if ox or oy:  # the edges show through while the arena shakes
            surface.fill((20, 16, 18), (0, 0, surface.get_width(), 380))
        surface.blit(battle_art.backdrop(self.kind, self.phase), offset)
        feet = battle_art.FEET_Y * 2 + oy
        if self.engine.phase == 2:
            self._draw_dark_sky(surface)
        self.fx.draw_ground(surface, offset)
        hero = self.hero_image()
        if self.hurt_flash and int(self.hurt_flash * 30) % 2:
            hero = hero.copy()
            hero.fill((255, 120, 110, 0), special_flags=pygame.BLEND_RGBA_MAX)
        breathe = round(math.sin(self.clock * 2.4) * 1.5)
        hx = battle_art.HERO_SPOT * 2 - hero.get_width() // 2 + self._offset("hero", 1) + ox
        surface.blit(hero, (hx, feet - hero.get_height() + breathe))
        alpha = 0 if self.mode == "done" and self.engine.result == "win" else self.enemy_alpha()
        if alpha:
            enemy, bob = enemy_idle(self.enemy["sprite"], self.enemy["size"], self.clock)
            ex = battle_art.ENEMY_SPOT * 2 - enemy.get_width() // 2 + self._offset("enemy", -1) + ox
            if self.engine.phase == 2:
                self._draw_aura(surface, ex + enemy.get_width() // 2, feet + bob, enemy.get_height())
            if (self.shake["enemy"] and int(self.shake["enemy"] * 30) % 2) or alpha < 255:
                enemy = enemy.copy()
                enemy.fill((255, 255, 255, 0), special_flags=pygame.BLEND_RGBA_MAX)
                if alpha < 255:
                    enemy.fill((255, 255, 255, alpha), special_flags=pygame.BLEND_RGBA_MULT)
            sink = 0 if alpha == 255 else round((255 - alpha) / 255 * 14)
            surface.blit(enemy, (ex, feet - enemy.get_height() + 4 + bob + sink))
        self.fx.draw(surface, offset)
        battle_fx.draw_ambient(surface, self.kind, self.clock, night=self.phase == "night",
                               rain=self.raining)
        self._draw_status_panels(surface)
        for popup in self.popups:
            alpha = 255 if popup["age"] < 0.6 else int(255 * (1 - (popup["age"] - 0.6) / 0.4))
            size = round(36 * battle_fx.popup_scale(popup["age"]) * (1.25 if popup.get("big") else 1))
            font = self.game.font(size)
            image = font.render(popup["text"], True, popup["color"])
            edge = font.render(popup["text"], True, (36, 24, 22))
            y = popup["y"] - int(popup["age"] * 40)
            layers = [(edge, dx, dy) for dx in (-2, 0, 2) for dy in (-2, 0, 2) if dx or dy] + [(image, 0, 0)]
            for img, dx, dy in layers:
                img.set_alpha(max(0, alpha))
                surface.blit(img, img.get_rect(center=(popup["x"] + dx, y + dy)))
        self._draw_bottom(surface)
        if self.flash:
            veil = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
            veil.fill((236, 214, 255, int(230 * min(1.0, self.flash / 0.7))))
            surface.blit(veil, (0, 0))

    @staticmethod
    def _draw_dark_sky(surface):
        """Malphas's second phase: the arena sinks into violet darkness."""
        veil = pygame.Surface((surface.get_width(), 374), pygame.SRCALPHA)
        veil.fill((34, 12, 48, 120))
        surface.blit(veil, (0, 0))

    def _draw_aura(self, surface, cx, feet, height):
        """Pulsing dark-violet flames behind the boss (drawn in blocky 4px steps)."""
        wave = (self.clock * 3) % 2
        pulse = 0.5 + 0.5 * (wave if wave < 1 else 2 - wave)  # triangle wave between 0.5 and 1
        layer = pygame.Surface((220, height + 60), pygame.SRCALPHA)
        w, h = layer.get_size()
        for ring, alpha in ((0, 70), (14, 90), (28, 120)):
            rect = pygame.Rect(ring + int(6 * pulse), ring // 2, w - 2 * ring - int(12 * pulse), h - ring)
            pygame.draw.ellipse(layer, (120, 50, 170, alpha), rect)
        small = pygame.transform.scale(layer, (w // 4, h // 4))
        layer = pygame.transform.scale(small, (w, h))
        surface.blit(layer, (cx - w // 2, feet - h + 10))

    def _draw_status_panels(self, surface):
        field, engine = self.game.field, self.engine
        ui.frame(surface, pygame.Rect(54, 24, 263, 104), "walnut")
        self.text(surface, f"수호자  Lv.{field.level}", (78, 38), 20)
        shown_hp = 0 if engine.result == "lose" else self.shown_hero_hp  # field HP is already the post-wake value
        self._bar(surface, 78, 70, 215, shown_hp, field.max_hp, self.game.colors["red"],
                  trail=0 if engine.result == "lose" else self.trail["hero"])
        self._bar(surface, 78, 90, 215, field.mp, field.max_mp, self.game.colors["blue"], 8)
        badges = [STATUS_NAMES[s] for s in engine.statuses["hero"]] + (["수호"] if engine.guarding else [])
        self._badges(surface, badges, (78, 104))
        ui.frame(surface, pygame.Rect(482, 24, 263, 104), "walnut")
        self.text(surface, self.enemy["name"], (506, 38), 20)
        self._bar(surface, 506, 70, 215, self.shown_enemy_hp, engine.enemy_max_hp, self.game.colors["green"],
                  trail=self.trail["enemy"])
        self._badges(surface, [STATUS_NAMES[s] for s in engine.statuses["enemy"]], (506, 92))

    def _badges(self, surface, names, pos):
        x, y = pos
        for name in names:
            image = self.game.font(16).render(name, True, (250, 240, 220))
            rect = pygame.Rect(x, y, image.get_width() + 10, 18)
            pygame.draw.rect(surface, (96, 62, 48), rect, border_radius=4)
            surface.blit(image, image.get_rect(center=rect.center))
            x = rect.right + 4

    def _draw_bottom(self, surface):
        field = self.game.field
        ui.plank_strip(surface, (0, 374, 800, 226))
        ui.frame(surface, pygame.Rect(8, 380, 784, 214), "walnut")
        recent = self.lines[-2:]
        for index, line in enumerate(recent):
            latest = index == len(recent) - 1
            self.text(surface, line, (400, 402 + index * 22), 18,
                      self.game.colors["gold"] if latest else self.game.colors["muted"], True)
        if self.mode == "items":
            items = self.item_list()
            for index, ((item_id, info, count), rect) in enumerate(zip(items, self._grid_buttons(len(items)))):
                self.button(surface, rect, f"{info['name']} ×{count}", index == self.item_index, 17)
            chosen = items[min(self.item_index, len(items) - 1)][1] if items else None
            footer = f"{chosen['desc']}   ·   Esc: 뒤로" if chosen else "Esc: 뒤로"
        elif self.mode == "skills":
            skills = self.skill_list()
            for index, (skill, rect) in enumerate(zip(skills, self._skill_buttons())):
                usable = field.mp >= skill["mp"]
                label = f"{skill['name']}  {skill['mp']}MP"
                self.button(surface, rect, label if usable else f"({label})", index == self.skill_index, 17)
            chosen = skills[self.skill_index]
            footer = f"{chosen['desc']}   ·   MP {field.mp}/{field.max_mp}   ·   Esc: 뒤로"
        elif self.mode == "done" and self.engine.result == "lose":
            for index, (label, rect) in enumerate(zip(("다시 도전", "마을로 돌아가기"), self._defeat_buttons())):
                self.button(surface, rect, label, index == self.defeat_choice, 18)
            footer = ("전투 직전 상태로 같은 적과 다시 싸웁니다." if self.defeat_choice == 0
                      else "HP 절반으로 오크밸리에서 깨어납니다.")
        elif self.mode == "done":
            footer = "Enter: 계속"
            self.text(surface, footer, (400, 520), 22, self.game.colors["cream"], True)
            footer = ""
        elif self.mode == "playing":
            footer = "Enter: 빨리 보기"
        else:
            for index, (label, rect) in enumerate(zip(self.ACTIONS, self._buttons())):
                if index == 2:
                    label = f"아이템 ({sum(count for _, _, count in self.item_list())})"
                self.button(surface, rect, label, index == self.selected)
            footer = (f"HP {field.hp}/{field.max_hp}   MP {field.mp}/{field.max_mp}   "
                      f"ATK {field.attack_power}   DEF {field.defense_power}   "
                      f"EXP {field.xp}/{self._xp_needed()}")
        if footer:
            self.text(surface, footer, (400, 572), 16, self.game.colors["muted"], True)

    def _xp_needed(self):
        from gameplay.combat import xp_to_next

        return xp_to_next(self.game.field.level)

    @staticmethod
    def _bar(surface, x, y, width, value, maximum, color, height=14, trail=0):
        pygame.draw.rect(surface, (55, 61, 73), (x, y, width, height))
        lost = int(width * max(0, trail) / maximum) if maximum else 0
        if lost:
            pygame.draw.rect(surface, (250, 236, 214), (x, y, min(width, lost), height))
        fill = int(width * max(0, value) / maximum) if maximum else 0
        if fill:
            pygame.draw.rect(surface, color, (x, y, min(width, fill), height))
