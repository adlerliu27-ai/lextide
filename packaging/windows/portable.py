"""Native x64 onedir build and offline preflight. Never uploads artifacts."""

import argparse
import ast
import hashlib
import importlib
import json
import os
import shutil
import subprocess
import sys
import sysconfig
import tomllib
import zipfile
from importlib import metadata
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SRC = ROOT / "src" / "lextide"
VERSION = tomllib.loads((ROOT / "pyproject.toml").read_text("utf-8"))["project"]["version"]


def windows_x64(platform, target):
    return platform == "win32" and target.lower() == "win-amd64"


def _platform_guard(test: ast.AST) -> str | None:
    """Classify explicit platform guards as 'windows', 'non_windows', or None."""
    expr = ast.unparse(test)
    if expr in {
        "IS_WINDOWS",
        'sys.platform == "win32"',
        "sys.platform == 'win32'",
        'os.name == "nt"',
        "os.name == 'nt'",
        'os.name != "posix"',
        "os.name != 'posix'",
    }:
        return "windows"
    if expr in {
        "not IS_WINDOWS",
        "IS_MACOS",
        'sys.platform != "win32"',
        "sys.platform != 'win32'",
        'sys.platform == "darwin"',
        "sys.platform == 'darwin'",
        'os.name == "posix"',
        "os.name == 'posix'",
        'os.name != "nt"',
        "os.name != 'nt'",
    }:
        return "non_windows"
    return None


def _iter_windows_ast(node: ast.AST):
    """Yield AST nodes reachable on win32, skipping explicit POSIX/macOS-only branches."""
    yield node
    if isinstance(node, ast.If):
        guard = _platform_guard(node.test)
        if guard == "non_windows":
            yield from _iter_windows_ast(node.test)
            for child in node.orelse:
                yield from _iter_windows_ast(child)
            return
        if guard == "windows":
            yield from _iter_windows_ast(node.test)
            for child in node.body:
                yield from _iter_windows_ast(child)
            return
    for child in ast.iter_child_nodes(node):
        yield from _iter_windows_ast(child)


def source_risks(source):
    """Conservative review gate. Do not silently remove Unix-only safety checks."""
    risks = []
    unix_only = {"os.O_NOFOLLOW", "os.O_DIRECTORY", "os.O_NONBLOCK", "os.fchmod", "os.killpg"}
    for file in sorted(source.rglob("*.py")):
        path = file.relative_to(source).as_posix()
        if path == "desktop/vision_ocr_worker.py":
            continue  # Excluded by the Windows spec.
        tree = ast.parse(file.read_bytes())
        for node in _iter_windows_ast(tree):
            if isinstance(node, ast.Import) and any(i.name == "fcntl" for i in node.names):
                risks.append(f"{path}:{node.lineno} imports fcntl")
            if isinstance(node, ast.Attribute) and ast.unparse(node) in unix_only:
                risks.append(f"{path}:{node.lineno} review {ast.unparse(node)}")
            if isinstance(node, ast.Call):
                fn = ast.unparse(node.func)
                if fn in {"select.select", "os.kill"}:
                    risks.append(f"{path}:{node.lineno} review {fn} for child lifetime")
                if fn == "provider.addItem" and any(
                    isinstance(value, ast.Constant) and value.value == "apple-vision"
                    for value in node.args
                ):
                    risks.append(f"{path}:{node.lineno} review Apple Vision picker")
    return risks


def preflight():
    risks = source_risks(SRC)
    if not windows_x64(sys.platform, sysconfig.get_platform()):
        return ["Native Windows x64 Python required", *risks]
    if sys.version_info[:2] != (3, 13):
        risks.append("This Windows build profile uses CPython 3.13")
    packages = tomllib.loads((ROOT / "uv.lock").read_text("utf-8"))["package"]
    installed = {p["name"]: p["version"] for p in packages}
    for name in ("lextide", "pyinstaller", "pyside6-addons", "pyside6-essentials", "shiboken6"):
        try:
            if metadata.version(name) != installed[name]:
                risks.append(f"Locked version mismatch for {name}")
        except metadata.PackageNotFoundError:
            risks.append(f"Missing {name}")
    for name in (
        "PySide6.QtWidgets",
        "PySide6.QtMultimedia",
        "edge_tts",
        "lextide.models",
        "lextide.desktop.worker",
        "lextide.longform.storage",
        "lextide.desktop.controller",
    ):
        try:
            importlib.import_module(name)
        except (ImportError, OSError, AttributeError) as error:
            risks.append(f"{name} import failed ({type(error).__name__})")
    return risks


