# Three small experiments · 三个小实验

[Documentation · 目录](README.md) · [Code map · 源码地图](ARCHITECTURE.md)

Use a local checkout, uv and Python 3.13. Run the commands in the repository root in a macOS shell. Dependency setup can require internet access. After setup these exercises need no online synthesis, speech model or personal data.

在仓库根目录运行。首次安装依赖可能联网。以下练习不发送正文，也不需要模型。Windows 可把第二个实验的 Python 代码保存到临时文件再执行，第三个实验用 PowerShell 设置 `$env:QT_QPA_PLATFORM="offscreen"`。

## 1. Inspect a preview · 观察预览

Find out what [`main`](../src/lextide/cli.py) prints before speech generation. Only the core dependencies are needed. 先装核心环境，再离线查看短句。无需 Qt。

```sh
uv sync --locked --no-default-groups --group dev --python 3.13
uv run --no-sync --offline lextide preview --text "The bus is here. Let us go."
```

Expect the two sentences, zero cleaning actions and a fingerprint beginning with `3347827e`. No MP3 is created. If `lextide` is missing, check the working directory and first command. 两句原文都应显示，清理记录为零。找不到命令时检查所在目录和依赖安装结果。

**Try it · 自测** — Change the period to a question mark. Does the fingerprint change? 修改标点后，还能沿用原来的正文确认吗？ [Tests](../tests/test_text_cli.py)

## 2. Locate a cue · 判断字幕边界

[`cue_at`](../src/lextide/desktop/player.py) uses the start time inclusively and the end time exclusively. Install the desktop extra because the module imports Qt. No player window or audio file is needed. 用两个区间观察句尾和空白，模块导入需要 Qt。

```sh
uv sync --locked --extra desktop --group dev --python 3.13
uv run --no-sync --offline python - <<'PY'
from lextide.desktop.player import cue_at

cues = [{"start_ms": 100, "end_ms": 400}, {"start_ms": 500, "end_ms": 700}]
starts = [cue["start_ms"] for cue in cues]
for position in (99, 100, 399, 400, 450, 500, 700):
    print(position, cue_at(cues, starts, position))
PY
```

The second column reads `None, 0, 0, None, None, 1, None`. If PySide6 is missing, repeat the desktop sync. 400 和 450 毫秒都在第一句之后，第二句尚未开始。

**Try it · 自测** — Move the second start to 400 and rebuild `starts`. Which cue owns 400? 第二句提前后，应显示哪一句？ [Tests](../tests/test_g9_listen.py)

## 3. Resize once · 一次布局更新

Keep the desktop environment. Read [`SettingsPathRows` and `_PathGrid.heightForWidth`](../src/lextide/desktop/presentation/settings_layout.py). Compare the predicted height with the actual card after one layout cycle. 观察路径控件切换排列时，父卡片怎样按目标宽度取得高度。

```sh
QT_QPA_PLATFORM=offscreen uv run --no-sync --offline python -m pytest -q \
  tests/ui/test_ui_settings_responsive.py::test_diagnostic_heights_follow_width_in_one_settle
```

Expect **2 passed**, one per language. A skip can indicate missing Qt. A failure reports the width being checked. Inspect the [width sequence and assertions](../tests/ui/test_ui_settings_responsive.py) before changing anything. 英文和中文分别验证。跳过时先查 Qt，失败时对照目标宽度与实际高度。离屏结果不能代替实体宽屏检查。

**Try it · 自测** — Why must both columns use the larger height? 如果只按旧宽度计算，变窄与变宽时分别会看到什么？
