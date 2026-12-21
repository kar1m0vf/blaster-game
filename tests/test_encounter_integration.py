"""The preview enters and exits through the native tactical hooks."""
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from blaster import storage
from blaster.encounter_boss import EncounterBoss
from blaster.encounter_waves import ENCOUNTERS
from blaster.encounters import EncounterGame


def test_encounter_flow_recovers_even_without_intercepts(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "DATA_DIR", str(tmp_path))
    monkeypatch.setattr(storage, "SETTINGS_FILE", str(tmp_path / "settings.json"))
    monkeypatch.setattr(storage, "HIGHSCORES_FILE", str(tmp_path / "highscores.json"))
    game = EncounterGame()
    game._reset_round()
    game.round_active = True
    director = game.encounters
    assert game.wave == 1 and len(game.enemies) == 0 and not game.wave_locked_by_shooters
    now = pygame.time.get_ticks()
    for frame in range(4200):  # up to 67 s fixed time; no damage is dealt to any contact
        now += 16
        for enemy in tuple(game.enemies):
            enemy.update(16)
        game._update_encounters(16, now)
        if game.pending_wave_advance:
            break
    assert director.finished and len(game.enemies) == 0 and director.intercepted == 0
    assert game.score == 0 and director.retreated == sum(group.count for group in ENCOUNTERS)
    assert [ev["pattern"] for ev in director.events if ev["event"] == "encounter_start"] == [
        group.title for group in ENCOUNTERS]
    game._advance_wave()
    assert game.wave == 2 and game.encounters is None and isinstance(game._boss_from_enemies(), EncounterBoss)
    game._stop_round_timers()
