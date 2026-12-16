"""G3 process lifetime guard: parent EOF kills and reaps the entire child session.

The supervisor loads no model. It polls a private parent pipe while the accepted
worker runs in its own process group (or Win32 Job Object on Windows), so hard
termination of the CLI cannot leave a native inference call running indefinitely.
This is a lifetime guard, not a sandbox.
"""

from __future__ import annotations

import asyncio
import contextlib
import os
import signal
import subprocess
import sys
import threading

from .._platform import subprocess_popen_kwargs
from ..runtime import is_frozen


async def run_supervised(arguments: list[str], *, env: dict | None = None) -> int:
    """Run a private command and wait for cleanup on cancellation.

    stdin is a liveness pipe only; no input text or output travels through it.
    The supervisor uses the caller's Python and standard library, while the
    command retains its chosen executable (including the isolated Kokoro venv).
    """
    prefix = ["--supervise"] if is_frozen() else ["-B", "-m", "lextide.longform.process"]
    process = await asyncio.create_subprocess_exec(
        sys.executable,
        *prefix,
        str(os.getpid()),
        *arguments,
        env=env,
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.DEVNULL,
        stderr=asyncio.subprocess.DEVNULL,
        **subprocess_popen_kwargs(),
    )
    try:
        return await process.wait()
    except BaseException:
        # Do not immediately SIGKILL the supervisor: it must reap its child.
        if process.stdin is not None:
            process.stdin.close()
        try:
            async with asyncio.timeout(5):
                await asyncio.shield(process.wait())
        except (TimeoutError, asyncio.CancelledError):
            # SIGTERM is handled by the supervisor as another cleanup request.
            with contextlib.suppress(ProcessLookupError):
                process.terminate()
            await asyncio.shield(process.wait())
        raise
    finally:
        if process.stdin is not None:
            process.stdin.close()


