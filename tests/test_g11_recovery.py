"""Use the G3 checkpoint fixture with real files, ffmpeg and no external requests."""

import asyncio

import pytest
from test_g3_tasks import harness as _harness

from lextide.config import Settings
from lextide.errors import StudioError
from lextide.longform import tasks
from lextide.longform.storage import read_json

harness = _harness


def test_cancel_while_waiting_online_stops_before_retry(harness, monkeypatch):
    engine, create, run = harness
    task = create(config=Settings())
    original = engine.synthesize
    closed = []

    async def stalled(self, text, destination, *, allow_online):
        if not engine.calls:
            return await original(self, text, destination, allow_online=allow_online)
        tasks.cancel_task(task)
        try:
            await asyncio.sleep(0.8)
            pytest.fail("cancel did not stop the in-flight request")
        finally:
            closed.append(True)

    monkeypatch.setattr(engine, "synthesize", stalled)
    assert run(task, allow_online=True) is None
    assert closed == [True]
    saved = read_json(task / "task.json")
    assert saved["status"] == "cancelled"
    assert [item["status"] for item in saved["chunks"]] == [
        "completed",
        "pending",
        "pending",
        "pending",
    ]
    assert not list((task / "exports").iterdir())
    monkeypatch.setattr(engine, "synthesize", original)
    with pytest.raises(StudioError, match="allow-online"):
        run(task)
    assert run(task, allow_online=True)
    assert len(engine.calls) == 4


def test_permission_must_be_boolean(harness):
    engine, create, run = harness
    task = create(config=Settings())
    with pytest.raises(StudioError, match="allow-online"):
        run(task, allow_online="false")
    assert engine.calls == []
