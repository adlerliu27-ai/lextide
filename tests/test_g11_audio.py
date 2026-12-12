"""Synthetic inputs and real local codecs. No online requests or model assets."""

import asyncio
import hashlib
import subprocess
import wave
from pathlib import Path

import pytest

from lextide.audio import inspect_mp3, resolve_media_tools, validate_audio
from lextide.config import Settings
from lextide.engines.base import EngineResult, SentenceBoundary
from lextide.errors import StudioError, ValidationError
from lextide.longform import media


@pytest.fixture(scope="module")
def tools():
    try:
        return resolve_media_tools()
    except StudioError:
        pytest.skip("These audio checks need local ffmpeg and ffprobe")


@pytest.fixture(scope="module")
def streams(tools, tmp_path_factory):
    directory = tmp_path_factory.mktemp("mp3")
    clips = {}
    profiles = {
        "raw": ("24000", "1", "0"),
        "indexed": ("24000", "1", "1"),
        "stereo": ("48000", "2", "1"),
    }
    for profile, (sample_rate, channels, indexed) in profiles.items():
        path = directory / f"test-{profile}.mp3"
        subprocess.run(
            [
                tools[0],
                "-nostdin",
                "-loglevel",
                "error",
                "-f",
                "lavfi",
                "-i",
                "sine=frequency=415:duration=0.72",
                "-ar",
                sample_rate,
                "-ac",
                channels,
                "-c:a",
                "libmp3lame",
                "-b:a",
                "48k",
                "-write_xing",
                indexed,
                "-id3v2_version",
                "0",
                "-f",
                "mp3",
                str(path),
            ],
            check=True,
        )
        clips[profile] = path.read_bytes()
    return clips


def receive(tmp_path, tools, monkeypatch, audio, *, duration=7_200_000, text="Meet me."):
    engine = media.LongEngine(Settings(), ffmpeg=tools[0], ffprobe=tools[1])

    async def fake_edge(request, destination, settings, *, allow_online):
        assert allow_online
        destination.write_bytes(audio)
        return EngineResult(
            [SentenceBoundary(0, duration, text)],
            True,
            len(audio),
            hashlib.sha256(audio).hexdigest(),
        )

    monkeypatch.setattr(engine.edge, "synthesize", fake_edge)
    return asyncio.run(engine.synthesize("Meet me.", tmp_path / "accepted.wav", allow_online=True))


@pytest.mark.parametrize("profile", ["raw", "indexed", "stereo"])
def test_decoded_edge_stream_is_exact_pcm_source(tmp_path, tools, streams, monkeypatch, profile):
    audio = streams[profile]
    result = receive(tmp_path, tools, monkeypatch, audio)
    assert result["samples"] == media.validate_pcm(tmp_path / "accepted.wav")["samples"]
    assert result["samples"] == (
        17280 if profile != "raw" else inspect_mp3(audio)["encoded_samples_per_channel"]
    )


@pytest.mark.parametrize("fault", ["empty", "tag", "partial", "sync", "timeline", "text"])
def test_bad_stream_does_not_publish_pcm(tmp_path, tools, streams, monkeypatch, fault):
    raw = streams["raw"]
    audio = {
        "empty": b"",
        "tag": b"ID3\x04" + bytes(6),
        "partial": raw[:-1],
        "sync": raw[:144] + b"\0" + raw[145:],
        "timeline": raw[: len(raw) // 2],
    }.get(fault, raw)
    with pytest.raises(ValidationError):
        receive(tmp_path, tools, monkeypatch, audio, text="Meet" if fault == "text" else "Meet me.")
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("change", ["missing", "extra", "count", "bytes", "flags", "header"])
def test_index_catches_complete_frame_loss_before_cache(
    tmp_path, tools, streams, monkeypatch, change
):
    raw = streams["indexed"]
    assert raw[13:17] in (b"Info", b"Xing")
    changed = bytearray(raw)
    if change == "missing":
        del changed[-144:]
    elif change == "extra":
        changed.extend(raw[-144:])
    elif change == "header":
        del changed[len(raw) - (inspect_mp3(raw)["frames"] - 1) * 144 :]
    else:
        changed[{"flags": 17, "count": 24, "bytes": 28}[change]] ^= 1
    # Every frame parses, and the supplied stream digest describes the damaged bytes.
    assert inspect_mp3(changed)["frames"] >= 1
    with pytest.raises(ValidationError, match="Info/Xing"):
        receive(tmp_path, tools, monkeypatch, bytes(changed))
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("mutation", ["short", "different"])
def test_second_decode_must_match_verified_pcm(tmp_path, tools, streams, monkeypatch, mutation):
    original = media.run_supervised

    async def damaged_decode(command, **kwargs):
        code = await original(command, **kwargs)
        with wave.open(command[-1], "rb") as source:
            params = source.getparams()
            samples = bytearray(source.readframes(params.nframes))
        if mutation == "short":
            del samples[-2:]
        else:
            samples[len(samples) // 2] ^= 1
        with wave.open(command[-1], "wb") as target:
            target.setparams(params)
            target.writeframes(samples)
        return code

    monkeypatch.setattr(media, "run_supervised", damaged_decode)
    with pytest.raises(ValidationError, match="verified"):
        receive(tmp_path, tools, monkeypatch, streams["raw"])
    assert list(tmp_path.iterdir()) == []


def test_raw_stream_rejects_decoder_skipping_complete_frame(tmp_path, tools, streams, monkeypatch):
    from lextide import audio

    real_run = audio._run

    def short_decode(command, **kwargs):
        result = real_run(command, **kwargs)
        if "pcm_s16le" in command:
            path = Path(command[-1])
            path.write_bytes(path.read_bytes()[:-1152])
        return result

    monkeypatch.setattr(audio, "_run", short_decode)
    path = tmp_path / "stream.mp3"
    path.write_bytes(streams["raw"])
    with pytest.raises(ValidationError, match="frame"):
        validate_audio(path, ffmpeg=tools[0], ffprobe=tools[1], stream=True)
