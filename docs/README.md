# Lextide documentation · 文档目录

[English home](../README.md) · [中文首页](README.zh-CN.md) · [FAQ](#faq)

Local links work in a complete source checkout. Downloads, GitHub and external references require internet access. 下载、GitHub 页面及外部资料需要联网。

## Use the app · 使用软件

- **EN / 中文** · Start with [Mac](distribution/INSTALL_EN.txt) / [Mac 中文](distribution/INSTALL_ZH.txt) or [Windows](../packaging/windows/INSTALL_WINDOWS_EN.txt) / [Windows 中文](../packaging/windows/INSTALL_WINDOWS_ZH.txt). Verify your download against the [current corrections](distribution/RELEASE_NOTES.md) before installing. 请先核对更正记录。
- **EN** · With a local installation, [try shadowing](../README.md#try-shadowing) and learn [OCR, engine setup, export and recovery](USAGE.md). The [examples](../examples/) include [short](../examples/short_english.txt) and [long](../examples/long_english.txt) passages.
- **中文** · 准备英文或双语材料，学习[整理正文](TEXT_PREPARATION.md)、[逐句跟读](README.zh-CN.md#开始跟读)和[核对中文字幕](BILINGUAL_SUBTITLES.md)。

## Understand the code · 理解源码

- **EN / 中文** · Know basic functions? Follow one passage through the [ten chapters in English](LEARNING_GUIDE_EN.md) or [同一套十章中文教程](LEARNING_GUIDE_ZH.md). Learn how requirements become tests. 先从需求推导可检验的行为。
- **EN / 中文** · Trace the [current architecture and tests](ARCHITECTURE.md) from click to playback. [补充源码阅读路线](LEARNING_GUIDE.md)以较早版本为例跟踪按钮调用，保留当时的历史说明。

## Practice · 动手练习

**EN / 中文** · Use Python and uv for [three short labs](LABS.md). Preview text without a network, locate a subtitle boundary, then test a resize. 首个实验只需核心环境，后两个需要桌面依赖。

## Contribute · 参与贡献

**EN** · With Git and a locked environment, [run local checks and file a minimal report](../CONTRIBUTING.md). See [Mac r2 changes](CHANGELOG.md) and the [source map](USAGE.md#repository-guide). [Early release checklists](release/GITHUB_OPEN_SOURCE_CHECKLIST.md) describe historical reviews. 历史发布清单仅作参考，当前测试范围见贡献指南。

## FAQ

**Where are 0.8× and 0.9×?** Use the [Mac r2 or updated Windows x64 downloads](../README.md#download) or [run from source](../README.md#run-from-source-on-macos). Mac r2、新版 Windows 安装程序/便携包和当前源码均已包含这两档速度。

**Why is my Library empty?** A new `--data-dir` has separate preferences and Library roots. Reopen the original workspace or select the original export folder. 换工作区不会删除原有导出。

**Can I listen without sending text?** Play a local export or use [Kokoro](USAGE.md#online-and-offline-engines) after setup. 本地播放无需上传正文。For other questions [report a problem](https://github.com/adlerliu27-ai/lextide/issues) without private files.
