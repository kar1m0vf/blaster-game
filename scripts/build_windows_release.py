"""Build and verify the Riven Orbit release candidate; never sign or publish."""
from datetime import datetime, timezone
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import struct
import subprocess
import sys
import sysconfig
from tempfile import TemporaryDirectory
from uuid import uuid4
import zipfile

ROOT=Path(__file__).resolve().parents[1]
LOCK=ROOT/"requirements-windows-release.lock"
SPEC=ROOT/"packaging/Blaster-Release.spec"

def run(argv,env=None,timeout=400):
    return subprocess.run([str(a) for a in argv],cwd=ROOT,env=env,check=True,timeout=timeout)

def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()

def check_pe(path):
    with path.open("rb") as stream:
        if stream.read(2)!=b"MZ":
            raise RuntimeError("Missing DOS header")
        stream.seek(0x3c)
        offset=struct.unpack("<I",stream.read(4))[0]
        stream.seek(offset)
        if stream.read(4)!=b"PE\0\0":
            raise RuntimeError("Missing Windows PE signature")
        machine=struct.unpack("<H",stream.read(2))[0]
        stream.seek(offset+24)
        magic=struct.unpack("<H",stream.read(2))[0]
        if machine!=0x8664 or magic!=0x20b:
            raise RuntimeError(f"Expected PE32+ AMD64; found machine 0x{machine:x}, format 0x{magic:x}")

