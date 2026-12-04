"""Reusable form controls for the settings-style pages."""
from __future__ import annotations

from typing import Callable

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QWidget

from .. import theme
from ..widgets_base import GlassSlider, ToggleSwitch


class Segmented(QWidget):
    """Exclusive row of toggle buttons; emits the selected key."""

    changed = Signal(str)

    def __init__(self, options: list[str], parent=None):
        super().__init__(parent)
        self.keys = list(options)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        self.buttons: dict[str, QPushButton] = {}
        for key in self.keys:
            b = QPushButton(key)
            b.setCheckable(True)
            b.setProperty("variant", "seg")
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _=False, k=key: self._clicked(k))
            self.buttons[key] = b
            lay.addWidget(b)
        self._current = ""

    def _clicked(self, key: str) -> None:
        self.set_current(key)
        self.changed.emit(key)

    def set_current(self, key: str) -> None:
        self._current = key
        for k, b in self.buttons.items():
            b.setChecked(k == key)

    def current(self) -> str:
        return self._current

    def set_labels(self, labels: dict[str, str]) -> None:
        for k, text in labels.items():
            if k in self.buttons:
                self.buttons[k].setText(text)


class SliderRow(QWidget):
    """Title + slider + numeric readout."""

    changed = Signal(int)

    def __init__(self, low: int, high: int, suffix: str = "", width: int = 260, parent=None):
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)
        self.suffix = suffix
        self.slider = GlassSlider(low, high)
        self.slider.setMinimumWidth(width)
        self.value_label = QLabel()
        self.value_label.setMinimumWidth(48)
        self.value_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.value_label.setStyleSheet(f"color:{theme.TEXT_DIM};")
        self.value_label.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        lay.addWidget(self.slider, 1)
        lay.addWidget(self.value_label)
        self.slider.valueChanged.connect(self._moved)
        self._update_label(self.slider.value())

    def _update_label(self, v: int) -> None:
        self.value_label.setText(f"{v}{self.suffix}")

    def _moved(self, v: int) -> None:
        self._update_label(v)
        self.changed.emit(v)

    def set_value(self, v: int) -> None:
        self.slider.blockSignals(True)
        self.slider.setValue(v)
        self.slider.blockSignals(False)
        self._update_label(self.slider.value())

    def value(self) -> int:
        return self.slider.value()
