"""Partial OCR is an explicit review result, never a fallback from provider failures."""

import asyncio
import hashlib
import json
import stat

import pytest

from lextide.desktop import image_ocr as ocr
from lextide.errors import StudioError


@pytest.fixture
def captured_image(tmp_path, monkeypatch):
    path = tmp_path / "source.png"
    data = b"a bounded image snapshot"
    path.write_bytes(data)
    monkeypatch.setattr(ocr, "_image_bytes", lambda source: source.read_bytes())
    return path, data


def adapter(monkeypatch, *, text="English only.", failure=None):
    seen = []

    async def recognize(local, language):
        import os

        seen.append(local)
        if os.name == "posix":
            assert stat.S_IMODE(local.stat().st_mode) == 0o600
        if failure is not None:
            raise failure
        return text, ocr._languages("tesseract", language), None

    monkeypatch.setattr(ocr, "_tesseract", recognize)
    return seen


@pytest.mark.parametrize(
    ("language", "text"),
    [
        ("mixed", "English only."),
        ("mixed", "只有中文。"),
        ("zh", "Chinese glyphs mistaken for Latin."),
        ("en", "只有中文。"),
        ("mixed", "123?!"),
    ],
)
def test_nonempty_language_mismatch_requires_explicit_partial_opt_in(
    captured_image, monkeypatch, language, text
):
    path, data = captured_image
    snapshots = adapter(monkeypatch, text=text)
    with pytest.raises(StudioError) as caught:
        asyncio.run(ocr.recognize(path, provider="tesseract", language=language))
    assert caught.value.code == "OCR_LANGUAGE_MISMATCH"
    result = asyncio.run(
        ocr.recognize(path, provider="tesseract", language=language, allow_partial=True)
    )
    assert result["review_required"] is True
    assert result["review_reason"] == "OCR_LANGUAGE_MISMATCH"
    assert result["text"] == text
    assert result["source_sha256"] == hashlib.sha256(data).hexdigest()
    assert result["source_path"] == str(path.absolute())
    assert result["source_name"] == "source.png"
    assert path.read_bytes() == data
    assert ocr.checked_metadata(result["ocr"]) == result["ocr"]
    assert len(snapshots) == 2 and all(not snapshot.parent.exists() for snapshot in snapshots)


@pytest.mark.parametrize(
    ("language", "text"),
    [("en", "English."), ("zh", "中文。"), ("mixed", "English. 中文。")],
)
def test_complete_result_remains_ordinary_import(captured_image, monkeypatch, language, text):
    path, _ = captured_image
    adapter(monkeypatch, text=text)
    result = asyncio.run(
        ocr.recognize(path, provider="tesseract", language=language, allow_partial=True)
    )
    assert result["text"] == text
    assert not result.get("review_required")
    assert "review_reason" not in result


@pytest.mark.parametrize(
    "code",
    [
        "OCR_UNAVAILABLE",
        "OCR_LANGUAGE_UNAVAILABLE",
        "OCR_TIMEOUT",
        "OCR_FAILED",
        "OCR_OUTPUT_LIMIT",
        "OCR_LANGUAGE_MISMATCH",
    ],
)
def test_provider_errors_never_become_partial_results(captured_image, monkeypatch, code):
    path, data = captured_image
    snapshots = adapter(monkeypatch, failure=ocr._error(code))
    with pytest.raises(StudioError) as caught:
        asyncio.run(ocr.recognize(path, provider="tesseract", language="mixed", allow_partial=True))
    assert caught.value.code == code
    assert path.read_bytes() == data
    assert len(snapshots) == 1 and not snapshots[0].parent.exists()


def test_cancel_cleans_snapshot_without_returning_partial(captured_image, monkeypatch):
    path, _ = captured_image
    snapshots = adapter(monkeypatch, failure=asyncio.CancelledError())
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(ocr.recognize(path, provider="tesseract", language="mixed", allow_partial=True))
    assert len(snapshots) == 1 and not snapshots[0].parent.exists()


@pytest.mark.parametrize(
    ("text", "code"), [("  \n", "OCR_EMPTY"), ("long text", "OCR_OUTPUT_LIMIT")]
)
def test_empty_and_oversized_output_remain_hard_failures(captured_image, monkeypatch, text, code):
    path, _ = captured_image
    if code == "OCR_OUTPUT_LIMIT":
        monkeypatch.setattr(ocr, "MAX_DOCUMENT_BYTES", 3)
    snapshots = adapter(monkeypatch, text=text)
    with pytest.raises(StudioError) as caught:
        asyncio.run(ocr.recognize(path, provider="tesseract", language="mixed", allow_partial=True))
    assert caught.value.code == code
    assert len(snapshots) == 1 and not snapshots[0].parent.exists()


