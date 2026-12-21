# Compatibility wrapper. The PyInstaller spec sets upx=False for EXE and COLLECT.
$ErrorActionPreference = "Stop"
& python (Join-Path $PSScriptRoot "build_windows_release.py") @args
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
