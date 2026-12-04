from __future__ import annotations

import math
import time

from PySide6.QtCore import QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from ..i18n import tr
from ..protocol import command_rgb
from ..widgets_base import GlassPanel, SectionCard, ToggleSwitch, make_row
from .base import Page, scroll_page
from .common import SliderRow

EFFECTS = ("static", "breathing", "rainbow", "cycle", "pulse", "meter")
PRESET_HUES = (0, 30, 60, 140, 198, 220, 270, 320)


def hue_color(h: float, s: float = 1.0, v: float = 1.0) -> QColor:
    return QColor.fromHsvF((h % 360) / 360.0, s, v)


class LedPreview(QWidget):
    """Software preview of the strip (not a photo of the real LEDs)."""

    N = 24

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(86)
        self.profile = (False, 0, 35, 5, 198, 5)
        self.t0 = time.monotonic()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update)

    def set_profile(self, enabled, effect, brightness, speed, hue, sens) -> None:
        self.profile = (enabled, effect, brightness, speed, hue, sens)
        self.update()

    def showEvent(self, e):  # noqa: N802
        self.timer.start(40)
        super().showEvent(e)

    def hideEvent(self, e):  # noqa: N802
        self.timer.stop()
        super().hideEvent(e)

    def led(self, i: int, t: float) -> QColor:
        enabled, effect, bright, speed, hue, sens = self.profile
        if not enabled:
            return QColor(30, 40, 52)
        b = bright / 100.0
        sp = speed / 5.0
        if effect == 0:
            c, lvl = hue_color(hue), 1.0
        elif effect == 1:
            c, lvl = hue_color(hue), 0.25 + 0.75 * (0.5 + 0.5 * math.sin(t * sp * 2))
        elif effect == 2:
            c, lvl = hue_color(i / self.N * 360 + t * 60 * sp), 1.0
        elif effect == 3:
            c, lvl = hue_color(t * 40 * sp), 1.0
        elif effect == 4:
            c, lvl = hue_color(hue), 0.2 + 0.8 * max(0.0, math.sin(t * 5 * sp)) ** 3 * sens / 10 + 0.1
        else:
            level = (0.5 + 0.5 * math.sin(t * 3 * sp)) * sens / 10
            c, lvl = hue_color(hue + i * 4), 1.0 if i / self.N < level else 0.08
        out = QColor(c)
        return QColor.fromHsvF(out.hueF(), out.saturationF(), min(1.0, max(0.0, lvl * (0.15 + 0.85 * b))))

    def paintEvent(self, _e):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        t = time.monotonic() - self.t0
        w, h = self.width(), self.height()
        gap = 6
        d = min(30.0, (w - gap * (self.N + 1)) / self.N)
        x0 = (w - (d * self.N + gap * (self.N - 1))) / 2
        for i in range(self.N):
            c = self.led(i, t)
            x = x0 + i * (d + gap)
            glow = QColor(c); glow.setAlpha(60)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(glow)
            p.drawEllipse(QRectF(x - 5, h / 2 - d / 2 - 5, d + 10, d + 10))
            p.setBrush(c)
            p.drawEllipse(QRectF(x, h / 2 - d / 2, d, d))
        p.end()


