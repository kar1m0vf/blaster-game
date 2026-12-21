"""Opt-in native Riven ship tactics. Gameplay integration lives outside this module."""
from collections import deque
import math
from array import array

import pygame

from . import settings
from .entities import Bullet

SHIPS = ("interceptor", "vanguard", "lancer")
ABILITY = {"interceptor": "Burst Link", "vanguard": "Aegis Counter", "lancer": "Rail Charge"}
COOLDOWN = {"interceptor": 4700, "vanguard": 4400, "lancer": 5400}
COLOR = {"interceptor": (149, 222, 246), "vanguard": (159, 240, 204), "lancer": (250, 213, 150)}
UPGRADES = {
    "interceptor": {"id": "tactic_resonance", "title": "Resonance Link", "desc": "+1.0s combo hold, +3 burst volleys", "icon": "LNK", "rarity": "rare"},
    "vanguard": {"id": "tactic_capacitor", "title": "Aegis Capacitor", "desc": "+0.22s block window, stronger counter", "icon": "CAP", "rarity": "rare"},
    "lancer": {"id": "tactic_rail", "title": "Rail Capacitors", "desc": "Quick charge; 6 targets instead of 4", "icon": "RAIL", "rarity": "rare"},
}

DASH_COOLDOWN = 1650
DASH_DURATION = 135
DASH_SPEED = 1.23
_DASH_KEYS = (pygame.K_LSHIFT, pygame.K_RSHIFT)
_ABILITY_KEYS = (pygame.K_q, pygame.K_e)


def _pressed(keys, key):
    try:
        return bool(keys[key])
    except (KeyError, IndexError, TypeError):
        return False


def _direction(keys):
    left = _pressed(keys, pygame.K_a) or _pressed(keys, pygame.K_LEFT)
    right = _pressed(keys, pygame.K_d) or _pressed(keys, pygame.K_RIGHT)
    return int(right) - int(left)


def _invoke(game, name, *args):
    func = getattr(game, name, None)
    if func is not None:
        func(*args)


class TacticsBullet(Bullet):
    """The same slug can hit several enemies but only once per enemy."""
    def __init__(self, x, y, *, ship, kind, speed, damage, targets=1, speedx=0, report=None):
        self.kind = kind
        self.color = COLOR[ship]
        self.hit_targets = set()
        self.target_cap = targets
        self.report = report
        super().__init__(x, y, variant=ship, speed=speed, speedx=speedx, damage=damage, pierce=targets - 1)
        self.prior_rect = self.rect.copy()

    def _build_image(self):
        if self.kind == "rail":
            s = pygame.Surface((24, 82), pygame.SRCALPHA)
            pygame.draw.line(s, (*self.color, 38), (12, 6), (12, 81), 19)
            pygame.draw.polygon(s, (*self.color, 190), [(12, 0), (17, 11), (14, 71), (12, 81), (10, 71), (7, 11)])
            pygame.draw.line(s, (255, 254, 236), (12, 3), (12, 62), 3)
            pygame.draw.line(s, (*self.color, 125), (3, 25), (3, 67))
            pygame.draw.line(s, (*self.color, 125), (21, 25), (21, 67))
            return s
        if self.kind == "counter":
            s = pygame.Surface((32, 45), pygame.SRCALPHA)
            pygame.draw.polygon(s, (*self.color, 58), [(16, 0), (31, 23), (16, 44), (0, 23)])
            pygame.draw.polygon(s, self.color, [(16, 3), (27, 23), (16, 39), (5, 23)], 2)
            pygame.draw.line(s, (219, 255, 242), (16, 5), (16, 37), 4)
            return s
        return super()._build_image()

    def update(self, dt=None):
        self.prior_rect = self.rect.copy()
        super().update(dt)

    def collides(self, enemy):
        if self.kind == "rail":
            swept = self.prior_rect.union(self.rect).inflate(-10, 0)
            return swept.colliderect(enemy.rect)
        return self.rect.colliderect(enemy.rect)

    def register_target(self, enemy, now):
        if not self.alive() or enemy in self.hit_targets:
            return False
        self.hit_targets.add(enemy)
        if self.report is not None and self.kind == "rail":
            self.report("rail_hit", now, target=id(enemy), hits=len(self.hit_targets), cap=self.target_cap,
                        x=enemy.rect.centerx, y=enemy.rect.centery)
        self.register_hit()
        return True


