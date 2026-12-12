"""Offline request gate tests. The child process uses the real OS file lock."""

import asyncio
import json
import os
import subprocess
import sys
from email.utils import formatdate
from pathlib import Path

import pytest

from lextide.engines.edge_coordination import EdgeCoordinator, Retryable, retry_after_seconds
from lextide.errors import StudioError, ValidationError


class Clock:
    def __init__(self):
        self.now = 1_800_000_000.0
        self.waits = []

    async def sleep(self, delay):
        self.waits.append(delay)
        self.now += delay

    def coordinator(self, folder, *, fraction=0):
        return EdgeCoordinator(
            folder,
            clock=lambda: self.now,
            sleep=self.sleep,
            jitter=lambda low, high: fraction * high,
        )


async def throttled():
    raise Retryable(StudioError("LIMIT", "429", 4), throttled=True)


@pytest.mark.parametrize(
    ("header", "expected"),
    [
        (" 37 ", 37),
        ("0", 0),
        ("-2", 0),
        ("2.5", 0),
        ("１２", 0),
        ("n/a", 0),
        ("8" * 5000, 0),
        ("8" * 50, 86400),
        (None, 0),
        (formatdate(1_800_000_017, usegmt=True), 17),
        (formatdate(1_799_999_999, usegmt=True), 0),
    ],
)
def test_retry_after_seconds_or_http_date(header, expected):
    assert retry_after_seconds(header, 1_800_000_000) == expected


def test_rate_limit_backoff_is_bounded_and_survives_exhaustion(tmp_path):
    clock = Clock()
    coordinator = clock.coordinator(tmp_path, fraction=1)
    with pytest.raises(StudioError, match="429"):
        asyncio.run(coordinator.run(throttled))
    assert clock.waits == [3.75, 7.5, 15.0]
    assert json.loads(coordinator.state.read_text()) == {
        "until": clock.now + 30,
        "strikes": 4,
        "expiry": clock.now + 120,
    }
    # A fresh worker and even an intervening successful lookup cannot reset it.
    worker = clock.coordinator(tmp_path, fraction=1)
    assert asyncio.run(worker.run(lambda: asyncio.sleep(0, result=True)))
    assert clock.waits[-1] == 30
    with pytest.raises(StudioError, match="429"):
        asyncio.run(worker.run(throttled, max_attempts=1))
    assert json.loads(worker.state.read_text())["until"] == clock.now + 60
    clock.now += 160
    with pytest.raises(StudioError, match="429"):
        asyncio.run(worker.run(throttled, max_attempts=1))
    assert json.loads(worker.state.read_text())["until"] == clock.now + 3.75


def test_transient_retries_only_when_opted_in(tmp_path):
    clock = Clock()
    coordinator = clock.coordinator(tmp_path)
    attempts = []

    async def interrupted():
        attempts.append(clock.now)
        if len(attempts) < 4:
            raise Retryable(StudioError("OFFLINE", "network", 4))
        return 42

    assert asyncio.run(coordinator.run(interrupted)) == 42
    assert clock.waits == [1, 2, 4]
    assert len(attempts) == 4

    async def permanent():
        attempts.append(clock.now)
        raise StudioError("FORBIDDEN", "403", 4)

    with pytest.raises(StudioError, match="403"):
        asyncio.run(coordinator.run(permanent))
    assert len(attempts) == 5
    with pytest.raises(ValueError):
        asyncio.run(coordinator.run(interrupted, max_attempts=5))


def test_server_delay_outlasts_local_deadline_and_is_shared(tmp_path):
    clock = Clock()
    worker = clock.coordinator(tmp_path)
    attempts = []

    async def limited():
        attempts.append(clock.now)
        header = formatdate(clock.now + 333, usegmt=True)
        raise Retryable(StudioError("LIMIT", "429", 4), header, throttled=True)

    async def run():
        with pytest.raises(StudioError, match="429"):
            await worker.run(limited, deadline=asyncio.get_running_loop().time() + 5)
        with pytest.raises(StudioError) as caught:
            await clock.coordinator(tmp_path).run(limited)
        assert caught.value.code == "ONLINE_COOLDOWN"

    asyncio.run(run())
    assert clock.waits == []
    assert attempts == [clock.now]
    assert json.loads(worker.state.read_text())["until"] == clock.now + 333


