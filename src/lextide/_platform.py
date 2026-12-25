"""Thin OS abstraction shell preserving POSIX/macOS behavior while enabling Windows.

All core business logic, audio verification, consent gates, and Carbon UI remain frozen.
"""

from __future__ import annotations

import errno
import os
import sys
from pathlib import Path

IS_WINDOWS = sys.platform == "win32"
IS_MACOS = sys.platform == "darwin"


def is_link_or_junction(path: Path) -> bool:
    """Detect symlinks on all platforms and NTFS junctions on Windows."""
    if path.is_symlink():
        return True
    if IS_WINDOWS and hasattr(path, "is_junction") and path.is_junction():
        return True
    return False


def local_appdata_root() -> Path:
    """Base directory for Lextide user data, models, and chunk cache."""
    if IS_WINDOWS:
        base = os.environ.get("LOCALAPPDATA")
        if base:
            return Path(base) / "Lextide"
        return Path.home() / "AppData" / "Local" / "Lextide"
    return Path.home() / "Library" / "Application Support" / "Lextide"


def default_desktop_data_dir() -> Path:
    return local_appdata_root() / "desktop"


def default_models_dir() -> Path:
    return local_appdata_root() / "models"


def default_chunk_cache_dir() -> Path:
    return local_appdata_root() / "chunk-cache"


def default_edge_coordination_dir() -> Path:
    if IS_WINDOWS:
        return local_appdata_root() / "edge-coordination"
    return Path.home() / "Library" / "Caches" / "Lextide" / "edge-coordination"


def venv_python_relpath() -> Path:
    if IS_WINDOWS:
        return Path("offline-runtime/.venv/Scripts/python.exe")
    return Path("offline-runtime/.venv/bin/python")


def subprocess_popen_kwargs() -> dict[str, int]:
    """Prevent child CLI tools from opening console windows when parent is WINDOWS_GUI."""
    if IS_WINDOWS:
        import subprocess

        return {"creationflags": subprocess.CREATE_NO_WINDOW}
    return {}


def ensure_windows_offscreen_fonts(app: object | None = None) -> None:
    """Register standard Windows UI fonts when qoffscreen starts with an empty font DB."""
    if not IS_WINDOWS:
        return
    try:
        from PySide6.QtGui import QFont, QFontDatabase
        from PySide6.QtWidgets import QApplication
    except ImportError:
        return
    instance = app if app is not None else QApplication.instance()
    if instance is None or getattr(instance, "platformName", lambda: "")() != "offscreen":
        return
    families = set(QFontDatabase.families())
    if not families:
        win_root = os.environ.get("SystemRoot") or os.environ.get("WINDIR") or r"C:\Windows"
        fonts_dir = Path(win_root) / "Fonts"
        for filename in (
            "msyh.ttc",
            "msyhbd.ttc",
            "segoeui.ttf",
            "segoeuib.ttf",
            "seguisb.ttf",
            "consola.ttf",
        ):
            candidate = fonts_dir / filename
            if candidate.is_file():
                QFontDatabase.addApplicationFont(str(candidate))
        families = set(QFontDatabase.families())
    for preferred in ("Microsoft YaHei UI", "Segoe UI"):
        if preferred in families:
            if instance.font().family() != preferred:
                instance.setFont(QFont(preferred))
            break


def media_tool_candidates(name: str, *, which_fn=None) -> list[str | None]:
    import shutil

    resolve = which_fn or shutil.which
    found = resolve(name)
    if IS_WINDOWS:
        exe = f"{name}.exe" if not name.lower().endswith(".exe") else name
        candidates: list[str | None] = [found]
        local = os.environ.get("LOCALAPPDATA")
        if local:
            candidates.append(str(Path(local) / "Microsoft" / "WinGet" / "Links" / exe))
        prog = os.environ.get("ProgramFiles", r"C:\Program Files")
        candidates.append(str(Path(prog) / "ffmpeg" / "bin" / exe))
        return candidates
    return [found, f"/opt/homebrew/bin/{name}"]


def tesseract_candidates(*, which_fn=None) -> list[str | None]:
    import shutil

    resolve = which_fn or shutil.which
    found = resolve("tesseract")
    if IS_WINDOWS:
        candidates: list[str | None] = [found]
        prog = os.environ.get("ProgramFiles", r"C:\Program Files")
        prog86 = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
        local = os.environ.get("LOCALAPPDATA")
        candidates.append(str(Path(prog) / "Tesseract-OCR" / "tesseract.exe"))
        candidates.append(str(Path(prog86) / "Tesseract-OCR" / "tesseract.exe"))
        if local:
            candidates.append(str(Path(local) / "Programs" / "Tesseract-OCR" / "tesseract.exe"))
        candidates.append(r"D:\software\tesseract\tesseract.exe")
        return candidates
    return [found, "/opt/homebrew/bin/tesseract", "/usr/local/bin/tesseract"]


