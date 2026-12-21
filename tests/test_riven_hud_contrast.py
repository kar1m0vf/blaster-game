"""The left HUD remains readable through the brightest part of the moving backdrop."""
import os
from types import SimpleNamespace

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest

from blaster.riven_orbit import RivenOrbit, _LEFT_ORIGIN, _STEEL


def luminance(color):
    def linear(c):
        v = c / 255.
        return v / 12.92 if v < .04045 else ((v+.055)/1.055)**2.4
    return sum(linear(c)*weight for c,weight in zip(color[:3],(.2126,.7152,.0722)))


@pytest.mark.parametrize("rgb", [(255,255,255),(235,163,122),(84,126,159)])
def test_reading_contrast_over_bright_pixels(rgb):
    pygame.display.init()
    pygame.font.init()
    pygame.display.set_mode((1280,720))
    screen = pygame.Surface((1280,720)).convert()
    orbit = RivenOrbit(screen.get_size())
    game = SimpleNamespace(
        screen=screen, score=10237, lives=4, wave=4,
        combo_chain=1, combo_multiplier=1.25, combo_timeout_ms=1500, combo_last_kill_at=100,
        _wave_label_and_progress=lambda: ("BOSS ACTIVE",0.,_STEEL),
        _ship_loadout=lambda: dict(short="VGD",weapon="Plasma Caster"),
        player=SimpleNamespace(_base_shoot_cooldown=275), player_bullet_damage=1,
    )
    cached = orbit.left_plates
    for combo in (False,True):
        screen.fill(rgb)
        game.combo_chain=3 if combo else 1
        orbit._draw_left_hud(game, 500)
        assert orbit.left_plates is cached
        rect=cached[combo].get_rect(topleft=_LEFT_ORIGIN)
        matte = screen.get_at((rect.right-14,rect.y+33))
        assert (luminance(_STEEL)+.05)/(luminance(matte)+.05) >= 4.5
        assert tuple(matte[:3]) != rgb
        assert rect.width==224 and rect.height==(160 if combo else 134)
        for x,y in ((rect.right,rect.y+31),(rect.x+10,rect.bottom),(rect.left-1,rect.centery),(630,615)):
            assert tuple(screen.get_at((x,y))[:3])==rgb
