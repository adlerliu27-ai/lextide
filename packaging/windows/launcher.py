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
    if not any(arg == "--data-dir" or arg.startswith("--data-dir=") for arg in args):
        args = ["--data-dir", str(root / "desktop"), *args]
    return ["gui", *args]


def main(args):
    if args[:1] == ["--supervise"]:
        from lextide.longform.process import main as supervisor

        return supervisor(args[1:])
    if args[:1] == ["--desktop-worker"]:
        from lextide.desktop.worker import main as worker

        return worker(args[1:])
    from lextide.cli import main as cli

    if args[:1] == ["--cli"]:
        return cli(args[1:])
    return cli(gui_args(args))


if __name__ == "__main__":
    multiprocessing.freeze_support()
    raise SystemExit(main(sys.argv[1:]))
