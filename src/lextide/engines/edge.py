"""Bounded calls to the pinned public Edge adapter. Never log upstream errors or text."""

import asyncio
import errno
import hashlib
import html
import os
import shutil
import socket
import ssl
import tempfile
from collections.abc import Callable
from importlib.metadata import version
from pathlib import Path

import aiohttp
import edge_tts

from ..config import MAX_AUDIO_BYTES, MAX_TTS_BYTES, Settings
from ..errors import InputError, StudioError, ValidationError
from ..voices import AMERICAN_VOICES
from .base import EngineCapabilities, EngineResult, SentenceBoundary
from .edge_coordination import EdgeCoordinator, Retryable


def _http_failure(exc: aiohttp.ClientResponseError) -> StudioError | Retryable:
    status = exc.status
    after = (exc.headers or {}).get("Retry-After")
    if status == 429:
        return Retryable(
            StudioError("ONLINE_RATE_LIMITED", "服务限流（HTTP 429），请稍后恢复任务。", 4),
            after,
            throttled=True,
        )
    error = StudioError("ONLINE_HTTP_ERROR", f"在线服务返回 HTTP {status}，请稍后再试。", 4)
    if status in {408, 500, 502, 503, 504}:
        return Retryable(error, after)
    if status != 403 and isinstance(exc, aiohttp.WSServerHandshakeError):
        return StudioError("ONLINE_HANDSHAKE_FAILED", "在线服务握手失败，请检查网络和服务状态。", 4)
    # The public library already performs its own single clock-skew correction for 403.
    return error


async def _attempt(operation):
    """Only known transient transport failures may replay an approved operation."""
    try:
        return await operation()
    except TimeoutError:
        raise Retryable(StudioError("ONLINE_TIMEOUT", "在线请求超时，请检查网络。", 4)) from None
    except aiohttp.ClientResponseError as exc:
        raise _http_failure(exc) from None
    except (ssl.SSLError, aiohttp.ClientSSLError, aiohttp.ServerFingerprintMismatch):
        raise StudioError("ONLINE_TLS_ERROR", "TLS 校验失败，请检查网络及系统时间。", 4) from None
    except (socket.gaierror, aiohttp.ClientConnectorDNSError):
        raise Retryable(StudioError("ONLINE_DNS_ERROR", "域名解析失败，请检查网络。", 4)) from None
    except (
        ConnectionError,
        aiohttp.ClientConnectionError,
        aiohttp.ClientPayloadError,
        edge_tts.exceptions.WebSocketError,
    ) as exc:
        if isinstance(exc, edge_tts.exceptions.WebSocketError) and (
            exc.args and isinstance(exc.args[0], aiohttp.WebSocketError)
        ):
            raise StudioError("ONLINE_RESPONSE_ERROR", "在线服务协议异常。", 4) from None
        raise Retryable(
            StudioError("ONLINE_CONNECTION_FAILED", "网络连接中断，请检查网络后恢复。", 4)
        ) from None
    except edge_tts.exceptions.NoAudioReceived:
        raise StudioError("ONLINE_NO_AUDIO", "服务未返回音频，请检查文本及声线。", 4) from None
    except edge_tts.exceptions.SkewAdjustmentError:
        raise StudioError(
            "ONLINE_HTTP_ERROR", "服务拒绝请求（HTTP 403），请检查系统时间。", 4
        ) from None
    except (aiohttp.ClientError, edge_tts.exceptions.EdgeTTSException):
        raise StudioError("ONLINE_RESPONSE_ERROR", "在线服务响应异常，请稍后重试。", 4) from None
    except (KeyError, TypeError, ValueError, IndexError):
        raise StudioError("ONLINE_METADATA_INVALID", "在线服务元数据无效。", 4) from None


async def _catalogue() -> frozenset[str]:
    voices = await edge_tts.list_voices()
    if not isinstance(voices, list) or not voices:
        raise StudioError("ONLINE_METADATA_INVALID", "在线声线清单无效。", 4)
    return frozenset(voice["ShortName"] for voice in voices)


def _stage_complete_stream(part: Path, destination: Path, expected: str) -> None:
    """Install only into the caller's private staging area, always exclusively."""
    try:
        os.link(part, destination)
        return
    except OSError as exc:
        if exc.errno not in {errno.ENOTSUP, errno.EOPNOTSUPP, errno.ENOSYS}:
            raise
    # Some removable volumes cannot hard-link. Never reopen an existing target
    # or repeat a successful network request just to move a validated stream.
    created = False
    try:
        with part.open("rb") as source, destination.open("x+b") as target:
            created = True
            shutil.copyfileobj(source, target)
            target.flush()
            os.fsync(target.fileno())
            target.seek(0)
            if hashlib.file_digest(target, "sha256").hexdigest() != expected:
                raise ValidationError("在线音频暂存校验失败。")
    except BaseException:
        if created:
            destination.unlink(missing_ok=True)
        raise


