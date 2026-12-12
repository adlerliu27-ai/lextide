"""Faults between synthesis, final verification and the completion checkpoint."""

from dataclasses import replace

import pytest
from test_g3_tasks import harness as _harness

from lextide.errors import StudioError, ValidationError
from lextide.jobs import verify_job
from lextide.longform import tasks
from lextide.longform.storage import atomic_json, read_json

harness = _harness


def test_failed_directory_checkpoint_recovers_verified_pair_without_reencoding(
    harness, monkeypatch
):
    engine, create, run = harness
    task = create()
    original = tasks._save

    def fail_checkpoint(root, state):
        if state["status"] == "completed":
            raise OSError("simulated interruption")
        original(root, state)

    with monkeypatch.context() as scope:
        scope.setattr(tasks, "_save", fail_checkpoint)
        with pytest.raises(StudioError):
            run(task)
    (first,) = (task / "exports").iterdir()
    assert verify_job(first)["status"] == "valid"
    assert tasks.task_status(task)["status"] != "completed"
    assert run(task) == first
    assert list((task / "exports").iterdir()) == [first]
    assert len(engine.calls) == 4
    assert tasks.task_status(task)["status"] == "completed"


def test_shifted_valid_cue_rejected_before_publish_and_prior_output_untouched(harness, monkeypatch):
    _, create, run = harness
    task = create(pause_ms=65)
    prior = run(task)
    assemble = tasks.assemble

    async def shift(*args, **kwargs):
        result = await assemble(*args, **kwargs)
        cues = list(result.boundaries)
        cues[1] = replace(cues[1], offset_ticks=cues[1].offset_ticks + 400000)
        return replace(result, boundaries=cues)

    monkeypatch.setattr(tasks, "assemble", shift)
    with pytest.raises(ValidationError):
        run(task)
    assert verify_job(prior)["status"] == "valid"
    assert list((task / "exports").iterdir()) == [prior]
    assert not list((task / "work").iterdir())
    assert tasks.task_status(task)["status"] == "failed"


@pytest.mark.parametrize("field", ["metadata", "count", "consent"])
def test_verify_refuses_false_chunk_record_even_when_mp3_and_srt_are_valid(harness, field):
    _, create, run = harness
    output = run(create())
    manifest = read_json(output / "manifest.json")
    if field == "metadata":
        manifest["chunks"][1]["metadata"]["samples"] += 240
    elif field == "count":
        manifest["effective_settings"]["chunk_count"] += 1
    else:
        manifest["consent"]["confirmed_text_sha256"] = "0" * 64
    atomic_json(output / "manifest.json", manifest)
    with pytest.raises(ValidationError):
        verify_job(output)


def test_staged_srt_write_fault_never_commits_incomplete_pair(harness, monkeypatch):
    _, create, run = harness
    task = create()
    original = tasks._write_text

    def partial(path, content):
        original(path, content[:-12] if path.name == "subtitles.srt" else content)

    monkeypatch.setattr(tasks, "_write_text", partial)
    with pytest.raises(ValidationError):
        run(task)
    assert not list((task / "exports").iterdir())
    assert not list((task / "work").iterdir())