def _main_windows(parent_pid: int, command: list[str]) -> int:
    import ctypes
    from ctypes import wintypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

    SYNCHRONIZE = 0x00100000
    JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x00002000
    JobObjectExtendedLimitInformation = 9
    WAIT_OBJECT_0 = 0

    class IO_COUNTERS(ctypes.Structure):
        _fields_ = [
            ("ReadOperationCount", ctypes.c_ulonglong),
            ("WriteOperationCount", ctypes.c_ulonglong),
            ("OtherOperationCount", ctypes.c_ulonglong),
            ("ReadTransferCount", ctypes.c_ulonglong),
            ("WriteTransferCount", ctypes.c_ulonglong),
            ("OtherTransferCount", ctypes.c_ulonglong),
        ]

    class JOBOBJECT_BASIC_LIMIT_INFORMATION(ctypes.Structure):
        _fields_ = [
            ("PerProcessUserTimeLimit", ctypes.c_longlong),
            ("PerJobUserTimeLimit", ctypes.c_longlong),
            ("LimitFlags", wintypes.DWORD),
            ("MinimumWorkingSetSize", ctypes.c_size_t),
            ("MaximumWorkingSetSize", ctypes.c_size_t),
            ("ActiveProcessLimit", wintypes.DWORD),
            ("Affinity", ctypes.c_size_t),
            ("PriorityClass", wintypes.DWORD),
            ("SchedulingClass", wintypes.DWORD),
        ]

    class JOBOBJECT_EXTENDED_LIMIT_INFORMATION(ctypes.Structure):
        _fields_ = [
            ("BasicLimitInformation", JOBOBJECT_BASIC_LIMIT_INFORMATION),
            ("IoInfo", IO_COUNTERS),
            ("ProcessMemoryLimit", ctypes.c_size_t),
            ("JobMemoryLimit", ctypes.c_size_t),
            ("PeakProcessMemoryUsed", ctypes.c_size_t),
            ("PeakJobMemoryUsed", ctypes.c_size_t),
        ]

    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    kernel32.WaitForSingleObject.restype = wintypes.DWORD
    kernel32.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
    kernel32.CreateJobObjectW.restype = wintypes.HANDLE
    kernel32.SetInformationJobObject.argtypes = [
        wintypes.HANDLE,
        ctypes.c_int,
        ctypes.c_void_p,
        wintypes.DWORD,
    ]
    kernel32.SetInformationJobObject.restype = wintypes.BOOL
    kernel32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    kernel32.AssignProcessToJobObject.restype = wintypes.BOOL
    kernel32.TerminateJobObject.argtypes = [wintypes.HANDLE, wintypes.UINT]
    kernel32.TerminateJobObject.restype = wintypes.BOOL
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel32.CloseHandle.restype = wintypes.BOOL

    TH32CS_SNAPPROCESS = 0x00000002

    class PROCESSENTRY32W(ctypes.Structure):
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

    kernel32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    kernel32.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
    kernel32.Process32FirstW.restype = wintypes.BOOL
    kernel32.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
    kernel32.Process32NextW.restype = wintypes.BOOL

    def _ppid_of(target_pid: int) -> int:
        snap = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
        if not snap or snap == wintypes.HANDLE(-1).value:
            return -1
        try:
            entry = PROCESSENTRY32W()
            entry.dwSize = ctypes.sizeof(PROCESSENTRY32W)
            ok = kernel32.Process32FirstW(snap, ctypes.byref(entry))
            while ok:
                if entry.th32ProcessID == target_pid:
                    return int(entry.th32ParentProcessID)
                ok = kernel32.Process32NextW(snap, ctypes.byref(entry))
            return -1
        finally:
            kernel32.CloseHandle(snap)

    direct_ppid = os.getppid()
    # Account for CPython Windows venvlauncher.exe trampoline (parent -> venvlauncher -> python).
    if parent_pid <= 0 or (direct_ppid != parent_pid and _ppid_of(direct_ppid) != parent_pid):
        return 2
    parent_handle = kernel32.OpenProcess(SYNCHRONIZE, False, parent_pid)
    if not parent_handle:
        return 2

    job = kernel32.CreateJobObjectW(None, None)
    if not job:
        kernel32.CloseHandle(parent_handle)
        return 2

    info = JOBOBJECT_EXTENDED_LIMIT_INFORMATION()
    info.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    if not kernel32.SetInformationJobObject(
        job, JobObjectExtendedLimitInformation, ctypes.byref(info), ctypes.sizeof(info)
    ):
        kernel32.CloseHandle(job)
        kernel32.CloseHandle(parent_handle)
        return 2

    stop_event = threading.Event()

    def stop(_signal, _frame):
        stop_event.set()

    for sig_name in ("SIGTERM", "SIGINT", "SIGBREAK"):
        sig = getattr(signal, sig_name, None)
        if sig is not None:
            signal.signal(sig, stop)

    def watch_stdin():
        try:
            fd = sys.stdin.fileno()
            while not stop_event.is_set():
                if not os.read(fd, 1):
                    break
        except OSError:
            pass
        stop_event.set()

    threading.Thread(target=watch_stdin, daemon=True).start()

    child = None
    try:
        try:
            child = subprocess.Popen(
                command,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW,
            )
        except OSError:
            return 2

        if not kernel32.AssignProcessToJobObject(job, wintypes.HANDLE(int(child._handle))):
            child.kill()
            child.wait()
            return 2

        while child.poll() is None:
            if stop_event.wait(0.05):
                break
            if kernel32.WaitForSingleObject(parent_handle, 0) == WAIT_OBJECT_0:
                break

        if child.poll() is None:
            kernel32.TerminateJobObject(job, 1)
        return child.wait()
    finally:
        kernel32.TerminateJobObject(job, 1)
        kernel32.CloseHandle(job)
        kernel32.CloseHandle(parent_handle)
        if child is not None:
            with contextlib.suppress(OSError):
                child.wait(timeout=2)


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) < 2:
        return 2
    try:
        parent_pid = int(args[0])
    except ValueError:
        return 2
    if sys.platform == "win32":
        return _main_windows(parent_pid, args[1:])
    else:
        import select

        if parent_pid <= 1 or os.getppid() != parent_pid:
            return 2
        stopping = False

        def stop(_signal, _frame):
            nonlocal stopping
            stopping = True

        signal.signal(signal.SIGTERM, stop)
        signal.signal(signal.SIGINT, stop)
        try:
            child = subprocess.Popen(
                args[1:],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
        except OSError:
            return 2
        try:
            while child.poll() is None:
                if stopping or os.getppid() != parent_pid:
                    break
                readable, _, _ = select.select([sys.stdin.fileno()], [], [], 0.05)
                if readable and not os.read(sys.stdin.fileno(), 1):
                    break
            if child.poll() is None:
                with contextlib.suppress(ProcessLookupError):
                    os.killpg(child.pid, signal.SIGKILL)
            return child.wait()
        finally:
            # Also stop descendants if the direct command exited before its children.
            with contextlib.suppress(ProcessLookupError):
                os.killpg(child.pid, signal.SIGKILL)
            child.wait()


if __name__ == "__main__":
    raise SystemExit(main())
