"""Isolated encounter preview built on the original native battle loop."""
import pygame

from .encounter_boss import EncounterBoss
from .encounter_waves import ENCOUNTER_TARGETS, EncounterWaves
from .main import Game
from .tactics_mission import TacticalGame


class EncounterGame(TacticalGame):
    encounters = None
    trial_title_caption = "RIVEN ORBIT  /  ENCOUNTER TRIAL"
    trial_module_hint = "Read each attack. Strike the exposed core after the last pulse."

    def _recompute_wave_params(self):
        super()._recompute_wave_params()
        if self.wave == 1:
            self.wave_target_kills = ENCOUNTER_TARGETS

    def _set_spawn_timer(self, interval_ms):
        # Classic and old tactics leave this method alone. Even mid-run difficulty
        # changes cannot introduce random stock spawns into a formation.
        super()._set_spawn_timer(0 if getattr(self, "wave", None) == 1 else interval_ms)

    def _shooter_enemy_count_for_wave(self):
        return 0

    def spawn_enemy(self):
        if self.wave != 1:
            super().spawn_enemy()

    def _start_wave(self, announce=True, start_timers=True):
        self.encounters = None
        # Keep native announcements/transitions, but don't create the old tactical gunners.
        Game._start_wave(self, announce, start_timers)
        if self.wave == 1 and start_timers:
            self.encounters = EncounterWaves(self)
            self.encounters.start(pygame.time.get_ticks())

    def _update_encounters(self, dt, now):
        if self.encounters is not None and not self.encounters.finished:
            # The original kill quota can complete on the last intercept.
            # The director owns resolution, including retreats and its exit beat.
            self.pending_wave_advance = False
            self.encounters.update(dt, now)
            if self.encounters.finished:
                self._reset_combo(show_text=False)

    def _spawn_boss(self):
        if self.boss_spawned_for_wave:
            return
        boss = EncounterBoss()
        self.enemies.add(boss)
        self.all_sprites.add(boss)
        self.boss_active = self.boss_spawned_for_wave = True
        self._start_shake(3, duration_ms=180)
        self.tactical_events.append({"event": "carrier_started", "wave": self.wave,
                                     "ms": pygame.time.get_ticks()})

    def _shift_tactical_pause(self, ms):
        super()._shift_tactical_pause(ms)
        if ms <= 0:
            return
        started = pygame.time.get_ticks() - ms
        player = self.player

        # Ship abilities and carrier warnings are shifted by the inherited hooks.
        # Ordinary pickup/feedback clocks must also stop with the battle.
        if player.shield and player.shield_end >= started:
            player.shield_start += ms
            player.shield_end += ms
        for name in ("rapid_end", "double_end"):
            value = getattr(player, name)
            if value and value >= started:
                setattr(player, name, value + ms)
        if player.last_shot:
            player.last_shot += ms
        if self.combo_chain:
            self.combo_last_kill_at += ms
        for name in ("player_invulnerable_until", "damage_flash_until",
                     "invulnerable_fx_last_at", "engine_fx_last_at"):
            value = getattr(self, name, 0)
            if value:
                setattr(self, name, value + ms)
        for sprite in set(self.all_sprites).union(self.effects):
            if hasattr(sprite, "start") and hasattr(sprite, "lifetime"):
                sprite.start += ms

    def _draw_tactical_backdrop(self, screen, boss, dx, dy, now):
        if isinstance(boss, EncounterBoss):
            boss.draw_attack_backdrop(screen, dx, dy, now)
        elif self.encounters is not None:
            self.encounters.draw_backdrop(screen, now, dx, dy)

    def _draw_tactical_foreground(self, screen, boss, dx, dy, now):
        super()._draw_tactical_foreground(screen, boss, dx, dy, now)
        if self.encounters is not None:
            self.encounters.draw_foreground(screen, now, dx, dy)
