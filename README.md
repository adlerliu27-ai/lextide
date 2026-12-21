# Lextide <img src="src/lextide/desktop/assets/brand/lextide-symbol-editable.svg" width="64" height="64" alt="Lextide logo" />

**A text-to-speech and listening studio for English practice.**

Turn a document, a screenshot or a passage into speech with sentence-level subtitles. Review the text in Studio, then follow the recording in Listen or replay a sentence at your own pace.

**v0.12.0** · Apple silicon (arm64) · Early Access · [MIT source code](LICENSE)

**[Download for macOS](https://github.com/adlerliu27-ai/lextide/releases/download/v0.12.0/Lextide-0.12.0-macOS-arm64.dmg)**　·　[Release Notes](https://github.com/adlerliu27-ai/lextide/releases/tag/v0.12.0)　·　[Source & Learning Guides](#source-and-learning-guides)

[中文安装说明](docs/distribution/INSTALL_ZH.txt) · [中文 Python 教程](docs/LEARNING_GUIDE_ZH.md) · [Windows x64 downloads](https://github.com/adlerliu27-ai/lextide/releases/tag/v0.12.0)

> **Before opening the DMG** · This build is ad-hoc signed and unnotarized. Use the [current checksums](https://github.com/adlerliu27-ai/lextide/releases/download/v0.12.0/SHA256SUMS). The packaged installation notes quote an older checksum. [See the corrections](docs/distribution/RELEASE_NOTES.md).

把英文文档、截图或段落变成可以逐句跟读的音频。先核对正文，再选用本地 Kokoro 或经你逐次授权的在线 Edge 语音。**请用发布页的 SHA256SUMS 核对下载文件**，安装包附带的旧校验值有误。

## Unreleased changes

These changes are available when you run the development source. The v0.12.0 installers and source ZIP remain unchanged.

- **Responsive Settings.** The Settings page switches between one and two columns as you resize the window. Long path fields get their own row when space is tight. Cards adjust to their contents and stay aligned with the save controls.
- **More playback speeds.** Listen now offers 0.75×, **0.8×**, **0.9×**, 1× (default), 1.25×, 1.5×, and 2×. For English listening and pronunciation practice, try shadowing a sentence at 0.8×, then move up to 0.9× and normal speed. Playback speed is independent of the speaking rate in Studio. Subtitles stay in sync, and the original audio and subtitle files stay intact.

开发源码中的设置页会随窗口宽度切换单栏和双栏。听读新增 0.8× 和 0.9×，方便逐步提速跟读。默认仍为 1×，播放倍率不影响合成语速或原始音频、字幕文件。**这些更新尚未包含在 v0.12.0 下载中。**

## What’s new in v0.12.0

- **More reliable online reading.** Requests sharing a coordination directory use bounded retries and a shared cooldown after rate limits. A 403 stops the request.
- **Better paragraph breaks.** Semantic chunking v2 keeps a question together with its answer when they fit. On a 50-pair benchmark, split pairs fell from four to zero. Older tasks retain their original plan.
- **Safer recovery.** Audio and subtitle checks reject incomplete responses before caching. Retry a failed chunk, reuse verified audio and export MP3 and SRT together through the atomic export workflow.
- **Clearer storage errors.** If a task or cache path includes a symbolic link, Lextide suggests a physical directory.

## Studio & Listen

| Studio · prepare the passage | Listen · follow the recording |
| --- | --- |
| ![Studio with the source text, editable reading draft, voice and rate](docs/images/carbon/studio.png) | ![Listen with a timestamp column and English and Chinese subtitles aligned beneath one another](docs/images/carbon/listen.png) |

<details>
<summary>More screenshots: OCR review, Focus View, Overview and dark mode</summary>

| Review OCR beside the original image | Read in Focus View |
| --- | --- |
| ![Original image beside the editable OCR text](docs/images/carbon/ocr-review.png) | ![Listen in Focus View with the transcript and playback controls](docs/images/carbon/focus.png) |
| **Overview** | **Overview in Simplified Chinese, dark mode** |
| ![Overview with recent sessions](docs/images/carbon/overview.png) | ![Overview in Simplified Chinese using the dark theme](docs/images/carbon/overview-zh-dark.png) |

</details>

[Earlier interface screenshots](docs/images/)

## What it does

1. **Prepare the text.** Paste a passage or import TXT, Markdown, DOCX or a PDF with a text layer. For a PNG, JPEG or clipboard image, run OCR locally and check the result. **English Only** prepares an editable preview from bilingual material and keeps the original. Ambiguous passages remain available for manual review.
2. **Choose a voice and generate.** Studio shows the resolved engine, voice and speaking rate, including in Auto mode. Available American voices include Guy and Aria on Edge, and Michael and Heart on Kokoro. Long jobs support pause, cancel and resume. A failed offline run never switches to online synthesis.
3. **Listen sentence by sentence.** Play the local MP3 with its timed transcript. Click a sentence to seek, press Space to play or pause, or use Cmd+Shift+F for Focus View. Import an existing Chinese TXT or SRT to add a second line under each English cue. Edits to the Chinese text leave the English SRT and audio intact.

## Install on macOS

Apple silicon · macOS 26.0 minimum declared · tested on 27.2.1, with a launch check on 27.3. Testing on 26.0 is still outstanding. The app has no Developer ID signature or Apple notarization. Gatekeeper may block it.

1. In the folder containing the download, run `shasum -a 256 Lextide-0.12.0-macOS-arm64.dmg`.
2. Compare all 64 characters with `539a36804b62e9b890f1327f5bfd567ab4cb895369ae8c2249f2a14487edd3a8`. Stop if anything differs.
3. Open the disk image, copy Lextide to Applications and eject the image. Keep any existing copy until you have a backup. If macOS blocks launch, follow the [installation guide](docs/distribution/INSTALL_EN.txt). Keep Gatekeeper enabled.

| To use | Install separately |
| --- | --- |
| MP3 export and verification | FFmpeg and ffprobe command-line tools |
| Local image OCR | Tesseract and language data, or use Apple Vision on macOS |
| Offline voices | Kokoro runtime, model and voice files |

The app opens without a separate Python installation. Edge needs a network connection and approval for each run. The [Windows release](https://github.com/adlerliu27-ai/lextide/releases/tag/v0.12.0) has its own installation instructions and build commit.

## Source and learning guides

[Download the macOS build source](https://github.com/adlerliu27-ai/lextide/releases/download/v0.12.0/Lextide-0.12.0-source.zip) · [English Python guide](docs/LEARNING_GUIDE_EN.md) · [中文 Python 教程](docs/LEARNING_GUIDE_ZH.md) · [Repository guide](#repository-guide)

The [v0.12.0 tag](https://github.com/adlerliu27-ai/lextide/tree/v0.12.0) matches the macOS app. Its version test still expects 0.11.0. [The test fix](https://github.com/adlerliu27-ai/lextide/commit/9a9c537bfc48aa3f2533619d13ee70105c38a93e) and Windows support landed later on `main`.

## Run from source on macOS

Install Python **3.12–3.14**, [uv](https://docs.astral.sh/uv/getting-started/installation/) and FFmpeg/ffprobe using your preferred trusted source. Python 3.13 is a useful choice if you also plan to install Kokoro's separate runtime. No administrator permissions are requested by Lextide.

From a local copy of this source directory:

```bash
uv sync --frozen --extra desktop --group dev
.venv/bin/lextide gui
```

The GUI uses `~/Library/Application Support/Lextide/desktop`. For an isolated trial:

```bash
.venv/bin/lextide gui --data-dir "$PWD/.artifacts/my-trial"
```

<details>
<summary>Studio, OCR, subtitles, voice setup and command-line examples</summary>

`--data-dir` selects a different local workspace, including its preferences, Library roots and Chinese subtitle attachments. An isolated trial may therefore show an empty Library; it does not delete exports in the normal workspace. Use the original data directory or choose the existing export folder in Library. This explains the workspace difference recorded as `OBS-G7-4`.

In Settings, select the actual FFmpeg and ffprobe executables if discovery cannot find them. Lextide does not install system packages or assume Homebrew paths. Qt Multimedia supplies the player; synthesis and integrity checks also require external FFmpeg/ffprobe.

### Language, text size and preparation

1. **Settings → Language / 语言 → English or 简体中文.** Your selection takes effect immediately and is saved automatically. Use **Save Settings** for changes to tool paths.
2. **Listen → Text size** is a non-editable dropdown, default 18 px. Selection applies immediately and is saved automatically; it only changes the display.
3. **Studio → Text Processing:** select **English Only / 仅英文** to preview the English extracted from the source. You can generate directly from that preview or apply it to the reading draft. Reapplying over manual edits asks for confirmation; the original remains available.
4. Check the visible **Reading text / 朗读文本**, voice and rate, then click **Generate Audio**. A ready Kokoro run starts locally. For Edge, review the exact text and settings in the online confirmation dialog and approve that run. If normalization changes the draft, review the updated text and click Generate again.

See [text preparation rules and limits](docs/TEXT_PREPARATION.md). The enhanced rules can remove clear translations adjacent to completed English sentences or separated by `|` / `：`, including repeated names and numbers inside those translations. They do not delete an entire mixed line solely because its Chinese-character ratio is high. Ambiguous mixed text, Chinese names that belong inside English sentences, unfamiliar scripts and uncertain OCR breaks require manual review. A Chinese-only document does not produce invented English; an empty result cannot synthesize. The GUI and submission boundary check the final draft before starting: retained Chinese must be edited before an English voice or English Only request can run. The check does not silently change approved text or use a global Chinese ban for other-language voices.

### Local image OCR

In Studio, choose **Import file**, select a PNG, JPG or JPEG, select the languages visible in the image and click **Recognize locally**. Tesseract is the default. Install the executable and local `eng` and `chi_sim` language data separately. For a nonstandard executable, set `LEXTIDE_TESSERACT` to its absolute path before starting the app. English mode requires `eng`. Both Chinese modes use `chi_sim+eng` for Chinese text containing numbers and names.

Check the extracted original and edit the reading draft before generation. English Only can prepare a local English preview. Recognition leaves the original image on disk. Using Edge with the resulting reading text requires separate approval.

The tested layout is clear horizontal single-column print. Mixed-language text can lose or misread a line, especially in columns or rotated images. The language check detects a completely missing expected script. Review each line against the image. [Chinese OCR baseline](docs/g10/OCR_BASELINE.md)

Apple Vision is an optional local provider on macOS. Its Python worker checks supported languages during recognition. If a mixed request can only run in English, review the partial result or retry with a provider that supports both languages. A Chinese-only request cannot silently switch to English.

### Existing Chinese subtitles

1. Open an existing verified export in **Listen**. The subtitle display starts as **English Only**; **English + Chinese** is saved independently of the interface language and theme.
2. Import a Chinese **SRT** whose cue numbers, cue count and every timestamp exactly match the English SRT, or a UTF-8 **TXT** with one non-empty line per English cue. TXT line count establishes an order only: **manually check that each line translates the corresponding English cue**.
3. Review the complete English/Chinese mapping and explicitly confirm before saving. Cancel leaves the current translation unchanged. Use the per-cue editor to correct or add Chinese for one cue. It rejects blank text; other cues may remain untranslated.
4. In bilingual mode, English remains visible for every cue. A missing Chinese translation does not interrupt playback. Both languages use the English cue's existing timing, seek, highlight and follow behavior.

Chinese text is stored under the desktop data directory's `translations/`, bound to the exact English SRT SHA-256 and cue identities. Changing the English SRT invalidates that attachment; it must not silently reuse a translation from another version. This feature does not generate, upload or automatically translate text. See the [Chinese subtitle guide and format rules](docs/BILINGUAL_SUBTITLES.md).

### Online and offline engines

| | Edge Online | Kokoro Offline |
|---|---|---|
| CLI default voice / rate | `en-US-GuyNeural` / `-4%` | `af_heart` / `-4%` |
| Network | The approved speech text and voice parameters are sent to Microsoft Edge TTS | Inference runs without text upload |
| Setup | Base dependencies + FFmpeg | Separate Python 3.13 environment, model, voices + FFmpeg |
| Availability | Depends on the remote service; no service guarantee | Depends on installed local runtime/models |
| Failure | Clear failure; valid completed chunks can be resumed | No automatic online fallback |

**Auto** is a third, explicit selection. It checks Edge connectivity through a voice-catalogue request that contains no document text. A successful check does not guarantee synthesis availability. Auto selects Edge when the check and local prerequisites succeed; otherwise it may select an already-ready Kokoro. In Studio, choose an American male or female voice. Recommended maps to Guy or Aria on Edge and Michael or Heart on Kokoro when available. Check the engine and voice ID before Generate. A specific voice selection stays pinned until you choose another voice or return to Recommended. Once synthesis starts, errors never trigger an automatic switch to another engine. Explicit Edge and Kokoro selections keep their existing meaning.

Kokoro installation is optional. Use an existing Python 3.13 interpreter; if absent, install it explicitly first:

```bash
UV_PYTHON_DOWNLOADS=never uv sync --project offline-runtime --frozen --python python3.13
.venv/bin/lextide models status --model-dir .models
# Explicitly authorize model download after reviewing the displayed sources and sizes:
.venv/bin/lextide models install --model-dir .models --allow-download --retries 2
.venv/bin/lextide models verify --model-dir .models
```

Then select the model root and `offline-runtime/.venv/bin/python` in Settings (use absolute paths through the file chooser). The base app does not include the offline model/runtime. Existing model directories can be reused. Model/voice identities and SHA-256 are pinned in [`model_catalog.py`](src/lextide/model_catalog.py). Kokoro output is **not byte-for-byte deterministic**: request cache keys and actual audio hashes have different roles.

## CLI examples

The old `tts-studio` alias remains available. CLI output and persisted diagnostic codes are stable; GUI language only affects the GUI.

```bash
.venv/bin/lextide --help
.venv/bin/lextide --version
.venv/bin/lextide preview --text "A quiet room helps me focus."

# Preview/review the printed text, then type YES in an interactive terminal:
.venv/bin/lextide synthesize --text "A quiet room helps me focus." \
  --out-dir .artifacts/short --allow-online

.venv/bin/lextide long --engine kokoro --input examples/long_english.txt --preview
.venv/bin/lextide long --engine kokoro --input examples/long_english.txt \
  --out-dir .artifacts/jobs --cache-dir .artifacts/chunks --model-dir .models \
  --offline-python "$PWD/offline-runtime/.venv/bin/python" --timeout 300

# Substitute a real task/job path printed by the command:
.venv/bin/lextide tasks status /path/to/task-ID
.venv/bin/lextide tasks resume /path/to/task-ID --allow-online
.venv/bin/lextide verify /path/to/task-ID/exports/job-ID
```

Use Ctrl-C for safe pause; `tasks cancel` persists a cancellation request. Resuming online tasks requires **fresh** online permission and text review. GUI text preparation is optional and does not silently alter CLI input. Use `--help` on a subcommand for supported limits and options.

</details>

<details>
<summary>Build a development app, run tests and explore the code</summary>

## Development bundle

```bash
uv sync --frozen --extra desktop --group dev --group bundle
.venv/bin/python scripts/build_macos.py --output "$PWD/.artifacts/build-0.12.0"
open "$PWD/.artifacts/build-0.12.0/dist/Lextide.app"
```

The output directory must be new. The builder records the commit, source hashes, bundle inventory and ZIP SHA-256. Python, Qt, icons and translation resources are bundled; **FFmpeg command-line tools and Kokoro runtime/models remain external**. No data belongs inside `.app/Contents`.

Local builds use ad-hoc signing. Keep system protections enabled.

### How the macOS integration works

Lextide uses Python for its project-authored programming code, PySide6 for its interface and PyObjC for access to Apple frameworks.

- Apple Vision OCR runs in a Python worker (`src/lextide/desktop/vision_ocr_worker.py`) through PyObjC, in a separate
  subprocess with the same JSON contract, timeouts and size limits as before.
- The frozen-app OCR QA automation (`scripts/qa_frozen_ocr.py`) is Python + PySide6 + Accessibility; it no longer uses
  AppleScript or `osascript`.
- Building the macOS bundle no longer compiles any project-specific Swift helper.
- **Tesseract remains the default local OCR engine.** Apple Vision is an optional engine.

**First launch from source.** Loading the macOS Vision bindings in a new virtual environment can exceed the normal worker budget. After installing the desktop dependencies, you can check local language support once before opening the app.

```bash
.venv/bin/python -m lextide.desktop.vision_ocr_worker --languages
```

This checks the source environment. The frozen app uses its own Python runtime. Startup time depends on the machine.

## Tests and learning

For the core-only offline CI environment (without Qt, Kokoro models or network TTS):

```bash
uv sync --locked --no-default-groups --group dev --python 3.13
```

Run the explicit offline subset in [CONTRIBUTING](CONTRIBUTING.md), or the current
[GitHub Actions workflow](.github/workflows/ci.yml). To include the desktop
tests below, use the desktop installation command above first.

```bash
.venv/bin/ruff check src tests scripts packaging/macos/launcher.py
.venv/bin/ruff format --check src tests scripts packaging/macos/launcher.py
.venv/bin/python -m compileall -q src
mkdir -p .artifacts
QT_QPA_PLATFORM=offscreen .venv/bin/pytest --basetemp=.artifacts/local-pytest
```

Pytest blocks socket/DNS traffic. Tests use mocks for TTS plus small generated PCM fixtures when FFmpeg is available. A mock does not establish real service reliability or audio quality. GitHub Actions runs lint, compilation, an offline core subset and OCR review regressions with Qt and FFmpeg. These checks use no model downloads or online synthesis. Real GUI/TTS/installation acceptance remains separate.

Lextide first published source at [v0.6.1](https://github.com/adlerliu27-ai/lextide/releases/tag/v0.6.1).

Start reading with the [Python learning guide](docs/LEARNING_GUIDE.md), then the [contribution guide](CONTRIBUTING.md). Main interfaces:

- [`desktop/controller.py`](src/lextide/desktop/controller.py): view actions and review/consent gates.
- [`desktop/service.py`](src/lextide/desktop/service.py): Qt-free worker boundary and local document provenance.
- [`cleaning.py`](src/lextide/cleaning.py): deterministic, source-preserving English preparation.
- [`reading.py`](src/lextide/reading.py): non-mutating text checks before an English reading request can be submitted.
- [`desktop/bilingual.py`](src/lextide/desktop/bilingual.py): subtitle attachment identity, import validation and independent local translation storage.
- [`engines/base.py`](src/lextide/engines/base.py): the small engine Protocol.
- [`longform/`](src/lextide/longform): chunks, cache, durable tasks and PCM assembly.
- [`audio.py`](src/lextide/audio.py), [`subtitles.py`](src/lextide/subtitles.py): integrity and timing validation.

</details>

## Repository guide

| Path | What you'll find |
| --- | --- |
| [`src/lextide/`](src/lextide/) | The application. Start with [the desktop interface](src/lextide/desktop/), [speech engines](src/lextide/engines/) or [long-document processing](src/lextide/longform/). |
| [`examples/`](examples/) | Short and long English passages, plus a [paired English passage](examples/bilingual_english.txt) and [Chinese subtitles](examples/bilingual_chinese.txt) for trying bilingual playback. |
| [`docs/`](docs/) | Guides to [text preparation](docs/TEXT_PREPARATION.md) and [Chinese subtitles](docs/BILINGUAL_SUBTITLES.md) (both in Chinese), OCR test results and release notes. |
| [`offline-runtime/`](offline-runtime/) | The separate Python 3.13 environment and locked dependencies for Kokoro. See [offline setup](#online-and-offline-engines) for the model installation step. |
| [`scripts/`](scripts/) | Build the macOS app, run OCR benchmarks and check the packaged interface. |
| [`packaging/macos/`](packaging/macos/) | The PyInstaller build specification, app launcher and bundled license notices. |
| [`tests/`](tests/) | Regression tests for text review, audio, subtitle timing, OCR, desktop interaction and task recovery. |
| [`.github/workflows/`](.github/workflows/) | The [GitHub Actions workflow](.github/workflows/ci.yml) that checks code style and runs offline tests. |

At the root, [`pyproject.toml`](pyproject.toml) defines the package and CLI, [`.python-version`](.python-version) selects the development interpreter, [`uv.lock`](uv.lock) pins dependencies, and [`.gitignore`](.gitignore) excludes generated and local files. For contributions, start with [CONTRIBUTING.md](CONTRIBUTING.md). For reuse, see the [MIT code license](LICENSE), [asset terms](ASSETS_LICENSE.md), [trademark policy](TRADEMARKS.md) and [third-party notices](THIRD_PARTY_NOTICES.md).

## Privacy and licensing

OCR images, original documents, Chinese subtitle attachments, cached audio and exports stay on your computer. If you choose Edge, Studio shows the exact reading text, SHA-256, voice and rate before sending the approved text and voice settings to Microsoft. The consent box starts unchecked for each run. Changing the draft or settings invalidates that approval. Resuming an online task requires fresh approval for the saved task's text, even if the editor now shows a different passage. Lextide has no telemetry. Task folders and diagnostic records can contain private text.

`.artifacts`, virtual environments, models, audio, app bundles and local handoffs are excluded from source publication. Integrity hashes detect changes but are not signatures against simultaneous malicious changes to both file and manifest. New clean-text metadata lives in an optional `document-review.json` field; historical schema 1/2/3 artifacts remain readable.

- **Software** · [MIT](LICENSE) · Copyright (c) 2026 Mingjia Liu. The source code may be used commercially under MIT.
- **Brand** · [Download the learning pack](https://github.com/adlerliu27-ai/lextide/releases/download/v0.12.0/Lextide-Brand-Learning-Pack.zip) for personal study, research and non-commercial education. The name and logo have [separate terms](ASSETS_LICENSE.md) and a [brand policy](TRADEMARKS.md). Contact mingjial@smu.edu for prior written permission for commercial branding. Functional UI icons and design tokens retain their existing licenses.
- **Third parties** · [Notices](THIRD_PARTY_NOTICES.md) · [Asset manifest](docs/release/ASSET_RELEASE_MANIFEST.md) · [Source and notice corrections for v0.12.0](docs/distribution/RELEASE_NOTES.md). Each dependency retains its own terms.

## About the project

[Mingjia Liu](https://github.com/adlerliu27-ai) created and maintains Lextide to explore Python, software engineering and English listening practice. Codex, DeepSeek and Antigravity assist with development, testing and code review.

Automatic translation remains a future possibility. Lextide does not install a translation service or model.

[Report an issue](https://github.com/adlerliu27-ai/lextide/issues) with the app version, operating system and steps to reproduce. Please remove personal text, file paths and credentials.
