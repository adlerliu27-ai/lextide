"""Responsive containers for Settings. All controls stay owned by the same page."""

from PySide6.QtCore import QEvent
from PySide6.QtWidgets import QGridLayout, QLabel, QLineEdit, QPushButton, QScrollArea, QWidget


class SettingsScrollArea(QScrollArea):
    def resizeEvent(self, event):
        # The viewport loses width only when the platform reserves a scrollbar gutter.
        content = self.widget()
        if content is not None and content.layout() is not None:
            layout = content.layout()
            margins = layout.contentsMargins()
            gutter = self.contentsRect().width() - self.viewport().width()
            right = max(0, margins.left() - gutter)
            if margins.right() != right:
                margins.setRight(right)
                layout.setContentsMargins(margins)
        super().resizeEvent(event)


class SettingsCardGrid(QGridLayout):
    """Move one heading/card pair at the breakpoint, keeping the other pair in place."""

    def __init__(
        self,
        first_heading: QWidget,
        first_card: QWidget,
        second_heading: QWidget,
        second_card: QWidget,
        stretches: tuple[int, int] = (1, 1),
    ):
        super().__init__()
        self.setContentsMargins(0, 0, 0, 0)
        self.setHorizontalSpacing(16)
        self.setVerticalSpacing(12)
        self.addWidget(first_heading, 0, 0)
        self.addWidget(first_card, 1, 0)
        self._heading = second_heading
        self._card = second_card
        self._stretches = stretches

    def reflow(self, two_column: bool) -> None:
        self.removeWidget(self._heading)
        self.removeWidget(self._card)
        row, column = (0, 1) if two_column else (2, 0)
        self.addWidget(self._heading, row, column)
        self.addWidget(self._card, row + 1, column)
        left, right = self._stretches if two_column else (1, 0)
        self.setColumnStretch(0, left)
        self.setColumnStretch(1, right)


class SettingsPathRows(QWidget):
    """Give long placeholders a full row when the label and chooser would crowd them."""

    def __init__(self, *rows: tuple[QLabel, QLineEdit, QPushButton]):
        super().__init__()
        self._rows = rows
        self._grid = QGridLayout(self)
        self._grid.setContentsMargins(0, 0, 0, 0)
        self._grid.setColumnStretch(1, 1)
        self._stacked = None
        self._arrange(False)

    def event(self, event):
        if event.type() in (QEvent.Type.Resize, QEvent.Type.LayoutRequest, QEvent.Type.Show):
            labels = max(label.sizeHint().width() for label, _, _ in self._rows)
            buttons = max(button.sizeHint().width() for _, _, button in self._rows)
            text = max(
                edit.fontMetrics().horizontalAdvance(edit.placeholderText())
                for _, edit, _ in self._rows
            )
            # Both sides of the field include 8 px padding, a border and text margins.
            required = labels + text + 24 + buttons + 2 * self._grid.horizontalSpacing()
            self._arrange(self.width() < required)
        return super().event(event)

    def _arrange(self, stacked: bool) -> None:
        if stacked == self._stacked:
            return
        self._stacked = stacked
        for index, (label, edit, button) in enumerate(self._rows):
            for widget in (label, edit, button):
                self._grid.removeWidget(widget)
            if stacked:
                self._grid.addWidget(label, 2 * index, 0, 1, 2)
                self._grid.addWidget(button, 2 * index, 2)
                self._grid.addWidget(edit, 2 * index + 1, 0, 1, 3)
            else:
                self._grid.addWidget(label, index, 0)
                self._grid.addWidget(edit, index, 1)
                self._grid.addWidget(button, index, 2)
