"""Distribution gates run on portable fixtures, independent of signing tools."""

import hashlib
import json
import runpy
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def build():
    pytest.importorskip("packaging.requirements")
    return runpy.run_path(str(ROOT / "scripts/build_macos.py"))


def test_supplemental_notices_only():
    src = ROOT / "packaging/macos/licenses"
    build()["check_notices"](src)
    assert not list(src.rglob("*.html"))
    assert (src / "QT_THIRD_PARTY_NOTICES.txt").stat().st_size > 0
    assert (src / "pyside6-6.12.0/GFDL-1.3-no-invariants-only.txt").is_file()
    assert (src / "cpython-3.14.6/incorporated-software-license.rst.txt").is_file()


@pytest.mark.parametrize("mutation", ["missing", "extra", "changed", "link", "duplicate", "escape"])
def test_notice_integrity(tmp_path, mutation):
    verify = build()["check_notices"]
    notice = tmp_path / "NOTICE"
    notice.write_bytes(b"Example license")
    item = {
        "file": notice.name,
        "sha256": hashlib.sha256(notice.read_bytes()).hexdigest(),
        "bytes": notice.stat().st_size,
    }
    manifest = tmp_path / "SOURCE_MANIFEST.json"
    manifest.write_text(json.dumps({"files": [item]}))
    verify(tmp_path)
    if mutation == "missing":
        notice.unlink()
    if mutation == "extra":
        (tmp_path / "reference.html").write_text("archived")
    if mutation == "changed":
        notice.write_bytes(b"example license")
    if mutation == "link":
        notice.unlink()
        notice.symlink_to(manifest)
    if mutation == "duplicate":
        manifest.write_text(json.dumps({"files": [item, item]}))
    if mutation == "escape":
        manifest.write_text(json.dumps({"files": [{**item, "file": "../NOTICE"}]}))
    with pytest.raises(ValueError):
        verify(tmp_path)


def test_launch_documentation():
    for lang in ("EN", "ZH"):
        guide = (ROOT / f"docs/distribution/INSTALL_{lang}.txt").read_text()
        for field in (
            "AD_HOC_DEVELOPMENT_ONLY",
            "NOT_DEVELOPER_ID_SIGNED",
            "NOTARIZATION_NOT_PERFORMED",
            "Gatekeeper",
            "Tesseract",
            "FFmpeg",
            "Kokoro",
        ):
            assert field in guide
