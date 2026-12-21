"""Preview-only Commander encounter: aim lock, center corridor, alternating sweep."""
from functools import lru_cache
import pygame

from . import settings
from .tactics_mission import COOL, COPPER, HOT, PressurePulse, TacticalBoss

# Lanes are always half-open pixel intervals, the same intervals hit by PressurePulse.
_ICE = (172, 228, 214)
_LIGHT = (255, 221, 166)
_PHASE_LABELS = {
    "lock": "01 / LOCK-ON",
    "split": "02 / CORRIDOR",
    "sweep_a": "03 / SWEEP 1 OF 2",
    "sweep_b": "03 / SWEEP 2 OF 2",
}


class EncounterPulse(PressurePulse):
    def __init__(self, left, y, width, kind):
        super().__init__(left, y, width)
        self.encounter_kind = kind
        if kind == "lock":
            return
        if kind == "split":
            # The two side shutters use copper caps and striped teeth, not bullet clusters.
            self.speedy = 23.5
            self.image.fill((137, 58, 41, 232))
            pygame.draw.rect(self.image, (*HOT, 238), (0, 2, width, 14), 2)
            pygame.draw.line(self.image, (*_LIGHT, 250), (0, 8), (width - 1, 8), 3)
            for x in range(5, width - 9, 24):
                pygame.draw.line(self.image, (249, 155, 105, 250), (x, 14), (x + 8, 9), 2)
            return
        # A heavy segmented wavefront. The orange face spans the collision rectangle;
        # underlaps in the dashed top rim are not holes in the wave.
        self.speedy = 25
        self.image.fill((123, 40, 41, 235))
        sign = 1 if "right" in kind else -1
        pygame.draw.rect(self.image, (246, 140, 111, 245), (0, 2, width, 14), 2)
        pygame.draw.line(self.image, (255, 207, 170, 250), (0, 12), (width - 1, 12), 3)
        for x in range(10, width - 11, 31):
            pygame.draw.lines(self.image, (251, 181, 143, 240), False,
                              [(x - sign * 6, 5), (x, 8), (x - sign * 6, 11)], 2)


@lru_cache(maxsize=27)
def _wash(width, style, level):
    """Static long hatching, cropped to arena on each draw."""
    ink = pygame.Surface((width, settings.HEIGHT), pygame.SRCALPHA)
    is_sweep = style.startswith("sweep")
    ink.fill((177, 53 if is_sweep else 69, 47, 25 + 3 * level))
    c = (246, 128, 100, 190) if is_sweep else (244, 146, 87, 175)
    pygame.draw.line(ink, c, (0, 0), (0, settings.HEIGHT - 1), 2)
    pygame.draw.line(ink, c, (width - 1, 0), (width - 1, settings.HEIGHT - 1), 2)
    if style == "lock":
        x = width // 2
        for y in range(73, settings.HEIGHT, 56):
            pygame.draw.lines(ink, (254, 162, 94, 135), False, [(x - 8, y), (x, y + 7), (x + 8, y)], 2)
    elif style == "split":
        for y in range(70, settings.HEIGHT, 42):
            for x in range(15, width - 20, 46):
                pygame.draw.line(ink, (249, 151, 99, 74), (x, y + 12), (x + 19, y), 1)
    else:
        sign = -1 if style == "sweep_a" else 1
        for y in range(68, settings.HEIGHT, 56):
            for x in range(25, width - 20, 73):
                pygame.draw.lines(ink, (253, 134, 109, 97), False, [(x - sign * 10, y), (x, y + 8), (x - sign * 10, y + 16)], 2)
    return ink


@lru_cache(maxsize=80)
def _label(text, size, tint):
    if not pygame.font.get_init():
        pygame.font.init()
    return pygame.font.Font(None, size).render(text, True, tint)


def _badge(screen, label, x, y, color):
    image = _label(label, 24, color)
    rect = image.get_rect(midtop=(x, y))
    box = rect.inflate(22, 13)
    pygame.draw.rect(screen, (16, 22, 27), box, border_radius=3)
    pygame.draw.line(screen, color, box.bottomleft, box.bottomright)
    screen.blit(image, rect)
    return box


