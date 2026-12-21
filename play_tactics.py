"""Opt-in tactical prototype; classic run_game.py is not modified."""
import os
from pathlib import Path
import sys


def tactics_data():
    if os.name=="nt":
        return Path(os.environ.get("APPDATA") or os.environ.get("LOCALAPPDATA") or Path.home())/"Blaster"/"Tactics"
    if sys.platform=="darwin":
        return Path.home()/"Library"/"Application Support"/"Blaster"/"Tactics"
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home()/".local"/"share")/"blaster"/"tactics"


if __name__=="__main__":
    os.environ.setdefault("BLASTER_DATA_DIR",str(tactics_data()))
    from blaster.tactics_mission import TacticalGame
    TacticalGame().run()
