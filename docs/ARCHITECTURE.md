# From passage to playback · 从文稿到播放

[Documentation · 目录](README.md) · [Labs · 实验](LABS.md)

Start with two paths. CLI preview stops at the terminal. Studio sends reviewed work to a separate process. The diagram follows a long task through export and a later playback request. The arrows show data flow across calls and processes.

先分清入口。命令行预览到终端显示为止。下面以桌面长文为例，跟踪数据怎样跨进程流动，以及用户稍后如何打开导出文件。

```mermaid
flowchart TD
    CLI[CLI preview] --> Text[Local text preview]
    Studio[Studio import or paste] --> Review[Review draft and engine]
    Review --> Worker[Worker request]
    Worker --> Gate{Review hash matches?}
    Gate -->|No| Stop[Stop]
    Gate -->|Yes| Engine{Engine}
    Engine -->|Edge| Consent{Online approval?}
    Consent -->|No| Stop
    Consent -->|Yes| Task[Chunk plan and task]
    Engine -->|Kokoro| Task
    Task --> Cache{Verified chunk?}
    Cache -->|No| Voice[Selected engine]
    Voice --> Check[Validate and cache PCM]
    Check --> Export[Assemble audio and timed cues]
    Cache -->|Yes| Export
    Export --> Files[Verified MP3 and SRT]
    Files --> Listen[Listen and seek]
```

If your viewer cannot render Mermaid, follow the numbered links below. 图表不可用时可按以下顺序阅读。

1. **Input · 输入** — [`cli.main`](../src/lextide/cli.py) returns after `_show_preview` in preview mode. [`Controller.prepare_preview` and `generate`](../src/lextide/desktop/controller.py) handle Studio actions. 先看两种入口何时停止，再看[命令行测试](../tests/test_text_cli.py)和[导入测试](../tests/test_desktop_importing.py)。
2. **Process boundary · 进程边界** — [`WorkerClient.start`](../src/lextide/desktop/process.py) launches a worker. [`_execute`](../src/lextide/desktop/worker.py) routes requests to [`dispatch`](../src/lextide/desktop/service.py). For synthesis, look at `start` and `_authorize`. [`resolve_engine`](../src/lextide/desktop/engine_policy.py) chooses a ready engine. 网络可达不代表用户同意。对照[选择策略](../tests/test_g8_engine_policy.py)和[正文审阅测试](../tests/test_desktop_service.py)。
3. **Reuse · 复用** — [`chunk_document`](../src/lextide/longform/document.py) plans text boundaries. [`create_task` and `run_task`](../src/lextide/longform/tasks.py) track progress. Follow [`LongEngine.synthesize` and `validate_pcm`](../src/lextide/longform/media.py) on a cache miss. 阅读[语义边界](../tests/test_g11_semantic.py)与[断点恢复](../tests/test_g11_recovery.py)，找出哪些块需要重做。
4. **Export · 导出** — [`assemble` and `verify_timeline`](../src/lextide/longform/media.py) connect samples and cues. [`_finish_export` and `verify_export`](../src/lextide/longform/tasks.py) handle publication and verification. 用[发布测试](../tests/test_g11_publication.py)区分临时文件与可打开的导出。
5. **Playback · 回放** — [`LocalPlayer.load`, `_apply_playback_rate` and `cue_at`](../src/lextide/desktop/player.py) use media milliseconds. [Playback tests](../tests/test_g12_playback_rate.py) cover the rate control. 改变播放速率后，走完一秒媒体所用的现实时间会变化，原始字幕的毫秒值仍然有效。
