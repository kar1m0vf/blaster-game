# -*- mode: python ; coding: utf-8 -*-
"""One-dir distribution retains real DLLs/asset paths; no UPX or temp-unpack launcher."""
from pathlib import Path
import runpy
import sys

root = Path(SPECPATH).parent.resolve()
manifest = runpy.run_path(str(root / "blaster" / "release_assets.py"))
manifest["validate"](root)
datas = [(str(root / item), Path(item).parent.as_posix()) for item in manifest["ASSET_PATHS"]]

a = Analysis(
    [str(root / "release_entry.py")], pathex=[str(root)], binaries=[], datas=datas,
    hiddenimports=[], hookspath=[], hooksconfig={}, runtime_hooks=[],
    excludes=["numpy", "pytest"], noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [], exclude_binaries=True, name="Blaster", debug=False,
    bootloader_ignore_signals=False, strip=False, upx=False, console=False,
    disable_windowed_traceback=False, icon=str(root / "blaster" / "icon.ico") if sys.platform == "win32" else None,
    contents_directory="_internal",
)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="Blaster")
