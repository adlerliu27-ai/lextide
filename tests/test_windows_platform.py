"""Cross-platform and Windows-specific regression tests for src/lextide/_platform.py."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from lextide import _platform as pf


def test_binary_open_preserves_ctrl_z_and_lf_bytes(tmp_path: Path):
    payload = b"header\x1a\x00\x0a\x0d\x0atailer"
    target = tmp_path / "binary-sample.bin"
    wfd = pf.open_exclusive_write(target)
    with os.fdopen(wfd, "wb") as stream:
        stream.write(payload)

    with pytest.raises(FileExistsError):
        pf.open_exclusive_write(target)

    rfd = pf.open_regular_readonly(target)
    with os.fdopen(rfd, "rb") as stream:
        assert stream.read() == payload


def test_multiprocess_shared_and_exclusive_nonblocking_locks(tmp_path: Path):
    lock_path = tmp_path / "resource.lock"
    fd1 = pf.open_lock_file(lock_path)
    fd2 = pf.open_lock_file(lock_path)
    try:
        # Two shared locks succeed simultaneously
        pf.try_flock(fd1, exclusive=False)
        pf.try_flock(fd2, exclusive=False)

        # Exclusive lock from another process must fail immediately with BlockingIOError
        probe_excl = (
            "import sys; from pathlib import Path; from lextide import _platform as pf; "
            f"fd = pf.open_lock_file(Path({str(lock_path)!r})); "
            "pf.try_flock(fd, exclusive=True)"
        )
        res = subprocess.run([sys.executable, "-c", probe_excl], capture_output=True)
        assert res.returncode != 0
        assert b"BlockingIOError" in res.stderr
    finally:
        os.close(fd1)
        os.close(fd2)

    # After closing shared handles, exclusive lock succeeds and blocks a shared lock
    fd3 = pf.open_lock_file(lock_path)
    try:
        pf.try_flock(fd3, exclusive=True)
        probe_shared = (
            "import sys; from pathlib import Path; from lextide import _platform as pf; "
            f"fd = pf.open_lock_file(Path({str(lock_path)!r})); "
            "pf.try_flock(fd, exclusive=False)"
        )
        res2 = subprocess.run([sys.executable, "-c", probe_shared], capture_output=True)
        assert res2.returncode != 0
        assert b"BlockingIOError" in res2.stderr
    finally:
        os.close(fd3)


@pytest.mark.skipif(sys.platform != "win32", reason="NTFS junction check is Windows-specific")
def test_ntfs_junction_is_detected_and_refused(tmp_path: Path):
    import _winapi

    real_dir = tmp_path / "real"
    real_dir.mkdir()
    (real_dir / "secret.txt").write_text("secret", encoding="utf-8")
    junction = tmp_path / "junction"
    _winapi.CreateJunction(str(real_dir), str(junction))
    try:
        assert pf.is_link_or_junction(junction) is True
        with pytest.raises(OSError):
            pf.sync_directory(junction)
        with pytest.raises(OSError):
            pf.tighten_directory_permissions(junction)
        with pytest.raises(OSError):
            pf.open_regular_readonly(junction)
    finally:
        os.rmdir(junction)
