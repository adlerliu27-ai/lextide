"""Build the Windows x64 Lextide portable bundle, notices, inventory and optional Setup script."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PORTABLE = ROOT / "packaging/windows/portable.py"


def _default_output() -> Path:
    base = Path(os.environ.get("LEXTIDE_WIN_BUILD_ROOT", r"D:\lextide-windows-dev\builds"))
    stamp = dt.datetime.now(dt.UTC).strftime("%Y%m%dT%H%M%SZ")
    return base / f"win-amd64-{stamp}"


def _write_inno_setup_script(output: Path, version: str) -> Path:
    bundle_dir = output / "dist" / "Lextide"
    ico_path = ROOT / "packaging/windows/Lextide.ico"
    iss = output / "Lextide-Setup.iss"
    desktop_task = (
        'Name: "desktopicon"; Description: "Create a desktop shortcut"; '
        'GroupDescription: "Additional shortcuts:"; Flags: unchecked'
    )
    iss.write_text(
        f"""; Per-user non-admin Inno Setup 6 script generated for Lextide {version}
[Setup]
AppId={{{{7D4D3A9E-46B8-4D95-9E12-6C5F0B9E0120}}}}
AppName=Lextide
AppVersion={version}
AppPublisher=Mingjia Liu
DefaultDirName={{autopf}}\\Lextide
DefaultGroupName=Lextide
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
SetupIconFile={ico_path}
UninstallDisplayIcon={{app}}\\Lextide.exe
Compression=lzma2
SolidCompression=yes
OutputDir={output}
OutputBaseFilename=Lextide-{version}-Windows-x64-setup

[Files]
Source: "{bundle_dir}\\*"; DestDir: "{{app}}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{{group}}\\Lextide"; Filename: "{{app}}\\Lextide.exe"
Name: "{{autodesktop}}\\Lextide"; Filename: "{{app}}\\Lextide.exe"; Tasks: desktopicon

[Tasks]
{desktop_task}
""",
        encoding="utf-8",
        newline="\r\n",
    )
    return iss


def _find_iscc() -> str | None:
    found = shutil.which("iscc")
    if found:
        return found
    for candidate in (
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs/Inno Setup 6/ISCC.exe",
        Path(r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe"),
        Path(r"C:\Program Files\Inno Setup 6\ISCC.exe"),
    ):
        if candidate.is_file():
            return str(candidate)
    return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="New build output directory")
    parser.add_argument(
        "--check-tools",
        action="store_true",
        help="Also verify external ffmpeg, ffprobe and tesseract (eng + chi_sim) before building",
    )
    args = parser.parse_args(argv)
    output = (args.output or _default_output()).resolve()

    if args.check_tools:
        rc = subprocess.call([sys.executable, str(PORTABLE), "tools"], cwd=ROOT)
        if rc != 0:
            return rc

    rc = subprocess.call(
        [sys.executable, str(PORTABLE), "build", "--output", str(output)], cwd=ROOT
    )
    if rc != 0:
        return rc

    record = json.loads((output / "build-record.json").read_text(encoding="utf-8"))
    iss = _write_inno_setup_script(output, record["version"])
    iscc = _find_iscc()
    if iscc:
        subprocess.run([iscc, str(iss)], cwd=output, check=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
