<p align="center">
  <img src="docs/assets/blaster-logo.svg" width="720" alt="Blaster: Riven Orbit">
</p>

<p align="center"><strong>A dark arcade space shooter by Kamil Kerimov.</strong><br>
Three ship abilities. Choreographed enemy formations. One carrier with three different rules.</p>

<p align="center"><a href="https://github.com/kar1m0vf/blaster-game/releases/latest">Download for Windows x64</a> · <a href="ENCOUNTERS.md">Encounter Trial guide</a> · <a href="AUDIO-NOTES.md">Soundtrack notes</a></p>

## Riven Orbit

**Encounter Trial** is the new two-stage mode. Read the entry markers as enemies fly in from above and both sides. Break an escort’s shield links, fit one upgrade, then take on the carrier. A locked lane, a shifting safe corridor and two alternating sweeps each demand a different response.

Pick the **Interceptor** to chain bursts, the **Vanguard** to time a block and return fire, or the **Lancer** to pierce aligned targets. The original eight-wave campaign is still available as **Classic**. Music and sound effects are separate; the orchestral score adds a second layer during the boss fight.

| Pincer formation | Carrier: shifting corridor |
| --- | --- |
| ![Ships advance from both sides of the arena](docs/media/riven-pincer.webp) | ![Two highlighted danger lanes with a clear passage between them](docs/media/riven-carrier.webp) |

![The escort relay's four active shield links](docs/media/riven-escort.webp)

## Play

**Windows x64:** Download `Blaster-Riven-Orbit-Windows-x64.zip` from [Releases](https://github.com/kar1m0vf/blaster-game/releases/latest). Extract the whole ZIP and open `Blaster.exe`. Keep the `_internal` folder alongside it. For Classic, run `.\Blaster.exe --classic` from PowerShell in that folder. The release is unsigned; if Windows blocks it, leave its protections enabled and see [Windows distribution notes](docs/WINDOWS_DISTRIBUTION.md).

**From source:** Run this from the repository folder with Python 3.12:

```sh
python -m pip install -r requirements.txt
python play_encounters.py  # Riven Orbit Encounter Trial
python run_game.py         # Original eight-wave campaign
```

| Key | Action |
| --- | --- |
| A / D or ← / → | Move |
| Space | Fire |
| Shift + direction | Dash (Encounter Trial) |
| Q | Use ship ability (Encounter Trial) |
| Esc / P | Pause |
| M | Toggle music without muting effects |
| F11 / F3 | Fullscreen / FPS display |

High scores and settings are local. Encounter Trial uses its own save location and does not read or overwrite Classic scores.

## Test and build

Run `python -m pytest -q` from the project folder. The release workflow also builds a frozen Windows x64 executable and tests it before publishing. See [Windows distribution notes](docs/WINDOWS_DISTRIBUTION.md) and the [changelog](CHANGELOG.md).

© 2026 FAINI Tech by Kamil Kerimov. See [LICENSE](LICENSE) and [COPYRIGHT](COPYRIGHT). [Soundtrack credits](AUDIO-NOTES.md).
