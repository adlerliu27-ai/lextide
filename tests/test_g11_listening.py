"""Phrase continuity uses reviewed text only and never stretches samples."""

import pytest
from test_g3_tasks import harness as _harness

from lextide.jobs import verify_job
from lextide.longform.document import chunk_document, prepare_document
from lextide.longform.storage import read_json

harness = _harness


@pytest.mark.parametrize("engine", ["edge-tts", "kokoro"])
@pytest.mark.parametrize(
    ("body", "budget", "phrase"),
    [
        ("We will meet you near the bridge.", 26, "near the bridge."),
        ("I made an appointment with Dr. Carter today.", 31, "with Dr. Carter today."),
        ("They saw the lights above the lake in the evening.", 30, "above the lake"),
        ("Look at the silver moon above the trees.", 35, "above the trees."),
        ("Meet us outside the museum tomorrow.", 29, "the museum tomorrow."),
    ],
)
def test_forced_sentence_break_avoids_dangling_title_or_article(engine, body, budget, phrase):
    plan = chunk_document(prepare_document(text=body), engine, budget)
    pieces = [chunk["text"] for chunk in plan["chunks"]]
    assert len(pieces) == 2 and "".join(pieces) == body
    assert any(phrase in text for text in pieces)


def test_join_report_uses_native_clock_and_does_not_add_silence(harness):
    _, create, run = harness
    output = run(create(pause_ms=25))
    result = verify_job(output)
    report = read_json(output / "validation.json")["joins"]
    assert report == result["joins"]
    assert report["count"] == 3
    assert report["within_sentence"] == 0
    assert report["extra_pause_ms"] == 25
    effective = read_json(output / "manifest.json")["effective_settings"]
    assert effective["pause_samples"] == 600  # exactly 25 ms at 24 kHz
    assert effective["samples"] == sum(5001 + i * 37 for i in range(1, 5)) + 3 * 600
    # The 5075-sample second cue is capped at 211 ms in G3. The next
    # offset is 4713750 ticks on the accumulated, unrounded sample clock.
    assert report["maximum_cue_gap_ms"] == (4713750 - 2349166 - 2110000) / 10000
    assert "speech" not in str(report)