def external_tools():
    # Probe only when explicitly requested by the operator.
    problems = []
    for name in ("ffmpeg", "ffprobe", "tesseract"):
        configured = os.environ.get("LEXTIDE_TESSERACT") if name == "tesseract" else None
        path = configured or shutil.which(name)
        if not path or not Path(path).is_absolute() or not Path(path).is_file():
            problems.append(f"Missing absolute executable for {name}")
            continue
        try:
            flag = "--version" if name == "tesseract" else "-version"
            process = subprocess.run([path, flag], capture_output=True, check=True, timeout=10)
            if name.encode() not in process.stdout.lower():
                problems.append(f"Unexpected {name} version output")
            if name == "tesseract":
                languages = subprocess.check_output([path, "--list-langs"], timeout=10)
                for language in (b"eng", b"chi_sim"):
                    if language not in languages.splitlines():
                        problems.append(f"Missing Tesseract {language.decode()} data")
        except (OSError, subprocess.SubprocessError):
            problems.append(f"Unable to probe {name}")
    return problems


def files_for_archive(bundle):
    forbidden = ("espeak", "phonemizer", "onnxruntime", "qtvirtualkeyboard", "direct_url.json")
    files = []
    for p in sorted(bundle.rglob("*")):
        name = p.relative_to(bundle).as_posix().lower()
        if (
            p.is_symlink()
            or p.is_junction()
            or any(s in name for s in forbidden)
            or p.suffix.lower() in {".onnx", ".mp3", ".wav", ".srt", ".pfx", ".key", ".swift"}
            or p.name.lower() in {"ffmpeg.exe", "ffprobe.exe", "tesseract.exe", "voices-v1.0.bin"}
        ):
            raise ValueError(f"Review unexpected payload {name}")
        if p.is_file():
            files.append(p)
    return files


def archive(bundle, target):
    files = files_for_archive(bundle)
    with zipfile.ZipFile(target, "x", zipfile.ZIP_DEFLATED) as z:
        for p in files:
            z.write(p, p.relative_to(bundle.parent))
    with zipfile.ZipFile(target) as z:
        if z.testzip() is not None or len(z.namelist()) != len(files):
            raise RuntimeError("Invalid ZIP")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _stage_notices(bundle: Path, commit: str) -> None:
    for file in (
        "LICENSE",
        "ASSETS_LICENSE.md",
        "TRADEMARKS.md",
        "THIRD_PARTY_NOTICES.md",
        "BRAND_LEARNING_LICENSE.md",
    ):
        shutil.copy2(ROOT / file, bundle)
    shutil.copy2(HERE / "README.md", bundle / "WINDOWS.md")
    licenses_dir = bundle / "licenses"
    licenses_dir.mkdir(exist_ok=True)
    supplied = ROOT / "packaging/macos/licenses"
    if supplied.is_dir():
        shutil.copytree(supplied, licenses_dir / "supplemental")
    guide = bundle / "Read Me"
    guide.mkdir(exist_ok=True)
    for doc in ("INSTALL_WINDOWS_EN.txt", "INSTALL_WINDOWS_ZH.txt"):
        candidate = HERE / doc
        if candidate.is_file():
            shutil.copy2(candidate, guide / doc)
    release_notes = ROOT / "docs/distribution/RELEASE_NOTES.md"
    if release_notes.is_file():
        shutil.copy2(release_notes, guide / "RELEASE_NOTES.md")
    (guide / "BUILD.txt").write_text(
        f"Lextide {VERSION} · Windows x64 Portable · internal QA build\n"
        f"BuildCommit {commit}\nUNSIGNED_DEVELOPMENT_ONLY\n"
        "NOT_AUTHENTICODE_SIGNED\n",
        encoding="utf-8",
        newline="",
    )


