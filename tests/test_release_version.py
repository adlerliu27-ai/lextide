"""Check the installed package, command line and desktop against the release metadata."""

import os
import subprocess
import sys
import tomllib
from importlib import metadata
from pathlib import Path

import pytest

from lextide import __version__

ROOT = Path(__file__).resolve().parents[1]


def test_release_version_matches_metadata_lock_and_cli():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    packages = tomllib.loads((ROOT / "uv.lock").read_text(encoding="utf-8"))["package"]
    assert project["version"] == "0.12.0"
    assert [p["version"] for p in packages if p["name"] == "lextide"] == [project["version"]]
    assert __version__ == metadata.version("lextide") == project["version"]
    result = subprocess.run(
        [sys.executable, "-m", "lextide", "--version"],
        check=True,
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert result.stdout.strip() == f"lextide {__version__}"


def test_desktop_launch_sets_qt_application_version(tmp_path):
    pytest.importorskip("PySide6.QtWidgets")
    # A fresh process keeps Qt's application-wide state out of other GUI tests.
    probe = """
import sys
from pathlib import Path
from unittest.mock import patch
from PySide6.QtWidgets import QApplication, QWidget
from lextide.desktop.app import launch

app = QApplication([])
app.setApplicationVersion("unset")
with (
    patch("lextide.desktop.window.MainWindow", QWidget),
    patch("lextide.desktop.controller.Controller", return_value=None),
    patch.object(app, "exec", return_value=0),
):
    assert launch(data_dir=Path(sys.argv[1])) == 0
print(app.applicationVersion())
"""
    result = subprocess.run(
        [sys.executable, "-c", probe, str(tmp_path)],
        check=True,
        capture_output=True,
        env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
        text=True,
        timeout=45,
    )
    assert result.stdout.strip() == __version__
