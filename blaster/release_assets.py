"""Application assets as used by the release PyInstaller spec and by runtime smoke."""
from pathlib import Path

ASSET_PATHS = (
    "assets/fonts/RivenDisplay-Regular.ttf",
    "blaster/icon.png",
    "blaster/blaster_shot.wav",
    "blaster/blaster_enemy_shot.wav",
    "blaster/blaster_explosion.wav",
    "blaster/blaster_hit.wav",
    "blaster/blaster_gameover.wav",
    *(f"blaster/art/orbit_{name}.png" for name in ("moon", "sky", "tether", "victory_dawn", "wisp", "wreck")),
    *(f"blaster/art/audio/riven/{name}.ogg" for name in (
        "twin_pulse", "plasma", "rail", "enemy_shot", "boss_volley", "charge", "impact",
        "shield", "hull", "explosion", "boss_break", "pickup", "clear", "defeat", "orbit_strings", "orbit_boss",
    )),
)


def validate(root):
    bad = [entry for entry in ASSET_PATHS if not (root / Path(entry)).is_file() or not (root / Path(entry)).stat().st_size]
    if bad:
        raise FileNotFoundError("Missing or empty Blaster assets: " + ", ".join(bad))