class ShipTactics:
    """Owned by one opted-in sortie; all times use the native ms clock."""
    def __init__(self, game):
        self.game = game
        style = getattr(game.player, "style", None)
        self.ship_id = style if style in SHIPS else getattr(game, "selected_ship_id", "interceptor")
        if self.ship_id not in SHIPS:
            self.ship_id = "interceptor"
        self.events = deque(maxlen=800)
        self._dash_sound = self._make_dash_sound()
        self.reset()

    @staticmethod
    def _make_dash_sound():
        mixer = pygame.mixer.get_init()
        if not mixer or mixer[1] != -16:
            return None
        hz, _, channels = mixer
        samples = array("h")
        duration = .115
        # A quiet falling air-sweep, synthesized in memory. No new assets are required.
        for i in range(round(hz * duration)):
            t = i / hz
            f = t / duration
            phase = math.tau * (760 * t - 315 * t * f)
            fade = (1 - f) ** 2 * min(1.0, f * 12)
            sample = int(4900 * fade * (math.sin(phase) * .74 + math.sin(phase * 1.83) * .26))
            samples.extend([sample] * channels)
        try:
            if pygame.mixer.get_num_channels() < 17:
                pygame.mixer.set_num_channels(17)
            return pygame.mixer.Sound(buffer=samples.tobytes())
        except pygame.error:
            return None

    def _play_dash(self, now):
        if self._dash_sound is None:
            return
        try:
            channel = pygame.mixer.Channel(16)
            channel.set_volume(max(0., min(1., getattr(self.game, "master_volume", .6))))
            channel.play(self._dash_sound)
            self._log("dash_audio", now)
        except pygame.error:
            pass

    def reset(self):
        self.events.clear()
        self.upgraded = False
        self.face = 1
        self.dash_dir = 0
        self.dash_until = self.dash_ready = 0
        self.dash_origin = 0.0
        self.ability_start = self.ability_ready = self.ability_until = 0
        self.burst_next = self.burst_remaining = self.combo_safe_until = 0
        self.counter_until = self.counter_power = self.counter_blocks = 0
        self.counter_consumed = False
        self.rail_pending = False
        self.trail = deque(maxlen=8)
        self.input = set()
        self._paused_at = None
        self._fonts = {}

    @property
    def upgrade_offer(self):
        return None if self.upgraded else UPGRADES[self.ship_id].copy()

    def apply_upgrade(self, now):
        if self.upgraded:
            return False
        self.upgraded = True
        self._log("upgrade", now, id=UPGRADES[self.ship_id]["id"])
        return True

    def _log(self, kind, now, **more):
        self.events.append(dict(type=kind, at=int(now), ship=self.ship_id, **more))

    def release_inputs(self):
        self.input.clear()

    def suspend(self, now):
        if self._paused_at is None:
            self._paused_at = now

    def resume(self, now, keys=None):
        if self._paused_at is None:
            return
        offset = max(0, now - self._paused_at)
        for attr in ("ability_start", "dash_until", "dash_ready", "ability_ready", "ability_until",
                     "burst_next", "combo_safe_until", "counter_until"):
            if getattr(self, attr):
                setattr(self, attr, getattr(self, attr) + offset)
        self.trail = deque(((x, y, t + offset) for x, y, t in self.trail), maxlen=8)
        self._paused_at = None
        keys = pygame.key.get_pressed() if keys is None else keys
        self.input = {k for k in (*_ABILITY_KEYS, *_DASH_KEYS) if _pressed(keys, k)}

    def handle_event(self, event, now, keys=None):
        if event.type == getattr(pygame, "WINDOWFOCUSLOST", -1):
            self.release_inputs()
        if event.type not in (pygame.KEYDOWN, pygame.KEYUP):
            return False
        key = event.key
        group = _DASH_KEYS if key in _DASH_KEYS else _ABILITY_KEYS if key in _ABILITY_KEYS else ()
        if not group:
            return False
        if event.type == pygame.KEYUP:
            self.input.discard(key)
            return True
        held = any(k in self.input for k in group)
        self.input.add(key)
        if not held and getattr(event, "repeat", 0) == 0 and self._paused_at is None:
            if group == _DASH_KEYS:
                self._begin_dash(_direction(keys) or self.face, now)
            else:
                self._begin_ability(now)
        return True

    def _begin_dash(self, direction, now):
        p = self.game.player
        limit = settings.WIDTH - p.rect.width
        if now < self.dash_ready or (direction < 0 and p.rect.left <= 0) or (direction > 0 and p.rect.left >= limit):
            return False
        self.dash_dir = direction
        self.dash_until = now + DASH_DURATION
        self.dash_ready = now + DASH_COOLDOWN
        self.dash_origin = p.pos_x
        self.trail.clear()
        self._log("dash", now, direction=direction, x=p.rect.centerx)
        self._play_dash(now)
        return True

    def dash_active(self, now):
        return bool(self.dash_dir and now < self.dash_until)

    def _begin_ability(self, now):
        if now < self.ability_ready:
            return False
        self.ability_start = now
        self.ability_ready = now + COOLDOWN[self.ship_id]
        if self.ship_id == "interceptor":
            self.burst_remaining = 12 if self.upgraded else 9
            self.burst_next = now
            self.ability_until = now + self.burst_remaining * 94
            # This can only protect a live chain, never invent or resurrect one.
            timeout = getattr(self.game, "combo_timeout_ms", 0)
            last = getattr(self.game, "combo_last_kill_at", 0)
            if getattr(self.game, "combo_chain", 0) > 0 and now <= last + timeout:
                self.combo_safe_until = now + (2500 if self.upgraded else 1500)
                self._log("chain_hold", now, chain=self.game.combo_chain, until=self.combo_safe_until)
        elif self.ship_id == "vanguard":
            self.ability_until = now + (620 if self.upgraded else 400)
            self.counter_blocks = 0
            self.counter_consumed = False
        else:
            self.ability_until = now + (460 if self.upgraded else 680)
            self.rail_pending = True
        self._log("ability", now, name=ABILITY[self.ship_id], until=self.ability_until, upgraded=self.upgraded)
        _invoke(self.game, "_play_sound", "shield" if self.ship_id == "vanguard" else "charge")
        return True

    def combo_protected(self, now):
        return self.ship_id == "interceptor" and getattr(self.game, "combo_chain", 0) > 0 and now < self.combo_safe_until

    def combo_remaining(self, now, natural_ms):
        return max(natural_ms, self.combo_safe_until - now) if self.combo_protected(now) else natural_ms

    def clear_combo_protection(self):
        self.combo_safe_until = 0

    def allows_normal_fire(self, now):
        return not (self.ship_id == "interceptor" and self.burst_remaining or self.rail_pending)

    def try_block(self, now, count=1):
        if self.ship_id != "vanguard" or count <= 0 or now >= self.ability_until or self.dash_active(now):
            return False
        self.counter_blocks += int(count)
        if not self.counter_consumed:
            self.counter_until = now + 2400
            self.counter_power = (5 if self.upgraded else 3) + min(2, max(0, self.counter_blocks - 1))
        self._log("block", now, blocked=int(count), total=self.counter_blocks, damage=self.counter_power)
        _invoke(self.game, "_emit_burst_fx", self.game.player.rect.center, "shield", 9)
        _invoke(self.game, "_play_sound", "shield")
        return True

    def _shot(self, kind, offset=0, *, speed, damage, targets=1, speedx=0):
        g = self.game
        p = g.player.rect
        shot = TacticsBullet(p.centerx + offset, p.top + 3, ship=self.ship_id, kind=kind, speed=speed,
                             damage=damage, targets=targets, speedx=speedx, report=self._log)
        g.bullets.add(shot)
        g.all_sprites.add(shot)
        return shot

    def fire_counter(self, now):
        if self.ship_id != "vanguard" or not self.counter_power or now >= self.counter_until:
            return False
        dmg = self.counter_power
        self.counter_power = self.counter_until = 0
        self.counter_consumed = True
        self._shot("counter", speed=13.25, damage=dmg)
        self.game.player.last_shot = now
        self._log("counter", now, damage=dmg, x=self.game.player.rect.centerx)
        _invoke(self.game, "_play_sound", "shot")
        _invoke(self.game, "_emit_muzzle_fx", 2)
        return True

    def update(self, dt_ms, now, keys, prev_x=None):
        if self._paused_at is not None:
            return
        p = self.game.player
        direction = _direction(keys)
        if direction:
            self.face = direction
        if self.dash_dir:
            # Integrate no more than the dash window, including on the last frame.
            # Base movement is suppressed for this period, and both float and rect stay in sync.
            t0 = max(self.dash_until - DASH_DURATION, now - min(50, max(0, dt_ms)))
            # A key event can arrive at now. Reserve the launch frame for reading direction.
            delta_ms = max(0, min(now, self.dash_until) - t0)
            source_x = p.pos_x if prev_x is None else prev_x
            next_x = source_x + self.dash_dir * DASH_SPEED * delta_ms
            left = min(settings.WIDTH - p.rect.width, max(0.0, next_x))
            p.pos_x = left
            p.rect.left = round(left)
            self.trail.append((p.rect.centerx, p.rect.centery, now))
            if left != next_x or now >= self.dash_until:
                self._log("dash_end", now, displacement=round(p.pos_x - self.dash_origin, 2),
                          boundary=left != next_x, x=p.rect.centerx)
                self.dash_dir = 0
                self.dash_until = 0
        if self.ship_id == "interceptor" and self.burst_remaining and now >= self.burst_next:
            for off in (-10, 10):
                self._shot("burst", off, speed=settings.BULLET_SPEED + 2.0, damage=1, speedx=off * .018)
            self.burst_remaining -= 1
            self.burst_next = now + 94
            self.game.player.last_shot = now
            self._log("burst_volley", now, left=self.burst_remaining, x=p.rect.centerx)
            _invoke(self.game, "_play_sound", "shot")
            _invoke(self.game, "_emit_muzzle_fx", 2)
        if self.rail_pending and now >= self.ability_until:
            self.rail_pending = False
            targets = 6 if self.upgraded else 4
            self._shot("rail", speed=19.5, damage=4, targets=targets)
            self.game.player.last_shot = now
            self._log("rail_fire", now, cap=targets, x=p.rect.centerx)
            _invoke(self.game, "_play_sound", "shot")
            _invoke(self.game, "_emit_muzzle_fx", 3)

    def hud_state(self, now):
        now = self._paused_at if self._paused_at is not None else now
        dash_ms = max(0, self.dash_ready - now)
        ability_ms = max(0, self.ability_ready - now)
        hint = ""
        if self.ship_id == "vanguard" and self.counter_power and now < self.counter_until:
            hint = "SPACE / COUNTER READY"
        elif now < self.ability_until:
            hint = {"interceptor": "BURST ACTIVE", "vanguard": "AEGIS ACTIVE", "lancer": "LINE CHARGING"}[self.ship_id]
        return {"name": ABILITY[self.ship_id], "color": COLOR[self.ship_id], "dash_ms": dash_ms,
                "ability_ms": ability_ms, "dash_ready": 1 - min(1, dash_ms / DASH_COOLDOWN),
                "ability_ready": 1 - min(1, ability_ms / COOLDOWN[self.ship_id]), "hint": hint}

    def draw_world(self, surface, now, cam_x=0, cam_y=0):
        p = self.game.player.rect
        x, y = p.centerx + cam_x, p.centery + cam_y
        accent = COLOR[self.ship_id]
        recent = [(px + cam_x, py + cam_y, 1 - (now - t) / 175) for px, py, t in self.trail if 0 <= now - t < 175]
        for px, py, f in recent:
            streak = tuple(round(c * (.22 + .28 * f)) for c in accent)
            pygame.draw.line(surface, streak, (px - 10, py + 14), (px + 10, py + 14), 2)
            pygame.draw.line(surface, streak, (px - 6, py + 20), (px + 6, py + 20))
        if self.ship_id == "vanguard" and now < self.ability_until:
            rect = pygame.Rect(x - 48, y - 53, 96, 96)
            veil = pygame.Surface(rect.size, pygame.SRCALPHA)
            pygame.draw.arc(veil, (*accent, 64), (1, 1, 94, 94), math.pi * .07, math.pi * .93, 12)
            pygame.draw.arc(veil, accent, (1, 1, 94, 94), math.pi * .07, math.pi * .93, 3)
            pygame.draw.arc(veil, (240, 250, 246), (8, 8, 80, 80), math.pi * .24, math.pi * .76, 1)
            surface.blit(veil, rect)
        if self.ship_id == "vanguard" and self.counter_power and now < self.counter_until:
            pygame.draw.polygon(surface, accent, [(x, y - 52), (x + 8, y - 42), (x, y - 34), (x - 8, y - 42)], 2)
        if self.ship_id == "interceptor" and self.burst_remaining:
            for sign in (-1, 1):
                px = x + sign * 43
                pygame.draw.lines(surface, accent, False, [(px, y + 12), (px, y - 12), (px - sign * 8, y - 21)], 2)
        if self.rail_pending:
            f = max(0, min(1, (now - self.ability_start) / max(1, self.ability_until - self.ability_start)))
            col = tuple(round(c * (0.29 + .47 * f)) for c in accent)
            for yy in range(104, y - 45, 23):
                pygame.draw.line(surface, col, (x, yy), (x, yy + 8))
            pygame.draw.circle(surface, accent, (x, y - 33), int(7 + 11 * f), 2)

    def draw_hud(self, surface, now, rect=None):
        if rect is None:
            rect = pygame.Rect(surface.get_width() - 235, surface.get_height() - 81, 215, 64)
        else:
            rect = pygame.Rect(rect)
        if not self._fonts:
            self._fonts = {n: pygame.font.SysFont("consolas,dejavusansmono", n, bold=True) for n in (13,)}
        view = self.hud_state(now)
        pygame.draw.rect(surface, (10, 17, 22), rect)
        pygame.draw.line(surface, (68, 89, 99), rect.topleft, rect.topright)
        for i, (lead, ready, countdown) in enumerate((("SHIFT / EVADE", view["dash_ready"], view["dash_ms"]),
                 ("Q / " + view["name"].upper(), view["ability_ready"], view["ability_ms"]))):
            y = rect.y + 6 + i * 23
            body = view["hint"] if i and view["hint"] else lead
            fg = view["color"] if ready == 1 or (i and view["hint"]) else (182, 199, 207)
            surface.blit(self._fonts[13].render(body, True, fg), (rect.x + 9, y))
            if countdown and not (i and view["hint"]):
                label = self._fonts[13].render(f"{countdown / 1000:.1f}s", True, (188, 206, 211))
                surface.blit(label, label.get_rect(topright=(rect.right - 10, y)))
            pygame.draw.rect(surface, (43, 61, 71), (rect.x + 9, y + 17, rect.w - 18, 2))
            pygame.draw.rect(surface, fg, (rect.x + 9, y + 17, round((rect.w - 18) * ready), 2))