def build(output):
    if subprocess.check_output(["git", "status", "--porcelain", "-uall"], cwd=ROOT):
        raise RuntimeError("Build only from a clean isolated checkout")
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    output.mkdir(parents=True, exist_ok=False)
    env = dict(os.environ, PYINSTALLER_CONFIG_DIR=str(output / "cache"))
    subprocess.run(
        [
            sys.executable,
            "-m",
            "PyInstaller",
            "--distpath",
            str(output / "dist"),
            "--workpath",
            str(output / "work"),
            str(HERE / "Lextide.spec"),
        ],
        cwd=ROOT,
        env=env,
        check=True,
    )
    bundle = output / "dist" / "Lextide"
    exe = bundle / "Lextide.exe"
    _stage_notices(bundle, commit)
    (bundle / "build-info.json").write_text(
        json.dumps(
            {
                "commit": commit,
                "version": VERSION,
                "target": "win-amd64",
                "distribution": "INTERNAL_QA_ONLY",
                "signing": "UNSIGNED_DEVELOPMENT_ONLY",
                "lock_sha256": digest(ROOT / "uv.lock"),
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
        newline="",
    )
    if not (bundle / "_internal/PySide6/plugins/platforms/qwindows.dll").is_file():
        raise RuntimeError("Missing Qt Windows platform plugin")
    smoke = output / "smoke"
    smoke.mkdir()
    runtime = dict(
        os.environ,
        LOCALAPPDATA=str(smoke),
        LEXTIDE_MODEL_DIR=str(smoke / "models"),
        LEXTIDE_CACHE_DIR=str(smoke / "cache"),
        LEXTIDE_EDGE_COORDINATION_DIR=str(smoke / "edge-coordination"),
        PYTHONUTF8="1",
    )
    cli = subprocess.check_output(
        [exe, "--cli", "--version"],
        env=runtime,
        cwd=smoke,
        text=True,
        encoding="utf-8",
        timeout=30,
    )
    if cli.strip() != f"lextide {VERSION}":
        raise RuntimeError("Version mismatch")
    engines_out = json.loads(
        subprocess.check_output(
            [exe, "--cli", "engines"],
            env=runtime,
            cwd=smoke,
            text=True,
            encoding="utf-8",
            timeout=30,
        )
    )
    rows = engines_out if isinstance(engines_out, list) else engines_out.get("engines", ())
    if {item["engine_id"] for item in rows} != {"edge-tts", "kokoro"}:
        raise RuntimeError("Frozen CLI engine inventory mismatch")
    preview_out = json.loads(
        subprocess.check_output(
            [exe, "--cli", "preview", "--text", "Hello world.", "--json"],
            env=runtime,
            cwd=smoke,
            text=True,
            encoding="utf-8",
            timeout=30,
        )
    )
    if (
        preview_out.get("tts_text") != "Hello world."
        or len(preview_out.get("text_sha256", "")) != 64
    ):
        raise RuntimeError("Frozen CLI preview check failed")
    request = smoke / "history.json"
    request.write_text(
        json.dumps({"command": "history", "roots": [str(smoke)], "paths": []}), encoding="utf-8"
    )
    reply = subprocess.check_output(
        [exe, "--desktop-worker", request], env=runtime, cwd=smoke, timeout=45
    )
    result = json.loads(reply.splitlines()[-1])
    if result.get("event") != "result" or result["data"]["items"] != []:
        raise RuntimeError("Isolated desktop worker smoke failed")
    files = files_for_archive(bundle)
    inventory_rows = [
        {
            "path": p.relative_to(bundle).as_posix(),
            "bytes": p.stat().st_size,
            "sha256": digest(p),
        }
        for p in files
    ]
    inventory_path = output / "bundle-inventory.json"
    inventory_path.write_text(
        json.dumps(inventory_rows, indent=2) + "\n", encoding="utf-8", newline=""
    )
    portable = output / f"Lextide-{VERSION}-Windows-x64-portable.zip"
    archive(bundle, portable)
    portable_sha = digest(portable)
    record_path = output / "build-record.json"
    record_path.write_text(
        json.dumps(
            {
                "version": VERSION,
                "commit": commit,
                "worktree_dirty": False,
                "architecture": "win-amd64",
                "python": sys.version.split()[0],
                "signing": "UNSIGNED_DEVELOPMENT_ONLY",
                "archive": portable.name,
                "archive_sha256": portable_sha,
                "archive_bytes": portable.stat().st_size,
                "inventory_sha256": digest(inventory_path),
                "file_count": len(inventory_rows),
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
        newline="",
    )
    (output / "SHA256SUMS").write_text(
        f"{portable_sha}  {portable.name}\n{digest(inventory_path)}  {inventory_path.name}\n",
        encoding="utf-8",
        newline="",
    )
    print(json.dumps({"archive": portable.name, "sha256": portable_sha, "commit": commit}))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("check", "build", "tools"))
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    if args.command == "build" and args.output is None:
        parser.error("build requires a new --output directory")
    if args.command == "tools":
        if not windows_x64(sys.platform, sysconfig.get_platform()):
            parser.error("The optional tool probe requires Windows x64")
        problems = external_tools()
    else:
        problems = preflight()
    print(
        json.dumps(
            {
                "version": VERSION,
                "target": sysconfig.get_platform(),
                "status": "BLOCKED" if problems else "PREFLIGHT_ONLY",
                "issues": problems,
            },
            indent=2,
        )
    )
    if problems:
        return 2
    if args.command == "build":
        build(args.output.absolute())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
