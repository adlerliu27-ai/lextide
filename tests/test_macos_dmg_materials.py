"""Verify staged materials before the first native copy. No image or certificate required."""

import hashlib
import importlib.util
import json
import os
import plistlib
import stat
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="macOS app symlinks")
SCRIPT = Path(__file__).resolve().parents[1] / "packaging/macos/create_dmg.py"
SPEC = importlib.util.spec_from_file_location("create_dmg", SCRIPT)
dmg = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(dmg)
VERSION = "1.2.3"
OLD = "b" * 40
SELECTED = f"Lextide-{VERSION}-Selected-Sources.zip"
SOURCE = f"Lextide-{VERSION}-source.zip"
BINARY = "Contents/MacOS/Lextide"


def sha(data):
    return hashlib.sha256(data).hexdigest()


class CopyStarted(Exception):
    pass


@pytest.fixture
def materials(tmp_path, monkeypatch):
    repo = tmp_path / "source"
    repo.mkdir()

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=repo)

    git("init", "-q")
    (repo / "main.py").write_bytes(b"src")
    (repo / "pyproject.toml").write_text(f'[project]\nversion = "{VERSION}"\n')
    git("add", "main.py", "pyproject.toml")
    git("-c", "user.name=Fixture", "-c", "user.email=test@example.invalid", "commit", "-qm", "test")
    commit = git("rev-parse", "HEAD").decode().strip()
    (tmp_path / SOURCE).write_bytes(git("archive", "--format=zip", "HEAD"))
    monkeypatch.setattr(dmg, "ROOT", repo, raising=False)
    monkeypatch.setattr(dmg, "_project_modules", lambda app: {"lextide"}, raising=False)
    app = tmp_path / "dist/Lextide.app"
    binary = app / BINARY
    binary.parent.mkdir(parents=True)
    binary.write_bytes(b"code")
    (binary.parent / "alias").symlink_to(binary.name)
    record = {
        "version": VERSION,
        "commit": commit,
        "worktree_dirty": False,
        "architecture": "arm64",
        "signing": "AD_HOC_DEVELOPMENT_ONLY",
        "source_sha256": {p.name: sha(p.read_bytes()) for p in repo.iterdir() if p.is_file()},
    }
    info = {
        "CFBundleVersion": VERSION,
        "CFBundleShortVersionString": VERSION,
        "LextideBuildCommit": commit,
    }
    (app / "Contents/Info.plist").write_bytes(plistlib.dumps(info))
    resources = app / "Contents/Resources"
    resources.mkdir()
    (resources / "build-info.json").write_text(json.dumps(record))
    inventory = []
    for path in app.rglob("*"):
        if path.is_file():
            row = {"path": path.relative_to(app).as_posix()}
            if path.is_symlink():
                row["symlink"] = os.readlink(path)
            else:
                row.update(bytes=path.stat().st_size, sha256=dmg.digest(path))
            inventory.append(row)
    data = json.dumps(inventory).encode()
    (tmp_path / "bundle-inventory.json").write_bytes(data)
    record["inventory_sha256"] = sha(data)
    (tmp_path / "build-record.json").write_text(json.dumps(record))
    for name in dmg.DOCUMENTS:
        (tmp_path / name).write_text(f"Lextide {VERSION}")
    component = {
        "version": VERSION,
        "source_version": VERSION,
        "source_url": SOURCE,
        "source_sha256": dmg.digest(tmp_path / SOURCE),
        "binary_files": [BINARY + "!PYZ/lextide"],
        "notices": ["Contents/MacOS/alias"],
    }
    manifest = {
        "version": VERSION,
        "commit": commit,
        "architecture": "macOS arm64",
        "components": [dict(component, id="L12"), dict(component, id="L59")],
        "app_file_sha256": {BINARY: sha(b"code"), "Contents/MacOS/alias": sha(b"code")},
        "supplement": {"archive": SELECTED},
    }
    native = subprocess.run
    calls = []

    def stop(command, **kwargs):
        if command[0] == "git":
            return native(command, **kwargs)
        if command[0] == "/usr/bin/codesign":
            assert command[1:4] == ["--verify", "--deep", "--strict"]
            calls.append("signed")
            return
        assert command[0] == "/usr/bin/ditto" and calls == ["signed"]
        raise CopyStarted

    monkeypatch.setattr(dmg.subprocess, "run", stop)

    def check(payload=b"guide", sums=None, external=None, extra=None):
        row = {"file": "SOURCE_ACCESS.md", "bytes": len(payload), "sha256": sha(payload)}
        manifest.setdefault("files", [row])
        checks = [sha(payload) + "  SOURCE_ACCESS.md"]
        if extra is not None:
            manifest["files"].append({"file": extra.filename, "bytes": 1, "sha256": sha(b"x")})
            checks.append(sha(b"x") + "  " + extra.filename)
        raw = json.dumps(manifest).encode()
        (tmp_path / "SOURCE_MANIFEST.json").write_bytes(raw if external is None else external)
        checks.append(sha(raw) + "  SOURCE_MANIFEST.json")
        if sums == "duplicate":
            checks.append(checks[0])
            sums = None
        with zipfile.ZipFile(tmp_path / SELECTED, "w") as archive:
            archive.writestr("SOURCE_ACCESS.md", payload)
            if extra is not None:
                archive.writestr(extra, b"x")
            archive.writestr("SOURCE_MANIFEST.json", raw)
            archive.writestr("SHA256SUMS", "\n".join(checks) + "\n" if sums is None else sums)
        dmg.create(tmp_path, tmp_path, tmp_path / "output")

    return manifest, check


