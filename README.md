# Lextide <img src="src/lextide/desktop/assets/brand/lextide-symbol-editable.svg" width="64" height="64" alt="Lextide logo" />

**Turn reading material into English listening practice on macOS.** Import a document or paste a screenshot, review the text in Studio, then create an MP3 and sentence-level SRT subtitles. In Listen, follow the current sentence or click another one to hear it again.

Choose **Microsoft Edge TTS (online)** to send the reviewed text with your approval for that run, or **Kokoro (offline)** to generate speech on your Mac after installing its runtime and model. The interface is available in English and 简体中文. You can also import your own Chinese subtitles and read both languages together.

[Run from source](#run-from-source-on-macos) · [Explore the repository](#repository-guide) · [Python learning guide (中文)](docs/LEARNING_GUIDE.md)

**Which version am I looking at?** [v0.10.0](https://github.com/adlerliu27-ai/lextide/releases/tag/v0.10.0) is the latest tagged source release. The screenshots and instructions below describe `main`, which also includes the updated interface, side-by-side OCR review and Python-based macOS utilities (G10.2.3). GitHub distributes source code only.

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

## Studio and Listen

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

Scanned-PDF OCR, built-in screen capture, automatic translation, word-level alignment, cloud accounts, auto-updates and Windows packaging are outside the current feature set. For a scanned page, you can import a PNG or JPEG of the text.

## Run from source on macOS

The native development bundle is built for **Apple Silicon (arm64)**; current acceptance evidence is from macOS 27.2.1. The bundle declares macOS 13 as its minimum, but older macOS and Intel are not yet verified.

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

`--data-dir` selects a different local workspace, including its preferences, Library roots and Chinese subtitle attachments. An isolated trial may therefore show an empty Library; it does not delete exports in the normal workspace. Use the original data directory or choose the existing export folder in Library. This explains the workspace difference recorded as `OBS-G7-4`.

In Settings, select the actual FFmpeg and ffprobe executables if discovery cannot find them. Lextide does not install system packages or assume Homebrew paths. Qt Multimedia supplies the player; synthesis and integrity checks also require external FFmpeg/ffprobe.

### Language, text size and preparation

1. **Settings → Language / 语言 → English or 简体中文 → Save Settings.** The language changes immediately after saving. A language-only save keeps the current editor, selection, engine settings, task and player instances. Existing settings default to English.
2. **Listen → Text size** is a non-editable dropdown, default 18 px. Selection applies immediately and is saved automatically; it only changes the display.
3. **Studio → Text Processing:** select **English Only / 仅英文** to preview the English extracted from the source. You can generate directly from that preview or apply it to the reading draft. Reapplying over manual edits asks for confirmation; the original remains available.
4. Check the visible **Reading text / 朗读文本**, voice and rate, then click **Generate Audio**. A ready Kokoro run starts locally. For Edge, review the exact text and settings in the online confirmation dialog and approve that run. If normalization changes the draft, review the updated text and click Generate again.

See [text preparation rules and limits](docs/TEXT_PREPARATION.md). The enhanced rules can remove clear translations adjacent to completed English sentences or separated by `|` / `：`, including repeated names and numbers inside those translations. They do not delete an entire mixed line solely because its Chinese-character ratio is high. Ambiguous mixed text, Chinese names that belong inside English sentences, unfamiliar scripts and uncertain OCR breaks require manual review. A Chinese-only document does not produce invented English; an empty result cannot synthesize. The GUI and submission boundary check the final draft before starting: retained Chinese must be edited before an English voice or English Only request can run. The check does not silently change approved text or use a global Chinese ban for other-language voices.

### Local image OCR

In Studio, choose **Import file**, select a PNG, JPG or JPEG, select the languages visible in the image and click **Recognize locally**. Tesseract is the default. Install the executable and local `eng` and `chi_sim` language data separately. For a nonstandard executable, set `LEXTIDE_TESSERACT` to its absolute path before starting the app. English mode requires `eng`. Both Chinese modes use `chi_sim+eng` for Chinese text containing numbers and names.

Check the extracted original and edit the reading draft before generation. English Only can prepare a local English preview. Recognition leaves the original image on disk. Using Edge with the resulting reading text requires separate approval.

The tested layout is clear horizontal single-column print. Mixed-language text can lose or misread a line, especially in columns or rotated images. The language check detects a completely missing expected script. Review each line against the image. [Chinese OCR baseline](docs/g10/OCR_BASELINE.md)

Apple Vision is an optional local provider. On `main`, the development bundle calls Vision through a Python worker. On the test Mac, accurate recognition exceeded the eight-second limit. Choose Tesseract explicitly if that happens. [Vision setup](docs/g10/VISION_HELPER.md)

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

## Development bundle

```bash
uv sync --frozen --extra desktop --group dev --group bundle
.venv/bin/python scripts/build_macos.py --output "$PWD/.artifacts/build-0.10.0"
open "$PWD/.artifacts/build-0.10.0/dist/Lextide.app"
```

The output directory must be new. The builder records the commit, source hashes, bundle inventory and ZIP SHA-256. Python, Qt, icons and translation resources are bundled; **FFmpeg command-line tools and Kokoro runtime/models remain external**. No data belongs inside `.app/Contents`.

This is an ad-hoc development bundle: **SIGNING_PENDING / NOTARIZATION_PENDING / LICENSE_REVIEW_PENDING**. Gatekeeper may block it; it is not a signed/notarized public installer. Source publication does not require buying Apple Developer Program. See [build/install/runtime guidance](docs/release/G5_RELEASE.md) and [license audit](docs/release/G5_LICENSE_AUDIT.md). Do not disable system protection to test distribution.

### How the macOS integration works

Lextide uses Python for its project-authored programming code, PySide6 for its interface and PyObjC for access to Apple frameworks.

- Apple Vision OCR runs in a Python worker (`src/lextide/desktop/vision_ocr_worker.py`) through PyObjC, in a separate
  subprocess with the same JSON contract, timeouts and size limits as before.
- The frozen-app OCR QA automation (`scripts/qa_frozen_ocr.py`) is Python + PySide6 + Accessibility; it no longer uses
  AppleScript or `osascript`.
- Building the macOS bundle no longer compiles any project-specific Swift helper.
- **Tesseract remains the default local OCR engine.** Apple Vision is an optional engine.

**First-time PyObjC initialisation.** In a brand-new Python virtual environment the very first import of the native
Vision bindings can take several seconds (measured 9–14 s on the development machine) because macOS scans the new
native libraries. Lextide's language query budget is 3 s and the recognition budget is 8 s, so run a one-off warm-up
before using Apple Vision from source:

```bash
uv sync --locked --extra desktop --group dev --group bundle --python 3.14
uv run python -m lextide.desktop.vision_ocr_worker --languages
```

The second call should drop to roughly 150–200 ms. The frozen `.app` is not affected by this and answers in well under
half a second. First-time Apple Vision recognition can still be affected by ordinary macOS cold-start behaviour; timings
are not guaranteed to be identical on every machine.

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

## Privacy, licenses and limits

OCR images, original documents, Chinese subtitle attachments, cached audio and exports stay on your computer. If you choose Edge, Studio shows the exact reading text, SHA-256, voice and rate before sending the approved text and voice settings to Microsoft. The consent box starts unchecked for each run. Changing the draft or settings invalidates that approval. Resuming an online task requires fresh approval for the saved task's text, even if the editor now shows a different passage. Lextide has no telemetry. Task folders and diagnostic records can contain private text.

`.artifacts`, virtual environments, models, audio, app bundles and local handoffs are excluded from source publication. Integrity hashes detect changes but are not signatures against simultaneous malicious changes to both file and manifest. New clean-text metadata lives in an optional `document-review.json` field; historical schema 1/2/3 artifacts remain readable.

**Code license:** [MIT](LICENSE) — Copyright (c) 2026 Mingjia Liu. You may use, study, modify, redistribute and commercially use the original project code under MIT.

**Brand and artwork:** the Lextide name, application icon and brand symbol are **not** MIT-licensed. They are reserved under [TRADEMARKS.md](TRADEMARKS.md) and [ASSETS_LICENSE.md](ASSETS_LICENSE.md): personal and non-commercial educational use is permitted, commercial use as another product's brand needs written permission. Functional UI icons and design tokens are MIT-compatible so the interface stays reusable.

**Third-party material** keeps its own terms — see [THIRD_PARTY_NOTICES](THIRD_PARTY_NOTICES.md) and the per-file [asset release manifest](docs/release/ASSET_RELEASE_MANIFEST.md). Optional downloads do not remove GPL/LGPL or model-license obligations.

Author: **Mingjia Liu** · Contact: **mingjial@smu.edu** · GitHub: <https://github.com/adlerliu27-ai>

Automatic translation remains future work. Any future online translation needs its own explicit upload permission. No translation service or model is installed by Lextide.