async def _stream(text: str, destination: Path, settings: Settings) -> EngineResult:
    # Every retry owns a fresh file, digest, metadata list and upstream generator.
    communicate = edge_tts.Communicate(
        text,
        settings.voice,
        rate=settings.rate,
        boundary="SentenceBoundary",
        connect_timeout=10,
        receive_timeout=30,
    )
    boundaries = []
    digest = hashlib.sha256()
    byte_count = 0
    with tempfile.TemporaryDirectory(dir=destination.parent, prefix=".edge-") as directory:
        part = Path(directory) / "stream.mp3"
        with part.open("xb") as target:
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    data = chunk["data"]
                    if not isinstance(data, bytes) or not data:
                        raise ValidationError("服务返回无效音频数据。")
                    byte_count += len(data)
                    if byte_count > MAX_AUDIO_BYTES:
                        raise ValidationError("音频超过 G1 的 32 MiB 上限。")
                    target.write(data)
                    digest.update(data)
                elif chunk["type"] == "SentenceBoundary":
                    boundaries.append(
                        SentenceBoundary(chunk["offset"], chunk["duration"], chunk["text"])
                    )
                else:
                    raise ValidationError("服务未满足句级字幕契约。")
            if not byte_count:
                raise StudioError("ONLINE_NO_AUDIO", "服务未返回音频，请检查文本及声线。", 4)
            if not boundaries:
                raise ValidationError("缺少句级时间元数据。")
            # In edge-tts 7.3.1 only turn.end commits these bytes. A WebSocket
            # can close cleanly after valid frames without that acknowledgement.
            state = getattr(communicate, "state", None)
            if not isinstance(state, dict) or "cumulative_audio_bytes" not in state:
                raise StudioError("ONLINE_METADATA_INVALID", "无法核对服务结束信号。", 4)
            if state.get("chunk_audio_bytes") != 0 or state["cumulative_audio_bytes"] != byte_count:
                raise Retryable(
                    StudioError("ONLINE_INCOMPLETE_STREAM", "音频流未完整结束，请恢复任务。", 4)
                )
            target.flush()
            os.fsync(target.fileno())
        _stage_complete_stream(part, destination, digest.hexdigest())
    return EngineResult(boundaries, True, byte_count, digest.hexdigest())


class EdgeEngine:
    engine_id = "edge-tts"
    version = version("edge-tts")
    online = True

    def __init__(self, coordinator: EdgeCoordinator | None = None):
        self.coordinator = coordinator or EdgeCoordinator()
        self.cancel: Callable[[], None] | None = None
        self._voices: frozenset[str] | None = None

    def capabilities(self) -> EngineCapabilities:
        return EngineCapabilities(
            self.engine_id,
            self.version,
            True,
            True,
            True,
            tuple(v.voice_id for v in AMERICAN_VOICES if v.online),
            notes=("声线列表与服务可用性仅在授权后的合成阶段联网确认。",),
        )

    async def synthesize(
        self, text: str, destination: Path, settings: Settings, *, allow_online: bool
    ) -> EngineResult:
        if allow_online is not True:
            raise StudioError("ONLINE_NOT_AUTHORIZED", "缺少 --allow-online，未发送请求。", 3)
        settings.validate()
        if not text.strip() or len(html.escape(text, quote=False).encode()) > MAX_TTS_BYTES:
            raise InputError("Edge 请求必须非空且转义后不超过 3000 字节。")
        if destination.exists() or destination.is_symlink():
            raise InputError("音频目标已存在。")
        deadline = asyncio.get_running_loop().time() + settings.timeout
        try:
            async with asyncio.timeout_at(deadline):
                if self._voices is None:
                    self._voices = await self.coordinator.run(
                        lambda: _attempt(_catalogue),
                        deadline=deadline,
                        cancel=self.cancel,
                        catalogue=True,
                    )
                if settings.voice not in self._voices:
                    raise InputError("服务未提供所选 voice，请核对英文 voice 名称后重试。")
                return await self.coordinator.run(
                    lambda: _attempt(lambda: _stream(text, destination, settings)),
                    deadline=deadline,
                    cancel=self.cancel,
                )
        except TimeoutError:
            raise StudioError("ONLINE_TIMEOUT", "在线请求超时，请检查网络后恢复。", 4) from None
