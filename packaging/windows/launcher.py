"""Windows onedir entry. Keep worker stdio and Qt startup separate."""

import multiprocessing
import os
import sys
from pathlib import Path


def gui_args(args):
    base = Path(os.environ["LOCALAPPDATA"])
    if not base.is_absolute():
        raise ValueError("An absolute LOCALAPPDATA path is required")
    root = base / "Lextide"
    os.environ.setdefault("LEXTIDE_MODEL_DIR", str(root / "models"))
    os.environ.setdefault("LEXTIDE_CACHE_DIR", str(root / "chunk-cache"))
    os.environ.setdefault("LEXTIDE_EDGE_COORDINATION_DIR", str(root / "edge-coordination"))
    if not any(arg == "--data-dir" or arg.startswith("--data-dir=") for arg in args):
        args = ["--data-dir", str(root / "desktop"), *args]
    return ["gui", *args]


def _configure_utf8_stdio(*, cli_mode: bool = False):
    os.environ["PYTHONUTF8"] = "1"
    os.environ.setdefault("QT_LOGGING_RULES", "qt.multimedia.ffmpeg.info=false")
    if cli_mode and sys.stdout is None and sys.platform == "win32":
        import contextlib
        import ctypes

        with contextlib.suppress(OSError, AttributeError):
            if ctypes.windll.kernel32.AttachConsole(-1):
                sys.stdout = open("CONOUT$", "w", encoding="utf-8", errors="replace")
                sys.stderr = open("CONOUT$", "w", encoding="utf-8", errors="replace")
    for name in ("stdout", "stderr"):
        stream = getattr(sys, name, None)
        if stream is None:
            setattr(sys, name, open(os.devnull, "w", encoding="utf-8"))
        elif hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    if getattr(sys, "stdin", None) is None:
        sys.stdin = open(os.devnull, encoding="utf-8")


def main(args):
    _configure_utf8_stdio(cli_mode=(args[:1] == ["--cli"]))
    if args[:1] == ["--supervise"]:
        from lextide.longform.process import main as supervisor

        return supervisor(args[1:])
    if args[:1] == ["--desktop-worker"]:
        from lextide.desktop.worker import main as worker

        return worker(args[1:])
    from lextide.cli import main as cli

    if args[:1] == ["--cli"]:
        return cli(args[1:])
    try:
        return cli(gui_args(args))
    except Exception:
        # Never present raw tracebacks (which may contain private text) in Explorer launches.
        from PySide6.QtWidgets import QApplication, QMessageBox

        from lextide.desktop.i18n import tr

        app = QApplication.instance() or QApplication(["Lextide"])
        QMessageBox.critical(
            None,
            tr("Lextide could not start"),
            tr(
                "Cannot initialize Lextide. Check that your user data folder is writable "
                "and the application was copied completely."
            ),
        )
        app.quit()
        return 1


if __name__ == "__main__":
    multiprocessing.freeze_support()
    raise SystemExit(main(sys.argv[1:]))
