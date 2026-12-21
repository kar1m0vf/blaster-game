# Windows distribution

1. Download the Windows x64 ZIP from the [official GitHub release](https://github.com/kar1m0vf/blaster-game/releases/latest).
2. Compare its SHA-256 with the release's `SHA256SUMS.txt`. In PowerShell:
   `Get-FileHash .\Blaster-Riven-Orbit-Windows-x64.zip -Algorithm SHA256`
3. Extract the entire ZIP. Keep `_internal` next to `Blaster.exe`, and launch the executable from the extracted folder. Use `.\Blaster.exe --classic` in PowerShell for the original eight-wave campaign.

Build instructions: [Windows release guide](../WINDOWS-RELEASE.md).

## If Windows blocks the game

The current build is **unsigned**. A checksum verifies that your download matches the published file; it is not a signature, a malware scan, or a guarantee of SmartScreen reputation. If Windows warns, blocks, or quarantines the download, stop, leave Windows protections enabled and share the exact warning with the maintainer. The source version can be run separately in Python as described in the README.

The build is made with PyInstaller in directory mode, without UPX, and tested on a GitHub-hosted Windows runner. That check is not a test of SmartScreen or your personal Windows installation. Future signed releases require a legitimate publisher signing setup.
