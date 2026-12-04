from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QFontMetrics
from PySide6.QtWidgets import QHBoxLayout, QLabel, QScrollArea, QSizePolicy, QVBoxLayout, QWidget

from ..context import AppContext


class Page(QWidget):
    """Base class: pages react to context changes through these hooks."""

    key = ""

    def __init__(self, ctx: AppContext, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)

    def retranslate(self) -> None: ...
    def on_state(self) -> None: ...
    def on_connection(self, connected: bool) -> None: ...
    def on_settings(self, key: str) -> None: ...
    def on_cover(self) -> None: ...
    def on_activate(self) -> None: ...


class ElidedLabel(QLabel):
    """Single-line label that elides instead of widening the layout."""

    def __init__(self, text: str = "", parent=None):
        super().__init__(text, parent)
        self._full = text
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.setMinimumWidth(10)

    def setText(self, text: str) -> None:  # noqa: N802
        self._full = text
        self.setToolTip(text if len(text) > 24 else "")
        self.update()

    def text(self) -> str:
        return self._full

    def sizeHint(self):  # noqa: N802
        hint = super().sizeHint()
        fm = QFontMetrics(self.font())
        hint.setHeight(fm.height() + 4)
        return hint

    def minimumSizeHint(self):  # noqa: N802
        hint = super().minimumSizeHint()
        hint.setWidth(10)
        hint.setHeight(QFontMetrics(self.font()).height() + 4)
        return hint

    def paintEvent(self, _e):  # noqa: N802
        from PySide6.QtGui import QPainter
        p = QPainter(self)
        p.setFont(self.font())
        p.setPen(self.palette().color(self.foregroundRole()))
        fm = QFontMetrics(self.font())
        elided = fm.elidedText(self._full, Qt.TextElideMode.ElideRight, max(0, self.width()))
        p.drawText(self.rect(), int(self.alignment()) | Qt.AlignmentFlag.AlignVCenter, elided)
        p.end()


def scroll_page(inner: QWidget, max_width: int = 960) -> QScrollArea:
    """Wrap ``inner`` into a transparent, centred, vertically scrolling column."""
    area = QScrollArea()
    area.setWidgetResizable(True)
    area.setFrameShape(QScrollArea.Shape.NoFrame)
    area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    host = QWidget()
    outer = QHBoxLayout(host)
    outer.setContentsMargins(24, 8, 24, 24)
    outer.addStretch(1)
    inner.setMaximumWidth(max_width)
    inner.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
    outer.addWidget(inner, 100)
    outer.addStretch(1)
    area.setWidget(host)
    area.viewport().setAutoFillBackground(False)
    host.setAutoFillBackground(False)
    return area


def vbox(margins=(0, 0, 0, 0), spacing: int = 12) -> QVBoxLayout:
    lay = QVBoxLayout()
    lay.setContentsMargins(*margins)
    lay.setSpacing(spacing)
    return lay


def role(label: QLabel, name: str) -> QLabel:
    label.setProperty("role", name)
    return label


def lead_alignment() -> Qt.AlignmentFlag:
    """Absolute alignment of the "start" edge for the current UI language."""
    from .. import i18n
    side = Qt.AlignmentFlag.AlignRight if i18n.language() == "fa" else Qt.AlignmentFlag.AlignLeft
    return side | Qt.AlignmentFlag.AlignAbsolute
