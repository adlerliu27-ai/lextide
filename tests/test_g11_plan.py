"""Resume only the partition that corresponds to the exact reviewed input."""

import pytest
from test_g3_tasks import harness as _harness

from lextide.config import Settings
from lextide.errors import ValidationError
from lextide.jobs import verify_job
from lextide.longform import document, tasks
from lextide.longform.storage import atomic_json, canonical_key, file_sha256, read_json

harness = _harness


@pytest.mark.parametrize("change", ["duplicate", "reorder", "range", "identity", "rules"])
def test_rehashed_plan_cannot_send_other_data(harness, change):
    engine, create, run = harness
    task = create(config=Settings())
    manifest = read_json(task / "task.json")
    plan = read_json(task / "plan.json")
    chunks = plan["chunks"]
    if change == "duplicate":
        chunks[1]["text"] = chunks[0]["text"]
        chunks[1]["text_sha256"] = chunks[0]["text_sha256"]
    elif change == "reorder":
        for name in ("text", "text_sha256"):
            chunks[0][name], chunks[1][name] = chunks[1][name], chunks[0][name]
    elif change == "range":
        chunks[0]["end"] += 1
    elif change == "identity":
        chunks[1]["chunk_id"] = chunks[0]["chunk_id"]
    else:
        plan["rule_version"] = "unknown"
    # Simulate internally consistent hashes for a different input or broken index.
    for chunk, saved in zip(chunks, manifest["chunks"], strict=True):
        saved["chunk_id"] = chunk["chunk_id"]
        saved["input_sha256"] = chunk["text_sha256"]
        request = tasks._request(chunk, manifest["config"]["raw_engine"], plan)
        saved["cache_key"] = canonical_key(request)
    manifest["export_key"] = tasks._export_key(manifest["chunks"], manifest["config"])
    atomic_json(task / "plan.json", plan)
    manifest["inputs"]["plan.json"] = file_sha256(task / "plan.json")
    atomic_json(task / "task.json", manifest)
    with pytest.raises(ValidationError, match="分块"):
        run(task, allow_online=True)
    assert not engine.calls


def test_legacy_partition_is_replayed_without_replacing_keys(harness, monkeypatch):
    engine, create, run = harness
    with monkeypatch.context() as scope:
        scope.setattr(
            tasks,
            "chunk_document",
            lambda *a, **kw: document.chunk_document(
                *a, **kw, rule_version=document.LEGACY_RULE_VERSION
            ),
        )
        task = create()
    plan = (task / "plan.json").read_bytes()
    assert verify_job(run(task))["status"] == "valid"
    assert verify_job(run(task))["status"] == "valid"
    assert (task / "plan.json").read_bytes() == plan
    assert len(engine.calls) == 4
    other = create()
    assert (
        read_json(task / "task.json")["export_key"] != read_json(other / "task.json")["export_key"]
    )


def test_repeated_sentences_are_not_deduplicated_in_the_timeline(harness, tmp_path):
    engine, _, run = harness
    text = "Good morning.\n\n" * 2 + "Good morning."
    settings = Settings(engine="kokoro", voice="af_heart")
    task = tasks.create_task(
        document.prepare_document(text=text),
        settings,
        tmp_path / "out",
        tmp_path / "cache",
        engine=engine(settings),
        chunk_bytes=16,
    )
    output = run(task)
    assert verify_job(output)["status"] == "valid"
    assert (output / "subtitles.srt").read_text().count("Good morning.") == 3
    assert len(engine.calls) == 2