def test_cancel_while_waiting_prevents_next_attempt(tmp_path):
    clock = Clock()
    checks = []

    def probe():
        checks.append(clock.now)
        if clock.waits:
            raise StudioError("CANCELLED", "cancelled", 130)

    with pytest.raises(StudioError, match="cancelled"):
        asyncio.run(clock.coordinator(tmp_path).run(throttled, cancel=probe))
    assert len(checks) == 3
    assert clock.waits == [0.1]


def test_async_lease_serializes_and_releases_on_cancellation(tmp_path):
    async def run():
        started = asyncio.Event()
        events = []

        async def stream():
            events.append("open")
            started.set()
            try:
                await asyncio.Event().wait()
            finally:
                events.append("closed")

        async def following():
            events.append("next")

        first = asyncio.create_task(EdgeCoordinator(tmp_path, interval=0).run(stream))
        await asyncio.wait_for(started.wait(), timeout=3)
        second = asyncio.create_task(EdgeCoordinator(tmp_path, interval=0).run(following))
        await asyncio.sleep(0)
        assert events == ["open"]
        first.cancel()
        with pytest.raises(asyncio.CancelledError):
            await first
        await asyncio.wait_for(second, timeout=3)
        assert events == ["open", "closed", "next"]

    asyncio.run(run())


def test_distinct_process_lock_and_persisted_throttle(tmp_path, monkeypatch):
    directory = tmp_path / "coord"
    monkeypatch.setenv("LEXTIDE_EDGE_COORDINATION_DIR", str(directory))
    coordinator = EdgeCoordinator(interval=0)
    assert not directory.exists()
    # Start a real second interpreter. The probe has no network operation.
    script = """
import asyncio
from lextide.engines.edge_coordination import EdgeCoordinator
from lextide.errors import StudioError

async def run():
    loop = asyncio.get_running_loop()
    try:
        await EdgeCoordinator().run(lambda: asyncio.sleep(0), deadline=loop.time() + 0.25)
    except StudioError as exc:
        print(exc.code)
    else:
        print("unexpected request")

asyncio.run(run())
"""

    def probe():
        env = {**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[1] / "src")}
        result = subprocess.run(
            [sys.executable, "-c", script],
            env=env,
            check=True,
            capture_output=True,
            text=True,
            timeout=15,
        )
        assert result.stdout.strip() == "ONLINE_COOLDOWN"

    async def active():
        await asyncio.to_thread(probe)
        raise Retryable(StudioError("LIMIT", "429"), "180", throttled=True)

    with pytest.raises(StudioError, match="429"):
        asyncio.run(coordinator.run(active, max_attempts=1))
    probe()


def test_filesystem_guards_and_transport_errors_remain_distinct(tmp_path):
    directory = tmp_path / "unsafe"
    directory.symlink_to(tmp_path)
    with pytest.raises(StudioError) as error:
        asyncio.run(EdgeCoordinator(directory).run(throttled))
    assert error.value.code == "STORAGE_IO"

    async def network():
        raise ConnectionResetError

    coordinator = EdgeCoordinator(tmp_path)
    with pytest.raises(ConnectionResetError):
        asyncio.run(coordinator.run(network))
    coordinator.state.write_text(json.dumps({"until": "not a clock"}))
    with pytest.raises(ValidationError):
        asyncio.run(coordinator.run(throttled))


def test_waiter_observes_a_new_429_from_an_inflight_peer(tmp_path):
    async def run():
        clock = Clock()
        queued = asyncio.Event()
        released = asyncio.Event()
        attempts = []
        first = clock.coordinator(tmp_path)
        second = clock.coordinator(tmp_path)

        async def limited():
            attempts.append(clock.now)
            await queued.wait()
            raise Retryable(StudioError("LIMIT", "429"), "17", throttled=True)

        async def peer():
            attempts.append(clock.now)

        async def sleep(delay):
            queued.set()
            await released.wait()
            await clock.sleep(delay)

        second.sleep = sleep
        active = asyncio.create_task(first.run(limited, max_attempts=1))
        await asyncio.sleep(0)
        waiter = asyncio.create_task(second.run(peer))
        with pytest.raises(StudioError, match="429"):
            await asyncio.wait_for(active, timeout=3)
        released.set()
        await asyncio.wait_for(waiter, timeout=3)
        assert len(attempts) == 2
        assert attempts[1] - attempts[0] == pytest.approx(17)

    asyncio.run(run())
