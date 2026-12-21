<p align="center"><img src="docs/assets/blaster-logo.svg" width="680" alt="Blaster: Riven Orbit"></p>

# Blaster: Riven Orbit

A single-player arcade shooter for the keyboard, built in Python and Pygame by Kamil Kerimov. Pilot one of three ships along the bottom of a shattered orbit, break enemy formations, then outmaneuver a carrier whose attacks change as it takes damage. A fast burst, a well-timed block and a shot through three ships solve very different problems.

**[Download for Windows x64](https://github.com/kar1m0vf/blaster-game/releases/latest)** · [Gameplay gallery](#gameplay-gallery) · [Controls](#controls) · [Run from source](#run-from-source)

## Your first flight

1. On the release page, download **Blaster-Riven-Orbit-Windows-x64.zip** under **Assets**, not the source code. Extract the entire ZIP, then open **Blaster.exe**. Keep the **_internal** folder next to it. You don't need Python for this build.
2. Choose **Start Game → Interceptor** for a first run. Hold **Space** to fire, steer with **A/D** or **←/→**, and watch the edges of the screen. The entry markers tell you where the next ships will appear.
3. Destroy a ship, then tap **Q** as the next group comes into reach. The Interceptor fires a burst and briefly keeps your *existing* combo alive. **Shift + direction** is your dash; save it for the moment you need to get out of a lane.

The Windows build is unsigned. If the system blocks it, leave its protections on. The [Windows guide](WINDOWS-RELEASE.md) explains what you downloaded and how to verify it.

## Inside the Encounter Trial

**The approach.** There are 25 contacts in three formations. *Spearhead* gives you nine ships in two staggered chevrons; pick a line and let them fly into it. In *Pincer*, eight ships enter from the sides, and the lead ships fire diagonally across the middle. In *Escort Relay*, follow the four links from the relay to its escorts. Destroy those first: even a direct hit won't damage the relay while one link remains. A ship you miss gets one return pass, then escapes for no points. You can still reach the boss.

**The refit.** Before the carrier, you get one choice: strengthen your ship's ability, repair one hull point, or keep your loadout. The upgrade depends on which ship you brought:

| Ship | What Q does | When it pays off |
| --- | --- | --- |
| **Interceptor · Burst Link** | Fires a series of paired volleys and briefly holds a live combo. | Bridge the gap between two groups. Its upgrade adds three volleys and a longer hold. |
| **Vanguard · Aegis Counter** | Opens a short block. Catch an enemy shot, then press **Space** to fire the counter yourself. | Time it for a shot that's about to hit. The upgrade gives you a longer block and a stronger return shot. |
| **Lancer · Rail Charge** | Charges a shot that pierces up to four targets in a line. | Aim where the chevron is going to be, not where it is now. The upgrade charges faster and can hit six targets. |

**The carrier.** Its hull deflects shots; aim for the opening in the center when the core is exposed. First it marks the lane you're *already* in, so move after it locks. Then two shutters leave a safe corridor that shifts between attacks. Finally it sweeps the two halves in succession: wait for the first front to pass your ship, then cross into the space it cleared. The second sweep, not the first, opens the core.

**A reason to replay.** An escaped enemy costs points, not the run. Once you can beat the carrier, try catching more of the formation on its first pass: closely spaced kills build a score multiplier up to **×2.2**. Your high scores stay on your machine.

## Gameplay gallery

Tap any image or **Open full size** for the original 1280 × 720 frame. The [full screenshot guide](docs/SCREENSHOTS.md) follows the run from ship selection to the exposed core.

### Choose your ship

[![Three ship cards showing Interceptor, Vanguard and Lancer with their weapons and hull stats](docs/media/riven-guide/01-ship-selection.webp)](https://raw.githubusercontent.com/kar1m0vf/blaster-game/main/docs/media/riven-guide/01-ship-selection.webp)

The cards show what you give up: Interceptor has the fastest movement, Vanguard starts with four hull, and Lancer trades speed for a piercing main shot.

[Open full size · 1280 × 720](https://raw.githubusercontent.com/kar1m0vf/blaster-game/main/docs/media/riven-guide/01-ship-selection.webp)

### Break the relay’s shield

[![Four visible links between the central relay and its escort ships](docs/media/riven-guide/03-escort-relay.webp)](https://raw.githubusercontent.com/kar1m0vf/blaster-game/main/docs/media/riven-guide/03-escort-relay.webp)

The four lines are live shield links, not decoration. Shoot the escorts first; the protected relay will take no shot damage until its links are gone.

[Open full size · 1280 × 720](https://raw.githubusercontent.com/kar1m0vf/blaster-game/main/docs/media/riven-guide/03-escort-relay.webp)

### Read the carrier’s warning

[![Two red hatched danger zones with an unshaded safe corridor between them](docs/media/riven-guide/04-carrier-corridor.webp)](https://raw.githubusercontent.com/kar1m0vf/blaster-game/main/docs/media/riven-guide/04-carrier-corridor.webp)

In phase two, the hatched areas are about to fire. Get into the clear corridor; its position alternates, so where you stood last time may not be safe.

[Open full size · 1280 × 720](https://raw.githubusercontent.com/kar1m0vf/blaster-game/main/docs/media/riven-guide/04-carrier-corridor.webp)

## Controls

| Input | Action |
| --- | --- |
| A / D or ← / → | Move left / right |
| Space | Fire |
| Shift + direction | Dash (Encounter Trial) |
| Q | Activate your ship's ability (Encounter Trial) |
| Esc or P | Pause |
| M | Toggle music; effects stay audible |
| F11 / F3 | Toggle fullscreen / FPS display |

## Want the original campaign?

The download includes **Classic**, the original eight-wave game. Open PowerShell in the extracted folder and run `.\Blaster.exe --classic`. Launching without that flag starts the two-stage **Encounter Trial**. The two modes keep separate local settings and score records. [Encounter Trial field guide](ENCOUNTERS.md).

## Run from source

With Python 3.12 installed, run these commands from the repository folder:

```sh
python -m pip install -r requirements.txt
python play_encounters.py
```

Use `python run_game.py` for Classic or `python -m pytest -q` for the test suite. [Windows build and verification](docs/WINDOWS_DISTRIBUTION.md) · [Changelog](CHANGELOG.md).

*Orbital Descent*, the original score, starts with cello and viola; the carrier brings in a second, synchronized layer of tremolo strings and timpani. [Recording credits and soundtrack notes](AUDIO-NOTES.md).

© 2026 FAINI Tech by Kamil Kerimov. [License](LICENSE) · [Copyright](COPYRIGHT) · [Third-party notices](THIRD-PARTY-NOTICES.md).
