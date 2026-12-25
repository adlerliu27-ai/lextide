# Changelog

[English](../README.md) · [中文](README.zh-CN.md) · [v0.12.0 downloads and corrections](distribution/RELEASE_NOTES.md)

## v0.12.0 · Revision 2 (r2 · macOS & Windows x64)

- **Listen** adds 0.8× and 0.9× to the existing five speeds. Playback starts at 1× and leaves the audio, subtitle timestamps and synthesis rate alone.
- **Settings** switches between one and two columns, compensates for non-overlay vertical scrollbars without shifting cards, and stacks long fields. Fixed stale card heights when resizing across the layout breakpoint.
- **Windows x64 (`5cdc1210`)** ships updated non-admin bilingual Inno Setup (`Lextide-0.12.0-Windows-x64-setup.exe`) and portable (`Lextide-0.12.0-Windows-x64-portable.zip`) packages verified on Windows 11 x64, and registers standard proportional Windows UI fonts automatically under `QT_QPA_PLATFORM=offscreen`.
- **macOS packaging (`1943f95f`)** checks the app, Git export, component records, selected sources, archive paths and checksums before creating a disk image. The source snapshot retains the reviewed Carbon images and brand learning terms.

Both the Mac r2 DMG and the updated Windows x64 installer and portable ZIP include the listening and Settings changes. The original `v0.12.0` Git tag remains unchanged.

Mac r2 镜像与新版 Windows x64 安装程序、便携包均已包含响应式设置页和两档新增倍率。原首发标签保持不变。
