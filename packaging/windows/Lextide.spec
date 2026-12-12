"""Windows QA onedir only. Invoke through portable.py for readiness gates."""

import sys
import sysconfig
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, copy_metadata
from PySide6.QtCore import QLibraryInfo

if sys.platform != "win32" or sysconfig.get_platform() != "win-amd64":
    raise SystemExit("Windows x64 runner required")

here = Path(SPECPATH)
root = here.parents[1]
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
# Desktop workers send JSON on stdout. Windowed mode would remove this channel.
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Lextide",
    console=True,
    hide_console="hide-early",
    debug=False,
    strip=False,
    upx=False,
    icon=str(here / "Lextide.ico"),
)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="Lextide")
