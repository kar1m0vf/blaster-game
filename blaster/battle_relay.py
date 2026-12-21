"""Compact battle announcements; actual entities and combat remain underneath them."""
from functools import lru_cache

import pygame

from .entities import FloatingText
from .riven_type import display_surface
from .ui import render_text_fit

BONE = (239, 225, 203)
COPPER = (202, 143, 104)
ASH = (183, 179, 176)
EDGE = (76, 64, 65)


class BattleNotice(FloatingText):
    """Same sprite lifetime, updates and PRNG use; different battle-only painting."""

    def __init__(self, x, y, text, *, color, lifetime, topic, headline="", detail=""):
        super().__init__(x, y, text, color=color, lifetime=lifetime)
        self.topic = topic
        self.headline = headline
        self.detail = detail


@lru_cache(maxsize=2)
def _font(size):
    return pygame.font.SysFont(None, size)


@lru_cache(maxsize=64)
def _panel(width, headline, detail):
    height = 64 if detail else 46
    surface = pygame.Surface((width, height), pygame.SRCALPHA)
    surface.fill((12, 15, 21, 234))
    pygame.draw.rect(surface, EDGE, surface.get_rect(), 1)
    pygame.draw.line(surface, COPPER, (0, 0), (25, 0), 2)
    pygame.draw.rect(surface, COPPER, (12, 11, 4, 4))
    surface.blit(_font(16).render("BATTLE RELAY", True, COPPER), (22, 8))
    title = display_surface(headline, BONE, 24, width=width-24, height=17, min_size=17)
    if title is None:
        title = render_text_fit(_font(22), headline, BONE, width-24)
    surface.blit(title, (12, 24))
    if detail:
        surface.blit(render_text_fit(_font(16), detail, ASH, width-24), (12, 47))
    return surface


def _draw_panel(screen, headline, detail, opacity, orbit):
    right = screen.get_width()-(116 if orbit else 200)
    left = max(right-236, screen.get_width()//2+(168 if orbit else 230))
    if right-left < 140:
        return  # don't put the relay over the boss HP on a short logical canvas
    panel = _panel(right-left, headline, detail)
    panel.set_alpha(round(opacity*255))
    screen.blit(panel, (left, 15))


def draw_ship_destroyed(screen, opacity, *, orbit):
    _draw_panel(screen, "SHIP DESTROYED", "", opacity, orbit)


def draw_battle_relay(screen, floating, now, *, orbit):
    active = [item for item in floating
              if isinstance(item, BattleNotice) and 0 <= now-item.start < item.lifetime]
    primaries = [item for item in active if item.headline]
    if not primaries:
        return
    # Don't let a routine wave intro displace the final boss confirmation on
    # the very next frame when no surviving reinforcements hold the next wave.
    notice = next((item for item in reversed(primaries) if item.topic == "defeat"), primaries[-1])
    detail = next((item.detail for item in reversed(active)
                   if item.topic == notice.topic and not item.headline and item.detail), notice.detail)
    if notice.topic == "defeat" and primaries[-1] is not notice:
        detail = primaries[-1].headline
    age = now-notice.start
    opacity = min(1., (age+18)/75, (notice.lifetime-age)/220)
    _draw_panel(screen, notice.headline, detail, opacity, orbit)
