"""Release regressions through the real SDL/Pygame loops."""
import inspect
import os
from pathlib import Path
import random
import subprocess
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pygame
import pytest

from blaster import settings, storage
from blaster.encounter_boss import EncounterBoss
from blaster.encounter_waves import ENCOUNTER_TARGETS
from blaster.encounters import EncounterGame


@pytest.fixture
def flight(tmp_path, monkeypatch):
    # Game installs SDL globals for the original logical mouse/display adapter.
    # Restore them and settings after each end-to-end test.
    for component, attr in ((pygame.event, "get"), (pygame.display, "flip"),
                            (pygame.display, "update")):
        monkeypatch.setattr(component, attr, getattr(component, attr))
    defaults = (settings.DIFFICULTY, settings.VISUAL_QUALITY, settings.FPS, settings.SHOW_FPS)
    for attr, path in (("DATA_DIR", tmp_path),
                       ("SETTINGS_FILE", tmp_path/"settings.json"),
                       ("HIGHSCORES_FILE", tmp_path/"highscores.json")):
        monkeypatch.setattr(storage, attr, str(path))
    # This process is shared with other SDL tests and font caches. Actual
    # teardown is separately exercised by the fresh-process launcher tests.
    monkeypatch.setattr(pygame, "quit", lambda: None)
    saved = random.getstate()
    random.seed(31)
    game = EncounterGame()
    monkeypatch.setattr(game, "fullscreen", False)
    game._apply_display_mode()
    clock = FixedClock()
    monkeypatch.setattr(pygame.time, "get_ticks", lambda: clock.now)
    monkeypatch.setattr(game, "clock", clock)
    yield game, clock
    game._stop_round_timers()
    settings.set_difficulty(defaults[0])
    settings.set_visual_quality(defaults[1])
    settings.set_fps_cap(defaults[2])
    settings.set_show_fps(defaults[3])
    random.setstate(saved)


class FixedClock:
    def __init__(self):
        self.now, self.frame = 1000, 0

    def tick(self, _fps):
        self.now += 16
        self.frame += 1
        return 16

    def get_fps(self):
        return 62.5


def key(value):
    return pygame.event.Event(pygame.KEYDOWN, key=value, unicode="")


def quit_event():
    return pygame.event.Event(pygame.QUIT)


def test_positive_powerup_combo_and_telegraph_timers_survive_native_pause(flight, monkeypatch):
    game, clock = flight
    game._reset_round()
    original_director = game.encounters
    game.wave = 2
    game._start_wave()
    boss = game._boss_from_enemies()
    boss.next_attack_at = clock.now + 720
    game.player.apply_powerup("shield", duration_ms=1000)
    game.player.apply_powerup("rapid", duration_ms=1000)
    game.player.apply_powerup("double", duration_ms=1000)
    game.combo_chain = 2
    game.combo_last_kill_at = clock.now
    game.combo_timeout_ms = 1000
    history = {}
    def events():
        if clock.frame == 3:
            history["paused_at"] = clock.now
            return [key(pygame.K_ESCAPE)]
        if clock.frame == 130:
            history["resumed_at"] = clock.now
            return [key(pygame.K_ESCAPE)]
        return [quit_event()] if clock.frame >= 132 else []
    monkeypatch.setattr(pygame.event, "get", events)
    assert game.gameplay_loop() == "quit"
    delay = history["resumed_at"] - history["paused_at"]
    assert game.player.shield and game.player.shield_end == 2000 + delay
    assert game.player.rapid_end == game.player.double_end == 2000 + delay
    assert game.combo_chain == 2 and game.combo_last_kill_at == 1000 + delay
    assert boss.next_attack_at == 1720 + delay and not boss.attack_lanes
    assert original_director.age == 0  # no prior formation advanced while modal


@pytest.mark.parametrize(("size", "letterbox"), [((800, 640), (0, 95, 800, 450)),
                                                  ((1400, 720), (60, 0, 1280, 720))])
