# Lextide 0.11.0 release candidate

This source candidate is for evaluation. The last tagged release is [v0.10.0](https://github.com/adlerliu27-ai/lextide/releases/tag/v0.10.0). Some changes since that tag already appear on the default branch.

## What to try

- **Studio** · Compare the source image and local OCR result side by side. Review partial text before adopting it. Editing a checked draft clears the check.
- **Local OCR** · Tesseract remains the default. On macOS the Python Vision worker validates languages inside the recognition process, avoiding a second process for each image. Mixed input can fall back to English with mandatory review. A Chinese-only request still requires Chinese recognition.
- **Listen** · Try the five playback rates and Focus View. Focus hides the subtitle status and keeps the transcript central. At small window sizes, scroll the Overview page to see all recent items.
- **Settings** · Switching the interface language saves it immediately. Tool paths still use Save Settings.
- **Version checks** · The CLI, Qt application, Python package and development bundle report the same release version.

## Compatibility and limits

The main package targets Python 3.12–3.14. The optional Kokoro environment remains separate and uses Python 3.13. Keep existing runtime paths when testing an upgrade. Use a separate data directory for a trial. This version change introduces no task or cache format migration.

Online synthesis still requires explicit approval for the reviewed text and settings. Free online access can be rate-limited. For long material, check that later sections are present. A playable MP3 alone cannot establish full spoken coverage.

First use of Apple Vision in a new source environment may incur extra startup time. See the [worker guide](../g10/VISION_HELPER.md). The file-panel automation has been checked on one macOS login session. Results do not establish cross-session reliability.

No Developer ID signed or notarized binary accompanies this source candidate. See [third-party material and outstanding binary checks](THIRD_PARTY_MAPPING_0_11_0.md).