def authenticode(exe):
    code=("$s=Get-AuthenticodeSignature -LiteralPath $env:BLASTER_RELEASE_EXE;"
          "$subject=$null;if($s.SignerCertificate){$subject=$s.SignerCertificate.Subject};"
          "[pscustomobject]@{status=$s.Status.ToString();signer=$subject}|ConvertTo-Json -Compress")
    try:
        info=subprocess.run(["powershell.exe","-NoProfile","-NonInteractive","-Command",code],
                            env=dict(os.environ,BLASTER_RELEASE_EXE=str(exe)),check=True,
                            capture_output=True,encoding="utf-8",timeout=45)
        return json.loads(info.stdout)
    except (OSError,ValueError,subprocess.SubprocessError) as e:
        return {"status":"unavailable","reason":type(e).__name__}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir",type=Path,default=ROOT/"release-output")
    parser.add_argument("--wheelhouse",type=Path,help="Optional offline folder with the pinned wheels.")
    parser.add_argument("--fixed-output",action="store_true",
                        help="Put results directly in the selected empty --output-dir")
    args=parser.parse_args()
    if sys.platform!="win32" or platform.machine().lower() not in ("amd64","x86_64") or struct.calcsize("P")!=8:
        raise SystemExit("Use native Windows x64 with 64-bit CPython; this command does not cross-compile.")
    if sys.version_info[:2] not in ((3,12),(3,13)) or sysconfig.get_config_var("Py_GIL_DISABLED"):
        raise SystemExit("Use regular (not free-threaded) CPython 3.13 or 3.12 x64.")
    timestamp=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    base=args.output_dir.resolve()
    outer=base if args.fixed_output else base/("Windows-x64-"+timestamp+"-"+uuid4().hex[:6])
    if args.fixed_output and outer.exists() and (not outer.is_dir() or any(outer.iterdir())):
        raise SystemExit("--fixed-output requires a new or empty directory; existing outputs were not touched.")
    outer.mkdir(parents=True,exist_ok=args.fixed_output)
    print("Release work folder:",outer,flush=True)
    venv=outer/".venv"
    run([sys.executable,"-m","venv",venv])
    python=venv/"Scripts"/"python.exe"
    pip=[python,"-m","pip","--isolated","install","--disable-pip-version-check","--no-input",
         "--require-hashes","--only-binary=:all:","-r",LOCK]
    if args.wheelhouse:
        pip+=["--no-index","--find-links",args.wheelhouse.resolve(strict=True)]
    else:
        pip+=["--index-url","https://pypi.org/simple"]
    run(pip,timeout=600)
    run([python,"-m","pip","check"])
    # The original .gitignore excludes several procedurally generated fallback sounds.
    # Generate missing files deterministically before pytest and before freezing.
    run([python, "-c", "import random; random.seed(38421); from blaster.assets import ensure_sounds; ensure_sounds()"],
        env=dict(os.environ, PYGAME_HIDE_SUPPORT_PROMPT="1"))
    env=dict(os.environ,SDL_VIDEODRIVER="dummy",SDL_AUDIODRIVER="dummy",PYGAME_HIDE_SUPPORT_PROMPT="1",
             PYINSTALLER_CONFIG_DIR=str(outer/"cache"))
    env.pop("BLASTER_AUDIO_TRACE",None)
    with TemporaryDirectory(prefix="blaster-release-source-") as temp:
        run([python,"-m","pytest","-q"],env=dict(env,BLASTER_DATA_DIR=temp))
    dist,work=outer/"dist",outer/"work"
    run([python,"-m","PyInstaller","--noconfirm","--clean","--distpath",dist,
         "--workpath",work,SPEC],env=env,timeout=900)
    bundle=dist/"Blaster"
    exe=bundle/"Blaster.exe"
    check_pe(exe)
    icon = subprocess.run([str(python), str(ROOT / "scripts/verify_release_icon.py"), str(exe),
                           str(ROOT / "blaster/icon.ico")], cwd=ROOT, check=True,
                          capture_output=True, text=True, timeout=30)
    embedded_icon = json.loads(icon.stdout)
    smoke=outer/"smoke-test.json"
    with TemporaryDirectory(prefix="blaster-frozen-cwd-") as temp:
        subprocess.run([str(exe),"--release-smoke",str(smoke)],cwd=temp,check=True,timeout=90,env=env)
    result=json.loads(smoke.read_text(encoding="utf-8"))
    if (result.get("status") != "passed" or not result.get("frozen") or result.get("platform") != "win32"
        or result.get("default_mode") != "EncounterGame" or result.get("classic_waves") != 8
        or result.get("default_frames", 0) < 3):
        raise RuntimeError("The packaged Windows executable did not pass its frozen smoke test")
    for name in ("LICENSE","COPYRIGHT","README.md","AUDIO-NOTES.md","ENCOUNTERS.md","TACTICS.md",
                 "WINDOWS-RELEASE.md","THIRD-PARTY-NOTICES.md"):
        shutil.copy2(ROOT/name,bundle/name)
    shutil.copy2(smoke,bundle/"smoke-test.json")
    notices=bundle/"third-party"
    notices.mkdir()
    # Preserve distribution-provided legal metadata when present in the pinned wheels.
    for package in (venv/"Lib/site-packages").glob("*.dist-info"):
        target=notices/package.name
        for file in (package/"licenses", package/"LICENSE", package/"LICENSE.txt", package/"COPYING", package/"METADATA"):
            if file.is_dir(): shutil.copytree(file, target/file.name, dirs_exist_ok=True)
            if file.is_file():
                target.mkdir(exist_ok=True)
                shutil.copy2(file,target/file.name)
    for candidate in (Path(sys.base_prefix)/"LICENSE.txt",Path(sys.base_prefix)/"LICENSE"):
        if candidate.is_file():
            shutil.copy2(candidate,notices/"Python-LICENSE.txt")
            break
    shutil.copy2(ROOT/"assets/fonts/README.md",notices/"RivenDisplay-NOTES.md")
    report={
        "target":"Windows x64", "image":"PE32+ AMD64", "format":"PyInstaller onedir",
        "python":platform.python_version(), "source_tests":"passed", "frozen_smoke":result,
        "source_commit":os.environ.get("GITHUB_SHA"), "embedded_icon":embedded_icon,
        "executable":exe.name, "executable_sha256":digest(exe), "lock_sha256":digest(LOCK),
        "authenticode":authenticode(exe),
        "limitations":["No signing or publication","No real display/audio or Defender/SmartScreen reputation test"],
    }
    (bundle/"build-report.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    members=sorted(f for f in bundle.rglob("*") if f.is_file())
    (bundle/"SHA256SUMS.txt").write_text("".join(f"{digest(f)}  {f.relative_to(bundle).as_posix()}\n"
                                                for f in members),encoding="utf-8")
    archive=outer/"Blaster-Riven-Orbit-Windows-x64.zip"
    with zipfile.ZipFile(archive,"x",zipfile.ZIP_DEFLATED,compresslevel=7) as z:
        for f in sorted(bundle.rglob("*")):
            if f.is_file():
                z.write(f,(Path("Blaster")/f.relative_to(bundle)).as_posix())
    with zipfile.ZipFile(archive, "r") as checked:
        bad = checked.testzip()
        if bad is not None:
            raise RuntimeError(f"Could not verify candidate ZIP CRC: {bad}")
    archive_checksum=f"{digest(archive)}  {archive.name}\n"
    for filename in (archive.name+".sha256","SHA256SUMS.txt"):
        (outer/filename).write_text(archive_checksum,encoding="utf-8")
    print("Windows release candidate:",archive,flush=True)
    print("SHA-256:",digest(archive),"| Authenticode:",report["authenticode"]["status"],flush=True)

if __name__=="__main__":
    main()
