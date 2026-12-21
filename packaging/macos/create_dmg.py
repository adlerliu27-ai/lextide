"""Assemble an internal Early Access disk image from a verified, frozen developer build."""

import argparse
import hashlib
import json
import os
import plistlib
import re
import shutil
import stat
import struct
import subprocess
import tempfile
import tomllib
import unicodedata
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GUIDE = "Read Me"
DOCUMENTS = (
    "INSTALL_EN.txt",
    "INSTALL_ZH.txt",
    "RELEASE_NOTES.md",
    "THIRD_PARTY_NOTICES.txt",
    "SOURCE_ACCESS.md",
    "SOURCE_MANIFEST.json",
    "BRAND_LEARNING_LICENSE.md",
    "LICENSE",
    "ASSETS_LICENSE.md",
    "TRADEMARKS.md",
    "THIRD_PARTY_NOTICES.md",
)


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify_bundle(app: Path, record: dict, inventory: Path) -> None:
    """Check signed contents, including every symlink, against the prior build."""
    if app.is_symlink() or digest(inventory) != record["inventory_sha256"]:
        raise ValueError("Untrusted bundle or inventory")
    info = plistlib.loads((app / "Contents/Info.plist").read_bytes())
    expected = record["version"]
    if (
        not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", expected)
        or not re.fullmatch(r"[0-9a-f]{40}", record["commit"])
        or record["worktree_dirty"] is not False
        or record["architecture"] != "arm64"
        or record["signing"] != "AD_HOC_DEVELOPMENT_ONLY"
        or info["CFBundleVersion"] != expected
        or info["CFBundleShortVersionString"] != expected
        or info["LextideBuildCommit"] != record["commit"]
    ):
        raise ValueError("Build identity mismatch")
    rows = json.loads(inventory.read_bytes(), object_pairs_hook=_unique)
    files = {
        f.relative_to(app).as_posix(): f for f in app.rglob("*") if f.is_symlink() or f.is_file()
    }
    if len(rows) != len(files) or {row["path"] for row in rows} != files.keys():
        raise ValueError("Unexpected bundle paths")
    for row in rows:
        f = files[row["path"]]
        if f.is_symlink():
            valid = os.readlink(f) == row.get("symlink") and f.resolve(strict=True).is_relative_to(
                app.resolve()
            )
        else:
            valid = f.stat().st_size == row.get("bytes") and digest(f) == row.get("sha256")
        if not valid:
            raise ValueError(f"Invalid payload at {f.name}")
    subprocess.run(["/usr/bin/codesign", "--verify", "--deep", "--strict", app], check=True)


