from __future__ import annotations

import time

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QComboBox, QLabel, QVBoxLayout, QWidget

from ..i18n import tr
from ..protocol import command_set
from ..widgets_base import SectionCard, make_row
from .base import Page, scroll_page
from .common import Segmented, SliderRow


class DeviceSettingsPage(Page):
    """Audio Hub hardware settings (sent over AHPC). Independent from Desktop Settings."""

    key = "device"

    def __init__(self, ctx, parent=None):
        super().__init__(ctx, parent)
        self._edit_at: dict[str, float] = {}
        self._rows = []
        inner = QWidget()
        col = QVBoxLayout(inner)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(14)
        self.banner = QLabel()
        self.banner.setProperty("role", "bannerInfo")
        self.banner.setWordWrap(True)
        self.offline = QLabel()
        self.offline.setProperty("role", "banner")
        self.offline.setWordWrap(True)
        col.addWidget(self.banner)
        col.addWidget(self.offline)

        self.c_display = SectionCard()
        self.backlight = SliderRow(0, 255)
        self.theme = Segmented(["dark", "light"])
        self._row(self.c_display, self.backlight, "dv.backlight", "dv.backlight.hint")
        self._row(self.c_display, self.theme, "dv.theme")
        col.addWidget(self.c_display)

        self.c_fonts = SectionCard()
        self.en_font = QComboBox()
        self.fa_font = QComboBox()
        self.en_size = QComboBox()
        self.menu_size = QComboBox()
        for c, n in ((self.en_font, 2), (self.fa_font, 3), (self.en_size, 3), (self.menu_size, 2)):
            for i in range(n):
                c.addItem("", i)
        self._row(self.c_fonts, self.en_font, "dv.en_font")
        self._row(self.c_fonts, self.fa_font, "dv.fa_font")
        self._row(self.c_fonts, self.en_size, "dv.en_size")
        self._row(self.c_fonts, self.menu_size, "dv.menu_size")
        col.addWidget(self.c_fonts)
        col.addStretch(1)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll_page(inner, 820))

        self._bl_timer = QTimer(self)
        self._bl_timer.setSingleShot(True)
        self._bl_timer.setInterval(90)
        self._bl_timer.timeout.connect(self._send_backlight)
        self.backlight.changed.connect(self._backlight_moved)
        self.backlight.slider.sliderReleased.connect(self._send_backlight)
        self.theme.changed.connect(lambda k: self._send("theme", k))
        self.en_font.activated.connect(lambda _i: self._send("english_font", self.en_font.currentData()))
        self.fa_font.activated.connect(lambda _i: self._send("persian_font", self.fa_font.currentData()))
        self.en_size.activated.connect(lambda _i: self._send("english_size", self.en_size.currentData()))
        self.menu_size.activated.connect(lambda _i: self._send("menu_size", self.menu_size.currentData()))
        self.retranslate()
        self.on_state()

    def _row(self, card, control, tk, hk=""):
        row, title, hint = make_row("", control, "x" if hk else "")
        self._rows.append((title, hint, tk, hk))
        card.add(row)

    def retranslate(self) -> None:
        self.banner.setText(tr("dv.banner"))
        self.offline.setText(tr("dv.offline"))
        for t, h, tk, hk in self._rows:
            t.setText(tr(tk))
            if h is not None and hk:
                h.setText(tr(hk))
        self.c_display.set_texts(tr("dv.card.display"))
        self.c_fonts.set_texts(tr("dv.card.fonts"))
        self.theme.set_labels({"dark": tr("dv.dark"), "light": tr("dv.light")})
        for combo, names in ((self.en_font, ("Original", "DM Sans")),
                             (self.fa_font, ("Noto Sans Arabic", "Vazirmatn", "Amiri")),
                             (self.en_size, ("Font 2", "Font 4", "Font 6")),
                             (self.menu_size, (tr("dv.compact"), tr("dv.standard")))):
            for i, n in enumerate(names):
                combo.setItemText(i, n)

    # ---- sending -----------------------------------------------------------
    def _send(self, name: str, value) -> None:
        self._edit_at[name] = time.monotonic()
        self.ctx.send(command_set(name, value))

    def _backlight_moved(self, _v: int) -> None:
        self._edit_at["backlight"] = time.monotonic()
        if not self._bl_timer.isActive():
            self._bl_timer.start()

    def _send_backlight(self) -> None:
        self._send("backlight", self.backlight.value())

    # ---- state -------------------------------------------------------------
    def on_connection(self, connected: bool) -> None:
        self.on_state()

    def on_state(self) -> None:
        s, connected = self.ctx.state, self.ctx.connected
        self.offline.setVisible(not connected)
        for w in (self.backlight.slider, self.theme, self.en_font, self.fa_font, self.en_size, self.menu_size):
            w.setEnabled(connected)

        def fresh(name):  # don't fight the user's own just-made change
            return time.monotonic() - self._edit_at.get(name, 0.0) > 1.5

        if connected:
            if fresh("backlight") and not self.backlight.slider.isSliderDown():
                self.backlight.set_value(s.backlight)
            if fresh("theme"):
                self.theme.set_current("dark" if s.theme else "light")
            for name, combo, v in (("english_font", self.en_font, s.english_font),
                                   ("persian_font", self.fa_font, s.persian_font),
                                   ("english_size", self.en_size, s.english_size),
                                   ("menu_size", self.menu_size, s.menu_size)):
                if fresh(name):
                    combo.setCurrentIndex(max(0, combo.findData(v)))
