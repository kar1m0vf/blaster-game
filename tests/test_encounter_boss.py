"""Preview mode Commander: geometry, telegraph lead, recovery, and renderer."""
import os
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest
from blaster import settings
from blaster.encounter_boss import EncounterBoss
from blaster.entities import Player
from blaster.tactics_mission import TacticalBoss


def fixture():
    boss = EncounterBoss()
    boss.rect.y = 70
    boss.next_attack_at = 10000
    return boss, pygame.sprite.Group(), pygame.sprite.Group()


def fire(boss, bullets, world, now, player_x):
    return boss.maybe_attack(now, bullets, world, player_x)[0]


def test_lock_freezes_x_and_real_lane_bounds():
    b, shots, world = fixture()
    assert fire(b, shots, world, 10000, 430) == 0
    assert b.attack_step == "lock" and b.attack_lanes == ((323,214),)
    assert fire(b, shots, world, 11179, 760) == 0
    assert fire(b, shots, world, 11180, 760) == 1
    shot = shots.sprites()[0]
    assert (shot.rect.left, shot.rect.width) == (323, 214)
    assert b.core_window_ms == 1700 and b.core_open(11181) and not b.core_open(12880)
    ship = Player()
    ship.rect.centery = shot.rect.centery
    ship.rect.centerx = 430
    assert shot.hits_player(ship)
    ship.rect.centerx = 750
    assert not shot.hits_player(ship)


def test_split_has_two_projectiles_and_center_passage():
    b, shots, world = fixture()
    b.health = 54
    assert b.maybe_attack(10000,shots,world,103) == (0, 2)
    assert b.attack_step == "split"
    assert b.attack_lanes == ((0,342),(632,648))
    assert b.attack_safe == (342,632)
    assert fire(b, shots, world, 12249, 640) == 0
    assert fire(b, shots, world, 12250, 640) == 2
    assert [(s.rect.left,s.rect.width) for s in shots.sprites()] == [(0,342),(632,648)]
    ship = Player()
    for shot in shots.sprites():
        ship.rect.centery = shot.rect.centery + 169
        # Swept movement through a long-low-FPS frame, with an exact passage.
        while shot.rect.bottom < ship.rect.top:
            shot.update(36)
        ship.rect.centerx = 487
        assert not shot.hits_player(ship)
        ship.rect.centerx = shot.rect.centerx
        assert shot.hits_player(ship)
    # Worst-positioned slow ship can walk (no dash) to center after seeing it.
    # Include a 250 ms human reaction and earliest contact with the pulse.
    slowest_vx = (settings.PLAYER_SPEED - .2) * 60
    actual_y_travel = ((settings.HEIGHT - 24 - ship.rect.height) - (b.rect.bottom - 4) - 18) / (23.5*60)
    assert (2.25 + actual_y_travel - .25) * slowest_vx >= 648
    assert b.core_window_ms == 1980
    assert fire(b, shots, world, b.next_attack_at, 640)==0
    assert b.attack_safe==(648,938)
    assert b.attack_lanes==((0,648),(938,342))


@pytest.mark.parametrize("player_x", [35,782,1240])
def test_sweeps_are_sequential_with_clear_side_switch_and_core_gate(player_x):
    b, shots, world = fixture()
    b.health = 22
    assert b.maybe_attack(10000,shots,world,player_x) == (0, 3)
    assert b.attack_step == "sweep_a"
    lane_a, safe_a = b.attack_lanes[0], b.attack_safe
    timer = b.telegraph_until
    assert fire(b, shots, world, timer - 1, 640) == 0
    assert fire(b, shots, world, timer, 640) == 1
    assert not b.core_open(timer + 1)
    assert fire(b, shots, world, timer + 409, player_x) == 0
    assert fire(b, shots, world, timer + 410, player_x) == 0
    assert b.attack_step == "sweep_b"
    lane_b, safe_b = b.attack_lanes[0], b.attack_safe
    assert lane_b != lane_a and safe_b != safe_a
    assert max(lane_a[0],lane_b[0]) < min(lane_a[0]+lane_a[1], lane_b[0]+lane_b[1])
    assert b.telegraph_until - b.telegraph_started_at == 1540
    assert fire(b, shots, world, b.telegraph_until, player_x) == 1
    assert b.core_open(b.open_until - 1) and b.core_window_ms == 2080
    assert [(s.rect.left,s.rect.width) for s in shots.sprites()] == [lane_a,lane_b]
    assert [e["pattern"] for e in b.events if e["event"]=="lane_fired"] == ["sweep_a","sweep_b"]


def test_pause_shifts_the_second_sweep_wait():
    b, shots, world = fixture()
    b.health = 22
    fire(b, shots, world, 10000, 320)
    at = b.telegraph_until
    assert fire(b, shots, world, at, 320) == 1
    b.shift_time(4000)
    assert fire(b, shots, world, at+410, 320) == 0 and b.telegraph_until == 0
    assert fire(b, shots, world, at+4409, 320) == 0 and b.telegraph_until == 0
    assert fire(b, shots, world, at+4410, 320) == 0 and b.attack_step == "sweep_b"


def test_render_all_patterns_and_parent_strategy_untouched():
    pygame.font.init()
    s = pygame.Surface((settings.WIDTH,settings.HEIGHT))
    stamps=[]
    for health in (84,54,21):
        b, shots, world = fixture()
        b.health = health
        b.maybe_attack(10000,shots,world,400)
        s.fill((6,8,12));b.draw_attack_backdrop(s,0,0,10600)
        stamps.append(pygame.image.tostring(s,"RGB"))
        if health == 21:
            at=b.telegraph_until
            fire(b, shots, world, at, 400)
            fire(b, shots, world, at+410, 400)
            s.fill((6,8,12));b.draw_attack_backdrop(s,0,0,at+650)
            assert pygame.image.tostring(s,"RGB") not in stamps
    assert len(set(stamps))==3
    boss=TacticalBoss()
    assert not hasattr(boss, "attack_lanes")
