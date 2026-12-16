"""Serialize Edge requests across CLI and desktop workers on the same machine.

Only absolute UTC times and a bounded throttle counter cross process boundaries.
The per-call deadline is monotonic. No request, credential or consent is persisted.
"""

import asyncio
import os
import random
import time
from collections.abc import Awaitable, Callable
from contextlib import ExitStack, closing
from datetime import UTC
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import TypeVar

from .._platform import (
    default_edge_coordination_dir,
    is_link_or_junction,
    verify_private_directory,
)
from ..errors import StudioError, ValidationError
from ..longform.storage import atomic_json, exclusive_lock, read_json, safe_directory

_T = TypeVar("_T")
_MAX_ATTEMPTS = 4
_MAX_COOLDOWN = 86400  # No untrusted header can disable the local client indefinitely.
_POLL = 0.1


class Retryable(Exception):
    """Only the adapter can opt a failed, restartable operation into retries."""

    def __init__(
        self, error: StudioError, retry_after: str | None = None, *, throttled: bool = False
    ):
        super().__init__(error.code)
        self.error = error
        self.retry_after = retry_after
        self.throttled = throttled


def retry_after_seconds(value: str | None, now: float) -> float:
    """Read Retry-After delta seconds or HTTP dates, including obsolete UTC asctime."""
    if not isinstance(value, str) or len(value) > 128:
        return 0.0
    value = value.strip()
    if value.isascii() and value.isdecimal():
        return min(int(value), _MAX_COOLDOWN)
    try:
        instant = parsedate_to_datetime(value)
        if instant.tzinfo is None:
            instant = instant.replace(tzinfo=UTC)
        return min(_MAX_COOLDOWN, max(0.0, instant.timestamp() - now))
    except (ValueError, TypeError, OverflowError, OSError):
        return 0.0


class EdgeCoordinator:
    """One in-flight public adapter call and one shared cooldown per state directory."""

    def __init__(
        self,
        directory: Path | None = None,
        *,
        clock=time.time,
        sleep=asyncio.sleep,
        jitter=random.uniform,
        interval: float = 1.0,
    ):
        self.directory = directory or Path(
            os.environ.get("LEXTIDE_EDGE_COORDINATION_DIR") or default_edge_coordination_dir()
        )
        self.state = self.directory / "cooldown.json"
        self.clock = clock
        self.sleep = sleep
        self.jitter = jitter
        self.interval = interval

    def _prepare(self) -> None:
        # Multiple workers may create their first state directory simultaneously.
        directory = safe_directory(self.directory)
        try:
            directory.mkdir(mode=0o700, parents=True, exist_ok=True)
            verify_private_directory(directory)
        except OSError:
            raise StudioError("STORAGE_IO", "Cannot safely access Edge request state.", 6) from None

    def _read(self, now: float) -> tuple[float, int, float]:
        if not self.state.exists() and not is_link_or_junction(self.state):
            return 0.0, 0, 0.0
        data = read_json(self.state, max_bytes=512)
        until, strikes, expiry = data.get("until"), data.get("strikes"), data.get("expiry")
        if (
            type(strikes) is not int
            or not 0 <= strikes <= 4
            or any(
                type(t) not in (int, float) or not 0 <= t <= now + _MAX_COOLDOWN + 90
                for t in (until, expiry)
            )
        ):
            raise ValidationError("Edge request state is invalid.")
        return (until, strikes, expiry) if expiry > now else (until, 0, 0.0)

    def _save(self, until: float, strikes: int, expiry: float) -> None:
        atomic_json(self.state, {"until": until, "strikes": strikes, "expiry": expiry})

    def _defer(self, failure: Retryable, attempt: int, strikes: int, expiry: float) -> float:
        now = self.clock()
        # Consecutive 429s back off across tasks, even if a voice-list call succeeds
        # between two failed streams. Other transient errors back off per operation.
        base = 3 * 2**strikes if failure.throttled else 2**attempt
        floor = max(base, self.interval, retry_after_seconds(failure.retry_after, now))
        delay = min(_MAX_COOLDOWN, floor + self.jitter(0.0, base / 4))
        until = now + delay
        if failure.throttled:
            strikes, expiry = min(4, strikes + 1), until + 90
        self._save(until, strikes, expiry)
        return delay

    async def run(
        self,
        operation: Callable[[], Awaitable[_T]],
        *,
        cancel: Callable[[], None] | None = None,
        deadline: float | None = None,
        max_attempts: int = _MAX_ATTEMPTS,
        catalogue: bool = False,
    ) -> _T:
        """Run a fresh operation per attempt, under the adapter's outer timeout.

        A cancellation probe can raise while queued. asyncio cancellation also
        propagates through an active stream and releases the OS lock immediately.
        """
        if type(max_attempts) is not int or not 1 <= max_attempts <= _MAX_ATTEMPTS:
            raise ValueError("Edge permits 1 to 4 attempts per operation.")
        monotonic = asyncio.get_running_loop().time
        if deadline is None:
            deadline = monotonic() + 300
        self._prepare()
        last = StudioError("ONLINE_COOLDOWN", "在线服务仍在冷却或忙碌，请稍后恢复。", 4)
        attempt = 0
        while True:
            if cancel:
                cancel()
            if monotonic() >= deadline:
                raise last
            # close() releases the storage lock without passing a transport OSError
            # to its filesystem error handler. No caller sleeps holding the lock.
            with closing(ExitStack()) as lease:
                try:
                    lease.enter_context(exclusive_lock(self.directory / "request.lock"))
                except StudioError as error:
                    if error.code != "TASK_BUSY":
                        raise
                    delay = _POLL
                else:
                    now = self.clock()
                    until, strikes, expiry = self._read(now)
                    delay = until - now
                    if delay <= 0:
                        # Reserve before sending, including when killed mid-request.
                        # A text-free lookup has to leave room for synthesis even
                        # under the shortest supported one-second job budget.
                        interval = min(0.5, self.interval) if catalogue else self.interval
                        self._save(now + interval, strikes, expiry)
                        if cancel:
                            cancel()
                        try:
                            return await operation()
                        except Retryable as failure:
                            last = failure.error
                            delay = self._defer(failure, attempt, strikes, expiry)
                            attempt += 1
            if attempt >= max_attempts or monotonic() + delay >= deadline:
                raise last
            if cancel:
                while delay > _POLL:
                    await self.sleep(_POLL)
                    cancel()
                    delay -= _POLL
            await self.sleep(delay)
