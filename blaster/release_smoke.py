"""Frozen smoke executes real encounter frames and a staged classic compatibility check."""
import json
from pathlib import Path
import platform
import sys
import traceback


def _require(condition, message):
    if not condition:
        raise RuntimeError(message)


def run_smoke(private, select_game):
    from .release_assets import ASSET_PATHS, validate
    import pygame
    from . import menu
    from .encounter_boss import EncounterBoss
    from .encounter_waves import ENCOUNTER_TARGETS
    from .main import Game
    from .riven_type import display_surface
    from .riven_victory import VictoryScreen, _dawn
    from .riven_audio import CUES
    from .storage import DATA_DIR, add_highscore, load_highscores

    validate(Path(__file__).resolve().parents[1])
    _require(Path(DATA_DIR).resolve() == Path(private).resolve(), "Smoke-test storage is not isolated")
    _require(select_game("classic") is Game and select_game(None) is not Game, "Launcher routes do not preserve classic")

    g = select_game(None)()
    try:
        title = display_surface("RIVEN ORBIT", (239, 225, 203), 42, width=450, height=45)
        _require(title is not None, "Bundled display font did not render")
        actions = ["Start Game", "Options", "High Scores", "Quit"]
        _require(len(menu.draw_menu(g.screen, g.font, "Blaster", actions, 0,
                                    run_caption=g.trial_title_caption)) == 4, "Title did not render its actions")
        g._reset_round(start_timers=True)
        _require(g.encounters is not None and g.wave_target_kills == ENCOUNTER_TARGETS,
                 "Default did not load authored ordinary encounters")
        _require(g.ship_tactics is not None, "Default did not load ship tactics")
        _require(pygame.mixer.get_init() and set(g.riven_audio.bank) == set(CUES), "Audio cues did not load")
        audio = g.riven_audio
        _require(all(audio.stems) and audio.stems[0].get_length() == audio.stems[1].get_length(),
                 "Adaptive music stems did not decode and sync")

        # Render an actual native loop, then quit cleanly after three frames.
        # The hook only counts rendered frames and posts a normal SDL quit event.
        rendered = 0
        draw_frame = g._draw_gameplay_frame

        def observe(dt, now):
            nonlocal rendered
            draw_frame(dt, now)
            rendered += 1
            if rendered == 3:
                pygame.event.post(pygame.event.Event(pygame.QUIT))

        g._draw_gameplay_frame = observe
        pygame.event.clear(pygame.QUIT)
        g.running = True
        outcome = g.gameplay_loop()
        g._draw_gameplay_frame = draw_frame
        _require(outcome == "quit" and rendered == 3, "Default mode did not run and exit the native frame loop")
        _require(getattr(g, "_riven_orbit", None) is not None, "Modern orbital renderer degraded to fallback")

        # Real Pygame projectiles ensure second-phase warning and hit geometry still agree.
        g._reset_round(start_timers=False)
        g.wave = 2
        g._spawn_boss()
        boss = g._boss_from_enemies()
        _require(isinstance(boss, EncounterBoss), "Default mode did not load the new Commander")
        boss.rect.y = 70
        boss.health = 54
        now = pygame.time.get_ticks() + 8000
        boss.maybe_attack(now, g.enemy_bullets, g.all_sprites, g.player.rect.centerx)
        _require(boss.attack_step == "split" and len(boss.attack_lanes) == 2, "Corridor did not telegraph")
        expected = boss.attack_lanes
        draw_frame(16, now + 180)
        shot_count, _ = boss.maybe_attack(boss.telegraph_until, g.enemy_bullets, g.all_sprites, g.player.rect.centerx)
        _require(shot_count == 2 and tuple((b.rect.left, b.rect.width) for b in g.enemy_bullets) == expected,
                 "Corridor did not create the two matching collision projectiles")
        audio.start()
        audio.update(now + 820, True)
        _require(audio.playing and pygame.mixer.Channel(15).get_busy(), "Adaptive boss audio did not start")
        audio.pause(True)
        audio.pause(False)
        audio.stop_score()

        g.score = 2475
        victory = VictoryScreen(g)
        victory.render(g.screen, 0, False, now)
        _require(victory.completed == g.run_final_wave and _dawn().get_width() == g.screen.get_width(),
                 "Victory assets did not render")
        add_highscore("Release smoke", g.score)
        _require(any(row.get("score") == 2475 for row in load_highscores()), "Temporary save write/read failed")

        classic = select_game("classic")()
        try:
            _require(classic.run_final_wave == 8 and getattr(classic, "ship_tactics", None) is None,
                     "Classic routes no longer preserve the eight-wave game")
            classic._draw_gameplay_frame(16, now)
        finally:
            classic._stop_round_timers()
        return {
            "status": "passed",
            "frozen": bool(getattr(sys, "frozen", False)),
            "python": platform.python_version(),
            "platform": sys.platform,
            "machine": platform.machine(),
            "pygame": pygame.version.ver,
            "display": list(g.screen.get_size()),
            "asset_count": len(ASSET_PATHS),
            "audio_cues": len(CUES),
            "music_seconds": audio.stems[0].get_length(),
            "default_frames": rendered,
            "default_mode": type(g).__name__,
            "classic_waves": classic.run_final_wave,
            "tests": ["native default loop", "real authored formation", "matching Commander corridor projectiles",
                      "adaptive audio", "victory renderer", "disposable record", "classic compatibility"],
            "storage": "Disposable isolated path, removed on process exit",
            "sdl_drivers": "Dummy video/audio; not hardware, campaign completion, or SmartScreen evidence",
        }
    finally:
        g._stop_round_timers()
        pygame.quit()


def main(report, private, select_game):
    try:
        result = run_smoke(private, select_game)
    except Exception:
        result = {"status": "failed", "frozen": bool(getattr(sys, "frozen", False)), "error": traceback.format_exc()}
    Path(report).write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return 0 if result["status"] == "passed" else 1