@pytest.mark.parametrize("helper_error", [False, True])
def test_vision_language_failure_is_not_an_accepted_fallback(
    captured_image, monkeypatch, helper_error
):
    path, _ = captured_image
    monkeypatch.setattr(ocr, "_tool", lambda _provider: "/fake/vision")

    async def run(args, _timeout, _limit):
        if args[-1] == "--languages":
            return 0, json.dumps({"supported_languages": ["zh-Hans", "en-US"]})
        if helper_error:
            return 1, json.dumps({"ok": False, "error_code": "LANGUAGE_MISMATCH"})
        return 0, json.dumps(
            {
                "ok": True,
                "provider": "apple-vision",
                "effective_languages": ["en-US"],
                "text": "An unrequested fallback.",
            }
        )

    monkeypatch.setattr(ocr, "_run", run)
    with pytest.raises(StudioError) as caught:
        asyncio.run(
            ocr.recognize(path, provider="apple-vision", language="mixed", allow_partial=True)
        )
    assert caught.value.code == "OCR_LANGUAGE_MISMATCH"


def test_failed_tesseract_with_nonempty_stdout_cannot_supply_partial(captured_image, monkeypatch):
    import sys

    path, _ = captured_image
    # Reuse an existing executable: freshly written shebang scripts have variable
    # host launch latency. Keep the real subprocess runner and its production limits.
    execute = ocr._run
    if sys.platform == "win32":
        py_script = (
            "import sys; "
            "print('eng\\nchi_sim') if sys.argv[1:2] == ['--list-langs'] "
            "else (print('Incomplete text from a failed recognition.'), sys.exit(1))"
        )

        async def run(args, timeout, limit):
            return await execute([args[0], "-c", py_script, *args[1:]], timeout, limit)

        monkeypatch.setattr(ocr, "_tool", lambda _provider: sys.executable)
    else:
        script = (
            'if [ "$1" = "--list-langs" ]; then printf "eng\\nchi_sim\\n"; '
            'else printf "Incomplete text from a failed recognition.\\n"; exit 1; fi'
        )

        async def run(args, timeout, limit):
            cmd = [args[0], "-c", script, "fake-tesseract", *args[1:]]
            return await execute(cmd, timeout, limit)

        monkeypatch.setattr(ocr, "_tool", lambda _provider: "/bin/sh")
    monkeypatch.setattr(ocr, "_run", run)
    with pytest.raises(StudioError) as caught:
        asyncio.run(ocr.recognize(path, provider="tesseract", language="mixed", allow_partial=True))
    assert caught.value.code == "OCR_FAILED"


@pytest.mark.parametrize("effective", [["zh-Hans", "en-US"], ["en-US"]])
@pytest.mark.parametrize("allow_partial", [True, False])
def test_mixed_vision_uses_one_call_and_reviews_capability_fallback(
    captured_image, monkeypatch, effective, allow_partial
):
    path, _ = captured_image
    requested = ["zh-Hans", "en-US"]
    calls = []
    monkeypatch.setattr(ocr, "_tool", lambda _provider: "/fake/vision")

    async def run(args, timeout, limit):
        calls.append(args)
        assert args[-1] == "zh-Hans,en-US"
        assert timeout == 8 and limit == 4 * ocr.MAX_DOCUMENT_BYTES
        return 0, json.dumps(
            {
                "ok": True,
                "provider": "apple-vision",
                "requested_languages": requested,
                "effective_languages": effective,
                "text": "Rare 𠀀",
            }
        )

    monkeypatch.setattr(ocr, "_run", run)
    recognize = ocr.recognize(
        path, provider="apple-vision", language="mixed", allow_partial=allow_partial
    )
    if not allow_partial and effective != requested:
        with pytest.raises(StudioError) as exc:
            asyncio.run(recognize)
        assert exc.value.code == "OCR_LANGUAGE_MISMATCH"
    else:
        result = asyncio.run(recognize)
        assert result.get("review_required", False) == (effective != requested)
        assert result["ocr"]["requested_languages"] == requested
        assert result["ocr"]["effective_languages"] == effective
        assert ocr.checked_metadata(result["ocr"]) == result["ocr"]
    assert len(calls) == 1


@pytest.mark.parametrize(
    ("worker_error", "public_error"),
    [
        ("EMPTY_RESULT", "OCR_EMPTY"),
        ("LANGUAGE_MISMATCH", "OCR_LANGUAGE_MISMATCH"),
        ("UNSUPPORTED_LANGUAGE", "OCR_LANGUAGE_UNAVAILABLE"),
        ("OUTPUT_LIMIT", "OCR_OUTPUT_LIMIT"),
        ("PROVIDER_UNAVAILABLE", "OCR_UNAVAILABLE"),
        ("INVALID_IMAGE", "OCR_INVALID_IMAGE"),
        ("RECOGNITION_FAILED", "OCR_FAILED"),
    ],
)
def test_vision_recognition_error_keeps_public_contract(
    captured_image, monkeypatch, worker_error, public_error
):
    path, _ = captured_image
    monkeypatch.setattr(ocr, "_tool", lambda _provider: "/fake/vision")

    async def run(args, timeout, limit):
        assert args[-1] == "zh-Hans,en-US"
        return 1, json.dumps({"ok": False, "error_code": worker_error})

    monkeypatch.setattr(ocr, "_run", run)
    with pytest.raises(StudioError) as exc:
        asyncio.run(
            ocr.recognize(path, provider="apple-vision", language="mixed", allow_partial=True)
        )
    assert exc.value.code == public_error
