# Lextide v0.12.0 · Early Access

[Release and downloads](https://github.com/adlerliu27-ai/lextide/releases/tag/v0.12.0) · [Install on macOS](INSTALL_EN.txt) · [中文安装说明](INSTALL_ZH.txt)

## [Download Mac r2 · 下载 Mac 最新修订版](https://github.com/adlerliu27-ai/lextide/releases/download/v0.12.0/Lextide-0.12.0-r2-macOS-arm64.dmg)

The r2 disk image includes responsive Settings and seven listening speeds, including 0.8× and 0.9×. The app still reports 0.12.0. Its [build commit](https://github.com/adlerliu27-ai/lextide/commit/1943f95f08aa26332500f3b80f8068cfeff669a1) is `1943f95f08aa26332500f3b80f8068cfeff669a1`. Use the two r2 source ZIPs together. The original tag, automatic source downloads and Windows packages retain their original identities.

Mac 请下载文件名中带 **r2** 的镜像。新版增加了 0.8×、0.9× 及响应式设置页。先按完整文件名核对 [SHA256SUMS](https://github.com/adlerliu27-ai/lextide/releases/download/v0.12.0/SHA256SUMS)。本次在 macOS 27.3 测试，采用 ad-hoc 签名，未经 Apple 公证。Windows 安装包本次未更新。

| Mac r2 | SHA-256 |
| --- | --- |
| [Lextide-0.12.0-r2-macOS-arm64.dmg](https://github.com/adlerliu27-ai/lextide/releases/download/v0.12.0/Lextide-0.12.0-r2-macOS-arm64.dmg) | `37d7bcdb8dc4760c8a31c1cfdd49c6bdfd30ff9a70092b0f6eca60bc995aab42` |
| [Lextide-0.12.0-r2-source.zip](https://github.com/adlerliu27-ai/lextide/releases/download/v0.12.0/Lextide-0.12.0-r2-source.zip) | `0875f74cb4092a434b271eefe7f56601cb828412e72c10ff8a7d152c447baeee` |
| [Lextide-0.12.0-r2-Selected-Sources.zip](https://github.com/adlerliu27-ai/lextide/releases/download/v0.12.0/Lextide-0.12.0-r2-Selected-Sources.zip) | `e2808915cd74957cfddd25ecc4bccdd7bcf1568ce440f6f763fbf2551bb613b9` |

[Source access](https://github.com/adlerliu27-ai/lextide/releases/download/v0.12.0/SOURCE_ACCESS-r2.md) · [Manifest](https://github.com/adlerliu27-ai/lextide/releases/download/v0.12.0/SOURCE_MANIFEST-r2.json) · [Notices](https://github.com/adlerliu27-ai/lextide/releases/download/v0.12.0/THIRD_PARTY_NOTICES-r2.txt) · [Library replacement](https://github.com/adlerliu27-ai/lextide/releases/download/v0.12.0/REPLACEMENT-r2.md)

## Original release · 首发记录

The corrections below refer only to the original Mac files without r2. 以下历史更正仅适用于不带 r2 的原版 Mac 文件。

G11 introduces reliability improvements while preserving the existing core audio architecture and dependency versions. The Windows shell and packages followed on a separate commit.

本版引入 G11 在线请求可靠性及长文本处理改进，同时保留原有核心音频架构和第三方依赖版本。Windows 壳层及安装包来自后续提交。

## macOS download correction · 下载校验更正

Use the [current SHA256SUMS](https://github.com/adlerliu27-ai/lextide/releases/download/v0.12.0/SHA256SUMS) and the exact filenames below. The original installation files in the release and disk image carry **obsolete hashes**. Stop if your download differs from the values below.

请使用下表和发布页的 SHA256SUMS。镜像和附件内原安装说明末尾的摘要来自上一版。若下载文件与下表不符，请停止安装。

| Official file · 文件 | SHA-256 |
| --- | --- |
| [Lextide-0.12.0-macOS-arm64.dmg](https://github.com/adlerliu27-ai/lextide/releases/download/v0.12.0/Lextide-0.12.0-macOS-arm64.dmg) | `539a36804b62e9b890f1327f5bfd567ab4cb895369ae8c2249f2a14487edd3a8` |
| [Lextide-0.12.0-source.zip](https://github.com/adlerliu27-ai/lextide/releases/download/v0.12.0/Lextide-0.12.0-source.zip) | `a08885f08e31b7b5f0a896a507f80d9c344311182a53a1c7dd48bad1e0d81570` |
| [Lextide-0.12.0-Selected-Sources.zip](https://github.com/adlerliu27-ai/lextide/releases/download/v0.12.0/Lextide-0.12.0-Selected-Sources.zip) | `783b656b538d23dd6f40fad04f182d7b6070e2d0e2b158b3548bf9cf0e2d5690` |

The macOS app and its source ZIP correspond to [`0f0689408ac88528d6276d31b4c84ba8b9345fd0`](https://github.com/adlerliu27-ai/lextide/commit/0f0689408ac88528d6276d31b4c84ba8b9345fd0). For library replacement, extract the two source ZIPs to separate empty directories. The selected sources start at the archive root. Use `SOURCE_MANIFEST.json` there. References to `cf9139f`, a `-r3.zip` download or a versioned parent folder in the original notes do not identify this build.

替换库时请将两个源码包分别解压到空目录，从对应源码包的根目录读取清单。旧文档的 `cf9139f`、`-r3.zip` 和带版本号的上层目录不适用于本版。历史附件保持原样，许可条款和替换权利不变。

## Source and notice details · 源码与许可说明

- For macOS 0.12.0, apply the table above to the application entries L12 and L59 in the release manifest. Their 0.11.0 references, the old supplement identifiers and the build references in `SOURCE_ACCESS.md`, `THIRD_PARTY_NOTICES.txt` and `REPLACEMENT.md` are historical. `RELEASE_NOTES.md` in the original download also predates these corrections.
- The application license is at `Contents/Resources/licenses/lextide/lextide-0.12.0.dist-info/licenses/LICENSE`. The manifest’s 367 application hashes match the files checked. Ten additional FFmpeg paths are aliases for five verified libraries. The previous application license path has moved. The embedded module list omits `lextide.engines.edge_coordination` and `lextide.longform.semantic`. Both modules ship in the macOS build and their sources are in the application ZIP.
- Keep the original license texts, notices and replacement instructions with the software. The 15 upstream archives match the earlier source collection. Older example paths in the enclosed guides refer to that collection. Use the release files and commit above when following the instructions, and work on a separate app copy. These corrections do not change the license terms or replace the published files.

清单 L12 和 L59 中旧版应用源码引用、补充包名称、旧版许可文件路径和归档内部分示例有误。请使用上表的应用源码与对应源码，保留全部许可正文和声明。十个 FFmpeg 路径指向五个已核对的库。应用另含两个未列入原模块表的 G11 模块，源码已包含在应用源码包。请在独立副本中进行库替换。

## Build references · 构建来源

The macOS tag snapshot contains a version test that expects 0.11.0. [Commit `9a9c537`](https://github.com/adlerliu27-ai/lextide/commit/9a9c537bfc48aa3f2533619d13ee70105c38a93e) fixed only this test on `main`. The original tag and macOS app retain their published identities. The Windows x64 installer and portable ZIP use [`d86d50770cab90f175812071af8600ed8a16b693`](https://github.com/adlerliu27-ai/lextide/commit/d86d50770cab90f175812071af8600ed8a16b693).

原 Tag 中有一条测试仍断言 0.11.0。主分支已单独修正该测试。Tag 与 macOS 构建身份保持不变，Windows 附件对应后续提交。
