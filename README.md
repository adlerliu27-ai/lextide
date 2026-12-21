# Lextide <img src="src/lextide/desktop/assets/brand/lextide-symbol-editable.svg" width="64" height="64" alt="Lextide logo" />

**A Text-to-Speech and Listening Studio.**　[简体中文](docs/README.zh-CN.md)

Turn an English passage into speech with sentence-level subtitles. Review the text, choose a voice, then listen and shadow one sentence at a time.

**[Download](#download)** · [Try shadowing](#try-shadowing) · [Run from source](#run-from-source-on-macos) · [Learn Python](docs/LEARNING_GUIDE_EN.md)

## Download

| Choose | What you get |
| --- | --- |
| [**Download for Mac · Apple silicon**](https://github.com/adlerliu27-ai/lextide/releases/download/v0.12.0/Lextide-0.12.0-r2-macOS-arm64.dmg) | v0.12.0 **r2** DMG · [Install](docs/distribution/INSTALL_EN.txt) |
| Windows x64 · [Setup](https://github.com/adlerliu27-ai/lextide/releases/download/v0.12.0/Lextide-0.12.0-Windows-x64-setup.exe) · [Portable](https://github.com/adlerliu27-ai/lextide/releases/download/v0.12.0/Lextide-0.12.0-Windows-x64-portable.zip) | v0.12.0 · [Windows guide](packaging/windows/INSTALL_WINDOWS_EN.txt) |
| [Run from source](#run-from-source-on-macos) | The Mac r2 build and current source include responsive Settings and the new 0.8× and 0.9× speeds. |

**Verify before opening.** Compare the full file hash with [SHA256SUMS](https://github.com/adlerliu27-ai/lextide/releases/download/v0.12.0/SHA256SUMS). On Mac, choose the file marked **r2**. [Builds, checksums and original download corrections](docs/distribution/RELEASE_NOTES.md). Stop on a mismatch or malware warning. Keep system protections enabled.

### Install on macOS

The app is ad-hoc signed, without Developer ID or Apple notarization. Gatekeeper may block launch. The declared minimum is macOS 26.0. Mac r2 was tested on 27.3. Physical testing on 26.0 is pending. Run `shasum -a 256 Lextide-0.12.0-r2-macOS-arm64.dmg` before copying the app to Applications.

Windows builds are unsigned. SmartScreen may warn. Use PowerShell `Get-FileHash -Algorithm SHA256` followed by the downloaded filename. Native Windows testing of the new source changes is pending.

[Release notes and all assets](https://github.com/adlerliu27-ai/lextide/releases/tag/v0.12.0) · [macOS build source](https://github.com/adlerliu27-ai/lextide/releases/download/v0.12.0/Lextide-0.12.0-r2-source.zip) · [Windows build source](https://github.com/adlerliu27-ai/lextide/tree/d86d50770cab90f175812071af8600ed8a16b693)

## Try shadowing

> The bus is here. Let us go.

1. Paste the lines into **Studio**. Check the reading text and punctuation. You can also import a document or review local OCR from an image.
2. Choose an engine, voice and speaking rate. Check the privacy notes below, then select **Generate Audio**. Open the verified recording in **Listen**.
3. Click a sentence to jump to it. On Mac r2 or the current source, listen at **0.8×**, imitate the speaker at **0.9×** and speak along at **1×**. On the original Mac or Windows builds, try **0.75×** and **1×**.
4. Outside text entry, press **Space** in Listen to pause or play. Toggle **Focus View** with **Cmd+Shift+F** on Mac or **Ctrl+Shift+F** on Windows.

### Online and offline engines

- **Edge** sends the reviewed reading text and voice settings to Microsoft only with your approval for that run. Review again when resuming. Private text can remain in local task folders.
- **Kokoro** runs locally after you install its separate Python 3.13 runtime, verified model and voices. **Auto** can check the Edge voice catalog without sending the passage. It selects Edge if ready and reachable, otherwise a ready Kokoro. A failed synthesis never switches engines.
- Install **FFmpeg and ffprobe** separately for export and verification. For local OCR use Tesseract with language data, or Apple Vision on macOS. Review the result before generating speech.

[Setup and troubleshooting](docs/USAGE.md) · [Local OCR](docs/USAGE.md#local-image-ocr) · [Bilingual subtitles](docs/USAGE.md#existing-chinese-subtitles)

## New in the Mac r2 download

Listen offers **0.75× · 0.8× · 0.9× · 1× · 1.25× · 1.5× · 2×**. Listen starts at 1×. Studio sets the rate for new speech. Changing Listen speed leaves the MP3, SRT and original subtitle timestamps intact.

Settings switches between one and two columns. Long paths stack as space narrows. Cards resize with their contents while Save stays in reach. The Windows installer and portable ZIP are unchanged. [Changelog](docs/CHANGELOG.md)

## Studio & Listen

These screenshots show the original v0.12.0 interface, before the new Settings layout and playback speeds.

![Studio with a reading draft, voice and speaking rate](docs/images/carbon/studio.png)

![Listen with bilingual subtitles and playback controls](docs/images/carbon/listen.png)

Add your own Chinese TXT with one nonempty line per English cue, or a Chinese SRT with identical numbering and timing. Check the mapping before saving. Lextide does not translate automatically.

<details>
<summary>OCR review, Focus View and Overview</summary>

![Compare the image with recognized text](docs/images/carbon/ocr-review.png)
![Focus View](docs/images/carbon/focus.png)
![Overview](docs/images/carbon/overview.png)
![Chinese Overview in dark mode](docs/images/carbon/overview-zh-dark.png)

[Earlier interface screenshots](docs/images/)

</details>

## Run from source on macOS

From the repository root, use Python 3.12–3.14 and [uv](https://docs.astral.sh/uv/getting-started/installation/). The trial uses its own workspace. Keep the same path to reopen it.

```sh
uv sync --locked --extra desktop --group dev
uv run --no-sync --offline lextide gui --data-dir "$PWD/.artifacts/my-trial"
```

For CLI examples, OCR, model setup and development builds, see the [usage guide](docs/USAGE.md). For Windows see [source setup](packaging/windows/README.md).

## Source and learning guides

[Documentation](docs/README.md) · [English Python course](docs/LEARNING_GUIDE_EN.md) · [中文 Python 教程](docs/LEARNING_GUIDE_ZH.md) · [Three hands-on labs](docs/LABS.md)

### Repository guide

Follow a passage through the [code map](docs/ARCHITECTURE.md), try the [sample texts](examples/) or [contribute](CONTRIBUTING.md). GitHub downloads and external resources require a connection.

### What’s new in v0.12.0

That release added bounded online retries, shared cooldown, semantic chunking and stricter audio validation. The [original release tag](https://github.com/adlerliu27-ai/lextide/tree/v0.12.0) contains an outdated test assertion. [The test correction](https://github.com/adlerliu27-ai/lextide/commit/9a9c537bfc48aa3f2533619d13ee70105c38a93e) and Windows support followed on main.

## Privacy and licensing

- **Software** · [MIT](LICENSE) · Copyright (c) 2026 Mingjia Liu. The source code may be used commercially under MIT.
- **Brand** · [Download the learning pack](https://github.com/adlerliu27-ai/lextide/releases/download/v0.12.0/Lextide-Brand-Learning-Pack.zip) for personal study, research and non-commercial education. The name and logo have [separate terms](ASSETS_LICENSE.md) and a [brand policy](TRADEMARKS.md). Contact mingjial@smu.edu for prior written permission for commercial branding. Functional UI icons and design tokens retain their existing licenses.
- **Third parties** · [Notices](THIRD_PARTY_NOTICES.md) · [Asset manifest](docs/release/ASSET_RELEASE_MANIFEST.md) · [Source and notice corrections for v0.12.0](docs/distribution/RELEASE_NOTES.md). Each dependency retains its own terms.

## About the project

[Mingjia Liu](https://github.com/adlerliu27-ai) created and maintains Lextide to explore Python, software engineering and English listening practice. Codex, DeepSeek and Antigravity assist with development, testing and code review.

Automatic translation remains a future possibility. Lextide does not install a translation service or model.

[Report an issue](https://github.com/adlerliu27-ai/lextide/issues) with the app version, operating system and steps to reproduce. Please remove personal text, file paths and credentials.

[Brand learning terms](BRAND_LEARNING_LICENSE.md) · [Examples and FAQ](docs/README.md#faq)