class RgbPage(Page):
    key = "rgb"

    def __init__(self, ctx, parent=None):
        super().__init__(ctx, parent)
        self._edit_at = 0.0
        self._rows = []
        inner = QWidget()
        col = QVBoxLayout(inner)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(14)
        self.hw_banner = QLabel()
        self.hw_banner.setProperty("role", "banner")
        self.hw_banner.setWordWrap(True)
        col.addWidget(self.hw_banner)

        self.c_prev = SectionCard()
        self.preview = LedPreview()
        self.c_prev.add(self.preview)
        col.addWidget(self.c_prev)

        self.c_ctl = SectionCard()
        self.enabled = ToggleSwitch()
        self.effect = QComboBox()
        for i in range(6):
            self.effect.addItem("", i)
        self.hue = SliderRow(0, 359, "°")
        self.hue.slider.set_track_gradient([(i / 6, hue_color(i * 60)) for i in range(7)])
        self.brightness = SliderRow(0, 100, "%")
        self.speed = SliderRow(1, 10)
        self.sens = SliderRow(1, 10)
        self._row(self.c_ctl, self.enabled, "rgb.enabled")
        self._row(self.c_ctl, self.effect, "rgb.effect")
        self._row(self.c_ctl, self.hue, "rgb.hue")
        presets = QHBoxLayout()
        presets.setSpacing(8)
        for h in PRESET_HUES:
            b = QPushButton()
            b.setFixedSize(30, 30)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setStyleSheet(f"background:{hue_color(h, .85, .95).name()}; border-radius:15px;"
                            "border:2px solid rgba(255,255,255,.5); padding:0;")
            b.clicked.connect(lambda _=False, hh=h: self.hue.slider.setValue(hh))
            presets.addWidget(b)
        presets.addStretch(1)
        self.c_ctl.add(presets)
        self._row(self.c_ctl, self.brightness, "rgb.brightness")
        self._row(self.c_ctl, self.speed, "rgb.speed")
        self._row(self.c_ctl, self.sens, "rgb.sens")
        col.addWidget(self.c_ctl)
        col.addStretch(1)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll_page(inner, 860))

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(220)
        self._timer.timeout.connect(self._send)
        self.enabled.toggled.connect(self._changed)
        self.effect.activated.connect(self._changed)
        for r in (self.hue, self.brightness, self.speed, self.sens):
            r.changed.connect(self._changed)
        self.retranslate()
        self.on_state()

    def _row(self, card, control, tk):
        row, title, _ = make_row("", control)
        self._rows.append((title, tk))
        card.add(row)

    def retranslate(self) -> None:
        for t, k in self._rows:
            t.setText(tr(k))
        self.c_prev.set_texts(tr("rgb.preview"), tr("rgb.preview.desc"))
        self.c_ctl.set_texts(tr("rgb.profile"))
        for i, k in enumerate(EFFECTS):
            self.effect.setItemText(i, tr(f"rgb.fx.{k}"))
        self.on_state()

    def _profile(self):
        return (self.enabled.isChecked(), self.effect.currentData() or 0, self.brightness.value(),
                self.speed.value(), self.hue.value(), self.sens.value())

    def _changed(self, *_a) -> None:
        self._edit_at = time.monotonic()
        self.preview.set_profile(*self._profile())
        self._timer.start()

    def _send(self) -> None:
        self.ctx.send(command_rgb(*self._profile()))

    def on_connection(self, connected: bool) -> None:
        self.on_state()

    def on_state(self) -> None:
        s, connected = self.ctx.state, self.ctx.connected
        for w in (self.enabled, self.effect, self.hue.slider, self.brightness.slider, self.speed.slider,
                  self.sens.slider):
            w.setEnabled(connected)
        if connected and time.monotonic() - self._edit_at > 1.5:
            self.enabled.blockSignals(True)
            self.enabled.setChecked(s.rgb_on)
            self.enabled.blockSignals(False)
            self.effect.setCurrentIndex(max(0, self.effect.findData(s.rgb_effect)))
            self.hue.set_value(s.rgb_hue)
            self.brightness.set_value(s.rgb_brightness)
            self.speed.set_value(min(10, max(1, s.rgb_speed)))
            self.sens.set_value(min(10, max(1, s.rgb_sensitivity)))
            self.preview.set_profile(*self._profile())
        if not connected:
            self.hw_banner.setText(tr("rgb.offline"))
        elif not s.rgb_hw:
            self.hw_banner.setText(tr("rgb.no_hw"))
        else:
            self.hw_banner.setText(tr("rgb.hw_ok", n=s.rgb_leds))
        self.hw_banner.setProperty("role", "bannerInfo" if connected and s.rgb_hw else "banner")
        self.hw_banner.style().unpolish(self.hw_banner)
        self.hw_banner.style().polish(self.hw_banner)
