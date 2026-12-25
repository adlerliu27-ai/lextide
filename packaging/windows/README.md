# Lextide for Windows x64 · native shell & portable packaging

This directory contains the native Windows 11 x64 packaging specification, launcher, preflight verifier and installation guides for Lextide `0.12.0`.

- **OS shell boundary (`src/lextide/_platform.py`)**: Win32 `LockFileEx` shared/exclusive non-blocking file locks, `CreateFileW` (`FILE_FLAG_OPEN_REPARSE_POINT` + binary CRT descriptors) reparse-point & junction protection, Win32 Job Object (`JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE`) supervisor & child process-tree reaping, graceful `.cancel` sentinel + `SIGBREAK` worker cancellation, Windows 11 `AppUserModelID`, DWM immersive dark titlebar, automatic `QT_QPA_PLATFORM=offscreen` proportional Windows system font registration, `%LOCALAPPDATA%\Lextide` storage layout and local **Tesseract** (`eng` + `chi_sim`) OCR.
- **Frozen core & Carbon UI**: Reused directly from macOS `0.12.0` (`r2`), including the 7 listening speeds (`0.75×` · `0.8×` · `0.9×` · `1×` · `1.25×` · `1.5×` · `2×`) and responsive 1/2-column Settings workspace with non-overlay scrollbar gutter compensation, without rewriting business logic, online consent gates, G11 Edge request coordination or media/subtitle verification.

```text
WINDOWS_IMPLEMENTATION_OWNER = ANTIGRAVITY
WINDOWS_DEVELOPMENT_PLATFORM = WINDOWS_11_X64
WINDOWS_PACKAGING_STATUS = PORTABLE_QA_VERIFIED
WINDOWS_OCR_PROVIDER = TESSERACT_LOCAL_ONLY
```

## Reproduce in a clean Windows x64 checkout

Use Windows PowerShell, Git, `uv` and CPython 3.13 x64 from the repository root. The GitHub Actions workflow `Windows x64 packaging preflight (internal)` runs only on manual dispatch with read-only repository permissions and never uploads artifacts.

```powershell
uv sync --locked --python 3.13 --extra desktop --group dev --group bundle
if ($LASTEXITCODE) { throw "Locked install failed" }
uv run --offline --no-sync python -m pytest -o addopts= -p no:cacheprovider -q packaging/windows/test_packaging.py
if ($LASTEXITCODE) { throw "Packaging tests failed" }
uv run --offline --no-sync python packaging/windows/portable.py check
if ($LASTEXITCODE) { throw "Review the listed Windows port blockers" }
```

To build the verified onedir bundle, inventory, checksums and portable ZIP into a new directory (or via `python scripts/build_windows.py`):

```powershell
$out = Join-Path $env:TEMP ("lextide-" + [guid]::NewGuid())
uv run --offline --no-sync python packaging/windows/portable.py build --output $out
if ($LASTEXITCODE) { throw "Build or smoke test failed" }
Get-FileHash -Algorithm SHA256 (Join-Path $out "Lextide-*-Windows-x64-portable.zip")
```

The onedir build embeds Win32 PE version metadata and `Lextide.ico`, uses `console=False` (`WINDOWS_GUI` subsystem) with `CREATE_NO_WINDOW` child tool execution so Windows 11 Explorer / ConPTY never opens a black Windows Terminal window while piped `--cli`, `--desktop-worker` and `--supervise` invocations retain UTF-8 stdio, stages third-party notices and `Read Me/` bilingual installation instructions, and smoke-tests `--cli --version`, `--cli engines`, `--cli preview` and `--desktop-worker` in an isolated `%LOCALAPPDATA%` sandbox.

## External dependencies on Windows

- **FFmpeg & ffprobe**: Add the directory containing `ffmpeg.exe` and `ffprobe.exe` to `PATH` (or configure in Lextide Settings).
- **Tesseract OCR**: Set `LEXTIDE_TESSERACT` (or install to `C:\Program Files\Tesseract-OCR\tesseract.exe` / `PATH`) with `eng.traineddata` and `chi_sim.traineddata`. Apple Vision is macOS-only and hidden on Windows.
  ```powershell
  uv run --offline --no-sync python packaging/windows/portable.py tools
  ```
- **Optional Kokoro offline TTS**: Kept outside the main portable archive. Point `LEXTIDE_OFFLINE_PYTHON` to the isolated Python 3.13 `offline-runtime` interpreter (`Scripts\python.exe`) and install models with `lextide models install --allow-download`.

## 中文说明

本目录提供 Lextide `0.12.0` 的 Windows 11 x64 原生壳层打包规格、启动器、静态预检与中英文安装说明。所有核心业务逻辑、在线授权门禁、G11 跨进程限流协调、音频/字幕完整性校验及 Carbon 界面与 macOS 版保持一致；底层通过 `src/lextide/_platform.py` 适配 Win32 `LockFileEx` 文件锁、重解析点/目录联接防护、Win32 Job Object 进程树回收与 `%LOCALAPPDATA%\Lextide` 数据目录，图片识别在 Windows 上仅展示并使用成熟的本地 Tesseract（`eng` + `chi_sim`）。

解压验证版 ZIP 前请先使用 `Get-FileHash -Algorithm SHA256` 校验哈希，保持 `Lextide.exe` 与 `_internal` 同级存放。卸载时退出全部进程后仅移除解压出的程序目录，`%LOCALAPPDATA%\Lextide` 及用户输出目录的数据会安全保留。
