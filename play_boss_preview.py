"""Shortcut for trying the art slice. The normal campaign is still run_game.py."""
import pygame
from blaster.main import Game

if __name__ == "__main__":
    game = Game()
    try:
        # A new game at its default loadout. Start the normal boss wave and the unmodified game loop.
        game._reset_round(start_timers=False)
        game.wave = 4
        pygame.time.set_timer(game.powerup_event, 9000)
        game._start_wave(announce=True, start_timers=True)
        game.gameplay_loop()
    finally:
        game._stop_round_timers()
        pygame.quit()
