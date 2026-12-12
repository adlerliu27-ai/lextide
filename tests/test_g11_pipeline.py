"""Public Edge events are synthetic, all codecs, task state and file locks are real."""

import asyncio
import subprocess

import aiohttp
import edge_tts
import pytest

from lextide.audio import resolve_media_tools
from lextide.config import Settings
from lextide.engines.edge_coordination import EdgeCoordinator
from lextide.errors import StudioError
from lextide.jobs import verify_job
from lextide.longform import tasks
from lextide.longform.document import prepare_document
from lextide.longform.media import LongEngine
from lextide.longform.storage import read_json

TEXT = "\n\n".join(
    [
        "Q: Where are we?\nA: At the museum.",
        "Q: What time is it?\nA: Half past four.",
        "Q: Who is coming?\nA: Morgan and Lee.",
        "Q: When do we leave?\nA: After the show.",
    ]
)


@pytest.mark.parametrize(
    ("fault", "expected"),
    [
        ("partial-429", "ONLINE_RATE_LIMITED"),
        ("no-turn-end", "ONLINE_INCOMPLETE_STREAM"),
        ("forbidden", "ONLINE_HTTP_ERROR"),
        ("body", "VALIDATION_FAILED"),
        ("tail", "VALIDATION_FAILED"),
    ],
)
def test_failed_second_block_cannot_poison_cache_or_duplicate_success(
    tmp_path, monkeypatch, fault, expected
):
    try:
        ffmpeg, _ = resolve_media_tools()
    except StudioError:
        pytest.skip("Real local FFmpeg tools are required.")
    sound = subprocess.check_output(
        [
            ffmpeg,
            "-nostdin",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=410:duration=0.72",
            "-ar",
            "24000",
            "-ac",
            "1",
            "-c:a",
            "libmp3lame",
            "-b:a",
            "48k",
            "-write_xing",
            "0",
            "-id3v2_version",
            "0",
            "-f",
            "mp3",
            "pipe:1",
        ]
    )
    calls = []
    now = 1000.0

    async def sleep(delay):
        nonlocal now
        now += delay

    queue = EdgeCoordinator(
        tmp_path / "gate", clock=lambda: now, sleep=sleep, jitter=lambda low, high: low
    )

    async def catalogue():
        return [{"ShortName": "en-US-GuyNeural"}]

    class Transport:
        def __init__(self, text, voice, **kwargs):
            self.text = text.strip()
            self.state = {"chunk_audio_bytes": 0, "cumulative_audio_bytes": 0}

        async def stream(self):
            calls.append(self.text)
            active = fault if self.text == TEXT.split("\n\n")[1] else None
            data = sound[:-1] if active == "tail" else sound
            self.state["chunk_audio_bytes"] = len(data)
            yield {"type": "audio", "data": data}
            if active in ("partial-429", "forbidden"):
                raise aiohttp.ClientResponseError(
                    None,
                    (),
                    status=403 if active == "forbidden" else 429,
                    message="sensitive",
                    headers={"Retry-After": "4"},
                )
            yield {
                "type": "SentenceBoundary",
                "offset": 0,
                "duration": 7200000,
                "text": self.text[:5] if active == "body" else self.text,
            }
            if active != "no-turn-end":
                self.state.update(chunk_audio_bytes=0, cumulative_audio_bytes=len(data))

    def factory(*args, **kwargs):
        engine = LongEngine(*args, **kwargs)
        engine.edge.coordinator = queue
        return engine

    monkeypatch.setattr(edge_tts, "Communicate", Transport)
    monkeypatch.setattr(edge_tts, "list_voices", catalogue)
    task = tasks.create_task(
        prepare_document(text=TEXT),
        Settings(),
        tmp_path / "中文 输出",
        tmp_path / "cache",
        engine=factory(Settings()),
        chunk_bytes=64,
    )

    def run(consent):
        return asyncio.run(tasks.run_task(task, allow_online=consent, engine_factory=factory))

    with pytest.raises(StudioError) as caught:
        run(True)
    assert caught.value.code == expected
    chunks = read_json(task / "task.json")["chunks"]
    assert [c["status"] for c in chunks] == ["completed", "failed", "pending", "pending"]
    assert not (tmp_path / "cache" / chunks[1]["cache_key"]).exists()
    assert not (task / chunks[1]["path"]).exists()
    assert not list((task / "exports").iterdir())
    assert not list((task / "work").iterdir())
    attempts = 4 if fault in ("partial-429", "no-turn-end") else 1
    with pytest.raises(StudioError, match="allow-online"):
        run(False)
    parts = TEXT.split("\n\n")
    assert calls == parts[:1] + [parts[1]] * attempts
    fault = None
    result = run(True)
    assert calls == parts[:1] + [parts[1]] * attempts + parts[1:]
    saved = read_json(task / "task.json")
    assert saved["chunks"][0]["artifact_sha256"] == chunks[0]["artifact_sha256"]
    assert [c["attempts"] for c in saved["chunks"]] == [1, 2, 1, 1]
    assert saved["status"] == "completed"
    assert (result / "tts.txt").read_text() == TEXT
    assert verify_job(result)["text_coverage"]["verified"]