def finder_layout() -> bytes:
    """One Finder metadata page. See Mac::Finder::DSStore, DSStoreFormat.pod."""

    def integer(number: int) -> bytes:
        return struct.pack(">I", number)

    def field(name: str, code: bytes, value: bytes) -> bytes:
        key = name.encode("utf-16-be")
        return integer(len(key) // 2) + key + code + b"blob" + integer(len(value)) + value

    window = {
        "WindowBounds": "{{160, 140}, {620, 360}}",
        "PreviewPaneVisibility": False,
        "ShowToolbar": False,
        "ShowSidebar": False,
        "ShowPathbar": False,
        "ShowStatusBar": False,
        "ShowTabView": False,
        "ContainerShowSidebar": False,
        "SidebarWidth": 0,
    }
    icons = {
        "viewOptionsVersion": 1,
        "arrangeBy": "none",
        "backgroundType": 0,
        "gridOffsetX": 0.0,
        "gridOffsetY": 0.0,
        "gridSpacing": 100.0,
        "iconSize": 92.0,
        "labelOnBottom": True,
        "showIconPreview": True,
        "showItemInfo": False,
        "textSize": 13.0,
    }
    entries = [
        field(".", b"bwsp", plistlib.dumps(window, fmt=plistlib.FMT_BINARY)),
        field(".", b"icvp", plistlib.dumps(icons, fmt=plistlib.FMT_BINARY)),
        integer(1) + b"\x00.icvltypeicnv",
        integer(1) + b"\x00.vSrnlong" + integer(1),
    ]
    for name, x, y in (("Applications", 453, 82), ("Lextide.app", 167, 82), (GUIDE, 310, 222)):
        entries.append(field(name, b"Iloc", struct.pack(">4I", x, y, 0xFFFFFFFF, 0xFFFF0000)))
    # Big-endian buddy allocator. Blocks start four bytes after their logical offsets.
    image = bytearray(8196)
    root = struct.pack(">5I", 3, 0, 2048 + 11, 32 + 5, 4096 + 12).ljust(1032, b"\0")
    root += integer(1) + b"\x04DSDB" + integer(1)
    for power in range(32):
        free = 6 <= power <= 10 or 13 <= power <= 30
        root += integer(1) + integer(1 << power) if free else integer(0)
    struct.pack_into(">I4sIII", image, 0, 1, b"Bud1", 2048, 2048, 2048)
    struct.pack_into(">4I", image, 20, 0x100C, 0x87, 0x200B, 0)
    image[2052 : 2052 + len(root)] = root
    struct.pack_into(">5I", image, 36, 2, 0, len(entries), 1, 4096)
    leaf = integer(0) + integer(len(entries)) + b"".join(entries)
    if len(leaf) > 4096:
        raise ValueError("Finder metadata exceeded one page")
    image[4100 : 4100 + len(leaf)] = leaf
    return bytes(image)


def _unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate JSON key")
    return result


def _members(archive: zipfile.ZipFile) -> set[str]:
    """Validate the whole namespace before reading even the manifest."""
    names = set()
    paths = {}
    folders = set()
    for entry in archive.infolist():
        name = entry.filename
        directory = entry.is_dir()
        parts = name.removesuffix("/").split("/")
        mode = stat.S_IFMT(entry.external_attr >> 16)
        if (
            entry.orig_filename != name
            or any(part in ("", ".", "..") or part.endswith((" ", ".")) for part in parts)
            or re.search(r"[\\:\x00-\x1f\x7f]", name)
            or mode not in (0, stat.S_IFDIR if directory else stat.S_IFREG)
            or entry.flag_bits & 1
            or name in names
            or (directory and entry.file_size)
        ):
            raise ValueError("Unsafe ZIP member")
        names.add(name)
        for index in range(1, len(parts) + 1):
            path = "/".join(parts[:index])
            key = unicodedata.normalize("NFC", path).casefold()
            kind = (path, index < len(parts) or directory)
            if paths.setdefault(key, kind) != kind:
                raise ValueError("Ambiguous ZIP path")
            if index < len(parts):
                folders.add(path + "/")
    files = {name for name in names if not name.endswith("/")}
    if names - files - folders:
        raise ValueError("Unexpected ZIP directory")
    return files


def _verify_source_zip(source: Path, record: dict) -> None:
    """The build inputs are only a subset. Compare the entire Git export, too."""
    commit = record["commit"]
    if subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT).decode().strip() != commit:
        raise ValueError("Run from the exact source commit")
    with tempfile.TemporaryFile() as export, zipfile.ZipFile(source) as archive:
        names = _members(archive)
        if archive.comment != commit.encode() or not record.get("source_sha256"):
            raise ValueError("Application source ZIP identity mismatch")
        subprocess.run(
            ["git", "archive", "--format=zip", commit], cwd=ROOT, stdout=export, check=True
        )
        with zipfile.ZipFile(export) as expected:
            inputs = record["source_sha256"]
            if names != _members(expected) or not inputs.keys() <= names:
                raise ValueError("Unexpected or missing application sources")
            for name in names:
                if archive.getinfo(name).file_size != expected.getinfo(name).file_size:
                    raise ValueError("Application source size mismatch")
                with archive.open(name) as actual, expected.open(name) as original:
                    value = hashlib.file_digest(actual, "sha256").hexdigest()
                    if value != hashlib.file_digest(original, "sha256").hexdigest() or (
                        name in inputs and inputs[name] != value
                    ):
                        raise ValueError(f"Application source mismatch for {name}")
        project = tomllib.loads(archive.read("pyproject.toml").decode())
        if project["project"]["version"] != record["version"]:
            raise ValueError("Application version mismatch")


