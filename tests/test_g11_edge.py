"""Fault injection at the public edge-tts API. No external synthesis."""

import asyncio
import errno
import hashlib
import os
import ssl

import aiohttp
import edge_tts
import pytest

from lextide.cli import main
from lextide.config import Settings
from lextide.engines.edge import EdgeEngine
from lextide.errors import InputError, StudioError

PRIVATE = "SYNTHETIC_PRIVATE_TEXT"
VOICE = "en-US-GuyNeural"


def http(code, after="0"):
    return aiohttp.ClientResponseError(
        None, (), status=code, headers={"Retry-After": after}, message=PRIVATE
    )


@pytest.fixture
def upstream(monkeypatch):
    calls = []
    encounters = []

    async def voices():
        calls.append("catalogue")
        return [{"ShortName": VOICE}]

    class Stream:
        def __init__(self, text, voice, **kwargs):
            assert text == PRIVATE and voice == VOICE
            self.state = {"chunk_audio_bytes": 0, "cumulative_audio_bytes": 0}

        async def stream(self):
            calls.append("stream")
            marker = encounters.pop(0) if encounters else "ok"
            if marker == "empty":
                return
            self.state["chunk_audio_bytes"] = 3
            yield {"type": "audio", "data": b"abc"}
            yield {"type": "SentenceBoundary", "offset": 0, "duration": 500000, "text": PRIVATE}
            if isinstance(marker, BaseException):
                raise marker
            if marker != "cut":
                self.state.update(chunk_audio_bytes=0, cumulative_audio_bytes=3)

    monkeypatch.setattr(edge_tts, "list_voices", voices)
    monkeypatch.setattr(edge_tts, "Communicate", Stream)
    return encounters, calls


def synth(engine, path, *, allow=True):
    return asyncio.run(engine.synthesize(PRIVATE, path, Settings(), allow_online=allow))


def test_early_exhaustion_after_audio_and_all_boundaries_fails(upstream, tmp_path, engine):
    events, calls = upstream
    events.extend(["cut"] * 4)
    with pytest.raises(StudioError) as caught:
        synth(engine, tmp_path / "audio")
    assert caught.value.code == "ONLINE_INCOMPLETE_STREAM"
    assert not (tmp_path / "audio").exists()


@pytest.mark.parametrize("command", ["long", "synthesize"])
def test_noninteractive_error_log_has_no_body(command, capsys, tmp_path):
    assert main([command, "--text", PRIVATE, "--out-dir", str(tmp_path)]) == 3
    result = capsys.readouterr()
    assert PRIVATE not in result.out + result.err


@pytest.fixture
def engine(tmp_path):
    from lextide.engines.edge_coordination import EdgeCoordinator

    now = 1000.0

    async def advance(seconds):
        nonlocal now
        now += seconds

    coordinator = EdgeCoordinator(
        tmp_path / "queue", clock=lambda: now, sleep=advance, jitter=lambda a, b: a, interval=0
    )
    return EdgeEngine(coordinator)


@pytest.mark.parametrize(
    ("problem", "code"),
    [
        (http(403), "ONLINE_HTTP_ERROR"),
        (ssl.SSLError(PRIVATE), "ONLINE_TLS_ERROR"),
        (aiohttp.WSServerHandshakeError(None, (), status=400), "ONLINE_HANDSHAKE_FAILED"),
        (edge_tts.exceptions.UnknownResponse(PRIVATE), "ONLINE_RESPONSE_ERROR"),
        (edge_tts.exceptions.NoAudioReceived(PRIVATE), "ONLINE_NO_AUDIO"),
        ("empty", "ONLINE_NO_AUDIO"),
        (http(429, "600"), "ONLINE_RATE_LIMITED"),
    ],
)
def test_no_blind_retry_or_partial_output(engine, upstream, tmp_path, problem, code):
    events, calls = upstream
    events.append(problem)
    with pytest.raises(StudioError) as caught:
        synth(engine, tmp_path / "audio")
    assert caught.value.code == code
    assert PRIVATE not in str(caught.value)
    assert calls == ["catalogue", "stream"]
    assert not (tmp_path / "audio").exists()


@pytest.mark.parametrize(
    "problem",
    [
        http(429),
        http(503),
        TimeoutError(PRIVATE),
        aiohttp.ServerDisconnectedError(PRIVATE),
        edge_tts.exceptions.WebSocketError(PRIVATE),
    ],
)
def test_retry_starts_from_empty_file_only_for_failed_request(engine, upstream, tmp_path, problem):
    events, calls = upstream
    events.append(problem)
    target = tmp_path / "audio"
    result = synth(engine, target)
    assert calls == ["catalogue", "stream", "stream"]
    assert target.read_bytes() == b"abc"
    assert result.audio_sha256 == hashlib.sha256(b"abc").hexdigest()
    assert len(result.boundaries) == 1
    synth(engine, tmp_path / "next")
    assert calls.count("catalogue") == 1
    with pytest.raises(StudioError, match="allow-online"):
        synth(engine, tmp_path / "next2", allow=False)
    assert calls.count("stream") == 3