def test_resized_game_remaps_native_mouse_before_nested_menus_consume_events(flight, size, letterbox):
    game, _clock = flight
    mother = game.screen
    pygame.display.set_mode(size, pygame.RESIZABLE)
    pygame.event.clear()
    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1,
                                        pos=(size[0]//2, size[1]//2)))
    pygame.event.post(pygame.event.Event(pygame.MOUSEMOTION, pos=(0, 0), rel=(4, 1),
                                        buttons=(0, 0, 0)))
    native = game._mapped_event_get()
    clicks = [e for e in native if e.type == pygame.MOUSEBUTTONDOWN]
    motions = [e for e in native if e.type == pygame.MOUSEMOTION]
    assert clicks[-1].pos == (640, 360)
    assert motions[-1].pos == (-10000, -10000)
    assert tuple(game.present_rect) == letterbox and game.screen is mother
    game._present()
    assert pygame.display.get_surface().get_size() == size


def test_run_keyboard_menu_starts_then_restarts_same_encounter_ship_with_fresh_director(flight, monkeypatch):
    game, _clock = flight
    actions = []
    reset = game._reset_round
    def track_reset(*args, **kwargs):
        reset(*args, **kwargs)
        actions.append((game.selected_ship_id, game.wave, game.score, game.encounters, game.ship_tactics))
    monkeypatch.setattr(game, "_reset_round", track_reset)
    calls = {}
    def events():
        where = inspect.currentframe().f_back.f_code.co_name
        calls[where] = calls.get(where, 0) + 1
        n = calls[where]
        if where == "title_menu":
            return [key(pygame.K_RETURN)] if n == 1 else [quit_event()]
        if where == "_ship_selection_screen":
            return [key(pygame.K_2)]
        if where == "gameplay_loop":
            if len(actions) == 1:
                return [key(pygame.K_ESCAPE)] if n == 3 else []
            return [quit_event()]
        if where == "pause_menu":
            return [key(pygame.K_DOWN)] if n == 1 else [key(pygame.K_RETURN)]
        return [quit_event()]
    monkeypatch.setattr(pygame.event, "get", events)
    game.run()
    assert calls["pause_menu"] == 2
    assert len(actions) == 2
    assert [a[:3] for a in actions] == [("vanguard", 1, 0)] * 2
    assert actions[0][3] is not actions[1][3] and actions[1][3].age <= 16
    assert actions[0][4] is not actions[1][4]


def test_native_no_fire_sortie_reaches_module_and_carrier_after_missed_contacts(flight, monkeypatch):
    game, clock = flight
    game._set_selected_ship("vanguard")
    game._reset_round()
    director = game.encounters
    class Keys:
        def __getitem__(self, k):
            return k == pygame.K_LEFT
    monkeypatch.setattr(pygame.key, "get_pressed", lambda: Keys())
    def events():
        where = inspect.currentframe().f_back.f_code.co_name
        if where == "_module_screen":
            return [key(pygame.K_RETURN)]
        if game.wave == 2 or clock.frame > 4400:
            return [quit_event()]
        return []
    monkeypatch.setattr(pygame.event, "get", events)
    # Advance the actual game logic and sprite updates; the viewport is tested
    # separately, so CI need not render several thousand throwaway frames.
    monkeypatch.setattr(game, "_draw_gameplay_frame", lambda *_: None)
    monkeypatch.setattr(game, "_capture_replay_frame", lambda *_: None)
    assert game.gameplay_loop() == "quit"
    assert director.finished and director.resolved == ENCOUNTER_TARGETS
    assert director.intercepted == 0 and director.retreated + director.collided == ENCOUNTER_TARGETS
    assert game.score == 0 and isinstance(game._boss_from_enemies(), EncounterBoss)


@pytest.mark.parametrize(("launcher", "mode"), [("run_game.py", "classic"),
                                                 ("play_tactics.py", "tactics"),
                                                 ("play_encounters.py", "encounters")])
def test_real_launch_entrypoints_keep_independent_profiles(tmp_path, launcher, mode):
    """Fresh Python ensures a profile override happens before storage imports."""
    env = os.environ.copy()
    env.pop("BLASTER_DATA_DIR", None)
    env.update(XDG_DATA_HOME=str(tmp_path), HOME=str(tmp_path),
               APPDATA=str(tmp_path), LOCALAPPDATA=str(tmp_path),
               SDL_AUDIODRIVER="dummy", SDL_VIDEODRIVER="dummy",
               PYGAME_HIDE_SUPPORT_PROMPT="1")
    base = (Path("Blaster") if os.name == "nt" else
            Path("Library/Application Support/Blaster") if sys.platform == "darwin" else
            Path("blaster"))
    if mode == "tactics":
        relative = base / ("tactics" if base.name == "blaster" else "Tactics")
    elif mode == "encounters":
        relative = base / "Encounters"
    else:
        relative = base
    code = (
        "import pygame, runpy, sys; "
        "pygame.event.get=lambda *a,**k:[pygame.event.Event(pygame.QUIT)]; "
        "runpy.run_path(sys.argv[1], run_name='__main__'); "
        "from blaster import storage; print(storage.DATA_DIR)"
    )
    project = Path(__file__).resolve().parents[1]
    result = subprocess.run([sys.executable,"-c",code,launcher], cwd=project, env=env,
                            check=True,text=True,capture_output=True,timeout=12)
    assert Path(result.stdout.strip().splitlines()[-1]) == tmp_path/relative
    assert (tmp_path/relative/"settings.json").is_file()
