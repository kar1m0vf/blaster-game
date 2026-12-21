from types import SimpleNamespace
import os
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame
import pytest
from blaster import settings
from blaster.entities import Player
from blaster.tactics_ship import ShipTactics, DASH_COOLDOWN


def make(ship, center=500):
    player=Player(style=ship)
    player.rect.centerx=center
    player.pos_x=player.rect.left
    game=SimpleNamespace(player=player, all_sprites=pygame.sprite.Group(player), bullets=pygame.sprite.Group(),
                         combo_chain=0, combo_timeout_ms=2800, combo_last_kill_at=0)
    return game,ShipTactics(game)

def key(typ, k=pygame.K_q, repeat=0):
    return pygame.event.Event(typ,key=k,repeat=repeat)

def step(t, dt, now, keys=None):
    t.update(dt, now, keys or {}, t.game.player.pos_x)

@pytest.mark.parametrize("ship", ["interceptor","vanguard","lancer"])
def test_dash_is_directional_and_one_edge_then_clamps(ship):
    g,t=make(ship, center=110)
    assert t.handle_event(key(pygame.KEYDOWN, pygame.K_LSHIFT),100,{pygame.K_LEFT:True})
    for now in range(100,270,10): step(t,10,now)
    assert g.player.rect.left==0
    assert not t.dash_active(270)
    movement=[e["type"] for e in t.events if e["type"]!="dash_audio"]
    assert movement==["dash","dash_end"]
    assert t.events[-1]["boundary"] is True
    t.handle_event(key(pygame.KEYDOWN,pygame.K_LSHIFT,repeat=1),100+DASH_COOLDOWN,{pygame.K_RIGHT:True})
    t.handle_event(key(pygame.KEYDOWN,pygame.K_LSHIFT),100+DASH_COOLDOWN+100,{pygame.K_RIGHT:True})
    assert len([e for e in t.events if e["type"]!="dash_audio"])==2
    t.handle_event(key(pygame.KEYUP,pygame.K_LSHIFT),2000)
    t.handle_event(key(pygame.KEYDOWN,pygame.K_LSHIFT),2010,{pygame.K_RIGHT:True})
    for now in range(2010,2180,10):step(t,10,now)
    assert t.events[-1]["displacement"]==pytest.approx(135*1.23,.001)
    assert g.player.pos_x==pytest.approx(g.player.rect.x,.5)


def test_burst_links_only_living_combo_and_upgrade_changes_live_volley():
    g,t=make("interceptor");g.combo_chain=4;g.combo_last_kill_at=1000
    t.handle_event(key(pygame.KEYDOWN),3680)
    for now in range(3680,4900,10):step(t,10,now)
    assert len(g.bullets)==18 and t.combo_protected(4900)
    t.clear_combo_protection(); assert not t.combo_protected(4900)
    t.handle_event(key(pygame.KEYUP),8400)
    t.handle_event(key(pygame.KEYDOWN),8420)
    assert not t.combo_protected(8420) # stale combo stays expired
    g2,t2=make("interceptor");assert t2.apply_upgrade(300);assert t2.upgrade_offer is None
    assert not t2.apply_upgrade(301)
    t2.handle_event(key(pygame.KEYDOWN),400)
    for now in range(400,1800,10):step(t2,10,now)
    assert len(g2.bullets)==24


def test_aegis_earns_one_counter_from_confirmed_projectile_only():
    g,t=make("vanguard")
    assert not t.fire_counter(500)
    assert not t.try_block(500,2)
    t.handle_event(key(pygame.KEYDOWN),530)
    assert not t.try_block(540,0)
    assert not t.fire_counter(550)
    assert t.try_block(630,2)
    assert t.fire_counter(650)
    assert not t.fire_counter(651)
    assert t.try_block(730,1) and not t.fire_counter(731)  # still blocks, one counter per press
    assert next(iter(g.bullets)).damage==4
    assert not t.try_block(931,1)
    g2,t2=make("vanguard");assert t2.apply_upgrade(20)
    t2.handle_event(key(pygame.KEYDOWN),100)
    assert t2.try_block(700) and t2.fire_counter(710)
    assert next(iter(g2.bullets)).damage==5


def test_rail_sweeps_and_has_distinct_target_cap():
    g,t=make("lancer");t.handle_event(key(pygame.KEYDOWN),100)
    step(t,16,779);assert not g.bullets
    step(t,16,780);assert len(g.bullets)==1
    rail=next(iter(g.bullets))
    # This specific target lies in the swept center line, even between rectangles.
    previous=rail.rect.center
    rail.update(50)
    enemy=lambda y:SimpleEnemy(previous[0],y)
    passed=enemy(previous[1]+30)
    assert rail.collides(passed)
    assert not rail.rect.colliderect(passed.rect)
    distinct=[passed]+[enemy(380-i*22) for i in range(4)]
    for x in distinct[:4]:
        assert rail.register_target(x,900)
        assert not rail.register_target(x,901)
    assert rail.target_cap==4 and not rail.alive()
    assert not rail.register_target(distinct[4],902)
    assert len({ev["target"] for ev in t.events if ev["type"]=="rail_hit"})==4
    g2,t2=make("lancer");assert t2.apply_upgrade(15)
    t2.handle_event(key(pygame.KEYDOWN),100)
    step(t2,16,560);assert next(iter(g2.bullets)).target_cap==6


class SimpleEnemy(pygame.sprite.Sprite):
    def __init__(self,x,y):
        super().__init__()
        self.rect=pygame.Rect(0,0,9,9)
        self.rect.center=(x,y)


def test_suspend_freezes_rail_and_renders_hud_and_world():
    pygame.init()
    g,t=make("lancer")
    t.handle_event(key(pygame.KEYDOWN),100)
    t.suspend(300)
    before=t.hud_state(300)
    assert t.hud_state(9300)==before
    step(t,16,9300);assert not g.bullets
    t.resume(9300,keys={pygame.K_q:True})
    t.handle_event(key(pygame.KEYDOWN),9500)
    step(t,16,9779);assert not g.bullets
    surface=pygame.Surface((1280,720))
    t.draw_world(surface,9779)
    t.draw_hud(surface,9779)
    assert surface.get_bounding_rect().width==1280
    step(t,16,9780);assert len(g.bullets)==1
    assert len([e for e in t.events if e["type"]=="ability"])==1
