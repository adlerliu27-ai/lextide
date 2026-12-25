# Lextide v0.12.0 · Early Access

[Release and downloads](https://github.com/adlerliu27-ai/lextide/releases/tag/v0.12.0) · [Install on macOS](INSTALL_EN.txt) · [中文安装说明](INSTALL_ZH.txt)

## [Download Mac r2 · 下载 Mac 最新修订版](https://github.com/adlerliu27-ai/lextide/releases/download/v0.12.0/Lextide-0.12.0-r2-macOS-arm64.dmg)

The r2 disk image includes responsive Settings and seven listening speeds, including 0.8× and 0.9×. The app still reports 0.12.0. Its [build commit](https://github.com/adlerliu27-ai/lextide/commit/1943f95f08aa26332500f3b80f8068cfeff669a1) is `1943f95f08aa26332500f3b80f8068cfeff669a1`. Use the two r2 source ZIPs together. The Windows x64 installer and portable ZIP have also been updated to include responsive Settings and all seven listening speeds (see below). The original tag and automatic source downloads retain their original identities.

Mac 请下载文件名中带 **r2** 的镜像；Windows x64 安装程序与便携包也已同步更新，均包含 0.8×、0.9× 及响应式设置页。先按完整文件名核对 [SHA256SUMS](https://github.com/adlerliu27-ai/lextide/releases/download/v0.12.0/SHA256SUMS)。Mac 版在 macOS 27.3 测试，采用 ad-hoc 签名，未经 Apple 公证；Windows 版在 Windows 11 x64 (`26300`) 完成真机测试。

| Mac r2 | SHA-256 |
| --- | --- |
| [Lextide-0.12.0-r2-macOS-arm64.dmg](https://github.com/adlerliu27-ai/lextide/releases/download/v0.12.0/Lextide-0.12.0-r2-macOS-arm64.dmg) | `37d7bcdb8dc4760c8a31c1cfdd49c6bdfd30ff9a70092b0f6eca60bc995aab42` |
| [Lextide-0.12.0-r2-source.zip](https://github.com/adlerliu27-ai/lextide/releases/download/v0.12.0/Lextide-0.12.0-r2-source.zip) | `0875f74cb4092a434b271eefe7f56601cb828412e72c10ff8a7d152c447baeee` |
| [Lextide-0.12.0-r2-Selected-Sources.zip](https://github.com/adlerliu27-ai/lextide/releases/download/v0.12.0/Lextide-0.12.0-r2-Selected-Sources.zip) | `e2808915cd74957cfddd25ecc4bccdd7bcf1568ce440f6f763fbf2551bb613b9` |

[Source access](https://github.com/adlerliu27-ai/lextide/releases/download/v0.12.0/SOURCE_ACCESS-r2.md) · [Manifest](https://github.com/adlerliu27-ai/lextide/releases/download/v0.12.0/SOURCE_MANIFEST-r2.json) · [Notices](https://github.com/adlerliu27-ai/lextide/releases/download/v0.12.0/THIRD_PARTY_NOTICES-r2.txt) · [Library replacement](https://github.com/adlerliu27-ai/lextide/releases/download/v0.12.0/REPLACEMENT-r2.md)

## [Download Windows x64 r2 · 下载 Windows 最新安装程序与便携包](https://github.com/adlerliu27-ai/lextide/releases/download/v0.12.0/Lextide-0.12.0-Windows-x64-setup.exe)

The updated Windows x64 installer and portable ZIP are built from [`5cdc1210b40e3d562afaca509d11c05e80b09c18`](https://github.com/adlerliu27-ai/lextide/commit/5cdc1210b40e3d562afaca509d11c05e80b09c18). They include responsive Settings, non-overlay scrollbar compensation, all seven listening speeds (`0.75×` to `2×`, including `0.8×` and `0.9×`), Windows `offscreen` proportional UI font support, and a bilingual non-admin per-user Inno Setup wizard. Verify the full SHA-256 with `Get-FileHash -Algorithm SHA256` before opening.

| Windows x64 (`5cdc1210`) | SHA-256 |
| --- | --- |
| [Lextide-0.12.0-Windows-x64-setup.exe](https://github.com/adlerliu27-ai/lextide/releases/download/v0.12.0/Lextide-0.12.0-Windows-x64-setup.exe) | `b206cbcce020f1f646729d0f17a70072d51799fd6c841a6d74a5746594a348af` |
| [Lextide-0.12.0-Windows-x64-portable.zip](https://github.com/adlerliu27-ai/lextide/releases/download/v0.12.0/Lextide-0.12.0-Windows-x64-portable.zip) | `e150d97d82e450e31541702c373dc7fe8fbea1aa39800b08b6fa49c788d1d845` |

[Windows installation (EN)](https://github.com/adlerliu27-ai/lextide/releases/download/v0.12.0/INSTALL_WINDOWS_EN.txt) · [Windows 中文安装说明](https://github.com/adlerliu27-ai/lextide/releases/download/v0.12.0/INSTALL_WINDOWS_ZH.txt)

<details>
<summary>Earlier Windows build (`d86d5077`) checksums · 早期 Windows 构建校验值</summary>

| Historical Windows file (`d86d5077`) | SHA-256 |
| --- | --- |
| `Lextide-0.12.0-Windows-x64-setup.exe` | `b2b99f1d5bc702243bdf7bf88395c811fd1d2bc9c9d876a8b02752843c0c637c` |
| `Lextide-0.12.0-Windows-x64-portable.zip` | `1a71fa3ba019296e4a5d52915877408435a5e8f8a1058262ea7cf73df7cdaf35` |

</details>

## Original release · 首发记录

The corrections below refer only to the original Mac files without r2. 以下历史更正仅适用于不带 r2 的原版 Mac 文件。

G11 introduces reliability improvements while preserving the existing core audio architecture and dependency versions. The Windows shell and packages followed on a separate commit.

本版引入 G11 在线请求可靠性及长文本处理改进，同时保留原有核心音频架构和第三方依赖版本。Windows 壳层及安装包来自后续提交。

## macOS download correction · 下载校验更正

For a **new download**, use Mac r2 above and the [current checksums](https://github.com/adlerliu27-ai/lextide/releases/download/v0.12.0/SHA256SUMS). The table below is for **existing copies of the first Mac build**. Its installation guides contain outdated hashes. Stop if a file differs from its corrected digest.

新下载请选上方 Mac r2，并核对当前校验单。以下仅供持有首发版的用户核验旧文件。首发版安装说明中的摘要有误，请以此表为准。摘要不符时请停止使用。

| Original Mac file · 首发文件 | Corrected SHA-256 |
| --- | --- |
| `Lextide-0.12.0-macOS-arm64.dmg` | `539a36804b62e9b890f1327f5bfd567ab4cb895369ae8c2249f2a14487edd3a8` |
| `Lextide-0.12.0-source.zip` | `a08885f08e31b7b5f0a896a507f80d9c344311182a53a1c7dd48bad1e0d81570` |
| `Lextide-0.12.0-Selected-Sources.zip` | `783b656b538d23dd6f40fad04f182d7b6070e2d0e2b158b3548bf9cf0e2d5690` |

<details>
<summary>Other original checksums · 其他历史文件校验值</summary>

| Historical file · 历史文件 | SHA-256 |
| --- | --- |
| `INSTALL_EN.txt` | `1d4c27daefd1cfc18e1601ba1908324d693d0db18563af5954a1267d11dbfd39` |
| `INSTALL_ZH.txt` | `cc1d7f6bdcd808053f474b18a0530b8ead6ed6795f1ec961d540889e289d313e` |
| `RELEASE_NOTES.md` | `c4e751125fb74accd35aff3d1b80165cdcfa343f8ef80c4d0719e31e4b8db693` |
| `REPLACEMENT.md` | `541db7b1db31fdaf77d6a45aed08c69f2b3afd52be5d1f4a72c4b0e6671cecdb` |
| `SHA256SUMS-original` | `f27dff192ccb34232a71cc1f529cf7e9eb4548555a62aa461267ebe2dd9b5e46` |
| `SOURCE_ACCESS.md` | `67258278d97d1652b05096c77d605ffcfe2833f6463811a7c78052c39300858a` |
| `SOURCE_MANIFEST.json` | `cdf3c55683c4ab15d4adf40af96737aa47283e20d450fe51dbb06a4985b34e56` |
| `THIRD_PARTY_NOTICES.txt` | `b1143870c97f1f2c9b09fecc6354118572151a1a306055e2ea6c857cc086b8e7` |

</details>

### Original sources · 首发版源码

- **Application.** Browse [the original v0.12.0 source](https://github.com/adlerliu27-ai/lextide/tree/0f0689408ac88528d6276d31b4c84ba8b9345fd0). GitHub’s automatic ZIP and tarball follow this tag. Their archive bytes may differ from the original custom ZIP. To export the original tree from a clone, run the command below in a directory without an existing output file.
- **Libraries.** Open the verified original disk image and copy `Read Me/Lextide-0.12.0-Selected-Sources.zip`. Its SHA-256 matches the third row above. Extract the two ZIPs to separate empty folders. Use `SOURCE_MANIFEST.json` at the root of the selected sources. Ignore references to `cf9139f`, `-r3.zip` or an extra parent folder in old instructions. If you no longer have the image, [request the original source materials](https://github.com/adlerliu27-ai/lextide/issues/new) using the filename and hash only.

```bash
git archive --format=zip --output=Lextide-0.12.0-source.zip 0f0689408ac88528d6276d31b4c84ba8b9345fd0
```

首发版应用源码可从原 Tag 获取。GitHub 自动打包的文件摘要可能不同。在仓库副本中确认输出文件不存在后，可用上面的命令导出。首发镜像的 `Read Me` 目录内含原版第三方源码 ZIP。请核对上表第三行，再将两个 ZIP 分别解压到空目录。第三方源码清单位于解压根目录，旧说明中的 `cf9139f`、`-r3.zip` 和带版本号的上层目录不适用。若没有原镜像，可通过上方链接索取原版源码材料，仅提供文件名和摘要即可。

## Source and notice details · 源码与许可说明

- For macOS 0.12.0, apply the table above to the application entries L12 and L59 in the release manifest. Their 0.11.0 references, the old supplement identifiers and the build references in `SOURCE_ACCESS.md`, `THIRD_PARTY_NOTICES.txt` and `REPLACEMENT.md` are historical. `RELEASE_NOTES.md` in the original download also predates these corrections.
- The application license is at `Contents/Resources/licenses/lextide/lextide-0.12.0.dist-info/licenses/LICENSE`. The manifest’s 367 application hashes match the files checked. Ten additional FFmpeg paths are aliases for five verified libraries. The previous application license path has moved. The embedded module list omits `lextide.engines.edge_coordination` and `lextide.longform.semantic`. Both modules ship in the macOS build and their sources are in the application ZIP.
- Keep the original license texts, notices and replacement instructions with the software. The 15 upstream archives match the earlier source collection. Older example paths in the enclosed guides refer to that collection. Use the release files and commit above when following the instructions, and work on a separate app copy. The original license terms and replacement rights still apply.

清单 L12 和 L59 中旧版应用源码引用、补充包名称、旧版许可文件路径和归档内部分示例有误。请使用上表的应用源码与对应源码，保留全部许可正文和声明。十个 FFmpeg 路径指向五个已核对的库。应用另含两个未列入原模块表的 G11 模块，源码已包含在应用源码包。请在独立副本中进行库替换。

## Build references · 构建来源

The macOS tag snapshot contains a version test that expects 0.11.0. [Commit `9a9c537`](https://github.com/adlerliu27-ai/lextide/commit/9a9c537bfc48aa3f2533619d13ee70105c38a93e) fixed only this test on `main`. The original tag and first macOS app retain their published identities; Mac r2 uses [`1943f95f08aa26332500f3b80f8068cfeff669a1`](https://github.com/adlerliu27-ai/lextide/commit/1943f95f08aa26332500f3b80f8068cfeff669a1), and the updated Windows x64 installer and portable ZIP use [`5cdc1210b40e3d562afaca509d11c05e80b09c18`](https://github.com/adlerliu27-ai/lextide/commit/5cdc1210b40e3d562afaca509d11c05e80b09c18) (superseding the initial Windows build [`d86d50770cab90f175812071af8600ed8a16b693`](https://github.com/adlerliu27-ai/lextide/commit/d86d50770cab90f175812071af8600ed8a16b693)).

原 Tag 中有一条测试仍断言 0.11.0。主分支已单独修正该测试。Tag 与 macOS 构建身份保持不变，Windows 附件对应后续提交。
