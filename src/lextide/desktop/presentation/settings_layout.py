"""Responsive containers for Settings. All controls stay owned by the same page."""

from PySide6.QtCore import QEvent, QSize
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


class _PathGrid(QGridLayout):
    """Measure the requested width before Qt resizes the path controls."""

    def __init__(self, parent: QWidget, rows: tuple[tuple[QLabel, QLineEdit, QPushButton], ...]):
        super().__init__(parent)
        self._rows = rows
        self.setContentsMargins(0, 0, 0, 0)
        self.setColumnStretch(1, 1)
        # A style can return -1 for pair-dependent spacing. Use one gap for both passes.
        if self.horizontalSpacing() < 0:
            self.setHorizontalSpacing(8)
        if self.verticalSpacing() < 0:
            self.setVerticalSpacing(8)

    def needs_stack(self, width: int) -> bool:
        labels = max(label.sizeHint().width() for label, _, _ in self._rows)
        buttons = max(button.sizeHint().width() for _, _, button in self._rows)
        text = max(
            edit.fontMetrics().horizontalAdvance(edit.placeholderText())
            for _, edit, _ in self._rows
        )
        # Both sides of the field include 8 px padding, a border and text margins.
        return width < labels + text + 24 + buttons + 2 * self.horizontalSpacing()

    def hasHeightForWidth(self) -> bool:
        return True

    def heightForWidth(self, width: int) -> int:
        return self._height(self.needs_stack(width))

    def minimumHeightForWidth(self, width: int) -> int:
        return self.heightForWidth(width)

    def minimumSize(self) -> QSize:
        size = super().minimumSize()
        # The current stacked minimum must not prevent a wider card from shrinking.
        size.setHeight(min(size.height(), self._height(False)))
        return size

    def _height(self, stacked: bool) -> int:
        heights = []
        for label, edit, button in self._rows:
            header = max(self._item_height(label), self._item_height(button))
            field = self._item_height(edit)
            if stacked:
                heights.extend((header, field))
            else:
                heights.append(max(header, field))
        return sum(heights) + (len(heights) - 1) * self.verticalSpacing()

    def _item_height(self, widget: QWidget) -> int:
        # Use Qt's layout rect, including any native control margins.
        item = self.itemAt(self.indexOf(widget))
        return item.sizeHint().height() if item is not None else widget.sizeHint().height()


class SettingsPathRows(QWidget):
    """Give long placeholders a full row when the label and chooser would crowd them."""

    def __init__(self, *rows: tuple[QLabel, QLineEdit, QPushButton]):
        super().__init__()
        self._rows = rows
        self._grid = _PathGrid(self, rows)
        self._stacked = None
        self._arrange(False)

    def event(self, event):
        if event.type() in (QEvent.Type.Resize, QEvent.Type.LayoutRequest, QEvent.Type.Show):
            self._arrange(self._grid.needs_stack(self.width()))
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
        if self.isVisible():
            self._grid.activate()
