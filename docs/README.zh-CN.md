# Lextide <img src="../src/lextide/desktop/assets/brand/lextide-symbol-editable.svg" width="64" height="64" alt="Lextide 标识" />

**语音合成与英语听读工作台**　[English](../README.md)

把英文短文变成带逐句字幕的语音。先核对正文，选好声音，再听一句、跟读一句。

**[下载](#下载)** · [开始跟读](#开始跟读) · [从源码运行](#从源码运行) · [学 Python](LEARNING_GUIDE_ZH.md)

## 下载

| 选择 | 版本与说明 |
| --- | --- |
| [**下载 Mac 版 · Apple 芯片**](https://github.com/adlerliu27-ai/lextide/releases/download/v0.12.0/Lextide-0.12.0-r2-macOS-arm64.dmg) | v0.12.0 **r2** DMG · [安装说明](distribution/INSTALL_ZH.txt) |
| **Windows x64** · [**安装程序**](https://github.com/adlerliu27-ai/lextide/releases/download/v0.12.0/Lextide-0.12.0-Windows-x64-setup.exe) · [便携包](https://github.com/adlerliu27-ai/lextide/releases/download/v0.12.0/Lextide-0.12.0-Windows-x64-portable.zip) | v0.12.0 **r2** · [安装与便携版指南](../packaging/windows/INSTALL_WINDOWS_ZH.txt) |
| [从源码运行](#从源码运行) | Mac r2、新版 Windows 安装程序/便携包与当前源码均包含响应式设置页和新增的 0.8×、0.9× 两档听读速度。 |

**先核对完整的 [SHA256SUMS](https://github.com/adlerliu27-ai/lextide/releases/download/v0.12.0/SHA256SUMS)。** Mac 请选文件名带 **r2** 的镜像，详见[下载更正与源码对应说明](distribution/RELEASE_NOTES.md)。摘要不符或系统提示恶意软件时请停止安装，保留系统安全保护。

- **Mac** 运行 `shasum -a 256 Lextide-0.12.0-r2-macOS-arm64.dmg`。核对后打开镜像，将应用拷贝到“应用程序”。本版仅有 ad-hoc 签名，无 Developer ID 签名和 Apple 公证，首次打开可能受阻。声明最低 macOS 26.0，本次修订在 27.3 上测试，26.0 实机尚未验证。
- **Windows** 在 PowerShell 用 `Get-FileHash -Algorithm SHA256` 加文件名核对。程序未签名，SmartScreen 可能提示风险。新版 Windows x64 安装程序与便携包已在 Windows 11 x64 完成实机验证。

[全部发行附件](https://github.com/adlerliu27-ai/lextide/releases/tag/v0.12.0) · [Mac r2 对应源码](https://github.com/adlerliu27-ai/lextide/releases/download/v0.12.0/Lextide-0.12.0-r2-source.zip) · [Windows 对应源码](https://github.com/adlerliu27-ai/lextide/tree/5cdc1210b40e3d562afaca509d11c05e80b09c18)

## 开始跟读

> The bus is here. Let us go.

1. 在 Studio 粘贴短句，核对朗读正文与标点。图片可用本机 Tesseract 和语言包识别，Mac 还可以用 Apple Vision。请逐行核对识别结果。
2. 选择引擎、声音和合成语速，读完下方隐私说明再生成。导出和校验需要另装 FFmpeg 与 ffprobe。
3. 在 Listen 点一句跳转。先用 **0.8×** 听清连读，再以 **0.9×** 模仿，最后用 **1×** 同步跟读。
4. 在听读页且未编辑文字时按空格播放或暂停。Mac 用 **Cmd+Shift+F**、Windows 用 **Ctrl+Shift+F** 切换专注视图。

**隐私与离线使用**　Edge 每次合成前都需要你明确同意，获准后才将审阅过的朗读文本和语音设置发给 Microsoft。恢复在线任务需重新确认。Kokoro 需要单独准备 Python 3.13 运行环境、模型和音色，之后可本地合成。Auto 可通过语音目录检查连接，不发送文稿。Edge 就绪且可达时优先使用，否则选择已就绪的 Kokoro。合成失败不会自动切换引擎。

**r2 修订版的七档播放速度（Mac 与 Windows）**　0.75×、0.8×、0.9×、1×、1.25×、1.5×、2×。默认 1×。Studio 的语速决定新音频的读速，Listen 变速不改写 MP3、SRT 或原始字幕时间轴。窗口变窄时长路径换行排列，卡片高度随内容调整。[查看更新记录](CHANGELOG.md)。

以下为 **v0.12.0 首发版** 的界面，早于本次布局和倍率更新。

![Studio 核对朗读正文](images/carbon/studio.png)
![Listen 逐句跟读](images/carbon/listen.png)

双语模式需自行提供中文文本。TXT 每条英文字幕对应一行非空译文，SRT 的编号、条数和时间必须完全匹配。先检查对应关系再保存。软件不会自动翻译。[字幕导入规则](BILINGUAL_SUBTITLES.md) · [更多截图](../README.md#studio--listen)

## 从源码运行

在仓库根目录使用 Python 3.12–3.14 和 [uv](https://docs.astral.sh/uv/getting-started/installation/)。下例使用独立工作区，适用于 macOS。

```sh
uv sync --locked --extra desktop --group dev
uv run --no-sync --offline lextide gui --data-dir "$PWD/.artifacts/my-trial"
```

[文档目录](README.md) · [十章教程](LEARNING_GUIDE_ZH.md) · [源码地图](ARCHITECTURE.md) · [三个实验](LABS.md) · [操作与诊断](USAGE.md) · [参与贡献](../CONTRIBUTING.md)

## 项目与许可

Mingjia Liu 创建并维护本项目，用于学习 Python、软件工程与英语听读。Codex、DeepSeek 和 Antigravity 协助开发、测试及代码审阅。软件源码采用 [MIT](../LICENSE)，[品牌学习素材](../BRAND_LEARNING_LICENSE.md)、[商标](../TRADEMARKS.md)和[第三方组件](../THIRD_PARTY_NOTICES.md)各有独立条款。商业品牌使用须事先书面授权，联系 mingjial@smu.edu。

[反馈问题](https://github.com/adlerliu27-ai/lextide/issues)时请删除私人文本、文件路径和账号信息。
