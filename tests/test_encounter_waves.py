"""Native sprite groups: fair entries, protection, and no-stall recovery."""
import os
from types import SimpleNamespace

os.environ.setdefault("SDL_VIDEODRIVER","dummy")
os.environ.setdefault("SDL_AUDIODRIVER","dummy")

import pygame

from blaster.encounter_waves import ENCOUNTER_TARGETS, EncounterFlight, EncounterWaves, _pincer, _relay


def game_stub():
    return SimpleNamespace(enemies=pygame.sprite.Group(),all_sprites=pygame.sprite.Group(),
                           wave_target_kills=0,wave_kills=0,pending_wave_advance=False,score=0)


def test_delayed_top_entry_and_first_reentry_reuse_native_enemies():
    pygame.init()
    game=game_stub()
    mission=EncounterWaves(game)
    mission.start(0)
    assert mission.plan.title=="SPEARHEAD" and mission.incoming_ms==1480
    for tick in range(1,88):
        mission.update(16,tick*16)
    assert not game.enemies
    for tick in range(88,94):
        mission.update(16,tick*16)
    assert len(game.enemies)==5
    assert all(isinstance(e,EncounterFlight) and e.rect.bottom<0 for e in game.enemies)
    pulse=game.enemies.sprites()[0]
    pulse.health=1
    returned=False
    second_entered=False
    for _ in range(660):
        before=pulse.rect.center
        pulse.update(16)
        after=pulse.rect.center
        assert max(abs(a-b) for a,b in zip(before,after))<60
        returned=returned or pulse.pass_index==1
        second_entered=second_entered or (returned and pulse.is_targetable())
    assert returned and second_entered and pulse.health==1
    assert not pulse.alive() and pulse.escaped


def test_relay_full_protection_until_last_actual_guard_falls():
    pygame.init()
    game=game_stub()
    guards_and_relay=_relay()
    game.enemies.add(*guards_and_relay)
    game.all_sprites.add(*guards_and_relay)
    relay=guards_and_relay[-1]
    assert relay.role=="relay" and len(relay.living_guards())==4
    hp=relay.health
    assert relay.absorb_player_damage(4,0)==(0,True)
    for guard in guards_and_relay[:-2]:
        guard.kill()
    assert len(relay.living_guards())==1 and relay.health==hp
    assert relay.absorb_player_damage(6,16)==(0,True)
    guards_and_relay[-2].kill()
    assert not relay.living_guards()
    assert relay.absorb_player_damage(4,32)==(4,False) and relay.health==hp-4


def test_completely_missed_contacts_recover_and_resolve_without_fake_points():
    pygame.init()
    game=game_stub()
    mission=EncounterWaves(game)
    mission.start(0)
    elapsed=0
    for _ in range(4400):
        elapsed+=16
        game.all_sprites.update(16)
        mission.update(16,elapsed)
        if game.pending_wave_advance:
            break
    assert 30_000<elapsed<=56_000
    assert mission.finished and game.pending_wave_advance
    assert mission.retreated==game.wave_kills==game.wave_target_kills==ENCOUNTER_TARGETS
    assert mission.intercepted==0 and game.score==0
    assert not game.enemies
    assert [e["pattern"] for e in mission.events if e["event"]=="encounter_start"]==["SPEARHEAD","PINCER","ESCORT RELAY"]
    assert all(e["returned"] for e in mission.events if e["event"]=="contact_resolved")


def test_pincer_projects_from_two_clear_leads_not_four_bodies():
    pygame.init()
    group=_pincer("pincer_a")
    assert len(group)==4
    assert [unit.weapon for unit in group]==["cross",None,"cross",None]
    bullets=pygame.sprite.Group()
    assert all(not unit.maybe_shoot(0,bullets,pygame.sprite.Group(),640) for unit in group)
    assert not bullets
