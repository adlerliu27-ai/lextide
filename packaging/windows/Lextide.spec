"""Windows QA onedir only. Invoke through portable.py for readiness gates."""

import sys
import sysconfig
import tomllib
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, copy_metadata
from PyInstaller.utils.win32.versioninfo import (
    FixedFileInfo,
    StringFileInfo,
    StringStruct,
    StringTable,
    VarFileInfo,
    VarStruct,
    VSVersionInfo,
)
from PySide6.QtCore import QLibraryInfo

if sys.platform != "win32" or sysconfig.get_platform() != "win-amd64":
    raise SystemExit("Windows x64 runner required")

here = Path(SPECPATH)
root = here.parents[1]
version_str = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))["project"][
    "version"
]
parts = [int(p) for p in version_str.split(".")[:3]]
while len(parts) < 4:
    parts.append(0)
ver_tuple = tuple(parts[:4])

version_info = VSVersionInfo(
    ffi=FixedFileInfo(
        filevers=ver_tuple,
        prodvers=ver_tuple,
        mask=0x3F,
        flags=0x0,
        OS=0x40004,
        fileType=0x1,
        subtype=0x0,
        date=(0, 0),
    ),
    kids=[
        StringFileInfo(
            [
                StringTable(
                    "040904B0",
                    [
                        StringStruct("CompanyName", "Mingjia Liu"),
                        StringStruct(
                            "FileDescription",
                            "Lextide - A Text-to-Speech and Listening Studio",
                        ),
                        StringStruct("FileVersion", version_str),
                        StringStruct("InternalName", "Lextide"),
                        StringStruct("LegalCopyright", "Copyright (c) 2026 Mingjia Liu"),
                        StringStruct("OriginalFilename", "Lextide.exe"),
                        StringStruct("ProductName", "Lextide"),
                        StringStruct("ProductVersion", version_str),
                    ],
                )
            ]
        ),
        VarFileInfo([VarStruct("Translation", [0x0409, 1200])]),
    ],
)
datas = collect_data_files(
    "lextide",
    includes=[
        "desktop/assets/**/*.png",
        "desktop/assets/**/*.svg",
        "desktop/assets/**/*.json",
        "desktop/translations/*.json",
    ],
)
qm = Path(QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)) / "qtbase_zh_CN.qm"
datas.append((str(qm), "PySide6/translations"))
for package in ("lextide", "PySide6-Essentials", "PySide6-Addons", "pypdf", "markdown-it-py"):
    datas += copy_metadata(package, recursive=True)
for source in sorted((root / "src/lextide").rglob("*.py")):
    if source.name != "vision_ocr_worker.py":
        dest = Path("worker-source") / source.relative_to(root / "src").parent
        datas.append((str(source), str(dest)))
a = Analysis(
    [str(here / "launcher.py")],
    pathex=[str(root / "src")],
    datas=datas,
    binaries=[],
    hiddenimports=["lextide.desktop.app", "lextide.desktop.worker"],
    excludes=[
        "objc",
        "Foundation",
        "Quartz",
        "Vision",
        "lextide.desktop.vision_ocr_worker",
        "pytest",
        "ruff",
        "numpy",
        "onnxruntime",
        "kokoro_onnx",
        "phonemizer",
        "espeakng_loader",
        "PySide6.QtWebEngineCore",
        "PySide6.QtWebEngineWidgets",
    ],
    noarchive=False,
)


def keep(row):
    return not any(s in row[0].lower() for s in ("direct_url.json", "qtvirtualkeyboard"))


a.datas = [row for row in a.datas if keep(row)]
a.binaries = [row for row in a.binaries if keep(row)]
pyz = PYZ(a.pure)
# Use WINDOWS_GUI subsystem (console=False) so Windows 11 Explorer / ConPTY never
# opens a Windows Terminal window; QProcess and subprocess pipes still attach valid
# STD_OUTPUT_HANDLE descriptors for --desktop-worker and --cli.
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Lextide",
    console=False,
    debug=False,
    strip=False,
    upx=False,
    icon=str(here / "Lextide.ico"),
    version=version_info,
)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="Lextide")
