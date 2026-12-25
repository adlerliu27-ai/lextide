"""Build the Windows x64 Lextide portable bundle, notices, inventory and Inno Setup installer."""

from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PORTABLE = ROOT / "packaging/windows/portable.py"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _default_output() -> Path:
    base = Path(os.environ.get("LEXTIDE_WIN_BUILD_ROOT", r"D:\lextide-windows-dev\builds"))
    stamp = dt.datetime.now(dt.UTC).strftime("%Y%m%dT%H%M%SZ")
    return base / f"win-amd64-{stamp}"


def _write_inno_setup_script(output: Path, version: str, *, iscc_path: str | None = None) -> Path:
    bundle_dir = output / "dist" / "Lextide"
    ico_path = ROOT / "packaging/windows/Lextide.ico"
    iss = output / "Lextide-Setup.iss"
    desktop_task = (
        'Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; '
        'GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked'
    )
    languages = ['Name: "english"; MessagesFile: "compiler:Default.isl"']
    if iscc_path:
        zh_isl = Path(iscc_path).resolve().parent / "Languages" / "ChineseSimplified.isl"
        if zh_isl.is_file():
            languages.append(
                'Name: "chinesesimplified"; '
                'MessagesFile: "compiler:Languages\\ChineseSimplified.isl"'
            )
    languages_block = "\n".join(languages)
    run_line = (
        'Filename: "{app}\\Lextide.exe"; Description: "{cm:LaunchProgram,Lextide}"; '
        "Flags: nowait postinstall skipifsilent"
    )
    iss.write_text(
        f"""; Per-user non-admin Inno Setup 6 script generated for Lextide {version}
[Setup]
AppId={{{{7D4D3A9E-46B8-4D95-9E12-6C5F0B9E0120}}}}
AppName=Lextide
AppVersion={version}
AppPublisher=Mingjia Liu
AppPublisherURL=https://github.com/adlerliu27-ai/lextide
DefaultDirName={{autopf}}\\Lextide
DefaultGroupName=Lextide
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
WizardStyle=modern
CloseApplications=yes
SetupIconFile={ico_path}
UninstallDisplayIcon={{app}}\\Lextide.exe
UninstallDisplayName=Lextide
Compression=lzma2
SolidCompression=yes
OutputDir={output}
OutputBaseFilename=Lextide-{version}-Windows-x64-setup

[Languages]
{languages_block}

[Files]
Source: "{bundle_dir}\\*"; DestDir: "{{app}}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{{group}}\\Lextide"; Filename: "{{app}}\\Lextide.exe"
Name: "{{autodesktop}}\\Lextide"; Filename: "{{app}}\\Lextide.exe"; Tasks: desktopicon

[Tasks]
{desktop_task}

[Run]
{run_line}
""",
        encoding="utf-8-sig",
        newline="\r\n",
    )
    return iss


def _find_iscc() -> str | None:
    configured = os.environ.get("LEXTIDE_ISCC")
    if configured and Path(configured).is_file():
        return str(Path(configured))
    found = shutil.which("iscc")
    if found:
        return found
    candidates: list[Path] = []
    if sys.platform == "win32":
        import winreg

        for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
            for subkey in (
                r"Software\Microsoft\Windows\CurrentVersion\Uninstall\Inno Setup 6_is1",
                r"Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\Inno Setup 6_is1",
            ):
                with contextlib.suppress(OSError):
                    with winreg.OpenKey(hive, subkey) as key:
                        location, _ = winreg.QueryValueEx(key, "InstallLocation")
                        if location:
                            candidates.append(Path(str(location)) / "ISCC.exe")
    local_app = Path(os.environ.get("LOCALAPPDATA", ""))
    candidates.extend(
        (
            local_app / "Programs/Inno Setup 6/ISCC.exe",
            local_app / "Programs/Inno Setup/ISCC.exe",
            Path(r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe"),
            Path(r"C:\Program Files\Inno Setup 6\ISCC.exe"),
            Path(r"C:\Program Files (x86)\Inno Setup\ISCC.exe"),
            Path(r"C:\Program Files\Inno Setup\ISCC.exe"),
            Path(r"D:\software\Inno Setup 6\ISCC.exe"),
            Path(r"D:\software\Inno Setup\ISCC.exe"),
        )
    )
    for candidate in candidates:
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
    parser.add_argument(
        "--require-installer",
        action="store_true",
        help="Fail if Inno Setup (ISCC.exe) is unavailable to build the Windows Setup .exe",
    )
    args = parser.parse_args(argv)
    output = (args.output or _default_output()).resolve()
    iscc = _find_iscc()
    if args.require_installer and not iscc:
        print("Inno Setup compiler (ISCC.exe) was not found.", file=sys.stderr)
        return 2

    if args.check_tools:
        rc = subprocess.call([sys.executable, str(PORTABLE), "tools"], cwd=ROOT)
        if rc != 0:
            return rc

    rc = subprocess.call(
        [sys.executable, str(PORTABLE), "build", "--output", str(output)], cwd=ROOT
    )
    if rc != 0:
        return rc

    record_path = output / "build-record.json"
    record = json.loads(record_path.read_text(encoding="utf-8"))
    version = record["version"]
    iss = _write_inno_setup_script(output, version, iscc_path=iscc)
    if iscc:
        subprocess.run([iscc, "/Q", str(iss)], cwd=output, check=True)
        installer = output / f"Lextide-{version}-Windows-x64-setup.exe"
        if not installer.is_file() or installer.stat().st_size <= 0:
            raise RuntimeError(f"Expected Inno Setup installer missing: {installer}")
        installer_sha = _sha256(installer)
        record["installer"] = installer.name
        record["installer_sha256"] = installer_sha
        record["installer_bytes"] = installer.stat().st_size
        record_path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8", newline="")
        sums_path = output / "SHA256SUMS"
        existing_sums = sums_path.read_text(encoding="utf-8")
        sums_path.write_text(
            f"{existing_sums}{installer_sha}  {installer.name}\n",
            encoding="utf-8",
            newline="",
        )
        print(
            json.dumps(
                {
                    "installer": installer.name,
                    "installer_sha256": installer_sha,
                    "commit": record["commit"],
                }
            )
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
