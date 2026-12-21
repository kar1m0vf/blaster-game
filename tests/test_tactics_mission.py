"""Focused tactical checks using the actual pygame sprites and collision groups."""
import os
from types import SimpleNamespace

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from blaster.entities import BossEnemy, Bullet
from blaster.main import Game
from blaster.tactics_mission import PressurePulse, TacticalBoss, TacticalGame


def test_real_lane_locks_and_only_punishes_inside_advertised_width():
    pygame.init()
    boss=TacticalBoss()
    boss.rect.top=72
    bullets=pygame.sprite.Group()
    scene=pygame.sprite.Group()
    start=boss.next_attack_at
    assert boss.maybe_attack(start,bullets,scene,490)==(0,None)
    locked=(boss.lane_left,boss.lane_width)
    assert locked==(383,214)
    fire=boss.telegraph_until
    assert boss.maybe_attack(fire-1,bullets,scene,810)==(0,None)
    assert not bullets and (boss.lane_left,boss.lane_width)==locked
    assert boss.maybe_attack(fire,bullets,scene,810)==(1,None)
    pulse=bullets.sprites()[0]
    assert isinstance(pulse,PressurePulse) and pulse.rect.left==locked[0]
    assert pulse.rect.right==locked[0]+locked[1] and pulse.image.get_width()==locked[1]
    pulse.update(125)
    assert pulse.rect.left==locked[0] and pulse.rect.right==locked[0]+locked[1]
    target_y=pulse.swept.centery
    inside=SimpleNamespace(rect=pygame.Rect(locked[0]+8,target_y,40,59))
    outside=SimpleNamespace(rect=pygame.Rect(locked[0]+locked[1]+1,target_y,40,59))
    assert pulse.hits_player(inside)
    assert not pulse.hits_player(outside)
    assert boss.core_open(fire) and boss.core_open(fire+1519) and not boss.core_open(fire+1520)


def test_tactical_core_blocking_and_boss_defeat_use_real_bullets(tmp_path, monkeypatch):
    monkeypatch.setattr("blaster.storage.DATA_DIR",str(tmp_path))
    monkeypatch.setattr("blaster.storage.HIGHSCORES_FILE",str(tmp_path/"highscores.json"))
    monkeypatch.setattr("blaster.storage.SETTINGS_FILE",str(tmp_path/"settings.json"))
    game=TacticalGame()
    game.selected_ship_id="lancer"
    game._reset_round()
    assert game.wave==1 and game.run_final_wave==2 and game.wave_target_kills==26
    assert len(game._alive_shooters())==2
    # Gameplay sets this before dispatching the native wave advance.
    game.round_active=True
    for enemy in tuple(game.enemies):
        enemy.kill()
    game._advance_wave()
    boss=game._boss_from_enemies()
    assert game.wave==2 and boss.wave==4 and isinstance(boss,BossEnemy)
    boss.rect.center=(640,128)
    start=pygame.time.get_ticks()+100
    bullet=Bullet(640,128,variant="lancer")
    game.bullets.add(bullet); game.all_sprites.add(bullet)
    game.combat.resolve_player_bullet_hits(start)
    assert boss.health==boss.max_health and boss.armor_hits==1
    boss.open_until=start+1520
    flank=Bullet(731,128,variant="lancer")
    game.bullets.add(flank); game.all_sprites.add(flank)
    game.combat.resolve_player_bullet_hits(start+20)
    assert boss.armor_hits==2 and boss.health==boss.max_health
    core=Bullet(640,128,variant="lancer",damage=2)
    game.bullets.add(core); game.all_sprites.add(core)
    game.combat.resolve_player_bullet_hits(start+40)
    assert boss.core_hits==1 and boss.health==boss.max_health-4
    boss.health=3
    last=Bullet(640,128,variant="lancer",damage=2)
    game.bullets.add(last); game.all_sprites.add(last)
    game.combat.resolve_player_bullet_hits(start+60)
    assert game._boss_from_enemies() is None and game.pending_wave_advance and game.score>0
    game._stop_round_timers()


def test_classic_entry_does_not_attach_tactics(tmp_path,monkeypatch):
    monkeypatch.setattr("blaster.storage.DATA_DIR",str(tmp_path))
    monkeypatch.setattr("blaster.storage.HIGHSCORES_FILE",str(tmp_path/"highscores.json"))
    monkeypatch.setattr("blaster.storage.SETTINGS_FILE",str(tmp_path/"classic.json"))
    game=Game()
    game._reset_round(start_timers=False)
    assert not getattr(game,"ship_tactics",None)
    assert game.wave==1 and game.run_final_wave==8 and game.wave_target_kills==9
    game.wave=4
    game._start_wave(announce=False,start_timers=True)
    boss=game._boss_from_enemies()
    assert type(boss) is BossEnemy and boss.wave==4 and boss.max_health==46
    game._stop_round_timers()
