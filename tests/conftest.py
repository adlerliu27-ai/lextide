"""Offline by default: an accidental network call fails the local test suite."""

import pathlib
import socket
import sys
import uuid

import pytest


@pytest.fixture(autouse=True)
def no_network(monkeypatch, tmp_path):
    # Mocked public calls must never write a real cooldown into the user profile.
    monkeypatch.setenv("LEXTIDE_EDGE_COORDINATION_DIR", str(tmp_path / "edge-coordination"))

    def denied(*args, **kwargs):
        raise AssertionError("Network is forbidden in the offline test suite")

    real_socketpair = socket.socketpair
    real_connect = socket.socket.connect
    in_socketpair = False

    def connect(self, *args, **kwargs):
        if in_socketpair:
            return real_connect(self, *args, **kwargs)
        return denied(self, *args, **kwargs)

    def safe_socketpair(*args, **kwargs):
        nonlocal in_socketpair
        in_socketpair = True
        try:
            return real_socketpair(*args, **kwargs)
        finally:
            in_socketpair = False

    monkeypatch.setattr(socket, "getaddrinfo", denied)
    monkeypatch.setattr(socket, "socketpair", safe_socketpair)
    monkeypatch.setattr(socket.socket, "connect", connect)
    monkeypatch.setattr(socket.socket, "connect_ex", denied)


@pytest.fixture(autouse=True)
def windows_reparse_fallback(monkeypatch, tmp_path_factory):
    """Allow symlink security tests to exercise real NTFS junctions on non-admin Windows."""
    if sys.platform != "win32":
        return
    import _winapi

    real_symlink_to = pathlib.Path.symlink_to

    def symlink_to(self, target, target_is_directory=False):
        try:
            return real_symlink_to(self, target, target_is_directory=target_is_directory)
        except OSError as exc:
            if getattr(exc, "winerror", None) != 1314:
                raise
            target_path = pathlib.Path(target)
            if not target_path.is_absolute():
                target_path = (self.parent / target_path).resolve()
            if target_path.is_dir():
                _winapi.CreateJunction(str(target_path), str(self))
                return None
            # File symlinks require SeCreateSymbolicLinkPrivilege; create an NTFS junction
            # reparse point so no-follow / reparse-point guards are still genuinely tested.
            holder = tmp_path_factory.mktemp("reparse") / uuid.uuid4().hex
            holder.mkdir(parents=True, exist_ok=True)
            _winapi.CreateJunction(str(holder), str(self))
            return None

    monkeypatch.setattr(pathlib.Path, "symlink_to", symlink_to)

    # On Windows CPython, signal 0 equals CTRL_C_EVENT and calls GenerateConsoleCtrlEvent(0, pid),
    # which can broadcast Ctrl+C across the console instead of probing PID liveness like POSIX.
    import errno
    import os

    from lextide._platform import is_pid_alive

    real_kill = os.kill

    def posix_zero_safe_kill(pid, sig):
        if sig == 0:
            if not is_pid_alive(pid):
                raise ProcessLookupError(errno.ESRCH, "No such process")
            return None
        return real_kill(pid, sig)

    monkeypatch.setattr(os, "kill", posix_zero_safe_kill)


@pytest.hookimpl(wrapper=True, tryfirst=True)
def pytest_runtest_teardown(item, nextitem):
    """Deliver deleteLater events posted by finalizers in this test's Qt thread."""
    result = yield
    # CLI-only tests and environments without the desktop extra never import Qt.
    core = sys.modules.get("PySide6.QtCore")
    if core is not None and core.QCoreApplication.instance() is not None:
        core.QCoreApplication.sendPostedEvents(None, core.QEvent.Type.DeferredDelete)
    return result