def verify_instructions(name: str, text: str, record: dict, archives: dict[str, str]) -> None:
    """Check release references in the published guide formats, excluding vendor revisions."""
    version = record["version"]
    if any(v != version for v in re.findall(r"\bLextide v?(\d+\.\d+\.\d+)\b", text)):
        raise ValueError(f"Stale Lextide version in {name}")
    commits = re.findall(
        r"(?:match the application to|build from|built (?:from|at)|application commit|"
        r"BuildCommit|correspond to|"
        r"Lextide \d+\.\d+\.\d+ at)\s*[:=]?\s+\[?`?([a-f0-9]{40})\b",
        text,
        re.I,
    )
    if any(value != record["commit"] for value in commits):
        raise ValueError(f"Stale application commit in {name}")
    dmg = f"Lextide-{version}-macOS-arm64.dmg"
    for filename in re.findall(r"Lextide-\d+\.\d+\.\d+-[\w.-]+?\.(?:zip|dmg)\b", text):
        if filename != dmg and filename not in archives:
            raise ValueError(f"Unavailable archive {filename} in {name}")
    # GitHub download tables and the two-line checksum example in INSTALL_*.txt.
    for command, table, value in re.findall(
        r"(?im)^(?:\s*shasum -a 256 (Lextide-\S+)\s*\n|"
        r"\|\s*\[(Lextide-[^\]]+)\]\([^)]+\)\s*\|\s*)\s*`?([0-9a-f]{64})\b",
        text,
    ):
        if archives.get(command or table) != value.lower():
            raise ValueError(f"Stale or circular release digest in {name}")
    for linked in re.findall(r"/commit/([a-f0-9]{40})\b", text):
        if f"adlerliu27-ai/lextide/commit/{linked}" in text and linked != record["commit"]:
            raise ValueError(f"Stale application link in {name}")
    # A staged document cannot contain the final digest of its own disk image.
    for value, filename in re.findall(r"(?im)^\s*([0-9a-f]{64})\s+\*?(Lextide-\S+)", text):
        if archives.get(filename) != value.lower():
            raise ValueError(f"Invalid or circular checksum in {name}")
    if re.search(r"enter its extracted `Lextide-\d+\.\d+\.\d+/` root", text):
        raise ValueError(f"Source ZIP has no versioned root in {name}")


def _project_modules(app: Path) -> set[str]:
    """Read the packaged module index with the builder's locked bundle extra."""
    from PyInstaller.archive.readers import PKG_ITEM_PYZ, CArchiveReader

    reader = CArchiveReader(str(app / "Contents/MacOS/Lextide"))
    (name,) = [key for key, value in reader.toc.items() if value[-1] == PKG_ITEM_PYZ]
    modules = reader.open_embedded_archive(name).toc
    return {key for key in modules if key == "lextide" or key.startswith("lextide.")}


def verify_components(app: Path, sources: dict, source: Path, source_hash: str) -> None:
    project = {"L12", "L59"}
    components = sources.get("components", [])
    ids = {row["id"] for row in components}
    if not project <= ids or len(ids) != len(components):
        raise ValueError("Missing or ambiguous application components")
    hashes = sources.get("app_file_sha256", {})
    packages = {row["file"] for row in sources["files"]}
    for row in components:
        if row["id"] in project and (
            row.get("version") != sources["version"]
            or row.get("source_version") != sources["version"]
            or row.get("source_url") != source.name
            or row.get("source_sha256") != source_hash
        ):
            raise ValueError("Application source identity mismatch")
        if not set(row.get("package_files", [])) <= packages:
            raise ValueError("Missing component source package")
        for path in (*row["binary_files"], *row["notices"]):
            if path.partition("!PYZ/")[0] not in hashes:
                raise ValueError(f"Missing application checksum for {path}")
    prefix = "Contents/MacOS/Lextide!PYZ/"
    declared = [
        name.removeprefix(prefix)
        for row in components
        if row["id"] == "L12"
        for name in row["binary_files"]
        if name.startswith(prefix)
    ]
    if (
        not declared
        or len(set(declared)) != len(declared)
        or set(declared) != _project_modules(app)
    ):
        raise ValueError("Incomplete or ambiguous application module list")
    for path, references in sources.get("arm64_path_to_component", {}).items():
        if not references or not set(references) <= ids:
            raise ValueError("Invalid binary component reference")
        if path not in hashes:
            raise ValueError("Missing architecture-specific checksum")
    root = app.resolve()
    for path, value in hashes.items():
        target = app / path
        if (
            not path.startswith("Contents/")
            or ".." in Path(path).parts
            or Path(path).as_posix() != path
            or not target.resolve().is_relative_to(root)
            or not target.is_file()
            or digest(target) != value
        ):
            raise ValueError(f"Invalid application file {path}")