if not IS_WINDOWS:
    import fcntl

    def open_regular_readonly(path: Path) -> int:
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
        return os.open(path, flags)

    def open_lock_file(path: Path) -> int:
        flags = os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
        return os.open(path, flags, 0o600)

    def open_exclusive_write(path: Path, mode: int = 0o600) -> int:
        return os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode)

    def try_flock(descriptor: int, *, exclusive: bool) -> None:
        operation = (fcntl.LOCK_EX if exclusive else fcntl.LOCK_SH) | fcntl.LOCK_NB
        fcntl.flock(descriptor, operation)

    def sync_directory(path: Path, *, fsync_fn=None) -> None:
        flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
        descriptor = os.open(path, flags)
        try:
            (fsync_fn or os.fsync)(descriptor)
        finally:
            os.close(descriptor)

    def tighten_directory_permissions(path: Path) -> None:
        flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
        descriptor = os.open(path, flags)
        try:
            os.fchmod(descriptor, 0o700)
        finally:
            os.close(descriptor)

    def set_windows_app_user_model_id(app_id: str = "local.lextide.development") -> None:
        del app_id

    def set_windows_dark_titlebar(hwnd: int, *, dark: bool) -> None:
        del hwnd, dark

    def verify_private_directory(path: Path) -> None:
        import stat

        info = path.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o022:
            raise OSError("Unsafe private directory ownership or permissions")

    def is_pid_alive(pid: int) -> bool:
        if pid <= 0:
            return False
        try:
            os.kill(pid, 0)
            return True
        except ProcessLookupError:
            return False
        except PermissionError:
            return True

    def kill_process_tree(pid: int) -> None:
        import contextlib
        import signal

        if pid <= 0:
            return
        with contextlib.suppress(ProcessLookupError, PermissionError):
            os.kill(pid, signal.SIGKILL)

