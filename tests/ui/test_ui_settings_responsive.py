"""Responsive Carbon layout regressions for Settings (1-col, 2-col Bento, ultrawide)."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6.QtWidgets")
from PySide6.QtCore import QCoreApplication, QEvent, QPoint  # noqa: E402
from PySide6.QtWidgets import QApplication, QScrollArea, QStyle, QStyleOptionFrame  # noqa: E402

from lextide.desktop.i18n import configure_language, current_language  # noqa: E402
from lextide.desktop.localized import retranslate_ui  # noqa: E402
from lextide.desktop.theme import ASSETS  # noqa: E402
from lextide.desktop.window import MainWindow  # noqa: E402


@pytest.fixture
def gui():
    app = QApplication.instance() or QApplication([])
    previous_quit = app.quitOnLastWindowClosed()
    app.setQuitOnLastWindowClosed(False)
    previous_language = current_language()
    previous_palette = app.palette()
    previous_stylesheet = app.styleSheet()
    configure_language("en", resource_dir=ASSETS.parent / "translations")
    yield app
    configure_language(previous_language, resource_dir=ASSETS.parent / "translations")
    app.setQuitOnLastWindowClosed(previous_quit)
    app.setPalette(previous_palette)
    app.setStyleSheet(previous_stylesheet)


@pytest.fixture
def settings_window(gui):
    window = MainWindow()
    window.show_page("Settings")
    window.show()
    gui.processEvents()
    yield window
    window.close_allowed = True
    window.close()
    window.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    gui.processEvents()


def settle_layout(gui):
    gui.processEvents()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.LayoutRequest)
    gui.processEvents()


def assert_edges(window):
    left = window.sidebar.width() + 26
    right = window.width() - 26
    assert window._settings_appearance_card.mapTo(window, QPoint()).x() == left
    for widget in (
        window.new_project_button,
        window._settings_storage_card,
        window.settings_save_button,
    ):
        assert widget.mapTo(window, QPoint(widget.width(), 0)).x() == right


def assert_placeholders_fit(window):
    for edit in (
        window.ffmpeg_edit,
        window.ffprobe_edit,
        window.model_dir_edit,
        window.offline_python_edit,
    ):
        option = QStyleOptionFrame()
        edit.initStyleOption(option)
        rect = edit.style().subElementRect(QStyle.SubElement.SE_LineEditContents, option, edit)
        assert edit.fontMetrics().horizontalAdvance(edit.placeholderText()) <= rect.width() - 4


@pytest.mark.parametrize("lang", ["en", "zh_CN"])
@pytest.mark.parametrize("theme", ["light", "dark"])
def test_settings_responsive_reflow_and_edge_alignment(gui, settings_window, lang, theme):
    window = settings_window
    configure_language(lang, resource_dir=ASSETS.parent / "translations")
    retranslate_ui(window)
    window.set_theme(theme)
    scroller = window.pages["Settings"].findChild(QScrollArea)
    assert scroller is not None

    appearance = window._settings_appearance_card
    storage = window._settings_storage_card
    media = window._settings_media_card
    engines = window._settings_engines_card

    # Stage 1: Compact & default window widths (< 1280px) -> fluid single-column stack
    widths_stage_1 = []
    for width in (980, 1180):
        window.resize(width, 832)
        settle_layout(gui)
        assert scroller.horizontalScrollBar().maximum() == 0
        assert appearance.x() == storage.x() == 26
        assert appearance.width() == storage.width()
        assert appearance.geometry().bottom() < storage.y()
        widths_stage_1.append(appearance.width())

        assert_edges(window)

    # Resizing from 980 -> 1180 must fluidly grow card width by +200px (no frozen 872px cap)
    assert widths_stage_1[1] - widths_stage_1[0] == 200

    # Stage 2 & 3: Wide desktop & 21:9 ultrawide (>= 1280px) -> 2-column Bento + edge-to-edge lock
    for expand in (False, True):
        window.settings_advanced_toggle.setChecked(expand)
        for width in (1280, 1647, 1920, 2560, 3440):
            window.resize(width, 960)
            settle_layout(gui)
            assert scroller.horizontalScrollBar().maximum() == 0
            assert window._settings_appearance_heading.y() == window._settings_storage_heading.y()
            assert appearance.y() == storage.y()
            assert appearance.height() == storage.height()
            # Guard against vertical card inflation when bottom stretch absorbs viewport height
            assert storage.height() <= storage.sizeHint().height() + 4
            assert appearance.x() == 26
            assert_edges(window)
            assert storage.x() - appearance.geometry().right() - 1 == 16
            # Storage column has 6:5 stretch ratio to give file paths slightly wider breathing room
            assert abs(6 * appearance.width() - 5 * storage.width()) <= 6

            if expand:
                assert window._settings_media_heading.y() == window._settings_engines_heading.y()
                assert media.y() == engines.y()
                assert media.height() == engines.height()
                assert engines.height() <= engines.sizeHint().height() + 4
                assert engines.x() - media.geometry().right() - 1 == 16
                assert abs(media.width() - engines.width()) <= 2
                assert_placeholders_fit(window)


@pytest.mark.parametrize("lang", ["en", "zh_CN"])
def test_diagnostic_heights_follow_width_in_one_settle(gui, settings_window, lang):
    window = settings_window
    configure_language(lang, resource_dir=ASSETS.parent / "translations")
    retranslate_ui(window)
    window.settings_advanced_toggle.setChecked(True)
    media = window._settings_media_card
    engines = window._settings_engines_card
    widths = (1180, 1280, 1647, 1920, 1647, 1280, 1180, 1279, 1280, 1279, 1280, 980, 3440, 980)

    for width in widths:
        window.resize(width, 832)
        settle_layout(gui)
        expected = [card.heightForWidth(card.width()) for card in (media, engines)]
        assert min(expected) > 0
        if window._settings_two_column:
            expected = [max(expected)] * 2
        assert [media.height(), engines.height()] == expected, (width, window.width())
        assert engines.height() <= engines.sizeHint().height() + 4
        for edit in (window.ffprobe_edit, window.offline_python_edit):
            paths = edit.parentWidget()
            assert paths.height() == paths.heightForWidth(paths.width())
            assert paths.rect().contains(edit.geometry())
        assert engines.contentsRect().contains(window.model_install_label.geometry())
        assert_placeholders_fit(window)


def test_settings_reversible_drag_preserves_frozen_controls_and_scroll_anchor(gui, settings_window):
    window = settings_window
    window.settings_output_dir_edit.setText("D:/lextide-windows-dev/projects")
    window.ffmpeg_edit.setText("D:/tools/ffmpeg.exe")
    window.ffprobe_edit.setText("D:/tools/ffprobe.exe")
    window.model_dir_edit.setText("D:/lextide-windows-dev/models")
    window.offline_python_edit.setText("D:/lextide-windows-dev/venvs/offline/python.exe")

    for width, expect_two_col in (
        (980, False),
        (1279, False),
        (1280, True),
        (1279, False),
        (1647, True),
        (3440, True),
        (1180, False),
        (1440, True),
        (980, False),
    ):
        window.resize(width, 700)
        # Jump immediately, before queued LayoutRequest events could mask a stale range.
        window._show_engine_settings()
        settle_layout(gui)
        assert window._settings_two_column is expect_two_col
        assert_edges(window)
        if not expect_two_col:
            media = window._settings_media_card
            engines = window._settings_engines_card
            assert media.geometry().bottom() < engines.y()
            assert media.width() == engines.width()
        scroller = window.pages["Settings"].findChild(QScrollArea)
        bar = scroller.verticalScrollBar()
        advanced_top = window.settings_advanced_toggle.mapTo(scroller.viewport(), QPoint()).y()
        if expect_two_col:
            assert (0 <= advanced_top <= 12) or (bar.value() == bar.maximum() and advanced_top >= 0)
        else:
            assert 0 <= advanced_top <= 12

    assert window.settings_output_dir_edit.text() == "D:/lextide-windows-dev/projects"
    assert window.ffmpeg_edit.text() == "D:/tools/ffmpeg.exe"
    assert window.ffprobe_edit.text() == "D:/tools/ffprobe.exe"
    assert window.model_dir_edit.text() == "D:/lextide-windows-dev/models"
    assert window.offline_python_edit.text() == "D:/lextide-windows-dev/venvs/offline/python.exe"


def test_diagnostic_paths_fit_during_live_language_and_width_changes(gui, settings_window):
    window = settings_window
    window.settings_advanced_toggle.setChecked(True)
    for width in (980, 1280, 1180):
        window.resize(width, 700)
        for language in ("zh_CN", "en"):
            configure_language(language)
            retranslate_ui(window)
            settle_layout(gui)
            assert_edges(window)
            assert_placeholders_fit(window)


def test_settings_toolbar_inset_is_scoped_to_the_page(gui, settings_window):
    window = settings_window
    for page, inset in (("Overview", 22), ("Settings", 26), ("Studio", 22)):
        window.show_page(page)
        gui.processEvents()
        new = window.new_project_button
        assert new.mapTo(window, QPoint(new.width(), 0)).x() == window.width() - inset