def verify_sources(guide: Path, materials: Path, app: Path, record: dict) -> None:
    version = record["version"]
    selected = guide / f"Lextide-{version}-Selected-Sources.zip"
    manifest = (guide / "SOURCE_MANIFEST.json").read_bytes()
    sources = json.loads(manifest, object_pairs_hook=_unique)
    if sources["architecture"] != "macOS arm64":
        raise ValueError("Unexpected source platform")
    if sources["commit"] != record["commit"] or sources["version"] != version:
        raise ValueError("Source manifest does not match the bundle")
    supplement = sources.get("supplement", {})
    if supplement.get("archive") != selected.name or "dmg_internal_archive_sha256" in supplement:
        raise ValueError("Invalid or self-referential Selected-Sources supplement")

    # Verify the companion ZIP alongside the inputs. It stays outside the disk image.
    source = materials / f"Lextide-{version}-source.zip"
    if source.is_symlink() or not source.is_file():
        raise ValueError(f"Missing or unsafe material {source.name}")
    _verify_source_zip(source, record)
    archives = {source.name: digest(source), selected.name: digest(selected)}
    verify_components(app, sources, source, archives[source.name])
    with zipfile.ZipFile(selected) as archive:
        names = _members(archive)
        if archive.read("SOURCE_MANIFEST.json") != manifest:
            raise ValueError("External source manifest differs from the archive")
        expected = {item["file"] for item in sources["files"]}
        if (
            not expected
            or len(expected) != len(sources["files"])
            or expected & {"SOURCE_MANIFEST.json", "SHA256SUMS"}
            or set(names) != expected | {"SOURCE_MANIFEST.json", "SHA256SUMS"}
        ):
            raise ValueError("Incomplete or ambiguous archive")
        rows = {row["file"]: row for row in sources["files"]}
        packages = sources.get("packages", [])
        if len({row["file"] for row in packages}) != len(packages):
            raise ValueError("Duplicate upstream package")
        for package in packages:
            item = rows.get(package["file"])
            if not item or any(item[key] != package[key] for key in ("sha256", "bytes")):
                raise ValueError("Inconsistent upstream archive")
        sums = {hashlib.sha256(manifest).hexdigest() + "  SOURCE_MANIFEST.json"}
        for row in sources["files"]:
            name = row["file"]
            if archive.getinfo(name).file_size != row["bytes"]:
                raise ValueError("Source package size mismatch")
            with archive.open(name) as stream:
                value = hashlib.file_digest(stream, "sha256").hexdigest()
            if type(row.get("bytes")) is not int or value != row["sha256"]:
                raise ValueError(f"Source package size or checksum mismatch for {name}")
            sums.add(f"{value}  {name}")
            if "/" not in name and name.endswith((".md", ".txt")) and name != "PYTHON-LICENSE.txt":
                body = archive.read(name)
                verify_instructions(name, body.decode(), record, archives)
        lines = archive.read("SHA256SUMS").decode().splitlines()
        if len(lines) != len(sums) or set(lines) != sums:
            raise ValueError("Invalid internal SHA256SUMS")
    for name in DOCUMENTS:
        if name.startswith(("INSTALL_", "RELEASE_NOTES", "SOURCE_ACCESS", "THIRD_PARTY_NOTICES")):
            verify_instructions(name, (guide / name).read_text(encoding="utf-8"), record, archives)
    replacement = materials / "REPLACEMENT.md"
    if replacement.is_symlink() or (replacement.exists() and not replacement.is_file()):
        raise ValueError("Unsafe REPLACEMENT.md")
    if replacement.exists():
        verify_instructions(
            replacement.name, replacement.read_text(encoding="utf-8"), record, archives
        )


