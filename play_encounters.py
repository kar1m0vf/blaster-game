"""Native preview of the redesigned encounters; classic/tactics entry points are unchanged."""
import os

from play_tactics import tactics_data


if __name__ == "__main__":
    os.environ.setdefault("BLASTER_DATA_DIR", str(tactics_data().with_name("Encounters")))
    from blaster.encounters import EncounterGame
    EncounterGame().run()