class EncounterBoss(TacticalBoss):
    """P1 lock-on; P2 dodge to center; P3 cross back through cleared space."""
    def __init__(self):
        super().__init__()
        self.is_encounter_boss = True
        self.health = self.max_health = 84
        self._split_sign = -1
        self.attack_lanes = ()
        self.core_window_ms = 1520
        self.last_lanes = ()
        self.attack_safe = None
        self.attack_step = ""
        self._queued_sweep = None
        self._sweep_at = 0
        self._attack_side = ""
        self._sweep_seam = 0

    def shift_time(self, ms):
        super().shift_time(ms)
        if ms > 0 and self._sweep_at:
            self._sweep_at += ms

    def _warn(self, now, step, lanes, duration, *, safe=None, side=""):
        self.attack_step = step
        self.attack_lanes = tuple(lanes)
        self.attack_safe = safe
        self._attack_side = side
        self.lane_left, self.lane_width = self.attack_lanes[0]
        self.telegraph_kind = "locked_lane" if step == "lock" else step
        self.telegraph_started_at = now
        self.telegraph_duration = duration
        self.telegraph_until = now + duration
        self.events.append(dict(event="lane_locked", pattern=step, ms=now, phase=self.phase,
                                lanes=self.attack_lanes, safe=safe, side=side, fire_at=self.telegraph_until,
                                lane_left=self.lane_left, lane_width=self.lane_width))

    def _fire(self, now, bullets, all_sprites):
        step = self.attack_step
        start_y = max(self.rect.bottom - 4, 94)
        pulse_kind = f"{step}_{self._attack_side}" if step.startswith("sweep") else step
        for left, width in self.attack_lanes:
            wave = EncounterPulse(left, start_y, width, pulse_kind)
            bullets.add(wave)
            all_sprites.add(wave)
        self.last_lanes = self.attack_lanes
        count = len(self.attack_lanes)
        self.executed_lanes += count
        self.pulse_until = now + 330
        self.telegraph_until = self.telegraph_started_at = self.telegraph_duration = 0
        self.telegraph_kind = ""
        if step == "sweep_a":
            self._sweep_at = now + 410
        else:
            self.core_window_ms = {"lock": 1700, "split": 1980, "sweep_b": 2080}[step]
            self.open_until = now + self.core_window_ms
            self.next_attack_at = now + {"lock": 4430, "split": 4200, "sweep_b": 4050}[step]
            self.attack_index += 1
        self.events.append(dict(event="lane_fired", pattern=step, ms=now, phase=self.phase,
                                lanes=self.attack_lanes, side=self._attack_side, count=count,
                                lane_left=self.lane_left, lane_width=self.lane_width,
                                core_until=self.open_until if self.core_open(now) else 0))
        self.attack_lanes = ()
        self.attack_safe = None
        return count

    def maybe_attack(self, now, bullets_group, all_sprites, player_x):
        phase = self._phase_from_health()
        changed = None
        if phase > self.phase:
            self.phase = changed = phase
        if self.telegraph_until:
            if now < self.telegraph_until:
                return 0, changed
            return self._fire(now, bullets_group, all_sprites), changed
        if self._queued_sweep is not None:
            if now >= self._sweep_at:
                lane, safe, side = self._queued_sweep
                self._queued_sweep = None
                self._sweep_at = 0
                self._warn(now, "sweep_b", (lane,), 1540, safe=safe, side=side)
            return 0, changed
        if now < self.next_attack_at or self.rect.top < 50:
            return 0, changed
        w = settings.WIDTH
        if self.phase == 1:
            width = 214
            left = max(10, min(w - width - 10, round(player_x - width / 2)))
            self._warn(now, "lock", ((left, width),), 1180)
        elif self.phase == 2:
            half_gap = 145
            center = w // 2 + self._split_sign * (w * 12 // 100)
            self._split_sign *= -1
            a, b = center - half_gap, center + half_gap
            self._warn(now, "split", ((0, a), (b, w - b)), 2250, safe=(a, b))
        else:
            # Two *different moments* of danger with a small overlap, so camping
            # the seam is not safe. Commit the seam before either warning.
            seam = max(w * 31 // 100, min(w * 69 // 100, round(player_x)))
            self._sweep_seam = seam
            lip = 30
            left = (0, seam + lip)
            right = (seam - lip, w - seam + lip)
            first_left = player_x < w / 2
            first, second = (left, right) if first_left else (right, left)
            safe_left, safe_right = (0, seam - lip), (seam + lip, w)
            safe_first, safe_second = (safe_right, safe_left) if first_left else (safe_left, safe_right)
            self._queued_sweep = (second, safe_second, "right" if first_left else "left")
            self._warn(now, "sweep_a", (first,), 1580, safe=safe_first, side="left" if first_left else "right")
        return 0, changed

    def draw_attack_backdrop(self, screen, dx, dy, now):
        """Replace TacticalGame's single-lane hazard overlay in this mode."""
        warning = self.telegraph_remaining_ms(now) > 0
        if not warning and now >= self.pulse_until and not self._sweep_at:
            return
        y = max(0, self.rect.bottom + dy - 4)
        h = screen.get_height() - y
        if h <= 0:
            return
        if not warning:
            for left, width in self.last_lanes:
                x = left + dx
                for edge in (x, x + width - 1):
                    pygame.draw.line(screen, (119, 73, 64), (edge, y), (edge, y + h - 1))
            if self._sweep_at:
                _badge(screen, "WAIT FOR THE WAVE TO PASS", self._sweep_seam + dx, y + 29, _LIGHT)
            return

        step = self.attack_step
        p = self.telegraph_progress(now)
        tint = _LIGHT if not step.startswith("sweep") else (255, 188, 161)
        for left, width in self.attack_lanes:
            x = left + dx
            screen.blit(_wash(width, step, round(5 * p)), (x, y), area=pygame.Rect(0, 0, width, h))
            pygame.draw.line(screen, COPPER, (x, y), (x + width - 1, y), 3)
            # Closing timers are attached to the exact area that will fire.
            at = int((width - 8) * p)
            pygame.draw.line(screen, tint, (x + 4, y + 8), (x + 4 + at, y + 8), 2)

        if self.attack_safe is None:
            left, width = self.attack_lanes[0]
            x = left + width // 2 + dx
            badge = _badge(screen, _PHASE_LABELS[step], x, y + 28, tint)
            image = _label("LEAVE THE MARKED LANE", 20, tint)
            screen.blit(image, image.get_rect(midtop=(x, badge.bottom + 8)))
            return

        a, b = self.attack_safe
        sx = (a + b) // 2 + dx
        for xx in (a + dx, b + dx - 1):
            for yy in range(y + 19, y + h - 11, 19):
                pygame.draw.line(screen, COOL, (xx, yy), (xx, yy + 8), 1)

        if step == "split":
            line = "ENTER THE CORRIDOR"
            lower = "OPEN CORRIDOR"
        else:
            target = "RIGHT" if self._attack_side == "left" else "LEFT"
            line = ("MOVE " if step == "sweep_a" else "CROSS ") + target
            lower = "STAY NEAR THE DIVIDE" if step == "sweep_a" else "CLEAR SIDE"
            # Badge near the seam, not all the way at the far safe edge.
            sx = self._sweep_seam + dx + (130 if target == "RIGHT" else -130)
            sx = max(110, min(screen.get_width() - 110, sx))
        badge = _badge(screen, _PHASE_LABELS[step], sx, y + 28, tint)
        for i, text in enumerate((line, lower)):
            image = _label(text, 24 if i == 0 else 19, _ICE if i == 0 else COOL)
            screen.blit(image, image.get_rect(midtop=(sx, badge.bottom + 10 + 20 * i)))