def test_retry_limit_and_sanitization(engine, upstream, tmp_path):
    events, calls = upstream
    events.extend(http(429) for _ in range(5))
    with pytest.raises(StudioError) as caught:
        synth(engine, tmp_path / "audio")
    assert calls.count("stream") == 4
    assert caught.value.code == "ONLINE_RATE_LIMITED"
    assert PRIVATE not in str(caught.value)
    assert not (tmp_path / "audio").exists()


def test_cancel_does_not_retry_or_overwrite(engine, upstream, tmp_path):
    events, calls = upstream
    events.append(asyncio.CancelledError())
    target = tmp_path / "audio"
    with pytest.raises(asyncio.CancelledError):
        synth(engine, target)
    assert not target.exists()
    target.write_bytes(b"previous")
    with pytest.raises((StudioError, FileExistsError)):
        synth(engine, target)
    assert target.read_bytes() == b"previous"
    assert calls == ["catalogue", "stream"]


def test_adapter_checks_escaped_budget_before_catalogue(engine, upstream, tmp_path):
    with pytest.raises(InputError):
        asyncio.run(
            engine.synthesize("a" + "&" * 600, tmp_path / "audio", Settings(), allow_online=True)
        )
    assert upstream[1] == []


def test_catalogue_probe_throttles_synthesis_without_sending_text(monkeypatch, tmp_path):
    from lextide.desktop.engine_policy import probe_edge_reachability

    calls = []

    async def limited(**kwargs):
        calls.append(set(kwargs))
        raise http(429, "180")

    monkeypatch.setattr(edge_tts, "list_voices", limited)
    assert asyncio.run(probe_edge_reachability())["http_status"] == 429
    with pytest.raises(StudioError) as caught:
        synth(EdgeEngine(), tmp_path / "audio")
    assert caught.value.code == "ONLINE_COOLDOWN"
    assert calls == [{"connector"}]


def test_shortest_supported_timeout_still_allows_a_fast_first_request(upstream, tmp_path):
    result = asyncio.run(
        EdgeEngine().synthesize(PRIVATE, tmp_path / "audio", Settings(timeout=1), allow_online=True)
    )
    assert result.stream_complete


def test_reject_wrapped_protocol_error_without_retry(upstream, tmp_path, engine):
    events, calls = upstream
    events.append(edge_tts.exceptions.WebSocketError(aiohttp.WebSocketError(1002, PRIVATE)))
    with pytest.raises(StudioError) as caught:
        synth(engine, tmp_path / "audio")
    assert caught.value.code == "ONLINE_RESPONSE_ERROR"
    assert calls == ["catalogue", "stream"]


def test_cancel_after_catalogue_stops_before_first_text_request(upstream, tmp_path, engine):
    _, calls = upstream

    def check():
        if calls:
            raise asyncio.CancelledError

    engine.cancel = check
    with pytest.raises(asyncio.CancelledError):
        synth(engine, tmp_path / "audio")
    assert calls == ["catalogue"]


@pytest.mark.parametrize("race", [True, False])
def test_stream_staging_on_volume_without_hard_links(engine, upstream, tmp_path, monkeypatch, race):
    target = tmp_path / "audio"

    def unsupported(part, destination):
        if race:
            destination.write_bytes(b"existing")
        raise OSError(errno.ENOTSUP, "No hard links")

    monkeypatch.setattr(os, "link", unsupported)
    if race:
        with pytest.raises(FileExistsError):
            synth(engine, target)
        assert target.read_bytes() == b"existing"
    else:
        result = synth(engine, target)
        assert result.audio_sha256 == hashlib.sha256(b"abc").hexdigest()
        assert target.read_bytes() == b"abc"
    assert upstream[1] == ["catalogue", "stream"]
    assert not list(tmp_path.glob(".edge-*"))


def test_copy_damage_rejected_before_staging(engine, upstream, tmp_path, monkeypatch):
    def unsupported(*args):
        raise OSError(errno.ENOTSUP, "No hard links")

    monkeypatch.setattr(os, "link", unsupported)
    monkeypatch.setattr("shutil.copyfileobj", lambda src, out: out.write(b"ab"))
    with pytest.raises(StudioError, match="暂存校验失败"):
        synth(engine, tmp_path / "audio")
    assert not (tmp_path / "audio").exists()
    assert upstream[1] == ["catalogue", "stream"]