else:
    import ctypes
    import msvcrt
    from ctypes import wintypes

    _kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

    _GENERIC_READ = 0x80000000
    _GENERIC_WRITE = 0x40000000
    _FILE_SHARE_ALL = 0x00000001 | 0x00000002 | 0x00000004  # READ | WRITE | DELETE
    _CREATE_NEW = 1
    _OPEN_ALWAYS = 4
    _OPEN_EXISTING = 3
    _FILE_ATTRIBUTE_NORMAL = 0x00000080
    _FILE_ATTRIBUTE_DIRECTORY = 0x00000010
    _FILE_ATTRIBUTE_REPARSE_POINT = 0x00000400
    _FILE_FLAG_OPEN_REPARSE_POINT = 0x00200000
    _INVALID_HANDLE_VALUE = wintypes.HANDLE(-1).value
    _FILE_TYPE_DISK = 0x0001

    _LOCKFILE_FAIL_IMMEDIATELY = 0x00000001
    _LOCKFILE_EXCLUSIVE_LOCK = 0x00000002
    _ERROR_LOCK_VIOLATION = 33
    _ERROR_IO_PENDING = 997

    class _BY_HANDLE_FILE_INFORMATION(ctypes.Structure):
        _fields_ = [
            ("dwFileAttributes", wintypes.DWORD),
            ("ftCreationTime", wintypes.FILETIME),
            ("ftLastAccessTime", wintypes.FILETIME),
            ("ftLastWriteTime", wintypes.FILETIME),
            ("dwVolumeSerialNumber", wintypes.DWORD),
            ("nFileSizeHigh", wintypes.DWORD),
            ("nFileSizeLow", wintypes.DWORD),
            ("nNumberOfLinks", wintypes.DWORD),
            ("nFileIndexHigh", wintypes.DWORD),
            ("nFileIndexLow", wintypes.DWORD),
        ]

    class _OVERLAPPED(ctypes.Structure):
        _fields_ = [
            ("Internal", ctypes.c_void_p),
            ("InternalHigh", ctypes.c_void_p),
            ("Offset", wintypes.DWORD),
            ("OffsetHigh", wintypes.DWORD),
            ("hEvent", wintypes.HANDLE),
        ]

    _kernel32.CreateFileW.argtypes = [
        wintypes.LPCWSTR,
        wintypes.DWORD,
        wintypes.DWORD,
        ctypes.c_void_p,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.HANDLE,
    ]
    _kernel32.CreateFileW.restype = wintypes.HANDLE
    _kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    _kernel32.CloseHandle.restype = wintypes.BOOL
    _kernel32.GetFileType.argtypes = [wintypes.HANDLE]
    _kernel32.GetFileType.restype = wintypes.DWORD
    _kernel32.GetFileInformationByHandle.argtypes = [
        wintypes.HANDLE,
        ctypes.POINTER(_BY_HANDLE_FILE_INFORMATION),
    ]
    _kernel32.GetFileInformationByHandle.restype = wintypes.BOOL
    _kernel32.LockFileEx.argtypes = [
        wintypes.HANDLE,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.DWORD,
        ctypes.POINTER(_OVERLAPPED),
    ]
    _kernel32.LockFileEx.restype = wintypes.BOOL

    def _raise_winerror(winerr: int, path: Path) -> None:
        mapping = {
            2: errno.ENOENT,
            3: errno.ENOENT,
            5: errno.EACCES,
            32: errno.EACCES,
            80: errno.EEXIST,
            183: errno.EEXIST,
        }
        err = mapping.get(winerr, errno.EIO)
        raise OSError(err, ctypes.FormatError(winerr), str(path), winerr)

    def _win_open(
        path: Path,
        access: int,
        disposition: int,
        crt_flags: int,
    ) -> int:
        p = Path(path)
        if is_link_or_junction(p):
            raise OSError(errno.ELOOP, "Refusing symlink or junction", str(p))
        if p.is_dir():
            raise OSError(errno.EISDIR, "Is a directory", str(p))
        handle = _kernel32.CreateFileW(
            str(p),
            access,
            _FILE_SHARE_ALL,
            None,
            disposition,
            _FILE_ATTRIBUTE_NORMAL | _FILE_FLAG_OPEN_REPARSE_POINT,
            None,
        )
        if handle is None or handle == _INVALID_HANDLE_VALUE:
            _raise_winerror(ctypes.get_last_error(), p)
        try:
            if _kernel32.GetFileType(handle) != _FILE_TYPE_DISK:
                raise OSError(errno.EINVAL, "Path is not a regular disk file", str(p))
            info = _BY_HANDLE_FILE_INFORMATION()
            if not _kernel32.GetFileInformationByHandle(handle, ctypes.byref(info)):
                _raise_winerror(ctypes.get_last_error(), p)
            if info.dwFileAttributes & _FILE_ATTRIBUTE_REPARSE_POINT:
                raise OSError(errno.ELOOP, "Refusing reparse point", str(p))
            if info.dwFileAttributes & _FILE_ATTRIBUTE_DIRECTORY:
                raise OSError(errno.EISDIR, "Is a directory", str(p))
            fd = msvcrt.open_osfhandle(handle, crt_flags | os.O_BINARY)
        except BaseException:
            _kernel32.CloseHandle(handle)
            raise
        return fd

    def open_regular_readonly(path: Path) -> int:
        return _win_open(path, _GENERIC_READ, _OPEN_EXISTING, os.O_RDONLY)

    def open_lock_file(path: Path) -> int:
        return _win_open(path, _GENERIC_READ | _GENERIC_WRITE, _OPEN_ALWAYS, os.O_RDWR)

    def open_exclusive_write(path: Path, mode: int = 0o600) -> int:
        del mode
        return _win_open(path, _GENERIC_WRITE, _CREATE_NEW, os.O_WRONLY)

    def try_flock(descriptor: int, *, exclusive: bool) -> None:
        handle = msvcrt.get_osfhandle(descriptor)
        flags = _LOCKFILE_FAIL_IMMEDIATELY | (_LOCKFILE_EXCLUSIVE_LOCK if exclusive else 0)
        overlapped = _OVERLAPPED()
        if not _kernel32.LockFileEx(handle, flags, 0, 1, 0, ctypes.byref(overlapped)):
            winerr = ctypes.get_last_error()
            if winerr in (_ERROR_LOCK_VIOLATION, _ERROR_IO_PENDING):
                raise BlockingIOError(errno.EAGAIN, "Resource temporarily unavailable")
            raise OSError(errno.EIO, ctypes.FormatError(winerr), None, winerr)

    def sync_directory(path: Path, *, fsync_fn=None) -> None:
        del fsync_fn
        p = Path(path)
        if is_link_or_junction(p) or not p.is_dir():
            raise OSError(errno.ENOTDIR, "Not a regular directory", str(p))
        # NTFS transaction log atomically journals directory metadata on os.replace().

    def tighten_directory_permissions(path: Path) -> None:
        p = Path(path)
        if is_link_or_junction(p) or not p.is_dir():
            raise OSError(errno.ENOTDIR, "Not a regular directory", str(p))

    def verify_private_directory(path: Path) -> None:
        import stat

        p = Path(path)
        info = p.lstat()
        if is_link_or_junction(p) or not stat.S_ISDIR(info.st_mode):
            raise OSError(errno.ENOTDIR, "Not a regular private directory", str(p))

    _SYNCHRONIZE = 0x00100000
    _WAIT_TIMEOUT = 0x00000102
    _kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    _kernel32.OpenProcess.restype = wintypes.HANDLE
    _kernel32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    _kernel32.WaitForSingleObject.restype = wintypes.DWORD

    def is_pid_alive(pid: int) -> bool:
        if pid <= 0:
            return False
        handle = _kernel32.OpenProcess(_SYNCHRONIZE, False, pid)
        if not handle:
            return ctypes.get_last_error() == 5  # ERROR_ACCESS_DENIED => process exists
        try:
            return _kernel32.WaitForSingleObject(handle, 0) == _WAIT_TIMEOUT
        finally:
            _kernel32.CloseHandle(handle)

    _PROCESS_TERMINATE = 0x0001
    _TH32CS_SNAPPROCESS = 0x00000002

    class _PROCESSENTRY32W(ctypes.Structure):
        _fields_ = [
            ("dwSize", wintypes.DWORD),
            ("cntUsage", wintypes.DWORD),
            ("th32ProcessID", wintypes.DWORD),
            ("th32DefaultHeapID", ctypes.c_size_t),
            ("th32ModuleID", wintypes.DWORD),
            ("cntThreads", wintypes.DWORD),
            ("th32ParentProcessID", wintypes.DWORD),
            ("pcPriClassBase", wintypes.LONG),
            ("dwFlags", wintypes.DWORD),
            ("szExeFile", wintypes.WCHAR * 260),
        ]

    _kernel32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    _kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    _kernel32.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(_PROCESSENTRY32W)]
    _kernel32.Process32FirstW.restype = wintypes.BOOL
    _kernel32.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(_PROCESSENTRY32W)]
    _kernel32.Process32NextW.restype = wintypes.BOOL
    _kernel32.TerminateProcess.argtypes = [wintypes.HANDLE, wintypes.UINT]
    _kernel32.TerminateProcess.restype = wintypes.BOOL

    def kill_process_tree(pid: int) -> None:
        if pid <= 0:
            return
        children_by_parent: dict[int, list[int]] = {}
        snap = _kernel32.CreateToolhelp32Snapshot(_TH32CS_SNAPPROCESS, 0)
        if snap and snap != _INVALID_HANDLE_VALUE:
            try:
                entry = _PROCESSENTRY32W()
                entry.dwSize = ctypes.sizeof(_PROCESSENTRY32W)
                ok = _kernel32.Process32FirstW(snap, ctypes.byref(entry))
                while ok:
                    children_by_parent.setdefault(int(entry.th32ParentProcessID), []).append(
                        int(entry.th32ProcessID)
                    )
                    ok = _kernel32.Process32NextW(snap, ctypes.byref(entry))
            finally:
                _kernel32.CloseHandle(snap)
        targets: list[int] = []
        stack = [pid]
        seen: set[int] = set()
        while stack:
            current = stack.pop()
            if current in seen:
                continue
            seen.add(current)
            targets.append(current)
            stack.extend(children_by_parent.get(current, ()))
        for target_pid in reversed(targets):
            handle = _kernel32.OpenProcess(_PROCESS_TERMINATE | _SYNCHRONIZE, False, target_pid)
            if handle:
                try:
                    _kernel32.TerminateProcess(handle, 1)
                    _kernel32.WaitForSingleObject(handle, 2000)
                finally:
                    _kernel32.CloseHandle(handle)

    def set_windows_app_user_model_id(app_id: str = "local.lextide.development") -> None:
        import contextlib

        with contextlib.suppress(OSError, AttributeError):
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(app_id)

    def set_windows_dark_titlebar(hwnd: int, *, dark: bool) -> None:
        import contextlib

        if not hwnd:
            return
        with contextlib.suppress(OSError, AttributeError):
            value = ctypes.c_int(1 if dark else 0)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                wintypes.HWND(int(hwnd)),
                20,  # DWMWA_USE_IMMERSIVE_DARK_MODE
                ctypes.byref(value),
                ctypes.sizeof(value),
            )
