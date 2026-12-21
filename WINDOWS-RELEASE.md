# Blaster: Riven Orbit · Windows x64

1. Extract the entire ZIP (do not move just the EXE). Run **Blaster.exe**. It starts the new Encounter Trial with the distinct formations and Commander boss.
2. Keep `_internal` beside the EXE. No Python installation or administrator access is needed to play the bundled build.
3. To play the original eight-wave campaign, open PowerShell in the extracted folder and run `.\Blaster.exe --classic`. The earlier tactical trial is available with `.\Blaster.exe --tactics`. These modes use separate local records/settings. From the source, `run_game.py` still launches the original.
4. Controls: **A/D** or arrows to move, **Space** to fire, **Shift** to dash, **Q** for your ship ability, **Esc** to pause, **F11** for fullscreen, **M** for music.

## Verify your download

The GitHub release includes an external `SHA256SUMS.txt` for the ZIP. In PowerShell, run `Get-FileHash -Algorithm SHA256 .\Blaster-Riven-Orbit-Windows-x64.zip` and compare the hash to that file. This detects accidental corruption or a differing archive. It does not prove the publisher's identity.

**Code signing:** see `build-report.json` for actual Authenticode status. The build script does not sign this game. A new unsigned app may still be flagged by Microsoft Defender SmartScreen. Do not disable system protections or change execution policies; if it is blocked or quarantined, stop and report it to the maintainer.

## Build from source

Use regular 64-bit CPython 3.13 or 3.12 on native Windows, then run `py -3.13 .\scripts\build_windows_release.py`. The builder pins wheel versions and hashes. Pass `--wheelhouse PATH` to install the pinned wheels offline. It validates the x64 PE and embedded icon, runs source tests, then launches the frozen app in a fresh working directory and disposable profile. Outputs live under `release-output`; `build-report.json` and `smoke-test.json` detail observed checks. Dummy SDL verifies the native loop but does not test real speakers, a physical display, a complete campaign, or SmartScreen reputation. The GitHub release workflow publishes only after the Windows build and smoke check pass. The local build script does not publish or sign.
