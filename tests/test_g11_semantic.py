"""Offline semantic planning. The Edge constructor never opens a connection."""

import hashlib
import html

import edge_tts
import pytest

from lextide.errors import InputError
from lextide.longform import document


def split(text, size, engine="edge-tts", **kwargs):
    plan = document.chunk_document(document.prepare_document(text=text), engine, size, **kwargs)
    chunks = plan["chunks"]
    assert "".join(part["text"] for part in chunks) == text
    position = 0
    result = []
    for i, part in enumerate(chunks):
        body = part["text"]
        assert part["index"] == i and part["start"] == position
        assert body == text[position : part["end"]]
        assert hashlib.sha256(body.encode()).hexdigest() == part["text_sha256"]
        assert any(c.isalnum() for c in body)
        wire = html.escape(body, quote=False) if engine == "edge-tts" else body
        assert len(wire.encode()) <= size
        if engine == "edge-tts":
            request = edge_tts.Communicate(body, "en-US-GuyNeural", boundary="SentenceBoundary")
            assert len(list(request.texts)) == 1
        result.append(body)
        position = part["end"]
    return result


def test_historical_50_pair_fixture_preserves_all_2266_words_and_reduces_split_rate():
    questions = []
    for n in range(1, 51):
        questions.extend(
            [
                f"Question {n}. What might children find at the gallery on a rainy "
                "summer afternoon?",
                f"Answer {n}. The guide will show them a map, three shells, and a small "
                "painted boat near the old lighthouse. They can compare the drawings & "
                "photographs before the doors close.",
            ]
        )
        if n == 45:
            questions.extend(
                [
                    "Option A. Some children prefer the river mural.",
                    "Option B. Other children enjoy a model train.",
                ]
            )
    text = "\n\n".join(questions)
    assert len(text.split()) == 2266
    assert hashlib.sha256(text.encode()).hexdigest() == (
        "fb90bcfaa2167062f5f1fb19e085a9fd5e21fbae54a2569235332ff80b46eb5f"
    )
    old = split(text, 2800, rule_version="english-document-chunks-v1")
    new = split(text, 2800)
    assert [len(c.encode()) for c in old] == [2655, 2590, 2590, 2590, 2601]
    assert [
        n
        for n in range(1, 51)
        if not any(f"Question {n}." in c and f"Answer {n}." in c for c in old)
    ] == [11, 21, 31, 41]
    assert len(new) == 5
    for pair in text.split("\n\nQuestion ")[1:]:
        assert any("Question " + pair in c for c in new)
    assert questions[0] + "\n\n" + questions[1] in new[0]


@pytest.mark.parametrize("engine", ["edge-tts", "kokoro"])
@pytest.mark.parametrize(
    "unit",
    [
        "Q: Where is the river?\nA: Behind the old mill.",
        "Q1: What is next?\n\nA1: Walk on.\n\nA2: Or turn.",
        "Who did it?\n\nTaylor did it.",
        "Q: How?\nA: First turn left.\nThen follow the narrow path.",
        "1. What is tomorrow?\nAnother beautiful day.",
        "What is it? A new toy.",
        "Interviewer: Ready?\nCandidate: Yes, I am.",
        "## Chapter One\n\nHere is the first story.",
        "- Foreground:\n  A dog on the lawn.",
        "**Q:** Why go?\n\n**A:** To swim.",
        "~~~python\nprint(1234)\nprint(5678)\n~~~",
        "Read [this chapter](https://example.com/abc/def) here.",
    ],
)
def test_fitting_units_move_together(engine, unit):
    prefix = "Separate introduction.\n\n"
    chunks = split(prefix + unit, len(unit.encode()) + 4, engine)
    assert any(unit in c for c in chunks)


def test_inline_question_and_a_reply_move_out_of_previous_sentence():
    text = "A long warm-up sentence. Did it work? Yes, it worked."
    assert split(text, 40) == ["A long warm-up sentence. ", "Did it work? Yes, it worked."]


def test_oversized_pair_keeps_question_and_first_answer_words_then_prefers_clauses():
    question = "Question 1. Where?\n\nAnswer 1. Below the window, "
    text = "Read this.\n\n" + question + "near the school; " + "keep going " * 10 + "stop."
    chunks = split(text, len(question) + 3)
    assert chunks[:2] == ["Read this.\n\n", question]
    assert all("Question" not in c for c in chunks[2:])


def test_long_unicode_and_xml_expansion_use_actual_budget_without_blank_chunks():
    unit = "Q: Where?\n\nA: Near the café & <gallery> 🙂."
    chunks = split("\n\n".join([unit] * 112), 2800)
    assert len(chunks) > 2
    assert sum(c.count(unit) for c in chunks) == 112


def test_combining_marks_stay_with_their_base_when_a_token_overflows():
    chunks = split("abcde\u0301xyz", 5)
    assert chunks == ["abcd", "e\u0301xy", "z"]


def test_unknown_rules_cannot_be_silently_interpreted_as_current_rules():
    with pytest.raises(InputError):
        split("Example.", 40, rule_version="future-version")


def test_inline_code_and_links_protected_inside_oversized_paragraph():
    text = "A very long warm-up [some docs](https://example.com) and more text."
    assert any("[some docs](https://example.com)" in c for c in split(text, 34))


def test_unusually_long_question_preserves_end_and_start_of_answer():
    text = "Q: " + "Where can I look " * 10 + "for the map?\nA: At the library."
    chunks = split(text, 40)
    assert any("for the map?\nA: At" in c for c in chunks)


@pytest.mark.parametrize(
    "unit",
    [
        "Q: Was the answer enough?\nA: Yes.",
        "# A title\n## A second heading\n\nThe opening body text follows.",
        "# Interview\n\nQ: What is this?\nA: A tiny test.",
    ],
)
def test_fitting_unit_with_separator_outside_the_budget(unit):
    chunks = split("Before.\n\n" + unit + "\n\nAfter.", len(unit.encode()))
    assert chunks == ["Before.\n\n", unit, "\n\nAfter."]


def test_intro_on_same_line_as_question_is_not_part_of_the_pair():
    unit = "Q: Was the answer enough?\nA: Yes."
    assert split("Intro. " + unit, len(unit)) == ["Intro. ", unit]


def test_unavoidable_separator_overflow_does_not_cut_word():
    unit = "Q: Where?\nA: Blue sky."
    assert split(unit + "\n\n" + unit, len(unit)) == [unit, "\n\nQ: Where?\nA: Blue ", "sky."]