def test_valid_materials_reach_copy(materials):
    manifest, check = materials
    with pytest.raises(CopyStarted):
        check()


@pytest.mark.parametrize(
    "issue", ["size", "duplicate", "hash", "sums", "outer", "commit", "duplicate_sums"]
)
def test_archive_integrity(materials, issue):
    manifest, check = materials
    row = {"file": "SOURCE_ACCESS.md", "bytes": 5, "sha256": sha(b"guide")}
    manifest["files"] = [row]
    if issue == "size":
        row["bytes"] += 1
    if issue == "duplicate":
        manifest["files"].append(row)
    if issue == "hash":
        row["sha256"] = "0" * 64
    if issue == "commit":
        manifest["commit"] = OLD
    with pytest.raises(ValueError):
        check(
            sums={"sums": "wrong", "duplicate_sums": "duplicate"}.get(issue),
            external=b"x" if issue == "outer" else None,
        )


@pytest.mark.parametrize("field", ["version", "source_version", "source_url", "source_sha256"])
@pytest.mark.parametrize("index", [0, 1])
def test_application_components(materials, index, field):
    manifest, check = materials
    manifest["components"][index][field] = "stale"
    with pytest.raises(ValueError):
        check()


@pytest.mark.parametrize("issue", ["missing", "mismatch", "escape", "absent", "supplement"])
def test_bundle_coverage_and_supplement(materials, issue):
    manifest, check = materials
    hashes = manifest["app_file_sha256"]
    if issue == "missing":
        del hashes["Contents/MacOS/alias"]
    if issue == "mismatch":
        hashes[BINARY] = "0" * 64
    if issue == "escape":
        hashes["../../INSTALL_EN.txt"] = sha(f"Lextide {VERSION}".encode())
    if issue == "absent":
        hashes["Contents/absent"] = sha(b"code")
    if issue == "supplement":
        manifest["supplement"]["archive"] = SELECTED.replace(".zip", "-r3.zip")
    with pytest.raises(ValueError):
        check()


@pytest.mark.parametrize(
    "document,text",
    [
        ("INSTALL_EN.txt", "0" * 64 + "  " + SELECTED),
        ("INSTALL_ZH.txt", "0" * 64 + "  Lextide-1.2.3-macOS-arm64.dmg"),
        ("SOURCE_ACCESS.md", f"Match the application to `{OLD}`"),
        ("REPLACEMENT.md", f"This guide covers the Apple silicon build from `{OLD}`"),
        ("REPLACEMENT.md", "enter its extracted `Lextide-1.2.3/` root"),
        ("THIRD_PARTY_NOTICES.txt", "Lextide-1.2.3-Selected-Sources-r3.zip"),
        ("internal", "# Lextide 1.2.2 · Source"),
        ("internal", f"Match the application to `{OLD}`"),
        ("internal", "Lextide-1.2.3-Selected-Sources-r3.zip"),
    ],
)
def test_stale_instructions(materials, tmp_path, document, text):
    manifest, check = materials
    if document != "internal":
        (tmp_path / document).write_text(text)
    with pytest.raises(ValueError):
        check(payload=text.encode() if document == "internal" else b"guide")


@pytest.mark.parametrize("issue", ["missing", "commit", "payload"])
def test_companion_source_zip(materials, tmp_path, issue):
    manifest, check = materials
    source = tmp_path / SOURCE
    if issue == "missing":
        source.unlink()
    else:
        with zipfile.ZipFile(source, "w") as archive:
            archive.comment = (OLD if issue == "commit" else manifest["commit"]).encode()
            archive.writestr("main.py", b"changed" if issue == "payload" else b"src")
        for row in manifest["components"]:
            row["source_sha256"] = sha(source.read_bytes())
    with pytest.raises(ValueError):
        check()


