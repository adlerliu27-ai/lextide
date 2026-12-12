"""Conservative cut-point masking. The input is never parsed back into new prose."""

import re
from bisect import bisect_left, bisect_right
from itertools import pairwise
from operator import itemgetter
from typing import NamedTuple

_TITLE = re.compile(r"#{1,6}\s+")
_ITEM = re.compile(r"(?:[-+*]|\d+[.)])\s+")
_QUESTION = re.compile(r"(?:q(?:uestion)?(?:\s*\d+)?|interviewer|teacher)\s*[:.)：-]", re.I)
_ANSWER = re.compile(
    r"(?:a(?:nswer)?(?:\s*\d+)?|option\s*[a-z0-9]+|candidate|student)\s*[:.)：-]", re.I
)
_WORD = re.compile(r"[^\W_]+")
_CLAUSE = re.compile(r"[,;:—–，；：]\s+")
_INLINE = re.compile(r"\[[^\[\]\n]*\]\([^\n()]*\)|`[^`\n]+`|\*\*[^*\n]+\*\*|__[^_\n]+__")


_LINKING_WORDS = frozenset(
    "a an the this that these those my your his her our their to of for near with above "
    "under in on at from by as and or but dr. mr. mrs. ms. prof.".split()
)
_TOKEN = re.compile(r"\S+")


def phrase_break(text: str, start: int, end: int, costs: list[int], limit: int) -> int:
    """Soften a forced mid-sentence cut without stranding a final word or title."""
    remaining = costs[-1] - costs[end]
    orphan = remaining <= limit and _TOKEN.fullmatch(text, end)
    cut = end
    for token in reversed(list(_TOKEN.finditer(text, start, end))[-4:]):
        if not orphan and token.group().casefold() not in _LINKING_WORDS:
            break
        orphan = False
        earlier = token.start()
        # Keep a useful prefix. Never turn the last two requests into three.
        if costs[earlier] - costs[start] < max(6, limit // 3) or (
            remaining <= limit < costs[-1] - costs[earlier]
        ):
            break
        cut = earlier
    return cut


class _Line(NamedTuple):
    start: int
    end: int
    kind: str
    body: int


def _lines(text: str, segments: list[dict]):
    """Recognize common interview labels, Markdown list entries and fenced blocks."""
    fence = None
    opening = 0
    for match in re.finditer(r"[^\n]+", text):
        line = match.group().strip()
        if not line:
            continue
        if fence:
            if line.startswith(fence):
                yield _Line(opening, match.end(), "code", opening)
                fence = None
            continue
        if line.startswith(("~~~", "```")):
            fence = line[:3]
            opening = match.start()
            continue
        marker = _TITLE.match(line) or _ITEM.match(line)
        content = line[marker.end() :] if marker else line
        label = content.lstrip("*_> ")
        reply = _ANSWER.match(label)
        if reply:
            kind = "answer"
            label = label[reply.end() :]
        elif _QUESTION.match(label) or label.rstrip("*_”\x22").endswith(("?", "？")):
            kind = "question"
        elif marker:
            kind = "title" if marker.re is _TITLE else "item"
        else:
            kind = "plain"
        start = match.start()
        end = match.end() - (len(match.group()) - len(match.group().rstrip()))
        body = end - len(label)
        if kind == "question" and not marker and not _QUESTION.match(label):
            # Do not bind an introductory sentence on the same line to a
            # following question that has its answer on the next line.
            index = bisect_right(segments, end - 1, key=itemgetter("start")) - 1
            if index > 0 and _QUESTION.match(segments[index - 1]["text"]):
                index -= 1
            start = max(start, segments[index]["start"])
            body = max(body, start)
        yield _Line(start, end, kind, body)
    if fence:
        yield _Line(opening, len(text), "code", opening)


def _units(text: str, segments: list[dict]):
    titles = []
    lines = iter(_lines(text, segments))
    line = next(lines, None)
    while line:
        first = line
        line = next(lines, None)
        if first.kind == "plain":
            continue
        if first.kind == "title" and line and line.kind != "plain":
            titles.append(first.start)
            continue
        last = first
        body = first.body
        if line and (
            (first.kind == "question" and line.kind in {"answer", "plain", "item"})
            or (first.kind in {"title", "item"} and line.kind == "plain")
        ):
            last = line
            body = last.body
            line = next(lines, None)
        while line and (
            (first.kind == "question" and line.kind == "answer")
            or (
                first.kind != "code"
                and line.kind == "plain"
                and text.count("\n", last.end, line.start) == 1
            )
        ):
            last = line
            line = next(lines, None)
        yield titles, first.start, last.end, body
        titles = []


def semantic_breaks(text: str, segments: list[dict], costs: list[int], limit: int):
    """Suppress cuts *inside* units, with a bounded fallback for oversized answers.

    Positions include whitespace in the original text. A fitting unit may start
    on a fresh request even when its neighbouring paragraph has space remaining.
    When a whole pair exceeds the cap, keep the question with at least the first
    answer word where possible. Never change a byte to make a group fit.
    """
    blocked = bytearray(len(text) + 1)
    starts = []

    def protect(start: int, end: int, body: int | None = None) -> None:
        if costs[end] - costs[start] > limit:
            if body is None or not (word := _WORD.search(text, body, end)):
                return
            end = word.end()
            # If the question alone is too long, keep its last whole words
            # together with the opening of the answer, when possible.
            tail = bisect_left(costs, costs[end] - limit, start, end)
            if tail > start and text[tail - 1].isalnum():
                while tail < end and text[tail].isalnum():
                    tail += 1
            start = tail
        if end > start:
            blocked[start + 1 : end] = b"\x01" * (end - start - 1)

    for titles, start, end, body in _units(text, segments):
        # Bind the longest suffix of heading lines that fits, without
        # sacrificing a complete question and answer to an oversized heading.
        starts.extend(titles)
        starts.append(start)
        if titles:
            index = bisect_left(titles, costs[end] - limit, key=costs.__getitem__)
            if index < len(titles):
                start = titles[index]
        protect(start, end, body)

    # With inline turns, use the same bounded fallback as for labelled blocks.
    for question, reply in pairwise(segments):
        stripped = question["text"].rstrip()
        if not stripped.endswith("?") or "\n" in question["text"][len(stripped) :]:
            continue
        end = reply["start"] + len(reply["text"].rstrip())
        label = _ANSWER.match(reply["text"])
        body = reply["start"] + (label.end() if label else 0)
        protect(question["start"], end, body)
    for match in _INLINE.finditer(text):
        protect(match.start(), match.end())
    return blocked, starts, [match.end() for match in _CLAUSE.finditer(text)]
