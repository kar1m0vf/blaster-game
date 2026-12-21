# Riven Orbit / Encounter Trial

Encounter Trial is the default two-stage run in Blaster: Riven Orbit v1.3.0. The eight-wave Classic campaign and earlier Tactical Trial still have their own launch commands. See the [screenshot guide](docs/SCREENSHOTS.md) for each formation and the carrier’s warnings.

```sh
python -m pip install -r requirements.txt
python play_encounters.py
```

| Input | Action |
|---|---|
| A/D or Left/Right | Move |
| Space | Fire |
| Shift + direction | Dash |
| Q | Ship ability |
| Esc | Pause |
| F11 | Toggle fullscreen |

- **Spearhead:** two top-entry formations approach in staggered chevrons.
- **Pincer:** paired wings enter from both side edges; the two lead ships fire diagonally.
- **Escort Relay:** the central relay rejects fire while any of its four visible escort links remain. Missed contacts make one return pass and then retreat without awarding points.

Choose one module between the groups and the carrier. The carrier starts with a locked lane; next, the safe corridor alternates off center; finally, two sweeping waves force you to switch sides. Wait for the final pulse to clear your position before returning fire at the open core.

This launcher uses its own local data folder, `Encounters`, alongside `Tactics`. It does not replace or read old high scores. Use `python run_game.py` for the classic campaign and `python play_tactics.py` for the earlier prototype.
