# Learning Python Through Lextide — 从软件需求分析到真实 Python 项目开发

[文档目录](README.md) · [English edition](LEARNING_GUIDE_EN.md) · [当前源码地图](ARCHITECTURE.md) · [三个实验](LABS.md)

你已经会写 Python 函数。现在有人给你一段中英对照材料，希望明天在路上只听英文，听不清时能重听一句。你的第一个决定是什么？

先在纸上写三行：他手上有什么、他希望做什么、他怎样知道软件做对了。读到第 5 章再打开 Python 实现。本教程沿同一份学习材料，从这三行纸上的话，走到可以检验的音频、字幕与交付记录。已有的[按钮调用链教程](LEARNING_GUIDE.md)适合在需要追踪 Qt 和 Python 的具体调用时并读。

## 第 1 章　项目起源：把阅读材料带到下一次听力练习里

第一次打开一段陌生的英语材料，你可能只想按下播放。第二次遇到听不清的长句，要求就变具体了：看见正在念的那句，点一下能再听，回到同一篇材料还能找到音频和字幕。一个一次性朗读按钮只能回答其中第一个问题。

Lextide 的早期公开记录给了我们一个可以核查的起点。首个公开源码版本已经包含可编辑的朗读稿、在线合成前的确认、可选的本地引擎、MP3 和句级字幕。那时还没有图片 OCR。后来，截图也能作为输入，这才产生“把 OCR 的结果和原图放在一起核对”的需求。查项目起源时，先问哪份材料能够证明哪一个阶段，再决定能把故事追溯多远。[首个公开版本的 README](https://github.com/adlerliu27-ai/lextide/blob/341f457591dae91d083cc14b0836c6f00335cbf9/README.md) · [本教程取样版本的功能说明](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/README.md)

**开卷练习。** 写出“只听英文”可能对应的两种输入：已经准备好的纯英文稿，以及一张包含中文译文的截图。前者需要朗读，后者还需要辨认文字、分出英文、允许纠错。尝试删掉其中一步，并说出用户何时才会发现这个错误。

## 第 2 章　像工程师一样提问：把“好用”改成可判断的结果

下面五个问题可以用在自己的项目里。用你自写的一句英文和一行中文译文练习即可。

| 问题 | 在 Lextide 中怎样问 | 答案会改变什么 |
| --- | --- | --- |
| 谁在什么场景下遇到困难？ | 用户正在电脑前核对截图，还是已经开始听音频？ | 前者需要保留原图和可编辑文本，后者需要用字幕定位。 |
| 做完之后，手里应留下什么？ | 是即时发声，还是能再次打开的 MP3 和句级 SRT？ | 后者需要确定文件何时完整、怎样重开和验证。 |
| 什么可以自动，什么需要本人决定？ | 自动生成英文预览后，能否把原稿直接交给网络服务？ | 截图识别、文本筛选和同意在线发送需要各自定义边界。 |
| 哪种失败最容易被误认成成功？ | 一张中英混排图只识别出英文，结果框里已经有文字了。 | “有输出”不足以证明每行都识别完整，需要和原图对照并可修订。 |
| 哪项观察能推翻当前方案？ | 用户刚确认一句话，随后只改了一个字，旧同意还能提交吗？ | 用一次修改构成反例，同时检查发送次数、正文与摘要。 |

**动手写一条标准。** 把“保护用户隐私”改写成三个能观察的结果：选择在线引擎后看见将发送的正文、尚未同意时没有发送、正文改变后需要重新核对。然后想想，哪一条可测试到服务调用边界，哪一条必须打开真窗口才能判断是否看得清。

在源码里，引擎选择和许可是两道不同的问题。给 `resolve_engine` 一份发现结果，它可以说明某个引擎的前提是否满足。它的接口没有接收朗读稿，也没有让设备对文稿发起合成。一个专门测试检查 Auto 的连通性探测没有文稿参数。两处合读，便能说明“找到可用的在线服务”究竟证明了什么。[引擎选择的函数契约](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/desktop/engine_policy.py#L37-L48) · [连通性探测的测试](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/tests/test_g8_engine_policy.py#L132-L158)

## 第 3 章　从需求到设计：先画出正文在哪里改变

在纸上写四行，用一支笔圈出用户有权修改的地方：

1. **输入**是一份学习材料。导入文件时保留来源；如果是图片，识别结果也可能有错。
2. **处理**产生可编辑的朗读稿。文字清理可以重新运行，用户改过的稿件需要保护。
3. **交接**发生在开始生成之前。确定本次实际引擎、音色、语速和正文。如果要在线发送，向用户展示这次的内容并取得同意。
4. **输出**是音频、句级字幕和可供再次打开的任务记录。一条字幕带着开始与结束时间，播放者靠它回到相应片段。

现在故意制造一个变化：用户在第 2 行把 `fifteen` 改成 `fifty`。原图不变，原先审核过的朗读内容与当前稿已经不同。让一份状态记录承担“原文”“可编辑稿”“获准发送的字节”三个职责，就很难回答工程师随后要问的那句：“这次到底念了哪个数？”研究设计时，可以把每份资料的身份、谁可修改、何时作废分别写出来。

| 在写代码前做的约定 | 输入与预期结果 | 怎样反驳一个有漏洞的实现 |
| --- | --- | --- |
| 有意义的视觉换行在审阅前处理 | 两行组成一个英文句子，使用者能在最终稿里看见结果 | 核对完成后若又静默改写，比较实际送出的正文即可发现。 |
| 一次确认只对一次具体的在线请求有效 | 已核对的正文与参数进入这一轮授权 | 改一个数字或改音色，用原确认再提交，检查服务是否拒绝。 |
| 半份 OCR 也值得给人看 | 当前图片有可用文字但缺少预期文字类型，进入部分结果审核 | 返回空文本、超时、旧回调时，检查会不会误显示上一张图的文字。 |

**设计练习（RETROSPECTIVE_ANALYSIS）。** 如果把所有状态只保存在界面按钮上，测试程序怎样发现有人从另一入口提交了混合正文？如果校验也在服务入口执行，什么应该在创建任务前就被拒绝？先画出你的设计，然后比较两个公开测试，一个断言不合格的输入没有进入引擎或创建任务，另一个检查通过的正文保留原来的字节。第 4 章再把这些职责对照到真实模块。[提交前阻断测试](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/tests/test_g9_reading.py#L35-L57) · [已核对正文的传递测试](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/tests/test_g9_reading.py#L180-L215)

## 第 4 章　系统架构：一次 Generate 跨过哪些边界

在 Studio 输入两句英文，按下 Generate。在等待预览返回时，你把第二句的句号改成问号。这时后台处理的是哪个版本？从这个问题读源码，比从头翻遍所有模块更容易找到各层的职责。

桌面入口是 `Controller.generate`。点击时它把界面上的正文、设置、正文摘要和草稿版本存进一个字典，再请求后台预览。标为 `VERIFIED_SOURCE_CODE` 的摘录均来自下方链接的固定公开提交。这里保留了方法体中的原始缩进。[Controller.generate](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/desktop/controller.py#L1257-L1297)

```python
        signature = self._signature()
        snapshot = {
            "text": text,
            "settings": self._settings(),
            "signature": signature,
            "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
            "revision": self.revision,
        }
        self.pending_submission = snapshot
```

这里有三个不同的问题。SHA-256 用来对照正文的 UTF-8 字节；`revision` 用来发现等待期间的编辑；`signature` 用来重新核对整组选项。预览返回后，`_submit_prepared` 先检查待提交的对象仍是同一次点击，再看快照与当前草稿是否一致。即使用户把问号重新改回句号，编辑历史仍可能使待处理的点击过期。[请求返回时的复核](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/desktop/controller.py#L1306-L1325) · [编辑导致待提交点击失效的测试](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/tests/test_desktop_gui.py#L73-L103)

| 沿一次任务往下读 | 此处负责什么 | 交付给下一层的东西 |
| --- | --- | --- |
| GUI 进程中的 Controller | 把当前点击与正文、引擎、声音和语速绑定；在线发送另需明确同意 | 本次请求的快照。[开始提交](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/desktop/controller.py#L1306-L1398) |
| WorkerClient 与桌面 worker | 父进程创建私有请求文件并启动 QProcess；子进程读取请求，经 stdout 逐行发回 JSON 事件 | 业务输入和进度、结果或错误消息。[启动子进程](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/desktop/process.py#L50-L72) · [worker 入口](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/desktop/worker.py#L76-L92) |
| 服务与长文任务 | 服务复核规范化正文及许可；任务模块按计划处理各块，持久化进度 | 已核验的原始音频块、句边界及可恢复状态。[服务端启动顺序](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/desktop/service.py#L370-L409) · [块处理与检查点](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/longform/tasks.py#L506-L545) |
| 媒体组装与播放 | 按样本数合并各块；经整段编码和验证后，由播放器读取本地 MP3 与字幕 | MP3、SRT、验证记录，以及播放器当前句的位置。[编码后核验](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/longform/media.py#L675-L687) · [载入经过核验的文件](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/desktop/player.py#L75-L95) |

**沿一个失败分支检查架构。** 把提交请求里的 `approved_sha256` 换成旧值，服务应在创建任务之前返回 `TEXT_REVIEW_REQUIRED`。即使摘要正确，选择 Edge 又缺少本次发送许可，仍会返回 `ONLINE_NOT_AUTHORIZED`。正文相同与用户同意联网是服务端独立检查的两件事。[service._authorize](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/desktop/service.py#L118-L128) · [规范化正文的对照测试](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/tests/test_g9_reading.py#L158-L179)

## 第 5 章　Python 实现：一个 & 怎样改变长文的切法

用 `A&B C&D E&F G&H` 做一个可手算的实验。为方便心算，这次给两个引擎都传入 10 字节的测试预算。先预测第一块能放几个词，再读 `chunk_document` 的这一小段。[chunk_document 的输入约定和成本表](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/longform/document.py#L173-L206)

**VERIFIED_SOURCE_CODE · 生产源码摘录**

```python
    costs = [0]
    meaningful = []
    try:
        for index, char in enumerate(text):
            if unicodedata.category(char) in {"Cc", "Cf", "Cs"} and char != "\n":
                raise InputError("输入含不支持的控制/隐藏字符；请先清理文档。")
            cost = {"&": 5, "<": 4, ">": 4}.get(char) if engine_id == "edge-tts" else None
            costs.append(costs[-1] + (cost if cost is not None else len(char.encode("utf-8"))))
            if char.isalnum():
                meaningful.append(index)
```

`enumerate` 同时给出字符和原文位置。对 Edge，请求发送时的 `&` 需要按转义后的 5 字节计算；Kokoro 则按原字符的 UTF-8 长度计算。`costs` 从 0 开始，每读一个字符就追加一次累计成本。要知道原文切片 `text[a:b]` 的成本，只需求 `costs[b] - costs[a]`。`meaningful` 另记字母或数字的位置，帮助判断一个候选片段能否构成有效请求。控制或隐藏字符在这里可以触发输入错误。[选取可用分界](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/longform/document.py#L209-L261)

| 预算 10 时 | 第一块 | 整份输入 |
| --- | --- | --- |
| Edge | `A&B `，占 8 字节，包含结尾空格 | 4 块 |
| Kokoro | `A&B C&D `，占 8 字节，包含结尾空格 | 2 块 |

预算改变了每次引擎调用的边界；原稿仍保留字面上的 `&`。可把“将所有块的 `text` 按顺序接起来，等于审阅后的正文”写成一个性质，再检查每种引擎是否满足。句子与请求块也要分开计数：一个超长句可能横跨多个请求，一小段话也可能整段只发一次。[上述四块、两块与无损拼接的实际断言](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/tests/test_g3_document.py#L115-L124) · [超长句和 Unicode 的回归](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/tests/test_g3_document.py#L99-L112)

**从文本走到声音。** Edge 适配器在同一个异步流里分别处理音频字节与原生句界；Kokoro worker 对每句话调用本地模型，记录真正生成的样本数量。长文组装据累计样本数移动下一块字幕的起点，在块间写入停顿，然后编码整篇。给定 24 kHz 音频，25 ms 停顿对应 600 个样本，还没有产生毫秒时间码就能精确计数。[Edge 的两类消息](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/engines/edge.py#L50-L74) · [Kokoro 的样本计数](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/engines/kokoro_worker.py#L105-L140) · [暂停样本和字幕位置](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/longform/media.py#L608-L630)

## 第 6 章　工程故障：操作已经取消，为什么还会收到结果

设想识别图片 A 时点了取消，随即导入图片 B。A 的子进程可能已经把结果写到 stdout，消息正在等待 GUI 处理。如果返回顺序是 B、A，会发生什么？公开回归测试用手动触发回调的方式构造了这个顺序，可以逐次查看草稿和界面错误列表。[A、B 两个请求的实际测试步骤](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/tests/test_g1011_ocr_lifecycle.py#L71-L91)

下面是 `Controller._import_image` 内部接收结果的闭包。外层给每次 OCR 分配新 `token`，并保存当时的 `revision`。[创建请求标识与完成回调](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/desktop/controller.py#L958-L992)

**VERIFIED_SOURCE_CODE · 生产源码摘录**

```python
        consumed = False

        def completed(data, input_path):
            nonlocal consumed
            if consumed or self.closing or self.ocr_request is not token:
                return
            consumed = True
            if self.revision != revision:
                if finish():
                    self._imported(data, revision)  # Existing late-edit rejection.
                return
```

`self.ocr_request is not token` 排除被另一请求取代的结果；`consumed` 排除同一回调被消费两次。`nonlocal` 允许内层函数更新外层这次识别专属的变量。如果请求仍有效，但用户改过正在编辑的草稿，版本检查将结果交给已有的“草稿已改”处理。取消按钮同时使标识失效并通知 worker 中断，分别处理已经排队的旧消息和仍在工作的进程。[取消动作和晚到编辑的处理](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/desktop/controller.py#L1087-L1106)

**另一个故障有不同的恢复成本。** 四块长文合成到第 2 块时失败，再次运行时，程序先核验任务原有的 WAV 和共享缓存。若第 1 块仍完整，就继续沿用其实际音频。若只有某一块的两个副本都损坏，就只重做这一块。读缓存会花文件 I/O 去核对字节数、摘要与时间元数据；这笔开销换来的是损坏文件不会因为名字或请求键正确而混进导出。[Cache.load 的命中条件](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/longform/storage.py#L321-L355) · [两份文件损坏、单块重做的测试](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/tests/test_g3_tasks.py#L159-L175)

**迁移也能用同一个问题来研究。** GitHub 上的 G10.2.3 提交把项目自写的 Swift 工具改成 Python。识别仍由 macOS 的 Apple Vision 执行，Python worker 通过 PyObjC 调用原生框架。沿着输入先读文件大小和解码限制，再读识别请求；这能说明实现语言变了，哪些边界仍需照常验证。把“能列出支持语言”“能识别一张图”“未勾选核对时不能采用”分别写成三个测试，判断哪些要求真实框架，哪些需要真实窗口。 [迁移提交](https://github.com/adlerliu27-ai/lextide/commit/5168447841747169bbe915941f62adabb5c0e997) · [读取和解码边界](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/desktop/vision_ocr_worker.py#L59-L125) · [Vision 请求实现](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/desktop/vision_ocr_worker.py#L167-L178) · [真实框架测试](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/tests/test_g1023_vision_ocr_worker.py#L64-L97) · [冻结 App 的审核探针](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/scripts/qa_frozen_ocr.py#L589-L610)

## 第 7 章　测试：怎样证明恢复成功，而且没有偷偷从头再做

先在纸上列出预期：总共四块，第 1 块已成功，第 2 块首次失败。恢复后还要运行第 2、3、4 块，所以两轮合计 5 次引擎调用。若最终只有一个可播放的文件，仍无法知道第 1 块是否被重复生成。

项目用 `FakeEngine` 记录调用，并在指定次数抛错；成功时它写出小而可解码的 24 kHz PCM。每次成功生成的样本长度随调用次数变化，即使重新处理同一块，也能从时长、元数据或摘要看到差异。下面摘录的是项目真实的回归测试（`tests/test_g3_tasks.py`），观察恢复前后的差异。[替身怎样记录调用和生成 WAV](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/tests/test_g3_tasks.py#L27-L86) · [失败、恢复与导出断言](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/tests/test_g3_tasks.py#L108-L129)

```python
    output = run(task)
    finished = read_json(task / "task.json")
    assert len(engine.calls) == 5
    assert [c["attempts"] for c in finished["chunks"]] == [1, 2, 1, 1]
    assert finished["chunks"][0]["metadata"] == first["metadata"]
    assert finished["chunks"][0]["artifact_sha256"] == first["artifact_sha256"]
    report = verify_job(output)
    assert report["status"] == "valid" and report["text_coverage"]["verified"]
    expected_samples = sum(c["metadata"]["samples"] for c in finished["chunks"]) + 3 * 600
    assert report["audio"]["decoded_samples_per_channel"] == expected_samples
```

第一组断言检查做了多少工作，每块的尝试数应为 `[1, 2, 1, 1]`。第二组比较第 1 块在两次运行间的元数据及文件 SHA。最后一组重新读取导出结果：四个块之间有三处 25 ms 停顿，故解码样本数应等于各块之和加上 `3 × 600`。其中任一组失败，都能把调查缩小到重试策略、文件复用或音频组装的一段。

| 还想验证什么 | 用哪种测试观察 | 可以据此判断什么 |
| --- | --- | --- |
| 分块是否保持原文 | 纯函数测试，用固定文本和预算比较每个片段 | 预算、边界和拼接性质。[分块断言](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/tests/test_g3_document.py#L115-L124) |
| GUI 是否真的能收到子进程消息 | 启动真实 QProcess 做本地预览，等待完成信号，查未清理的请求文件 | 进程启动、消息格式和清理是否配合。[QProcess 测试](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/tests/test_desktop_gui.py#L345-L357) |
| 请求有没有携带正确 voice/rate | 用模拟的 Edge 事件流捕捉调用参数 | 适配器向上游传了什么、怎样处理回应。真实服务连通性和听感要另作验证。[Edge 流测试](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/tests/test_edge.py#L22-L45) |

**动手复查。** 在依赖与 FFmpeg 已按仓库说明准备好的源码环境，从仓库根目录运行 `.venv/bin/pytest -q tests/test_g3_tasks.py::test_failed_chunk_resume_skips_saved_samples_and_exports_real_pcm`。读到 `engine.fail_at = 2` 后先遮住末尾断言，分别写下首次失败时的四块状态、恢复后的尝试次数和总样本数公式，再打开断言对照。这个练习不需要调用在线 TTS 或下载离线模型。[公开测试环境与测试范围](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/README.md#L191-L213)

## 第 8 章　从开发到交付：读者拿到的究竟是什么？

假设你把字幕定位修好，准备告诉同学“可以试了”。先写下你实际验证过的三个对象：你改的函数、读者能够取得的源码、读者双击的应用。它们各有自己的检查办法。在本教程引用的版本，README 将 v0.10.0 列为带标签的源码发行版，main 还包含后续界面与 Python 版 macOS 工具，公开分发形态为源码。 [公开版本说明](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/README.md#L9)

| 交付步骤 | Lextide 实际怎样做 | 读者能据此检验什么 |
| --- | --- | --- |
| 固定源码与依赖 | 从具体提交开始，依赖按锁文件同步。CI 在 Python 3.13 上做格式、语法与选定离线测试，再安装桌面依赖和 FFmpeg 运行 OCR 回归。 | 到工作流中查找自己的测试文件。一次绿色 CI 只能说明这份工作流所选的检查成功。 [CI 的实际步骤](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/.github/workflows/ci.yml#L21) |
| 准备可审阅的源码包 | `prepare_snapshot` 选择已跟踪且在允许范围内的文件，记录提交及清单；默认拒绝脏工作树。它生成的候选保留 `BLOCKED` 状态，供发布前另行审阅。 | 在测试中分别找“同样输入可重复导出”“已有输出不被覆盖”和“未跟踪文件未加入”。 [导出函数](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/scripts/prepare_source_snapshot.py#L187) · [复现与覆盖测试](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/tests/test_source_snapshot.py#L67) |
| 验证冻结的 App | 构建脚本检查 App 签名结构，实际启动包内程序查询 Vision 语言，核对返回 JSON，再写 bundle 文件清单并压缩。 | 包内 worker 缺失时，即使应用能打开主窗口，探针也会暴露问题。探针成功只验证了语言清点，还需用图片测实际识别。 [冻结应用探针](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/scripts/build_macos.py#L212) |
| 说明交付边界 | 公开说明列出 Apple Silicon 开发包与已验证环境，源码依赖及运行入口也单列。签名检查、开发包本机运行、向他人分发已公证安装包是不同的证据。 | 记录提交、运行环境、入口、结果和未测条件。找到文件后先确认它是源码快照、开发包还是公开版本。 [运行条件](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/README.md#L53) · [构建清单](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/scripts/build_macos.py#L218) |

**练习。** 假设你改了字幕的相邻区间判断，在直接函数测试中看到期望结果。写下接下来两项验收：第一项让代码读一份真正的 SRT，第二项在播放器里把位置拖到两句交界处。给每项写一个故障现象。这样同学反馈“有时亮错句”时，你可以分别排查时间解析、句子定位和界面更新。 [SRT 校验](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/subtitles.py#L376) · [播放器位置回调](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/desktop/player.py#L114)

## 第 9 章　学到了什么：用四个问题检验自己的理解

1. **文件没有改，为什么还要再次确认要朗读的正文？** 文件摘要绑定读入的字节。用户可以在 Studio 改稿、换声线或改变引擎，因此真正发送前还要核对当次请求。试着沿 `import_document` 的返回字典和服务的 _authorize 函数，分别指出摘要是在何时生成、用什么输入核对。拒绝授权的测试还检查引擎调用和输出副作用。 [导入与来源摘要](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/desktop/importing.py#L469) · [服务授权](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/desktop/service.py#L118) · [拒绝授权测试](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/tests/test_jobs.py#L42)
2. **两段能独立播放的 MP3 为什么不直接拼起来？** 长文合成先累加 PCM 样本，用这些样本定位字幕和段间停顿，再进行一次最终编码。检查时可以把输入样本数、实际解码样本数和编码器记录对账。仅用播放器打开文件，发现不了所有整帧截尾问题。 [长文组装](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/longform/media.py#L538) · [整帧截断的反例](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/tests/test_g3_roundtrip.py#L102)
3. **OCR 出现了正确语言的字母，如何知道整页都识别对了？** 语言、输出长度、非空与错误状态是程序可以查的条件。字形相似、少一行、行顺序变化需要对原图或真值检查。项目让待审核稿在编辑后清空原来的勾选；测试也直接检查“先勾选，再编辑”这类状态变化。 [OCR 结果和限制](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/desktop/image_ocr.py#L244) · [编辑后重新确认](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/desktop/ocr_ui.py#L262) · [对话框测试](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/tests/test_g10_partial_review_gui.py#L41)
4. **同一句字幕为什么可以在稍后再次出现？** 唯一的一次播放事件由它的时间区间定位。同一段英语可能在练习中重复读两遍，按文本去重会丢掉后一段。给出两个相同的文本、不同的合法时段，再说明应在哪些毫秒显示哪个序号。 [重复朗读的测试](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/tests/test_subtitles.py#L133) · [按时间找句子](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/desktop/player.py#L22)

给自己的答案加一列“我会怎样推翻它”。能举出一项确实应失败的输入，再指出断言检查的是返回值、状态还是副作用，你就可以把同样的方法用在自己的项目上。

## 第 10 章　继续学习：独立做一个字幕定位器

**目标。** 写一个本地命令行小程序 `cue_lookup`。输入一份很小的 UTF-8 SRT 和一个毫秒位置，输出此刻的字幕。只需 Python 标准库；此题是独立教学练习（`TEACHING_EXAMPLE`），题目由本章定义，可以从空目录开始。Lextide 有可对照的生产代码，建议先完成自己的首版，再比较解析和区间判断。 [公开的时间转换](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/subtitles.py#L215) · [播放器的区间约定](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/desktop/player.py#L22)

**先约定接口。** 运行 `python cue_lookup.py sample.srt 1200`。本练习限定字幕编号从 1 连续递增，每段包含一个整数序号、一个时间行和至少一行非空正文，支持 LF 与 CRLF；多行正文用一个空格连接后输出。起止时刻遵守 HH:MM:SS,mmm，分钟、秒取 00–59；起点包含、终点排除。相邻区间可以相接，也可留有静默。查询位置必须是非负整数。

把下列内容保存为 `sample.srt`。刻意让第一、第三段说同一句话，便于检验你有没有错误地按文本去重。

```text
1
00:00:00,000 --> 00:00:01,000
Read again.

2
00:00:01,200 --> 00:00:02,000
Listen closely.

3
00:00:02,000 --> 00:00:02,600
Read again.
```

**把实现拆成三个能各自测的函数。** `parse_time(value) -> int` 把时刻转为整数毫秒。`parse_srt(text)` 返回按序排列的记录，每条有序号、起点、终点、正文；遇到逆序、重叠、空正文、错误格式或跳号就停止。`find_cue(cues, position)` 返回命中的记录或 `None`。命令行层负责读文件、把正常结果写到标准输出，并把错误原因写到标准错误。合法查询落在静默段时输出单行 `GAP`，退出码仍为 0。

| 验收场景 | 输入或改动 | 可直接断言的结果 |
| --- | --- | --- |
| 起点与第一句末端 | 0、999 ms | 均输出 `1 Read again.`，退出码 0 |
| 句间静默 | 1000、1199 ms | 均输出 `GAP`，退出码 0 |
| 进入下一句 | 1200、1999 ms | 均输出 `2 Listen closely.` |
| 无缝衔接与重复文本 | 2000、2599 ms | 均输出 `3 Read again.`；2600 ms 输出 `GAP` |
| 文件无法解析 | 把第二句起点改为 00:00:00,900，或把 2 改为 4 | 退出码 2，标准错误含出错字幕块的序号或所在位置，标准输出为空 |
| 参数或文件非法 | 分别传 `-1`、`abc`、不存在的文件 | 每次均退出 2，标准错误指明无效位置或文件无法读取，标准输出为空 |
| 系统换行不同 | 把同一文件保存成 CRLF | 与 LF 的全部查询逐字一致 |

**完成标准。** 先为时间转换写一组表驱动测试，再为命中、静默、重叠和坏参数写回归测试。最后从命令行跑一次真实文件，分别记录标准输出、标准错误和退出码。若用线性扫描写成了正确首版，可以换成二分查找重跑同一组用例；若忘记在二分后再判断终点，1000 ms 的用例就会失败。项目中的 `cue_at` 正好展示了这一步。 [二分后的终点判断](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/desktop/player.py#L22)
