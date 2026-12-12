"""Assemble an internal Early Access disk image from a verified, frozen developer build."""

import argparse
import hashlib
import json
import os
import plistlib
import re
import shutil
import struct
import subprocess
import tempfile
import zipfile
from pathlib import Path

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
        or record["worktree_dirty"]
        or record["architecture"] != "arm64"
        or record["signing"] != "AD_HOC_DEVELOPMENT_ONLY"
        or info["CFBundleVersion"] != expected
        or info["CFBundleShortVersionString"] != expected
        or info["LextideBuildCommit"] != record["commit"]
    ):
        raise ValueError("Build identity mismatch")
    rows = json.loads(inventory.read_bytes())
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


def create(build: Path, materials: Path, output: Path) -> None:
    record = json.loads((build / "build-record.json").read_bytes())
    app = build / "dist/Lextide.app"
    inventory = build / "bundle-inventory.json"
    verify_bundle(app, record, inventory)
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
        with zipfile.ZipFile(guide / supplemental) as archive:
            manifest = (guide / "SOURCE_MANIFEST.json").read_bytes()
            if archive.read("SOURCE_MANIFEST.json") != manifest:
                raise ValueError("External source manifest differs from the archive")
            sources = json.loads(manifest)
            if sources["commit"] != commit or sources["version"] != version:
                raise ValueError("Source manifest does not match the bundle")
            names = archive.namelist()
            expected = {item["file"] for item in sources["files"]}
            if (
                not expected
                or len(names) != len(set(names))
                or set(names) != expected | {"SOURCE_MANIFEST.json", "SHA256SUMS"}
            ):
                raise ValueError("Incomplete or ambiguous archive")
            for row in sources["files"]:
                with archive.open(row["file"]) as stream:
                    if hashlib.file_digest(stream, "sha256").hexdigest() != row["sha256"]:
                        raise ValueError("Source package checksum mismatch")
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
