"""G12 playback selection and backend resets, without decoding user media."""

import pytest

pytest.importorskip("PySide6.QtWidgets")
from PySide6.QtMultimedia import QMediaPlayer  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from lextide.desktop.i18n import configure_language, current_language, tr  # noqa: E402
from lextide.desktop.localized import retranslate_ui  # noqa: E402
from lextide.desktop.player import LocalPlayer  # noqa: E402
from lextide.desktop.window import MainWindow  # noqa: E402


@pytest.fixture
def desktop():
    app = QApplication.instance() or QApplication([])
    language = current_language()
    palette = app.palette()
    stylesheet = app.styleSheet()
    configure_language("en")
    window = MainWindow()
    window.resize(980, 740)
    window.show_page("Listen")
    window.show()
    app.processEvents()
    yield app, window
    window.close_allowed = True
    window.close()
    window.deleteLater()
    configure_language(language)
    app.setPalette(palette)
    app.setStyleSheet(stylesheet)


def test_default_rate_is_normal_speed(desktop):
    _, window = desktop
    combo = window.playback_rate_combo
    player = LocalPlayer(window)
    assert combo.currentIndex() == 3
    assert combo.currentText() == "1×"
    assert combo.currentData() == pytest.approx(1.0, abs=1e-5)
    assert player.media.playbackRate() == pytest.approx(1.0, abs=1e-5)


@pytest.mark.parametrize("rate", [0.8, 0.9])
def test_preselected_speed_survives_source_and_decoder_resets(desktop, tmp_path, monkeypatch, rate):
    _, window = desktop
    combo = window.playback_rate_combo
    combo.setCurrentIndex(combo.findData(rate))
    player = LocalPlayer(window)
    assert player.media.playbackRate() == pytest.approx(rate, abs=1e-5)

    def reset_on_source(_source):
        player.media.setPlaybackRate(1.0)

    monkeypatch.setattr(player.media, "setSource", reset_on_source)
    for name in ("first.mp3", "second.mp3"):
        player.load({"audio_path": tmp_path / name, "cues": []})
        assert player.media.playbackRate() == pytest.approx(rate, abs=1e-5)
        player.media.setPlaybackRate(1.0)
        player.media.mediaStatusChanged.emit(QMediaPlayer.MediaStatus.LoadedMedia)
        assert player.media.playbackRate() == pytest.approx(rate, abs=1e-5)
        assert combo.currentText() == f"{rate:g}×"


@pytest.mark.parametrize("rate", [0.8, 0.9])
def test_slow_speed_survives_play_pause_focus_and_retranslation(desktop, rate):
    app, window = desktop
    player = LocalPlayer(window)
    player.media.mediaStatusChanged.emit(QMediaPlayer.MediaStatus.LoadedMedia)
    combo = window.playback_rate_combo
    states = QMediaPlayer.PlaybackState
    for state in (states.PlayingState, states.PausedState):
        player.media.playbackStateChanged.emit(state)
        combo.setCurrentIndex(combo.findData(1.0))
        combo.setCurrentIndex(combo.findData(rate))
        for focused, theme, language in ((True, "dark", "zh_CN"), (False, "light", "en")):
            window.focus_check.setChecked(focused)
            window.set_theme(theme)
            configure_language(language)
            retranslate_ui(window)
            app.processEvents()
            assert combo.toolTip() == combo.accessibleName() == tr("Playback speed")
            assert combo.currentText() == f"{rate:g}×"
            assert player.media.playbackRate() == pytest.approx(rate, abs=1e-5)
            assert window.player_bar.height() == 64
