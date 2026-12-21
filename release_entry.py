"""Frozen launcher. No arguments starts Riven Orbit; --classic uses the original campaign."""
import argparse
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory


def game_class(mode):
    if mode == "classic":
        from blaster.main import Game
        return Game
    if mode == "tactics":
        from blaster.tactics_mission import TacticalGame
        return TacticalGame
    from blaster.encounters import EncounterGame
    return EncounterGame


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--classic", action="store_true", help="Start the original eight-wave campaign")
    modes.add_argument("--tactics", action="store_true", help="Start the earlier two-stage tactical mode")
    modes.add_argument("--release-smoke", type=Path, metavar="REPORT", help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if args.release_smoke:
        # Set BEFORE importing any blaster module, since its storage is initialized at import.
        with TemporaryDirectory(prefix="blaster-release-smoke-") as private:
            os.environ.update(BLASTER_DATA_DIR=private, SDL_VIDEODRIVER="dummy",
                              SDL_AUDIODRIVER="dummy", PYGAME_HIDE_SUPPORT_PROMPT="1")
            os.environ.pop("BLASTER_AUDIO_TRACE", None)
            from blaster.release_smoke import main as smoke_main
            return smoke_main(args.release_smoke.resolve(), private, game_class)

    if not args.classic:
        from play_tactics import tactics_data
        if args.tactics:
            os.environ.setdefault("BLASTER_DATA_DIR", str(tactics_data()))
        else:
            os.environ.setdefault("BLASTER_DATA_DIR", str(tactics_data().with_name("Encounters")))
    selected = "classic" if args.classic else "tactics" if args.tactics else None
    game_class(selected)().run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
