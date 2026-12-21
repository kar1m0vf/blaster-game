**Riven Orbit is a new two-stage run for Blaster.** Three formations stand between you and the Commander carrier. If a ship slips past, it comes back once; let it escape a second time and you lose the points, not the run. The original eight-wave Classic campaign is still in the download.

**[Download the Windows x64 ZIP](https://github.com/kar1m0vf/blaster-game/releases/download/v1.3.0/Blaster-Riven-Orbit-Windows-x64.zip)** · [Five screenshots with a player’s guide](https://github.com/kar1m0vf/blaster-game/blob/main/docs/SCREENSHOTS.md)

[![The carrier marks two danger zones and leaves a dark safe corridor](https://raw.githubusercontent.com/kar1m0vf/blaster-game/main/docs/media/riven-guide/04-carrier-corridor.webp)](https://raw.githubusercontent.com/kar1m0vf/blaster-game/main/docs/media/riven-guide/04-carrier-corridor.webp)

*The two marked zones are about to fire. Move into the dark corridor before they do.* [Open full size · 1280 × 720](https://raw.githubusercontent.com/kar1m0vf/blaster-game/main/docs/media/riven-guide/04-carrier-corridor.webp)

### What changes in a run

- **Targets matter more than numbers.** Spearhead flies in chevrons; Pincer's lead ships fire across the center from opposite sides. When the relay arrives, trace its four shield links back to the escorts. Shooting the relay itself won't help until the last link breaks.
- **Same controls, three different ships.** Interceptor uses bursts to hold an existing kill chain. Vanguard catches a shot and arms a stronger countershot. Lancer charges a rail shot through aligned targets. All three can dash. Before the carrier, pick a stronger ability or a hull repair, or fly on as you are.
- **The carrier changes the dodge.** Its opening attack locks onto your lane. As the fight goes on, you have to find an off-center corridor and then cross between two successive sweeps. Use the opening at its core to deal damage. The orchestral score adds tremolo strings and timpani when the carrier arrives.

### Start playing

Extract the **whole ZIP** and launch **Blaster.exe** beside its **_internal** folder; no Python installation is required. Pick **Start Game → Interceptor** if you're new. **A/D or ←/→** steer, **Space** fires, **Shift + direction** dashes, **Q** uses your ability, and **Esc** pauses.

For Classic, run `.\Blaster.exe --classic` from PowerShell in the extracted folder. Classic and Encounter Trial keep separate scores. [Full player guide and source launch](https://github.com/kar1m0vf/blaster-game#your-first-flight).

**Windows verification:** Compare the archive with the separate **SHA256SUMS.txt** release asset if you want to verify your download. The executable is unsigned; leave Windows protections enabled if it is blocked. The release was checked with the Python regression suite and a packaged launch in Windows CI, not a physical-PC SmartScreen test.
