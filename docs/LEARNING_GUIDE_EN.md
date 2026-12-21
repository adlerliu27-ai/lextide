# Learning Python Through Lextide — From Software Requirements to a Working Python Application

[Documentation](README.md) · [中文十章教程](LEARNING_GUIDE_ZH.md) · [Current source map](ARCHITECTURE.md) · [Three labs](LABS.md)

You already know how to write a Python function. Someone hands you a passage in English with a Chinese translation. They want to listen to just the English on the way to work tomorrow and replay any sentence they miss. What would you decide first?

Write three lines on paper. What does the listener have? What do they want to do? How will they know the software got it right? Keep the Python implementation closed until Chapter 5. We’ll follow that same passage from those three lines to audio, subtitles, and a record of what was delivered, all of which you can check. When you want to trace a specific call from Qt into Python, read the companion [guide that follows a button click (in Chinese)](LEARNING_GUIDE.md).

## Chapter 1 — Why Lextide Exists: Turning Reading Material into Listening Practice

The first time you open an unfamiliar English passage, pressing Play might be enough. Then you miss a long sentence. Now you want to see which sentence is playing, click it to hear it again, and find the audio and subtitles when you reopen the passage tomorrow. A button that reads the text aloud once solves only the first of those problems.

Lextide’s early public record gives us a starting point we can check. The first public source release already had an editable reading draft, confirmation before online synthesis, an optional local engine, MP3 output, and sentence-level subtitles. Image OCR came later. Once screenshots became a possible input, learners also needed a way to check recognized text against the original image. When tracing a project’s origins, ask which source documents each stage and how far back the evidence goes. [README from the first public release](https://github.com/adlerliu27-ai/lextide/blob/341f457591dae91d083cc14b0836c6f00335cbf9/README.md) · [Feature description at the revision used in this guide](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/README.md)

**Opening exercise.** Write down two inputs that fit the request “I only want to hear the English.” One is a prepared English script. The other is a screenshot that also contains a Chinese translation. The first needs to be read aloud. The second also needs text recognition, a way to extract the English, and a chance to correct mistakes. Take one of those steps away. At what point would the listener discover what went wrong?

## Chapter 2 — Ask an Engineer’s Questions: Make “Easy to Use” Testable

You can use the following five questions on your own project. For this exercise, write one English sentence and one line of Chinese translation.

| Question | How it applies to Lextide | How the answer shapes the design |
| --- | --- | --- |
| Who is having trouble, and when? | Is the learner at the computer checking a screenshot, or already listening? | Checking requires the original image and editable text. Listening requires subtitles that can take the learner to a particular sentence. |
| What should the learner have at the end? | Spoken audio right now, or an MP3 and a sentence-level SRT file they can reopen? | Delivering files means deciding when they are complete and how to reopen and verify them. |
| What can happen automatically, and what does the learner decide? | Once the English preview is ready, may the app send the original passage directly to a network service? | Recognizing a screenshot, selecting text, and authorizing an online transfer each need their own rules. |
| Which failure would be easiest to mistake for success? | A bilingual image yields only English, but the results box already contains text. | A nonempty result tells us little about missing lines. The learner needs to compare it with the image and correct it. |
| What observation would expose a flaw in the design? | The user approves a sentence, then changes one character. Can the old approval still submit it? | Make that single edit and check the number of sends, the submitted text, and its digest. |

**Write one acceptance criterion.** Turn “protect the user’s privacy” into three observable outcomes. Selecting the online engine shows the exact text to be sent. Nothing is sent before consent. Editing the text requires a fresh review. Which outcomes can a test observe at the service boundary? Which one needs a real window so you can judge whether the user can actually read what they are approving?

The source code treats engine selection and permission to send text as separate decisions. Give `resolve_engine` the results of engine discovery and it can tell you whether an engine’s prerequisites are met. Its interface takes no reading text and starts no synthesis. A dedicated test checks that Auto’s connectivity probe has no document argument. Read the function and the test together to see exactly what “an online service is available” establishes. [Engine-selection contract](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/desktop/engine_policy.py#L37-L48) · [Connectivity probe test](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/tests/test_g8_engine_policy.py#L132-L158)

## Chapter 3 — From Requirements to Design: Mark Where the Text Can Change

Write these four lines on paper and circle the places where the user can make a change.

1. **Input.** Start with a piece of study material. Preserve the source when importing a file. If it is an image, expect that recognition may introduce errors.
2. **Processing.** Produce an editable reading draft. Text cleanup can run again, so the design needs to protect the user’s edits.
3. **Handoff.** Before generation starts, establish the actual engine, voice, speaking rate, and text for this run. If the text will go online, show it to the user and obtain consent.
4. **Output.** Produce audio, sentence-level subtitles, and a task record that can be reopened. Each subtitle cue has a start and end time so the listener can return to that passage.

Now introduce a change on purpose. At step 2 the user replaces `fifteen` with `fifty`. The original image stays the same, but the reviewed text and the current draft now differ. If one state record stands for the original, the editable draft, and the bytes approved for sending, a simple question becomes hard to answer: “Which number did this run actually read aloud?” For each representation, write down what identifies it, who can change it, and when it becomes stale.

| Agreement to make before coding | Input and expected result | How to expose a faulty implementation |
| --- | --- | --- |
| Resolve visual line breaks that affect reading before review. | An English sentence wraps across two lines. The user can see the reflowed sentence in the final draft. | If something silently rewrites the text after review, compare the reviewed text with what was actually sent. |
| Each approval applies to one specific online request. | The authorization covers the reviewed text and parameters for this run. | Change a number or the voice, then try submitting with the old approval. Check that the service refuses. |
| Even a partial OCR result can be worth reviewing. | The current image yields usable text but an expected script is missing. The app opens the partial-review flow. | Return empty text, cause a timeout, or deliver a late callback. Check whether any of them brings back text from the previous image. |

**Design exercise (`RETROSPECTIVE_ANALYSIS`).** If all validation lived in the state of a GUI button, how would a test catch mixed-language text submitted through another entry point? If the service validates requests too, which inputs should it reject before creating a task? Sketch your own design, then compare two public tests. One checks that invalid input reaches neither the engine nor a new task. The other checks that accepted text keeps its original bytes. In Chapter 4 we’ll trace these responsibilities to their modules. [Pre-submission rejection test](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/tests/test_g9_reading.py#L35-L57) · [Test for passing through the exact reviewed text](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/tests/test_g9_reading.py#L180-L215)

## Chapter 4 — System Architecture: What Happens When You Click Generate?

Type two English sentences into Studio and click Generate. While you wait for the preview, change the period at the end of the second sentence to a question mark. Which version is the background process working on? Following that question through the source makes it easier to see what each layer does.

The desktop entry point is `Controller.generate`. When you click Generate, it saves the text from the editor, the settings, the text digest, and the draft revision in a dictionary, then requests a preview in the background. Excerpts marked `VERIFIED_SOURCE_CODE` come from the specific public commit linked below. The indentation here is as it appears in the method body. [Controller.generate](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/desktop/controller.py#L1257-L1297)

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

Each field answers a different question. The SHA-256 digest tells you whether the UTF-8 bytes of the text match. The `revision` tells you whether someone edited the draft while the preview was pending. The `signature` lets the controller recheck the full set of options. When the preview comes back, `_submit_prepared` first checks that the pending submission still belongs to the same click, then compares the snapshot with the current draft. Even if you change the question mark back to a period, the intervening edits can invalidate that click. [Checks when the preview returns](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/desktop/controller.py#L1306-L1325) · [Test showing how an edit invalidates a pending click](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/tests/test_desktop_gui.py#L73-L103)

| Follow one task through the code | What this layer does | What it passes on |
| --- | --- | --- |
| Controller in the GUI process | Ties the click to the current text, engine, voice, and speech rate. Sending the text online also requires explicit consent. | A snapshot of this request. [Starting a submission](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/desktop/controller.py#L1306-L1398) |
| WorkerClient and the desktop worker | The parent process creates a private request file and starts a QProcess. The child reads the request and sends JSON events back on stdout, one per line. | The input for the task, followed by messages reporting progress, results, or errors. [Starting the child process](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/desktop/process.py#L50-L72) · [Worker entry point](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/desktop/worker.py#L76-L92) |
| Service and long-form task processing | The service rechecks the normalized text and authorization. The task module processes each chunk according to the plan and saves its progress. | Verified raw audio chunks, sentence boundaries, and the state needed to resume. [How the service starts a task](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/desktop/service.py#L370-L409) · [Chunk processing and checkpoints](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/longform/tasks.py#L506-L545) |
| Media assembly and playback | The assembler joins chunks by sample count, then encodes and verifies the complete recording. The player reads the local MP3 and subtitles. | The MP3, the SRT file, the verification record, and the position of the current sentence in the player. [Verification after encoding](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/longform/media.py#L675-L687) · [Loading verified files](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/desktop/player.py#L75-L95) |

**Trace a failure through the architecture.** Replace `approved_sha256` in the submission request with an old value. The service should return `TEXT_REVIEW_REQUIRED` before it creates a task. Even with the correct digest, choosing Edge without authorizing this transmission returns `ONLINE_NOT_AUTHORIZED`. The service checks independently whether the text matches and whether the user agreed to send it online. [service._authorize](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/desktop/service.py#L118-L128) · [Test comparing the normalized text](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/tests/test_g9_reading.py#L158-L179)

## Chapter 5 — Python Implementation: How an Ampersand Changes Where a Document Is Split

Try an example you can work out by hand using `A&B C&D E&F G&H`. Give both engines a 10-byte budget for this test to keep the arithmetic simple. Predict how many words will fit in the first chunk, then read this excerpt from `chunk_document`. [Input requirements and cost table in chunk_document](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/longform/document.py#L173-L206)

**VERIFIED_SOURCE_CODE · Production source excerpt**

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

`enumerate` gives you each character and its position in the original text. For Edge, an `&` costs 5 bytes because it is escaped when the request is sent. For Kokoro, it costs the UTF-8 length of the original character. The `costs` list starts at 0 and records the running total after each character. The cost of the slice `text[a:b]` is simply `costs[b] - costs[a]`. The separate `meaningful` list records the positions of letters and digits so the code can tell whether a candidate chunk can form a valid request. A control or hidden character can trigger an input error here. [Choosing a valid split point](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/longform/document.py#L209-L261)

| Engine with a 10-byte budget | First chunk | Whole input |
| --- | --- | --- |
| Edge | `A&B `, 8 bytes including the trailing space | 4 chunks |
| Kokoro | `A&B C&D `, 8 bytes including the trailing space | 2 chunks |

The budget determines where each engine call ends. The draft keeps its literal `&`. Try stating this as a property and checking it for each engine: joining every chunk’s `text` in order reproduces the reviewed text exactly. Count sentences and request chunks separately. A long sentence can span several requests, while a short passage may fit into one. [Assertions for four chunks, two chunks, and exact reassembly](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/tests/test_g3_document.py#L115-L124) · [Regression tests for long sentences and Unicode](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/tests/test_g3_document.py#L99-L112)

**From text to audio.** The Edge adapter handles audio bytes and native sentence boundaries separately within the same asynchronous stream. The Kokoro worker calls the local model for each sentence and records how many samples it actually produces. The long-form assembler uses the running sample count to position the next chunk’s subtitles, inserts pauses between chunks, and then encodes the entire document. At 24 kHz, a 25 ms pause is exactly 600 samples. You can count those samples before generating any millisecond timestamps. [The two kinds of Edge messages](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/engines/edge.py#L50-L74) · [How Kokoro counts samples](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/engines/kokoro_worker.py#L105-L140) · [Pause samples and subtitle placement](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/longform/media.py#L608-L630)

## Chapter 6 — Engineering Failures: Why Can a Result Arrive After You Cancel?

Suppose you cancel OCR on image A and immediately import image B. The child process for A may already have written its result to stdout, leaving the message queued for the GUI. What happens if the results arrive in the order B, then A? The public regression test triggers the callbacks manually in that order so you can inspect the draft and the list of errors in the GUI after each callback. [Test steps for requests A and B](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/tests/test_g1011_ocr_lifecycle.py#L71-L91)

The following closure inside `Controller._import_image` receives the result. The enclosing method assigns each OCR request a fresh `token` and saves the current `revision`. [Creating the request token and completion callback](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/desktop/controller.py#L958-L992)

**VERIFIED_SOURCE_CODE · Production source excerpt**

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

`self.ocr_request is not token` discards results from a request that another request has replaced. The `consumed` flag prevents the same callback from handling a result twice. With `nonlocal`, the inner function can update the variable that the enclosing method created for this OCR request. If the request is still current but the user has edited the draft, the revision check passes the result to the existing handler for a changed draft. Clicking Cancel both invalidates the token and signals the worker to stop. The first action handles old messages already in the queue, and the second handles a process that is still running. [Cancellation and handling edits made while OCR is running](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/desktop/controller.py#L1087-L1106)

**A different failure has a different recovery cost.** Suppose synthesis of a four-chunk document fails on the second chunk. On the next run, the program first verifies the task’s existing WAV files and the shared cache. If the first chunk is intact, it reuses the audio already generated. If just one chunk has two damaged copies, it regenerates only that chunk. Reading the cache costs file I/O to verify byte counts, digests, and timing metadata. Those checks keep a damaged file out of the export even when it has the right name or request key. [What counts as a hit in Cache.load](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/longform/storage.py#L321-L355) · [Test showing that two damaged copies require one chunk to be regenerated](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/tests/test_g3_tasks.py#L159-L175)

**Ask the same question about a migration.** The G10.2.3 commit on GitHub ported the project’s own Swift utilities to Python. Apple Vision on macOS still performs recognition, and the Python worker calls the native framework through PyObjC. Follow an input through the file-size and decoding limits, then read the recognition request. Which boundaries still need checking after the change of language? Write three separate tests: one for listing supported languages, one for recognizing text in an image, and one for preventing the user from accepting a result while the review checkbox is unchecked. Decide which tests need the real framework and which need a real application window. [Migration commit](https://github.com/adlerliu27-ai/lextide/commit/5168447841747169bbe915941f62adabb5c0e997) · [File reading and decoding limits](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/desktop/vision_ocr_worker.py#L59-L125) · [Vision request implementation](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/desktop/vision_ocr_worker.py#L167-L178) · [Tests using the real framework](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/tests/test_g1023_vision_ocr_worker.py#L64-L97) · [Review check in the packaged app](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/scripts/qa_frozen_ocr.py#L589-L610)

## Chapter 7 — Testing: How Can You Tell a Job Resumed Where It Left Off?

Write down what you expect before you run the test. There are four chunks. The first succeeds, and the second fails on its first attempt. When the job resumes, the engine still has to process chunks 2, 3, and 4. That adds up to five engine calls across the two runs. A playable file at the end tells you nothing about whether the engine generated the first chunk twice.

Lextide uses a `FakeEngine` that records each call and raises an exception on whichever call the test specifies. On success, it writes a short, decodable 24 kHz PCM recording. The number of samples depends on the call count. If the engine processes the same chunk twice, the difference shows up in the duration, the metadata, or the file hash. This excerpt from the project's regression test (`tests/test_g3_tasks.py`) shows what to compare before and after the job resumes. [How the test double records calls and writes WAV files](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/tests/test_g3_tasks.py#L27-L86) · [Assertions for failure, resumption, and export](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/tests/test_g3_tasks.py#L108-L129)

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

The first set of assertions checks how much work the engine did. The attempt counts for the four chunks should be `[1, 2, 1, 1]`. The second set compares the first chunk's metadata and SHA-256 file hash across runs. The final set reads the exported files back. Four chunks have three 25 ms pauses between them, so the decoded sample count should equal the sum of the chunks' sample counts plus `3 × 600`. A failing assertion narrows the search to the retry logic, the reuse of saved files, or the assembly of the final audio.

| What else would you like to verify? | How can you test it? | What can you learn? |
| --- | --- | --- |
| Does chunking preserve the original text? | Test the pure function with a fixed text and byte budget. Compare each chunk with its expected value. | You can check the budget, the chunk boundaries, and whether joining the chunks reproduces the text. [Chunking assertions](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/tests/test_g3_document.py#L115-L124) |
| Does the GUI actually receive messages from the child process? | Start a real QProcess for a local preview, wait for the completion signal, and check for leftover request files. | You can see whether process startup, the message format, and cleanup work together. [QProcess test](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/tests/test_desktop_gui.py#L345-L357) |
| Does the request carry the correct voice and rate? | Capture the call arguments using a simulated stream of Edge events. | You can see what the adapter sends upstream and how it handles the response. You still need to test connectivity to the live service and listen to the audio to judge how it sounds. [Edge stream test](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/tests/test_edge.py#L22-L45) |

**Try the test yourself.** Set up the dependencies and FFmpeg as described in the repository, then run `.venv/bin/pytest -q tests/test_g3_tasks.py::test_failed_chunk_resume_skips_saved_samples_and_exports_real_pcm` from the repository root. When you reach `engine.fail_at = 2`, cover the final assertions. Write down the state of each chunk after the first failure, the attempt counts after the job resumes, and the formula for the total sample count. Uncover the assertions and compare. You can complete the exercise without calling an online TTS service or downloading an offline model. [Public test setup and scope](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/README.md#L191-L213)

## Chapter 8 — From Development to Delivery: What Do Readers Get When You Ship?

Suppose you’ve fixed subtitle highlighting and you’re about to tell a classmate, “It’s ready to try.” What have you actually verified about the function you changed, the source code your classmate can obtain, and the app they can double-click? Write down your checks for each. Each calls for a different check. In the revision cited here, the README lists v0.10.0 as a tagged source release. The main branch also contains later interface changes and Python-based macOS tools. The public distribution is source code. [Public release notes](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/README.md#L9)

| Delivery step | What Lextide does | What you can verify |
| --- | --- | --- |
| Pin the source and dependencies | Start from a specific commit and sync dependencies from the lockfile. CI runs formatting and syntax checks and selected offline tests on Python 3.13. It then installs the desktop dependencies and FFmpeg and runs the OCR regression tests. | Look for your test file in the workflow. A green CI run confirms only the checks that workflow selected. [CI workflow steps](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/.github/workflows/ci.yml#L21) |
| Prepare a source archive for review | `prepare_snapshot` selects tracked files within the allowed scope, records the commit, and writes a manifest. By default it refuses to run on a dirty working tree. The resulting release candidate keeps its `BLOCKED` status pending a separate pre-release review. | Find the tests that show the same inputs produce the same export, existing outputs survive a second attempt, and untracked files stay out of the archive. [Export function](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/scripts/prepare_source_snapshot.py#L187) · [Reproducibility and overwrite tests](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/tests/test_source_snapshot.py#L67) |
| Verify the frozen app | The build script checks the app’s code-signature structure, launches the bundled executable to query the languages Vision supports, and checks the JSON response. It then writes a manifest of the files in the bundle and compresses the bundle. | If the worker is missing from the bundle, the probe exposes the problem even when the main window opens. A successful probe verifies the language list. Use an image to test recognition itself. [Frozen-app probe](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/scripts/build_macos.py#L212) |
| Document what was delivered | The public notes describe the Apple Silicon development build and the environment where it was verified. They list the dependencies and entry points for running from source separately. Checking a signature, running a development build locally, and distributing a notarized installer each provide different evidence. | Record the commit, runtime environment, entry point, outcome, and untested conditions. When you find a download, first establish whether it is a source snapshot, a development build, or a public release. [Runtime requirements](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/README.md#L53) · [Build manifest](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/scripts/build_macos.py#L218) |

**Exercise.** Suppose you changed how the player handles adjacent subtitle intervals and a direct test of the function gives the expected result. Write down two further acceptance checks. First, have the code read an actual SRT file. Then drag the playhead to the boundary between two cues. For each check, describe one symptom you might see if it failed. When a classmate reports that “sometimes the wrong line lights up,” you can then investigate timestamp parsing, cue lookup, and interface updates separately. [SRT validation](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/subtitles.py#L376) · [Player position callback](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/desktop/player.py#L114)

## Chapter 9 — Four Questions to Test Your Understanding

1. **If the file hasn’t changed, why confirm the text to be read aloud again?** The file digest identifies the bytes read from disk. In Studio, the user can edit the text, choose another voice, or switch engines, so the service checks the current request before sending it. Trace the dictionary returned by `import_document` and the service’s `_authorize` function. Where is the digest computed, and what inputs does the service check? The authorization-denial test also checks for engine calls and output side effects. [Import and source digest](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/desktop/importing.py#L469) · [Service authorization](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/desktop/service.py#L118) · [Authorization-denial test](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/tests/test_jobs.py#L42)
2. **If two MP3 files play on their own, why not just concatenate them?** Long-form synthesis first assembles the PCM samples. Their counts determine where the subtitles and pauses between segments go. The finished audio is then encoded once. To verify the result, compare the input sample count, the number of samples actually decoded, and the encoder’s records. An MP3 can still open in a player after a whole frame has been cut from the end. [Long-form audio assembly](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/longform/media.py#L538) · [Whole-frame truncation example](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/tests/test_g3_roundtrip.py#L102)
3. **If OCR returns letters in the expected language, how do you know it read the whole page correctly?** The program can check the language, output length, whether the output is empty, and whether an error occurred. To catch look-alike characters, missing lines, or lines in the wrong order, compare the output with the original image or a known-correct transcription. Editing a draft under review clears its confirmation checkbox. A test exercises that exact sequence by checking the box and then editing the draft. [OCR results and limits](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/desktop/image_ocr.py#L244) · [Confirming again after an edit](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/desktop/ocr_ui.py#L262) · [Dialog test](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/tests/test_g10_partial_review_gui.py#L41)
4. **Why can the same subtitle appear again later?** Each occurrence has its own time interval. A learner may hear the same English sentence twice in an exercise. Deduplicating by text would discard the second occurrence. Give two cues the same text and different valid intervals. Then specify which cue number should appear at which millisecond positions. [Repeated-sentence test](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/tests/test_subtitles.py#L133) · [Looking up a cue by time](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/desktop/player.py#L22)

Add a column to your answers headed “How would I prove this wrong?” If you can name an input that ought to fail and identify whether the assertion checks a return value, a state change, or a side effect, you can use the same approach in your own project.

## Chapter 10 — Build Your Own Subtitle Cue Finder

**Goal.** Write a small local command-line program called `cue_lookup`. Given a short UTF-8 SRT file and a position in milliseconds, it prints the subtitle at that position. The Python standard library is all you need. This standalone exercise (`TEACHING_EXAMPLE`) is defined entirely in this chapter, so you can start in an empty directory. Once you have a working first version, compare your parsing and interval checks with Lextide’s production code. [Timestamp conversion](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/subtitles.py#L215) · [The player’s interval convention](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/desktop/player.py#L22)

**Define the interface first.** Run `python cue_lookup.py sample.srt 1200`. For this exercise, cues are numbered consecutively starting at 1. Each block contains an integer cue number, a timestamp line, and at least one nonempty line of text. Accept both LF and CRLF line endings. If the cue text spans several lines, join them with a single space for output. Start and end times use HH:MM:SS,mmm, with minutes and seconds in the range 00–59. Each interval includes its start and excludes its end. Consecutive intervals may touch or leave a gap. The query position must be a nonnegative integer.

Save the following as `sample.srt`. The first and third cues deliberately use the same sentence so you can catch accidental deduplication by text.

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

**Split the implementation into three functions you can test independently.** `parse_time(value) -> int` converts a timestamp to integer milliseconds. `parse_srt(text)` returns an ordered sequence of records, each containing a cue number, start, end, and text. Stop on reversed or out-of-order times, overlapping cues, empty text, malformed input, or a break in the cue numbering. `find_cue(cues, position)` returns the matching record or `None`. The command-line layer reads the file, writes normal results to standard output, and sends error messages to standard error. When a valid query falls in a gap, print the single line `GAP` and exit with status 0.

| Acceptance case | Input or change | Expected result |
| --- | --- | --- |
| Start and last millisecond of the first cue | 0 and 999 ms | Both print `1 Read again.` and exit with status 0 |
| Silence between cues | 1000 and 1199 ms | Both print `GAP` and exit with status 0 |
| Inside the next cue | 1200 and 1999 ms | Both print `2 Listen closely.` |
| Adjacent cues and repeated text | 2000 and 2599 ms | Both print `3 Read again.` and a query at 2600 ms prints `GAP` |
| Unparseable file | Change the second cue’s start to 00:00:00,900, or change its cue number from 2 to 4 | Exit with status 2. Standard error identifies the offending block by cue number or location. Standard output is empty |
| Invalid position or file | Pass `-1`, `abc`, and a nonexistent file in separate runs | Each run exits with status 2. Standard error identifies the invalid position or unreadable file. Standard output is empty |
| Different line endings | Save the same file with CRLF line endings | Every query produces exactly the same output as for the LF file |

**Completion criteria.** Start with table-driven tests for timestamp conversion. Then write regression tests for a matching cue, a gap, an overlap, and invalid arguments. Finally, run the program on a real file from the command line and record standard output, standard error, and the exit status separately. If your first version works with a linear scan, try binary search and rerun the same cases. If you forget to check the end time after the search, the 1000 ms case will fail. Lextide’s `cue_at` shows where that check belongs. [Checking the end time after binary search](https://github.com/adlerliu27-ai/lextide/blob/30809f374676b335389dfa709766d125498c560c/src/lextide/desktop/player.py#L22)
