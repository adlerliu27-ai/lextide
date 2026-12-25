"""Run separately from the product suite, on any host with the desktop extras."""

import os
import struct
import sys
import zipfile
from pathlib import Path

import portable
import pytest

HERE = Path(__file__).resolve().parent


def test_ico_contains_decodable_rgba_sizes():
    from PySide6.QtGui import QImage

    data = (HERE / "Lextide.ico").read_bytes()
    assert struct.unpack_from("<HHH", data) == (0, 1, 7)
    for i, dimension in enumerate((16, 24, 32, 48, 64, 128, 256)):
        w, h, _, _, planes, depth, size, offset = struct.unpack_from("<BBBBHHII", data, 6 + i * 16)
        assert (w or 256, h or 256, planes, depth) == (dimension, dimension, 1, 32)
        image = QImage.fromData(data[offset : offset + size], "PNG")
        assert image.width() == image.height() == dimension
        assert image.hasAlphaChannel()


def test_host_rejects_non_native_and_arm():
    assert portable.windows_x64("win32", "win-amd64")
    assert not portable.windows_x64("win32", "win-arm64")
    assert not portable.windows_x64("darwin", "win-amd64")
    assert not portable.windows_x64("win32", "win32")


def test_import_and_windows_path_hazards(tmp_path):
    (tmp_path / "guard.py").write_text(
        "import fcntl\nimport os\nflags = os.O_NOFOLLOW\n", encoding="utf-8"
    )
    problems = portable.source_risks(tmp_path)
    assert any("fcntl" in item for item in problems)
    assert any("O_NOFOLLOW" in item for item in problems)


def test_source_risks_respects_platform_guards_without_hiding_windows_branches(tmp_path):
    (tmp_path / "safe_shim.py").write_text(
        "import os, sys\n"
        'if sys.platform != "win32":\n'
        "    import fcntl\n"
        "    flags = os.O_NOFOLLOW\n"
        'if sys.platform == "darwin":\n'
        '    provider.addItem("Apple Vision", "apple-vision")\n',
        encoding="utf-8",
    )
    assert portable.source_risks(tmp_path) == []
    (tmp_path / "leaky_win.py").write_text(
        'import os, sys\nif sys.platform == "win32":\n    os.kill(1, 0)\n',
        encoding="utf-8",
    )
    assert any("os.kill" in item for item in portable.source_risks(tmp_path))


def test_failed_gate_does_not_write_output(tmp_path, monkeypatch):
    target = tmp_path / "output"
    monkeypatch.setattr(portable, "preflight", lambda: ["synthetic incompatible dependency"])
    assert portable.main(["build", "--output", str(target)]) != 0
    assert not target.exists()


@pytest.mark.parametrize("name", ["model.onnx", "espeak-ng.dll", "direct_url.json", "raw.mp3"])
def test_block_unwanted_payload(tmp_path, name):
    (tmp_path / name).write_bytes(b"fixture")
    with pytest.raises(ValueError, match="payload"):
        portable.files_for_archive(tmp_path)


def test_archive_is_complete_and_never_replaces_existing_file(tmp_path):
    bundle = tmp_path / "Lextide"
    bundle.mkdir()
    (bundle / "payload.txt").write_bytes(b"synthetic")
    target = tmp_path / "a.zip"
    portable.archive(bundle, target)
    with zipfile.ZipFile(target) as z:
        assert z.read("Lextide/payload.txt") == b"synthetic"
    with pytest.raises(FileExistsError):
        portable.archive(bundle, target)


def test_entry_keeps_user_selected_paths(tmp_path, monkeypatch):
    import launcher

    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setenv("LEXTIDE_MODEL_DIR", str(tmp_path / "我的模型"))
    monkeypatch.delenv("LEXTIDE_CACHE_DIR", raising=False)
    monkeypatch.delenv("LEXTIDE_EDGE_COORDINATION_DIR", raising=False)
    args = ["--data-dir", str(tmp_path / "我的数据")]
    assert launcher.gui_args(args) == ["gui", *args]
    assert launcher.gui_args([]) == ["gui", "--data-dir", str(tmp_path / "Lextide" / "desktop")]
    assert os.environ["LEXTIDE_MODEL_DIR"] == str(tmp_path / "我的模型")
    assert os.environ["LEXTIDE_CACHE_DIR"] == str(tmp_path / "Lextide" / "chunk-cache")
    assert os.environ["LEXTIDE_EDGE_COORDINATION_DIR"] == str(
        tmp_path / "Lextide" / "edge-coordination"
    )
    assert not (tmp_path / "Lextide").exists()


def test_native_job_cannot_publish():
    text = (HERE.parents[1] / ".github/workflows/windows-portable.yml").read_text()
    assert "workflow_dispatch:" in text and "contents: read" in text
    assert "upload-artifact" not in text and "git push" not in text
    assert "windows-" in text
    assert "--output" in text
    assert "continue-on-error" not in text


@pytest.mark.skipif(sys.platform == "win32", reason="Negative non-Windows host check")
def test_no_cross_compilation(tmp_path):
    out = tmp_path / "foreign"
    assert portable.main(["build", "--output", str(out)]) != 0
    assert not out.exists()


def test_external_tools_require_both_languages(tmp_path, monkeypatch):
    executable = tmp_path / "trusted tool"
    executable.write_bytes(b"fixture")
    monkeypatch.setenv("LEXTIDE_TESSERACT", str(executable))
    monkeypatch.setattr(portable.shutil, "which", lambda _: str(executable))
    monkeypatch.setattr(
        portable.subprocess,
        "run",
        lambda *args, **kwargs: portable.subprocess.CompletedProcess(
            [], 0, stdout=b"ffmpeg ffprobe tesseract"
        ),
    )
    monkeypatch.setattr(
        portable.subprocess, "check_output", lambda *args, **kwargs: b"eng\nchi_sim_vert\n"
    )
    assert portable.external_tools() == ["Missing Tesseract chi_sim data"]
    monkeypatch.setattr(
        portable.subprocess, "check_output", lambda *args, **kwargs: b"eng\r\nchi_sim\r\n"
    )
    assert portable.external_tools() == []


def test_inno_setup_script_generation_and_iscc_discovery(tmp_path, monkeypatch):
    import importlib.util

    script_path = HERE.parents[1] / "scripts/build_windows.py"
    spec = importlib.util.spec_from_file_location("build_windows", script_path)
    build_windows = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build_windows)

    fake_inno = tmp_path / "Inno Setup"
    (fake_inno / "Languages").mkdir(parents=True)
    fake_iscc = fake_inno / "ISCC.exe"
    fake_iscc.write_bytes(b"MZ")
    (fake_inno / "Languages" / "ChineseSimplified.isl").write_text("", encoding="utf-8")

    monkeypatch.setenv("LEXTIDE_ISCC", str(fake_iscc))
    assert build_windows._find_iscc() == str(fake_iscc)

    out_dir = tmp_path / "build-out"
    out_dir.mkdir()
    iss = build_windows._write_inno_setup_script(out_dir, "0.12.0", iscc_path=str(fake_iscc))
    body = iss.read_text(encoding="utf-8-sig")
    assert "AppId={{7D4D3A9E-46B8-4D95-9E12-6C5F0B9E0120}}" in body
    assert "PrivilegesRequired=lowest" in body
    assert "WizardStyle=modern" in body
    assert "CloseApplications=yes" in body
    assert "ChineseSimplified.isl" in body
