"""Safety, boundary, activation, and AppleScript-free checks for scripts/qa_frozen_ocr.py."""

from __future__ import annotations

import hashlib
import importlib.util
import plistlib
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/qa_frozen_ocr.py"


def _load_qa_module():
    spec = importlib.util.spec_from_file_location("qa_frozen_ocr_under_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_qa_script_contains_no_applescript_or_swift_execution():
    source = SCRIPT.read_text(encoding="utf-8")
    assert "/usr/bin/osascript" not in source
    assert "System Events" not in source
    assert "tell application" not in source
    assert ".swift" not in source or "former scripts/qa_frozen_ocr.swift" in source
    assert "swiftc" not in source


@pytest.mark.skipif(sys.platform != "darwin", reason="macOS /Applications .app bundle layout")
def test_validate_bundle_rejects_installed_applications_and_invalid_bundles(tmp_path):
    qa = _load_qa_module()
    run_dir = tmp_path / "run-1"

    with pytest.raises(qa.QABlockedError, match="outside installed Applications"):
        qa.validate_bundle_and_run_dir(Path("/Applications/Lextide.app"), run_dir)

    with pytest.raises(qa.QABlockedError, match="outside installed Applications"):
        qa.validate_bundle_and_run_dir(Path.home() / "Applications/Lextide.app", run_dir)

    wrong = tmp_path / "Other.app"
    wrong.mkdir()
    with pytest.raises(qa.QABlockedError, match="development Lextide.app"):
        qa.validate_bundle_and_run_dir(wrong, run_dir)

    dev_app = tmp_path / "dist/Lextide.app"
    binary = dev_app / "Contents/MacOS/Lextide"
    binary.parent.mkdir(parents=True)
    binary.write_text("#!/bin/sh\n")
    binary.chmod(0o755)
    plist_path = dev_app / "Contents/Info.plist"
    with plist_path.open("wb") as stream:
        plistlib.dump(
            {"CFBundleShortVersionString": "0.10.0", "LextideBuildCommit": "abc123"},
            stream,
        )
    bundle, out_dir, info = qa.validate_bundle_and_run_dir(dev_app, run_dir)
    assert bundle == dev_app.resolve()
    assert out_dir == run_dir.absolute()
    assert info["LextideBuildCommit"] == "abc123"


def test_render_synthetic_fixture_creates_png_and_refuses_overwrite(tmp_path, capsys):
    pytest.importorskip("PySide6.QtGui")
    qa = _load_qa_module()
    target = tmp_path / "english.png"
    info = qa.render_synthetic_fixture(target)
    raw = target.read_bytes()
    assert raw.startswith(b"\x89PNG\r\n\x1a\n")
    assert info["sha256"] == hashlib.sha256(raw).hexdigest()
    assert info["text"] == qa.FIXTURE_TEXT
    assert capsys.readouterr().out.strip()

    with pytest.raises(qa.QABlockedError, match="already exists"):
        qa.render_synthetic_fixture(target)


def test_verify_unchecked_review_gate_states(monkeypatch):
    qa = _load_qa_module()
    fake_as = SimpleNamespace(
        kAXCheckBoxRole="AXCheckBox",
        kAXButtonRole="AXButton",
        kAXTextAreaRole="AXTextArea",
        kAXValueAttribute="AXValue",
        kAXEnabledAttribute="AXEnabled",
    )
    monkeypatch.setitem(sys.modules, "ApplicationServices", fake_as)

    box_sentinel = object()
    btn_sentinel = object()
    area_sentinel = object()
    fit_sentinel = object()

    def fake_find(_pid, _title, role, name=None):
        if role == "AXCheckBox":
            return box_sentinel
        if role == "AXButton" and name == qa.ACCEPT_BUTTON_LABEL:
            return btn_sentinel
        if role == "AXButton" and name == "Hide image":
            return fit_sentinel
        if role == "AXTextArea":
            return area_sentinel
        return None

    monkeypatch.setattr(qa, "find_control", fake_find)

    def attrs_ok(el, _k):
        if el is box_sentinel:
            return 0
        if el is btn_sentinel:
            return False
        if el is area_sentinel:
            return qa.FIXTURE_TEXT
        return None

    monkeypatch.setattr(qa, "ax_attr", attrs_ok)
    res = qa.verify_unchecked_review_gate(12345)
    assert res["gate"] == "UNCHECKED"
    assert res["use_checked_text"] == "DISABLED"
    assert res["preview_text_matches_fixture"] is True
    assert res["image_preview_pane_present"] is True

    monkeypatch.setattr(qa, "ax_attr", lambda el, _k: 1 if el is box_sentinel else False)
    with pytest.raises(qa.QABlockedError, match="unchecked"):
        qa.verify_unchecked_review_gate(12345)

    monkeypatch.setattr(qa, "ax_attr", lambda el, _k: 0 if el is box_sentinel else True)
    with pytest.raises(qa.QABlockedError, match="unchecked"):
        qa.verify_unchecked_review_gate(12345)


def test_activate_qa_instance_uses_ignoring_other_apps_and_ax_raise(monkeypatch, tmp_path):
    qa = _load_qa_module()
    binary = tmp_path / "Lextide"
    binary.write_text("#!/bin/sh\n")
    binary.chmod(0o755)
    state = {
        "options_seen": [],
        "active": False,
        "raised": False,
        "ax_front_set": False,
        "frontmost_pid": 999,
    }

    class FakeURL:
        def URLByResolvingSymlinksInPath(self):
            return self

        def path(self):
            return str(binary.resolve())

    class FakeRunningApp:
        def executableURL(self):
            return FakeURL()

        def unhide(self):
            pass

        def activateWithOptions_(self, opts):
            state["options_seen"].append(opts)
            state["active"] = True
            state["frontmost_pid"] = 4242
            return True

        def isActive(self):
            return state["active"]

    class FakeWorkspace:
        def frontmostApplication(self):
            return SimpleNamespace(processIdentifier=lambda: state["frontmost_pid"])

    fake_appkit = SimpleNamespace(
        NSApplicationActivateAllWindows=1,
        NSApplicationActivateIgnoringOtherApps=2,
        NSRunningApplication=SimpleNamespace(
            runningApplicationWithProcessIdentifier_=lambda _pid: FakeRunningApp()
        ),
        NSWorkspace=SimpleNamespace(sharedWorkspace=lambda: FakeWorkspace()),
    )
    win_sentinel = object()
    fake_as = SimpleNamespace(
        kAXErrorSuccess=0,
        kAXFrontmostAttribute="AXFrontmost",
        kAXFocusedWindowAttribute="AXFocusedWindow",
        kAXTitleAttribute="AXTitle",
        kAXRaiseAction="AXRaise",
        AXUIElementCreateApplication=lambda _pid: object(),
        AXUIElementPerformAction=lambda el, action: (
            state.__setitem__("raised", True) or 0
            if el is win_sentinel and action == "AXRaise"
            else -1
        ),
    )
    monkeypatch.setitem(sys.modules, "AppKit", fake_appkit)
    monkeypatch.setitem(sys.modules, "ApplicationServices", fake_as)
    monkeypatch.setattr(qa, "pump_runloop", lambda _s=0.05: None)
    monkeypatch.setattr(qa, "ax_window", lambda _pid, _t: win_sentinel)
    monkeypatch.setattr(
        qa,
        "ax_set_attr",
        lambda _el, key, val: (
            state.__setitem__("ax_front_set", bool(val)) or True if key == "AXFrontmost" else True
        ),
    )
    monkeypatch.setattr(
        qa,
        "ax_attr",
        lambda el, key: (
            state["ax_front_set"]
            if key == "AXFrontmost"
            else win_sentinel
            if key == "AXFocusedWindow"
            else qa.MAIN_WINDOW_TITLE
            if el is win_sentinel and key == "AXTitle"
            else None
        ),
    )

    result = qa.activate_qa_instance(4242, binary, timeout=2.0)
    assert result["activated"] is True
    assert state["options_seen"] == [3]
    assert state["ax_front_set"] is True
    assert state["raised"] is True
    assert result["ws_frontmost_pid"] == 4242
    assert result["ax_frontmost"] is True


def test_activate_qa_instance_rejects_wrong_executable_and_timeout(monkeypatch, tmp_path):
    qa = _load_qa_module()
    expected = tmp_path / "Lextide"
    other = tmp_path / "OtherApp"
    expected.write_text("#!/bin/sh\n")
    other.write_text("#!/bin/sh\n")

    class WrongURL:
        def URLByResolvingSymlinksInPath(self):
            return self

        def path(self):
            return str(other.resolve())

    fake_appkit = SimpleNamespace(
        NSApplicationActivateAllWindows=1,
        NSApplicationActivateIgnoringOtherApps=2,
        NSRunningApplication=SimpleNamespace(
            runningApplicationWithProcessIdentifier_=lambda _pid: SimpleNamespace(
                executableURL=lambda: WrongURL(),
                unhide=lambda: None,
                activateWithOptions_=lambda _o: False,
                isActive=lambda: False,
            )
        ),
        NSWorkspace=SimpleNamespace(
            sharedWorkspace=lambda: SimpleNamespace(
                frontmostApplication=lambda: SimpleNamespace(processIdentifier=lambda: 111)
            )
        ),
    )
    fake_as = SimpleNamespace(
        kAXErrorSuccess=0,
        kAXFrontmostAttribute="AXFrontmost",
        kAXFocusedWindowAttribute="AXFocusedWindow",
        kAXTitleAttribute="AXTitle",
        kAXRaiseAction="AXRaise",
        AXUIElementCreateApplication=lambda _pid: object(),
        AXUIElementPerformAction=lambda _e, _a: -1,
    )
    monkeypatch.setitem(sys.modules, "AppKit", fake_appkit)
    monkeypatch.setitem(sys.modules, "ApplicationServices", fake_as)
    monkeypatch.setattr(qa, "pump_runloop", lambda _s=0.05: None)

    with pytest.raises(qa.QABlockedError, match="Wrong executable") as caught:
        qa.activate_qa_instance(4242, expected, timeout=0.3)
    assert caught.value.category == "APP_ACTIVATION_FAILED"

    # Matching executable that never becomes foreground must fail with APP_ACTIVATION_FAILED
    class ExpectedURL:
        def URLByResolvingSymlinksInPath(self):
            return self

        def path(self):
            return str(expected.resolve())

    fake_appkit.NSRunningApplication = SimpleNamespace(
        runningApplicationWithProcessIdentifier_=lambda _pid: SimpleNamespace(
            executableURL=lambda: ExpectedURL(),
            unhide=lambda: None,
            activateWithOptions_=lambda _o: True,
            isActive=lambda: False,
        )
    )
    monkeypatch.setattr(qa, "ax_window", lambda _p, _t: object())
    monkeypatch.setattr(qa, "ax_set_attr", lambda *_a: False)
    monkeypatch.setattr(qa, "ax_attr", lambda *_a: False)
    with pytest.raises(qa.QABlockedError, match="Cannot activate QA instance") as caught:
        qa.activate_qa_instance(4242, expected, timeout=0.2, max_attempts=1)
    assert caught.value.category == "APP_ACTIVATION_FAILED"


def test_run_qa_stops_immediately_when_accessibility_denied(monkeypatch, tmp_path):
    qa = _load_qa_module()
    monkeypatch.setattr(
        qa,
        "check_permissions",
        lambda: {"accessibility_trusted": False, "screen_recording_granted": False},
    )
    fake_as = SimpleNamespace()
    fake_quartz = SimpleNamespace()
    monkeypatch.setitem(sys.modules, "ApplicationServices", fake_as)
    monkeypatch.setitem(sys.modules, "Quartz", fake_quartz)
    with pytest.raises(qa.QABlockedError, match="Accessibility") as caught:
        qa.run_qa(tmp_path / "Lextide.app", tmp_path / "run-denied")
    assert caught.value.category == "ACCESSIBILITY_PERMISSION_DENIED"


def test_terminate_qa_instance_reaps_only_owned_process():
    qa = _load_qa_module()
    proc = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    assert proc.poll() is None
    qa.terminate_qa_instance(proc)
    assert proc.poll() is not None


def test_file_qa_uses_physical_storage_under_aliased_parent(monkeypatch, tmp_path):
    from lextide.models import model_status

    qa = _load_qa_module()
    alias = tmp_path / "tmp"
    real = tmp_path / "private" / "tmp"
    real.mkdir(parents=True)
    alias.symlink_to(real, target_is_directory=True)
    run = alias / "qa-file"
    monkeypatch.setitem(sys.modules, "ApplicationServices", SimpleNamespace())
    monkeypatch.setitem(sys.modules, "Quartz", SimpleNamespace())
    monkeypatch.setattr(qa, "check_permissions", lambda: {"accessibility_trusted": True})
    monkeypatch.setattr(qa, "validate_bundle_and_run_dir", lambda app, dest: (app, dest, {}))
    monkeypatch.setattr(qa, "render_synthetic_fixture", lambda path: None)

    class LaunchObserved(Exception):
        pass

    def inspect_launch(args, *, env, cwd, **kwargs):
        root = real.resolve() / "qa-file"
        model_dir = Path(env["LEXTIDE_MODEL_DIR"])
        model_status(model_dir, verify=True)
        assert model_dir == root / "data" / "models"
        assert Path(env["LEXTIDE_CACHE_DIR"]) == root / "data" / "cache"
        assert Path(args[args.index("--data-dir") + 1]) == root / "data"
        assert Path(cwd) == root
        raise LaunchObserved

    monkeypatch.setattr(qa.subprocess, "Popen", inspect_launch)
    with pytest.raises(LaunchObserved):
        qa.run_qa(tmp_path / "Lextide.app", run)
    with pytest.raises(qa.QABlockedError, match="must be new"):
        qa.run_qa(tmp_path / "Lextide.app", run)
    leaf = alias / "occupied"
    leaf.symlink_to(real / "missing", target_is_directory=True)
    with pytest.raises(qa.QABlockedError, match="must be new"):
        qa.run_qa(tmp_path / "Lextide.app", leaf)
    assert not (real / "missing").exists()


@pytest.mark.parametrize("owner", [81, 92], ids=["main", "xpc"])
@pytest.mark.parametrize("role", ["AXTextField", "AXComboBox"])
def test_file_panel_path_uses_exact_sheet_on_both_owners(monkeypatch, tmp_path, owner, role):
    qa = _load_qa_module()
    field = {"AXRole": role}
    sheet = {"AXRole": "AXSheet", "AXChildren": [field]}
    panel = {"AXSheets": [sheet]}
    fake_as = SimpleNamespace(
        kAXErrorSuccess=0,
        kAXRoleAttribute="AXRole",
        kAXChildrenAttribute="AXChildren",
        kAXSheetRole="AXSheet",
        kAXTextFieldRole="AXTextField",
        kAXComboBoxRole="AXComboBox",
        kAXButtonRole="AXButton",
        kAXValueAttribute="AXValue",
        kAXConfirmAction="AXConfirm",
        AXIsProcessTrusted=lambda: True,
        AXUIElementIsAttributeSettable=lambda el, k, out: (0, el is field and k == "AXValue"),
        AXUIElementPerformAction=lambda el, action: 0,
    )
    monkeypatch.setitem(sys.modules, "ApplicationServices", fake_as)
    monkeypatch.setitem(
        sys.modules, "Quartz", SimpleNamespace(kCGEventFlagMaskCommand=1, kCGEventFlagMaskShift=2)
    )
    monkeypatch.setattr(
        qa,
        "ax_window",
        lambda pid, title: panel if pid == owner and title == qa.FILE_PANEL_TITLE else None,
    )
    monkeypatch.setattr(qa, "ax_attr", lambda el, key: el.get(key))
    monkeypatch.setattr(qa, "ax_set_attr", lambda el, key, value: el.update({key: value}) is None)
    monkeypatch.setattr(qa, "_require_foreground_qa", lambda *args: None)
    monkeypatch.setattr(
        qa,
        "window_present",
        lambda pid, title: {"found": True}
        if pid == 81 and title == qa.OPTIONS_WINDOW_TITLE
        else None,
    )
    events = []
    monkeypatch.setattr(qa, "_post_key_to_pid", lambda *args: events.append(args))
    fixture = tmp_path / "英文材料.png"
    assert qa.drive_native_file_panel(81, str(fixture), xpc_panel_pid=92) == "ax_set_value_verified"
    assert field["AXValue"] == str(fixture.resolve())
    assert [event[0] for event in events] == [81]

    # A readback mismatch cannot trigger a blind Return or Unicode typing fallback.
    monkeypatch.setattr(qa, "ax_set_attr", lambda el, key, value: True)
    field["AXValue"] = "some-other-file.png"
    with pytest.raises(qa.QABlockedError, match="exact fixture path"):
        qa.drive_native_file_panel(81, str(fixture), xpc_panel_pid=92)


def test_unrelated_xpc_panel_and_search_field_are_ignored(monkeypatch):
    qa = _load_qa_module()
    fake_as = SimpleNamespace(
        kAXTextFieldRole="AXTextField", kAXComboBoxRole="AXComboBox", kAXSheetRole="AXSheet"
    )
    monkeypatch.setitem(sys.modules, "ApplicationServices", fake_as)
    panel = {"AXSheets": [{}]}
    field = {"AXSubrole": "AXSearchField"}
    monkeypatch.setattr(
        qa,
        "ax_window",
        lambda pid, title: panel if pid == 42 and title == qa.FILE_PANEL_TITLE else None,
    )
    monkeypatch.setattr(qa, "ax_attr", lambda el, key: el.get(key))
    monkeypatch.setattr(
        qa, "ax_find_control", lambda root, role: field if role == "AXTextField" else None
    )
    assert qa._find_sheet_text_field(41, qa.FILE_PANEL_TITLE, 42) is None
    assert qa._find_sheet_text_field(41, qa.FILE_PANEL_TITLE, 43) is None


@pytest.mark.parametrize("outcome", ["success", "occupied", "unknown", "concurrent", "timeout"])
def test_clipboard_entry_safeguards_and_review_routing(monkeypatch, tmp_path, outcome):
    qa = _load_qa_module()
    writes = []
    events = []
    cleanup = []
    content = ["existing"] if outcome == "occupied" else None if outcome == "unknown" else []
    generation = [7]

    def prepare(local_only):
        assert local_only == 1
        generation[0] += 1
        return generation[0]

    def write(data, kind):
        writes.append((data, kind))
        return True

    board = SimpleNamespace(
        types=lambda: content,
        changeCount=lambda: generation[0],
        prepareForNewContentsWithOptions_=prepare,
        setData_forType_=write,
        clearContents=lambda: cleanup.append(True),
    )
    monkeypatch.setitem(
        sys.modules,
        "AppKit",
        SimpleNamespace(
            NSPasteboard=SimpleNamespace(generalPasteboard=lambda: board),
            NSPasteboardContentsCurrentHostOnly=1,
            NSPasteboardTypePNG="public.png",
        ),
    )
    monkeypatch.setitem(
        sys.modules,
        "Foundation",
        SimpleNamespace(NSData=SimpleNamespace(dataWithContentsOfFile_=lambda p: b"fixture")),
    )
    monkeypatch.setitem(sys.modules, "Quartz", SimpleNamespace(kCGEventFlagMaskCommand=1))
    monkeypatch.setitem(
        sys.modules, "ApplicationServices", SimpleNamespace(kAXButtonRole="AXButton")
    )
    monkeypatch.setattr(qa, "_require_foreground_qa", lambda pid, title: None)
    monkeypatch.setattr(qa, "_post_key_to_pid", lambda *args: events.append(args))
    monkeypatch.setattr(qa, "find_control", lambda pid, title, role, name: name == "Paste")

    def options(pid, title):
        assert pid == 81 and title == qa.OPTIONS_WINDOW_TITLE
        if outcome == "concurrent":
            generation[0] += 1
        if outcome == "timeout":
            raise qa.QABlockedError("No options")
        return {"ax_found": True}

    monkeypatch.setattr(qa, "window_present", options)
    if outcome in ("occupied", "unknown"):
        with pytest.raises(qa.QABlockedError, match="occupied"):
            qa.drive_clipboard_paste(81, tmp_path / "fixture.png")
        assert not writes and not events and not cleanup
        return
    if outcome == "timeout":
        with pytest.raises(qa.QABlockedError, match="No options"):
            qa.drive_clipboard_paste(81, tmp_path / "fixture.png")
    else:
        assert qa.drive_clipboard_paste(81, tmp_path / "fixture.png") == "studio_cmd_v"
    assert events == [(81, qa.KEYCODE_N, 1), (81, qa.KEYCODE_V, 1)]
    assert writes == [(b"fixture", "public.png")]
    assert len(cleanup) == (0 if outcome == "concurrent" else 1)


def test_panel_pid_inventory_matches_exact_native_executables(monkeypatch):
    qa = _load_qa_module()
    output = (
        " 123 /system/native/com.apple.appkit.xpc.openAndSavePanelService\n"
        " 456 /system/native/openAndSavePanelService\n"
        " 777 /unrelated/openAndSavePanelServiceBackup\n"
        " 888 /usr/bin/python\n"
    )
    monkeypatch.setattr(
        qa.subprocess, "run", lambda *args, **kwargs: SimpleNamespace(returncode=0, stdout=output)
    )
    assert qa._list_xpc_panel_pids() == {123, 456}


def test_xpc_focused_window_must_have_exact_panel_title(monkeypatch):
    qa = _load_qa_module()
    monkeypatch.setitem(
        sys.modules,
        "ApplicationServices",
        SimpleNamespace(
            kAXWindowsAttribute="AXWindows",
            kAXTitleAttribute="AXTitle",
            kAXFocusedWindowAttribute="AXFocusedWindow",
            AXUIElementCreateApplication=lambda pid: {"AXFocusedWindow": {"AXTitle": "Import QA"}},
        ),
    )
    monkeypatch.setattr(qa, "ax_attr", lambda el, key: el.get(key))
    assert qa.ax_window(92, "Import QA") == {"AXTitle": "Import QA"}
    assert qa.ax_window(92, "Unrelated panel") is None


def test_visible_file_opens_only_exact_url_and_checks_successor(monkeypatch, tmp_path):
    qa = _load_qa_module()
    fixture = tmp_path / "english.png"
    opened = []
    other = tmp_path / "other" / fixture.name

    def element(path):
        return {
            "AXRole": "AXTextField",
            "AXURL": SimpleNamespace(isFileURL=lambda: True, path=lambda: str(path)),
        }

    wanted, wrong = element(fixture), element(other)
    panel = {"AXChildren": [wanted, wrong]}
    monkeypatch.setattr(qa, "_panel_roots", lambda pid, title, xpc: [panel])
    monkeypatch.setattr(qa, "ax_attr", lambda el, key: el.get(key))
    monkeypatch.setattr(qa, "_require_foreground_qa", lambda pid, title: None)
    monkeypatch.setitem(
        sys.modules,
        "ApplicationServices",
        SimpleNamespace(
            kAXRoleAttribute="AXRole",
            kAXChildrenAttribute="AXChildren",
            kAXErrorSuccess=0,
            AXUIElementCopyActionNames=lambda el, arg: (0, ["AXOpen"]),
            AXUIElementPerformAction=lambda el, action: opened.append(el) or -25205,
        ),
    )
    seen = []
    monkeypatch.setattr(
        qa, "window_present", lambda pid, title: seen.append((pid, title)) or {"ax_found": True}
    )
    assert qa._open_visible_fixture(81, fixture, 92)
    assert opened == [wanted]
    assert seen == [(81, qa.OPTIONS_WINDOW_TITLE)]
    panel["AXChildren"] = [wrong]
    assert not qa._open_visible_fixture(81, fixture, 92)
    assert opened == [wanted]


def test_file_qa_diagnoses_axopen_without_options_and_stays_blocked(monkeypatch, tmp_path):
    qa = _load_qa_module()
    fixture = tmp_path / "english.png"
    url = SimpleNamespace(isFileURL=lambda: True, path=lambda: str(fixture))
    item = {"AXRole": "AXTextField", "AXURL": url}
    records = []
    monkeypatch.setattr(qa, "record", records.append)
    monkeypatch.setattr(qa, "_panel_roots", lambda *args: [item])
    monkeypatch.setattr(qa, "ax_attr", lambda el, key: el.get(key))
    monkeypatch.setattr(qa, "_require_foreground_qa", lambda *args: None)
    monkeypatch.setattr(qa, "is_qa_foreground", lambda pid: {"active": True})
    monkeypatch.setattr(qa, "ax_window", lambda pid, title: item if pid == 92 else None)
    monkeypatch.setattr(qa, "window_present", lambda pid, title: None)
    monkeypatch.setitem(
        sys.modules,
        "ApplicationServices",
        SimpleNamespace(
            kAXRoleAttribute="AXRole",
            kAXChildrenAttribute="AXChildren",
            kAXErrorSuccess=0,
            AXUIElementCopyActionNames=lambda el, arg: (0, ["AXOpen"]),
            AXUIElementPerformAction=lambda el, action: 0,
        ),
    )
    ticks = iter([0.0, 9.0])
    monkeypatch.setattr(qa, "time", SimpleNamespace(monotonic=lambda: next(ticks)))
    with pytest.raises(qa.QABlockedError, match="did not open") as error:
        qa._open_visible_fixture(81, fixture, 92)
    assert error.value.category == "FILE_PANEL_BLOCKED"
    assert records[0]["event"] == "fixture_ax_open"
    assert records[0]["ax_result"] == 0
    assert records[-1]["event"] == "ocr_options_missing"
    assert records[-1]["host_panel_ax"] is False
    assert records[-1]["xpc_panel_ax"] is True
    assert records[-1]["active"] is True
    assert str(fixture) not in str(records)
