# Lextide for Windows x64 · internal packaging checks

**No Windows download is available for 0.11.0.** The frozen product imports Unix-only file locking from both the GUI and the worker. The preflight intentionally stops before PyInstaller runs. Do not replace a failed gate with a no-op lock, skip the worker or ship a ZIP produced by running the spec directly.

## Reproduce in a fresh Windows x64 checkout

Use PowerShell, Git, uv 0.12.5 and CPython 3.13 x64. Run from the repository root. The workflow `Windows x64 packaging preflight (internal)` runs only on manual dispatch with read-only repository permissions. It does not publish artifacts.

```powershell
uv sync --locked --python 3.13 --extra desktop --group dev --group bundle
if ($LASTEXITCODE) { throw "Locked install failed" }
uv run --offline --no-sync python -m pytest -o addopts= -p no:cacheprovider -q packaging/windows/test_packaging.py
if ($LASTEXITCODE) { throw "Packaging tests failed" }
uv run --offline --no-sync python packaging/windows/portable.py check
if ($LASTEXITCODE) { throw "Review the listed Windows port blockers" }
```

Exit 2 from the preflight records blockers. Review each code location after a separately approved port. In particular, verify exclusive file locks, reparse-point protection, cancellation of child process trees and restricted access to temporary files. Apple Vision must be unavailable in the UI on Windows.

After the gate passes, build from the same clean checkout with a new output directory.

```powershell
$out = Join-Path $env:TEMP ("lextide-" + [guid]::NewGuid())
uv run --offline --no-sync python packaging/windows/portable.py build --output $out
if ($LASTEXITCODE) { throw "Build or smoke test failed" }
Get-FileHash -Algorithm SHA256 (Join-Path $out "Lextide-*-Windows-x64-portable.zip")
```

The onedir build keeps worker JSON on stdout. It checks the Windows Qt platform plugin, CLI version and isolated empty history request. Inspect the archive and all bundled dependencies, including Qt Multimedia DLLs and notices, before any redistribution. A passing build alone does not authorize release.

## External dependencies for a future QA machine

Use approved x64 builds with verified origins. The build does not fetch tools, voices or models. Add the trusted directory containing both `ffmpeg.exe` and `ffprobe.exe` to the current process PATH. Qt Multimedia libraries do not provide these CLI programs. Set `LEXTIDE_TESSERACT` to the absolute path of the trusted `tesseract.exe`. If required by the installation, set `TESSDATA_PREFIX` to the data directory containing `eng.traineddata` and `chi_sim.traineddata`. The optional probe executes these three tools and checks both language IDs.

```powershell
uv run --offline --no-sync python packaging/windows/portable.py tools
```

Keep the optional Kokoro runtime separate. Its own lock, Windows DLL loading, eSpeak and model distribution rights need independent review. Only after that review, point `LEXTIDE_OFFLINE_PYTHON` to its absolute `Scripts\python.exe` path. The main bundle excludes these components. Keep Edge opt-in and test without sending user text.

## Portable QA installation and removal

When a verified QA archive exists, compare its SHA-256 with the supplied manifest. Extract the entire archive into a fresh user-writable directory. Keep `Lextide.exe` and `_internal` together. Launch only in an isolated test account. Check the application identity, Chinese paths, both UI languages, OCR review, playback, subtitles, cancellation and recovery before approval. Do not disable system protections.

Close the app and its workers before removing only the extracted program folder. Keep settings, models and cache under `%LOCALAPPDATA%\Lextide` and all user-selected output directories. Back up user data separately.

## 中文说明

当前没有可下载的 Windows 客户端。现有 GUI 和后台任务依赖 Unix 文件锁，预检会阻止打包。上方 PowerShell 命令只用于隔离工程验证。Tesseract 需要英文和简体中文语言数据，FFmpeg 与 ffprobe 需单独核准。Apple Vision 不适用于 Windows。主包不包含 Kokoro 独立运行环境、模型或音色资源。

以后收到独立验收通过的测试 ZIP 后，先比对 SHA-256，再完整解压到新的用户可写目录，保留 `_internal`，在隔离测试账户启动 `Lextide.exe`。卸载时先退出所有进程，只移除解压出的程序目录，保留 `%LOCALAPPDATA%\Lextide` 和自行选择的任务、音频及字幕目录。请勿关闭系统安全保护。
