from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from ..i18n import tr
from ..widgets_base import AlbumArt, GlassPanel, SectionCard
from .base import ElidedLabel, Page, lead_alignment, scroll_page


def fmt_uptime(ms: int) -> str:
    s = ms // 1000
    h, rem = divmod(s, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}"


class Metric(GlassPanel):
    def __init__(self, parent=None):
        super().__init__(parent, radius=16, soft=True)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 12, 16, 12)
        lay.setSpacing(2)
        self.title = QLabel()
        self.title.setProperty("role", "faint")
        self.value = QLabel("—")
        self.value.setProperty("role", "metric")
        lay.addWidget(self.title)
        lay.addWidget(self.value)


class HomePage(Page):
    key = "home"

    def __init__(self, ctx, parent=None):
        super().__init__(ctx, parent)
        inner = QWidget()
        col = QVBoxLayout(inner)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(14)

        self.now = GlassPanel(radius=22)
        nl = QHBoxLayout(self.now)
        nl.setContentsMargins(18, 16, 18, 16)
        nl.setSpacing(16)
        self.cover = AlbumArt()
        self.cover.setFixedSize(124, 124)
        nl.addWidget(self.cover)
        t = QVBoxLayout()
        t.setSpacing(3)
        self.now_kicker = QLabel()
        self.now_kicker.setProperty("role", "kicker")
        self.title = ElidedLabel()
        self.title.setStyleSheet("font-size:22px; font-weight:700;")
        self.title.setFixedHeight(34)
        self.artist = ElidedLabel()
        self.artist.setProperty("role", "dim")
        self.open_btn = QPushButton()
        self.open_btn.setProperty("variant", "primary")
        t.addStretch(1)
        t.addWidget(self.now_kicker)
        t.addWidget(self.title)
        t.addWidget(self.artist)
        row = QHBoxLayout()
        row.addWidget(self.open_btn)
        row.addStretch(1)
        t.addSpacing(6)
        t.addLayout(row)
        t.addStretch(1)
        nl.addLayout(t, 1)
        col.addWidget(self.now)

        self.guide = QLabel()
        self.guide.setProperty("role", "bannerInfo")
        self.guide.setWordWrap(True)
        col.addWidget(self.guide)

        grid = QGridLayout()
        grid.setSpacing(12)
        self.metrics = {k: Metric() for k in ("volume", "backlight", "theme", "position", "uptime", "firmware")}
        for i, m in enumerate(self.metrics.values()):
            grid.addWidget(m, i // 3, i % 3)
        col.addLayout(grid)

        self.c_link = SectionCard()
        self.link_rows: dict[str, QLabel] = {}
        self.link_titles: dict[str, QLabel] = {}
        g = QGridLayout()
        g.setHorizontalSpacing(24)
        g.setVerticalSpacing(8)
        for i, k in enumerate(("a2dp", "avrc", "source", "rgb_hw", "protocol")):
            tl, vl = QLabel(), QLabel("—")
            tl.setProperty("role", "dim")
            self.link_titles[k], self.link_rows[k] = tl, vl
            g.addWidget(tl, i, 0)
            g.addWidget(vl, i, 1)
        g.setColumnStretch(1, 1)
        self.c_link.add(g)
        col.addWidget(self.c_link)
        col.addStretch(1)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll_page(inner, 980))

        self.open_btn.clicked.connect(lambda: self.window().navigate("player"))
        self.retranslate()
        self.on_cover()
        self.on_state()

    def retranslate(self) -> None:
        self.now_kicker.setText(tr("home.now"))
        self.open_btn.setText(tr("home.open_player"))
        self.guide.setText(tr("home.guide"))
        for k, m in self.metrics.items():
            m.title.setText(tr(f"home.m.{k}"))
        self.c_link.set_texts(tr("home.link"))
        for k, l in self.link_titles.items():
            l.setText(tr(f"home.l.{k}"))
        self.cover.badge_text = tr("player.cover_placeholder")
        self.on_state()

    def on_cover(self) -> None:
        self.cover.badge_text = tr({"online": "player.cover_online", "cache": "player.cover_cache",
                                    "manual": "player.cover_manual", "searching": "player.cover_searching",
                                    "not_found": "player.cover_not_found", "disabled": "player.cover_disabled"}
                                   .get(self.ctx.cover_status, "player.cover_placeholder"))
        self.cover.glow_color = self.ctx.palette[0]
        self.cover.set_image(self.ctx.cover_image, self.ctx.cover_is_placeholder)

    def on_state(self) -> None:
        s, c = self.ctx.state, self.ctx.connected
        yes, no = tr("home.yes"), tr("home.no")
        self.guide.setVisible(not c)
        if c:
            self.title.setText(s.title or tr("player.nothing_playing"))
            self.artist.setText(s.artist or "")
        else:
            self.title.setText("Audio Hub")
            self.artist.setText(tr("player.sub_disconnected"))
        m = self.metrics
        m["volume"].value.setText(f"{s.volume}" if c and s.volume >= 0 else "—")
        m["backlight"].value.setText(f"{s.backlight}" if c else "—")
        m["theme"].value.setText((tr("dv.dark") if s.theme else tr("dv.light")) if c else "—")
        m["position"].value.setText(f"{s.position_ms // 60000}:{s.position_ms // 1000 % 60:02d}" if c else "—")
        m["uptime"].value.setText(fmt_uptime(s.uptime_ms) if c else "—")
        m["firmware"].value.setText(s.firmware if c and s.firmware != "Unknown" else "—")
        r = self.link_rows
        r["a2dp"].setText((yes if s.a2dp else no) if c else "—")
        r["avrc"].setText((yes if s.avrc else no) if c else "—")
        r["source"].setText({1: "Bluetooth", 2: "AUX"}.get(s.source, tr("player.source.unknown")) if c else "—")
        r["rgb_hw"].setText((f"{yes} ({s.rgb_leds})" if s.rgb_hw else no) if c else "—")
        r["protocol"].setText("AHPC v1 · 115200" if c else "—")

    def on_connection(self, connected: bool) -> None:
        self.on_state()
