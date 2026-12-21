"""Native SDL_mixer and optional-asset coverage for the adaptive score."""
import json
import os
import subprocess
import sys
from pathlib import Path


def run_with_driver(driver, code, tmp_path):
    env=dict(os.environ,SDL_AUDIODRIVER=driver,SDL_VIDEODRIVER="dummy",
             BLASTER_DATA_DIR=str(tmp_path),PYGAME_HIDE_SUPPORT_PROMPT="hide",
             BLASTER_AUDIO_TRACE=str(tmp_path/"audio.jsonl"))
    subprocess.run([sys.executable,"-c",code],cwd=Path(__file__).resolve().parents[1],
                   env=env,check=True,timeout=20)


def test_native_adaptive_boss_music_pause_mute_and_trace(tmp_path):
    run_with_driver("dummy", '''
import pygame
from blaster.main import Game
from blaster.riven_audio import CUES, MUSIC_LANES
from blaster.storage import load_user_settings
g=Game(); a=g.riven_audio
assert set(a.bank)==set(CUES) and pygame.mixer.get_init()[2]==2
assert all(a.stems) and a.stems[0].get_length()==a.stems[1].get_length()
assert pygame.mixer.get_num_channels()>=16
ticks=[1000]
pygame.time.get_ticks=lambda: ticks[0]
def advance(count,boss,dt=16):
    for _ in range(count):
        ticks[0]+=dt
        a.update(ticks[0],boss)
a.start()
base,boss=(pygame.mixer.Channel(i) for i in MUSIC_LANES)
assert base.get_busy() and boss.get_busy() and not pygame.mixer.music.get_busy()
assert .53<base.get_volume()<.57 and boss.get_volume()==0
advance(48,True)
assert .48<base.get_volume()<.53 and .45<boss.get_volume()<.50
steady=a.gains
for ship in ("interceptor","vanguard","lancer"):
    g.selected_ship_id=ship
    g._play_sound("shot")
g._play_sound("charge")
advance(7,True)
assert a.gains[0]<steady[0] and a.gains[1]<steady[1]
before_pause=(a.gains,a.boss_level,a.duck_level)
a.pause(True)
advance(200,False)
assert a.paused and (a.gains,a.boss_level,a.duck_level)==before_pause
g._play_sound("hit")  # pause does not let a gameplay cue leak
a.toggle()
assert base.get_volume()==0 and boss.get_volume()==0 and a.bank["hull"].get_volume()>.41
g.music_enabled=a.music_enabled;g._save_user_preferences()
assert not load_user_settings()["music_enabled"]
a.pause(False);a.toggle()
g._play_sound("hit")
advance(60,False)
assert not a.paused and boss.get_volume()==0 and .53<base.get_volume()<.57
a.set_volume(1.)
assert .90<base.get_volume()<.94 and .70<a.bank["hull"].get_volume()<.74
a.set_volume(0)
assert a.bank["rail"].get_volume()==0 and base.get_volume()==0 and boss.get_volume()==0
a.pause(True)
a.stop_score()
assert not a.playing and not a.paused and not base.get_busy() and not boss.get_busy()
a.set_volume(.6)
a.start()
assert a.playing and not a.paused and boss.get_volume()==0 and base.get_volume()>.53
a.stop_score()
pygame.quit()
''',tmp_path)
    events=[json.loads(line) for line in (tmp_path/"audio.jsonl").read_text().splitlines()]
    assert [e["key"] for e in events if e["op"]=="effect"]==["twin_pulse","plasma","rail","charge","hull"]
    starts=[e for e in events if e["op"]=="start"]
    assert len(starts)==2
    assert all(e["base"]=="orbit_strings" and e["boss"]=="orbit_boss" and e["boss_gain"]==0 for e in starts)
    assert [e["present"] for e in events if e["op"]=="boss"]==[True,False]
    assert {"start","pause","resume","stop","score_mix"}<={e["op"] for e in events}


def test_missing_device_does_not_block_game(tmp_path):
    run_with_driver("intentionally_missing_driver", '''
import pygame
from blaster.main import Game
g=Game(); assert not pygame.mixer.get_init()
g.riven_audio.start(); g._play_sound("shot")
g.riven_audio.pause(True); g.riven_audio.update(2000,True)
g.riven_audio.toggle(); g.riven_audio.pause(False); g.riven_audio.stop_score()
assert g.player is not None and not g.riven_audio.playing
pygame.quit()
''',tmp_path)


def test_missing_or_mismatched_stem_never_uses_retired_music(tmp_path):
    run_with_driver("dummy", '''
import pygame,shutil,os,wave
from pathlib import Path
from blaster import riven_audio
def write_stem(path,frames):
    with wave.open(str(path),"wb") as w:
        w.setnchannels(2);w.setsampwidth(2);w.setframerate(44100)
        w.writeframes(b"\\x00"*(frames*4))
pygame.mixer.init(44100,-16,2,512)
pack=Path(os.environ["BLASTER_DATA_DIR"])
shutil.copy(riven_audio.PACK/"twin_pulse.ogg",pack/"twin_pulse.ogg")
old=riven_audio.PACK/"cinders_beyond_the_rim.ogg"
if old.exists(): shutil.copy(old,pack/old.name)
riven_audio.PACK=pack
a=riven_audio.RivenAudio()
a.start()
assert not a.playing and (a.stems==(None,None)) and not pygame.mixer.music.get_busy()
a.play("twin_pulse")
assert pygame.mixer.Channel(0).get_busy()
a.stop_score()
write_stem(pack/"orbit_strings.ogg",44100);write_stem(pack/"orbit_boss.ogg",17640)
a=riven_audio.RivenAudio();a.start()
assert a.stems[0] is not None and a.stems[1] is None and a.playing
a.update(pygame.time.get_ticks()+800,True)
assert not pygame.mixer.Channel(15).get_busy() and pygame.mixer.Channel(14).get_busy()
a.stop_score()
pygame.quit()
''',tmp_path)