def create(build: Path, materials: Path, output: Path) -> None:
    for path in (
        build,
        materials,
        output,
        build / "dist",
        build / "build-record.json",
        build / "bundle-inventory.json",
    ):
        if path.absolute() != path.resolve():
            raise ValueError("Use physical build, material and output paths")
    record = json.loads((build / "build-record.json").read_bytes(), object_pairs_hook=_unique)
    app = build / "dist/Lextide.app"
    inventory = build / "bundle-inventory.json"
    verify_bundle(app, record, inventory)
    embedded = json.loads(
        (app / "Contents/Resources/build-info.json").read_bytes(), object_pairs_hook=_unique
    )
    for key in ("commit", "version", "architecture", "signing", "worktree_dirty", "source_sha256"):
        if embedded[key] != record[key]:
            raise ValueError("Embedded build information does not match")
    version = record["version"]
    commit = record["commit"]
    output.mkdir(parents=True, exist_ok=True)
    target = output / f"Lextide-{version}-macOS-arm64.dmg"
    if os.path.lexists(target):
        raise FileExistsError(target)
    with tempfile.TemporaryDirectory(dir=output) as scratch:
        stage = Path(scratch) / "volume"
        guide = stage / GUIDE
        guide.mkdir(parents=True)
        supplemental = f"Lextide-{version}-Selected-Sources.zip"
        for name in (*DOCUMENTS, supplemental):
            source = materials / name
            if source.is_symlink() or not source.is_file() or not source.stat().st_size:
                raise ValueError(f"Missing or unsafe material {name}")
            shutil.copyfile(source, guide / name)
        verify_sources(guide, materials, app, record)
        subprocess.run(["/usr/bin/ditto", app, stage / app.name], check=True)
        verify_bundle(stage / app.name, record, inventory)
        (stage / "Applications").symlink_to("/Applications")
        shutil.copyfile(app / "Contents/Resources/Lextide.icns", stage / ".VolumeIcon.icns")
        (stage / ".DS_Store").write_bytes(finder_layout())
        subprocess.run(["/usr/bin/SetFile", "-a", "C", stage], check=True)
        shutil.copyfile(inventory, guide / "bundle-inventory.json")
        (guide / "BUILD.txt").write_text(
            f"Lextide {version} · Early Access · internal test only\n"
            f"BuildCommit {commit}\nAD_HOC_DEVELOPMENT_ONLY\n"
            "NOT_DEVELOPER_ID_SIGNED\nNOTARIZATION_NOT_PERFORMED\n",
            encoding="utf-8",
        )
        # The external checksum file covers the DMG. Do not create a circular digest.
        lines = [
            f"{digest(f)}  {f.relative_to(stage)}\n"
            for f in sorted(stage.rglob("*"))
            if not f.is_symlink() and f.is_file() and f.name != ".DS_Store"
        ]
        (guide / "SHA256SUMS").write_text("".join(lines), encoding="utf-8")
        temp = Path(scratch) / target.name
        subprocess.run(
            [
                "/usr/bin/hdiutil",
                "create",
                "-fs",
                "HFS+",
                "-format",
                "UDZO",
                "-volname",
                f"Lextide {version} Early Access",
                "-srcfolder",
                stage,
                temp,
            ],
            check=True,
        )
        subprocess.run(["/usr/bin/hdiutil", "verify", temp], check=True)
        verify_bundle(app, record, inventory)
        os.link(temp, target)
    print(f"{digest(target)}  {target.name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build", type=Path)
    parser.add_argument("materials", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    create(args.build, args.materials, args.output)