def test_correct_current_digest_and_unrelated_revision(materials, tmp_path):
    manifest, check = materials
    commit = manifest["commit"]
    value = sha((tmp_path / SOURCE).read_bytes())
    (tmp_path / "INSTALL_EN.txt").write_text(f"{value}  {SOURCE}\nQt commit {OLD}")
    with pytest.raises(CopyStarted):
        check(payload=f"Match the application to `{commit}`".encode())


@pytest.mark.parametrize(
    "name", ["../escape", "/root", "A/./B", "C:/a", "a\\b", "source_access.md", "link"]
)
@pytest.mark.parametrize("target", [SOURCE, SELECTED])
def test_ambiguous_or_unsafe_zip(materials, tmp_path, name, target):
    manifest, check = materials
    extra = zipfile.ZipInfo(name)
    if name == "link":
        extra.external_attr = (stat.S_IFLNK | 0o777) << 16
    if target == SOURCE:
        with zipfile.ZipFile(tmp_path / SOURCE, "a") as archive:
            archive.writestr(extra, b"x")
        for c in manifest["components"]:
            c["source_sha256"] = dmg.digest(tmp_path / SOURCE)
        extra = None
    with pytest.raises(ValueError):
        check(extra=extra)


@pytest.mark.parametrize(
    "text",
    [
        f"shasum -a 256 {SOURCE}\n" + "0" * 64,
        f"| [{SOURCE}](https://example.invalid/{SOURCE}) | " + "`" + "0" * 64 + "` |",
        f"The app and its source ZIP correspond to [`{OLD}`](https://example.invalid/commit/{OLD}).",
        f"BuildCommit {OLD}",
    ],
)
def test_current_guide_formats(materials, tmp_path, text):
    _, check = materials
    (tmp_path / "RELEASE_NOTES.md").write_text(text)
    with pytest.raises(ValueError):
        check()


def test_extra_source_file_even_with_updated_hash(materials, tmp_path):
    manifest, check = materials
    with zipfile.ZipFile(tmp_path / SOURCE, "a") as archive:
        archive.writestr("extra.txt", b"not in the commit")
    for c in manifest["components"]:
        c["source_sha256"] = dmg.digest(tmp_path / SOURCE)
    with pytest.raises(ValueError):
        check()


@pytest.mark.parametrize("link", [False, True])
def test_existing_image_protected(materials, tmp_path, link):
    _, check = materials
    dest = tmp_path / "output" / f"Lextide-{VERSION}-macOS-arm64.dmg"
    dest.parent.mkdir()
    if link:
        dest.symlink_to("missing")
    else:
        dest.write_bytes(b"keep")
    with pytest.raises(FileExistsError):
        check()
    assert os.readlink(dest) == "missing" if link else dest.read_bytes() == b"keep"


@pytest.mark.parametrize("issue", ["module", "inventory", "package", "architecture", "dirty"])
def test_incomplete_mapping_or_record(materials, tmp_path, issue):
    manifest, check = materials
    if issue == "module":
        manifest["components"][0]["binary_files"] = [BINARY]
    elif issue == "inventory":
        (tmp_path / "bundle-inventory.json").write_bytes(b"[]")
    elif issue == "package":
        row = {"file": "SOURCE_ACCESS.md", "bytes": 5, "sha256": sha(b"guide")}
        manifest["packages"] = [row, row]
    elif issue == "architecture":
        manifest["arm64_path_to_component"] = {"Contents/missing": ["L12"]}
    else:
        path = tmp_path / "build-record.json"
        record = json.loads(path.read_bytes())
        record["worktree_dirty"] = None
        path.write_text(json.dumps(record))
    with pytest.raises(ValueError):
        check()


def test_duplicate_source_entry(materials, tmp_path):
    manifest, check = materials
    with zipfile.ZipFile(tmp_path / SOURCE, "a") as archive, pytest.warns(UserWarning):
        archive.writestr("main.py", b"src")
    for c in manifest["components"]:
        c["source_sha256"] = dmg.digest(tmp_path / SOURCE)
    with pytest.raises(ValueError):
        check()


def test_redirected_source_is_rejected(materials, tmp_path):
    _, check = materials
    source = tmp_path / SOURCE
    source.symlink_to(source.rename(tmp_path / "real.zip"))
    with pytest.raises(ValueError):
        check()


def test_invalid_signature_stops_assembly(materials, monkeypatch):
    _, check = materials

    def reject(command, **kwargs):
        assert command[0] == "/usr/bin/codesign"
        raise subprocess.CalledProcessError(1, command)

    monkeypatch.setattr(dmg.subprocess, "run", reject)
    with pytest.raises(subprocess.CalledProcessError):
        check()
