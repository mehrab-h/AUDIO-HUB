from __future__ import annotations

import time

from PySide6.QtCore import QPoint, QRect, QRectF, Qt, QTimer
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from .. import theme
from ..i18n import tr
from ..protocol import command_playback, command_set
from ..widgets_base import AlbumArt, GlassPanel, GlassSlider, IconButton, SeekBar, Visualizer
from .base import ElidedLabel, Page, lead_alignment


def fmt_time(ms: int) -> str:
    ms = max(0, int(ms))
    s = ms // 1000
    h, rem = divmod(s, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


class TrackInfoBlock(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(2)
        self.chips = QHBoxLayout()
        self.chips.setSpacing(8)
        self.chips.addStretch(0)
        self.source_chip = QLabel()
        self.source_chip.setProperty("role", "chipAccent")
        self.state_chip = QLabel()
        self.state_chip.setProperty("role", "chip")
        self.chips.addWidget(self.source_chip)
        self.chips.addWidget(self.state_chip)
        self.chips.addStretch(1)
        lay.addLayout(self.chips)
        self.title = ElidedLabel()
        self.title.setStyleSheet("font-size: 28px; font-weight: 700;")
        self.title.setFixedHeight(42)
        self.artist = ElidedLabel()
        self.artist.setStyleSheet(f"font-size: 16px; color: {theme.TEXT_DIM};")
        self.album = ElidedLabel()
        self.album.setStyleSheet(f"font-size: 13px; color: {theme.TEXT_FAINT};")
        for w in (self.title, self.artist, self.album):
            lay.addWidget(w)
        self.set_center(False)

    def set_center(self, center: bool) -> None:
        a = Qt.AlignmentFlag.AlignHCenter if center else lead_alignment()
        for w in (self.title, self.artist, self.album):
            w.setAlignment(a)
        self.chips.setStretch(0, 1 if center else 0)
        self.chips.setStretch(self.chips.count() - 1, 1)

    def preferred_height(self) -> int:
        return 24 + 42 + 24 + 20 + 8


class ControlBlock(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        seek = QHBoxLayout()
        seek.setSpacing(10)
        self.cur = QLabel("00:00")
        self.cur.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:12px;")
        self.cur.setMinimumWidth(44)
        self.total = QLabel("00:00")
        self.total.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:12px;")
        self.total.setMinimumWidth(44)
        self.total.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.seek = SeekBar()
        seek.addWidget(self.cur)
        seek.addWidget(self.seek, 1)
        seek.addWidget(self.total)
        lay.addLayout(seek)

        tr_row = QHBoxLayout()
        tr_row.setSpacing(14)
        tr_row.addStretch(1)
        self.prev = IconButton("prev", 46, tooltip="")
        self.rw = IconButton("rw", 40, tooltip="", flat=True)
        self.play = IconButton("play", 64, primary=True)
        self.ff = IconButton("ff", 40, tooltip="", flat=True)
        self.next = IconButton("next", 46)
        for b in (self.prev, self.rw, self.play, self.ff, self.next):
            tr_row.addWidget(b, 0, Qt.AlignmentFlag.AlignVCenter)
        tr_row.addStretch(1)
        lay.addLayout(tr_row)

        vol = QHBoxLayout()
        vol.setSpacing(10)
        self.vol_icon = IconButton("vol", 28, flat=True)
        self.slider = GlassSlider(0, 150)
        self.vol_label = QLabel("0")
        self.vol_label.setMinimumWidth(34)
        self.vol_label.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:12px;")
        self.vol_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        vol.addWidget(self.vol_icon)
        vol.addWidget(self.slider, 1)
        vol.addWidget(self.vol_label)
        lay.addLayout(vol)

    @staticmethod
    def preferred_height() -> int:
        return 22 + 64 + 28 + 18


class PlayerPage(Page):
    key = "player"
    M = 24

    def __init__(self, ctx, parent=None):
        super().__init__(ctx, parent)
        self.panel = GlassPanel(self, radius=26)
        self.cover = AlbumArt(self)
        self.vis = Visualizer(self)
        self.info = TrackInfoBlock(self)
        self.ctrl = ControlBlock(self)
        self.hint = QLabel(self)
        self.hint.setProperty("role", "bannerInfo")
        self.hint.setWordWrap(True)
        self.hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.hint.hide()
        self._anchor_pos = 0
        self._anchor_time = time.monotonic()
        self._last_volume_edit = 0.0
        self._sent_volume = -1
        self._volume_timer = QTimer(self)
        self._volume_timer.setSingleShot(True)
        self._volume_timer.setInterval(90)
        self._volume_timer.timeout.connect(self._send_volume)
        self._clock = QTimer(self)
        self._clock.setInterval(100)
        self._clock.timeout.connect(self._tick)
        self._clock.start()

        c = self.ctrl
        c.prev.clicked.connect(lambda: self._cmd("previous"))
        c.next.clicked.connect(lambda: self._cmd("next"))
        c.rw.clicked.connect(lambda: self._cmd("seek_backward"))
        c.ff.clicked.connect(lambda: self._cmd("seek_forward"))
        c.play.clicked.connect(self._toggle_play)
        c.slider.valueChanged.connect(self._volume_moved)
        c.slider.sliderReleased.connect(self._send_volume)
        self.retranslate()
        self.on_settings("*")
        self.on_cover()
        self.on_state()

    # ------------------------------------------------------------------ i18n
    def retranslate(self) -> None:
        c = self.ctrl
        c.prev.setToolTip(tr("player.previous"))
        c.next.setToolTip(tr("player.next"))
        c.rw.setToolTip(tr("player.rewind"))
        c.ff.setToolTip(tr("player.forward"))
        c.vol_icon.setToolTip(tr("player.volume"))
        c.slider.setToolTip(tr("player.volume"))
        c.seek.setToolTip(tr("player.seek_unavailable"))
        self.cover.badge_text = self._cover_badge()
        self.vis.tag_text = tr("player.simulated")
        self.on_state()

    # ----------------------------------------------------------------- layout
    def resizeEvent(self, e):  # noqa: N802
        super().resizeEvent(e)
        self._relayout()

    def _mirror(self, r: QRect) -> QRect:
        if not self.ctx.settings.rtl:
            return r
        return QRect(self.width() - r.x() - r.width(), r.y(), r.width(), r.height())

    def _place(self, widget: QWidget, r: QRect) -> None:
        widget.setGeometry(self._mirror(r))

    def _relayout(self) -> None:
        W, H, M = self.width(), self.height(), self.M
        if W < 50 or H < 50:
            return
        mode = self.ctx.settings.player_layout
        area = QRect(M, M // 2, W - 2 * M, H - M - M // 2)
        info_h, ctrl_h = self.info.preferred_height(), ControlBlock.preferred_height()
        vis_h = 58
        pad = 18
        self.cover.tilt = 0.0
        self.info.set_center(mode == "center")
        self.vis.alpha = 1.0
        if mode == "center":
            cw = min(area.width(), 680)
            cx = area.x() + (area.width() - cw) // 2
            s = max(120, min(380, area.height() - (info_h + ctrl_h + vis_h + 2 * pad + 4 * 12)))
            cover = QRect(area.x() + (area.width() - s) // 2 - 14, area.y() - 14, s + 28, s + 28)
            y = area.y() + s + 12
            info = QRect(cx, y, cw, info_h)
            y += info_h + 8
            panel = QRect(cx, y, cw, ctrl_h + 2 * pad)
            ctrl = QRect(cx + 28, y + pad, cw - 56, ctrl_h)
            vis = QRect(area.x(), area.bottom() - vis_h + 1, area.width(), vis_h)
            if panel.bottom() > vis.top() - 4:
                vis.moveTop(min(panel.bottom() + 6, H - vis_h))
        elif mode == "split":
            s = max(160, min(area.height() - 20, int(area.width() * 0.40), 520))
            cover = QRect(area.x() - 14, area.y() + (area.height() - s) // 2 - 14, s + 28, s + 28)
            px = cover.right() - 14 + 26
            pw = area.right() - px
            ph = min(area.height(), info_h + vis_h + ctrl_h + 2 * pad + 40)
            py = area.y() + (area.height() - ph) // 2
            panel = QRect(px, py, pw, ph)
            info = QRect(px + 26, py + pad, pw - 52, info_h)
            vis = QRect(px + 22, info.bottom() + 8, pw - 44, max(40, ph - info_h - ctrl_h - 2 * pad - 24))
            ctrl = QRect(px + 26, py + ph - pad - ctrl_h, pw - 52, ctrl_h)
        else:  # floating composition
            s_max = area.height() - (ctrl_h + pad + 14) - 12
            s = max(150, min(int(area.height() * 0.68), int(area.width() * 0.40), 460, s_max))
            cover = QRect(area.x() - 14, area.y() + 4 - 14, s + 28, s + 28)
            self.cover.tilt = -3.0 if not self.ctx.settings.rtl else 3.0
            ph = info_h + vis_h + ctrl_h + 2 * pad + 28
            px = area.x() + int(s * 0.60)
            py = max(area.y() + int(s * 0.30), area.bottom() - ph)
            panel = QRect(px, py, area.right() - px, area.bottom() - py)
            ctrl = QRect(px + 26, panel.bottom() - pad - ctrl_h, panel.width() - 52, ctrl_h)
            ix = px + int(s * 0.46)
            info = QRect(ix, py + pad, area.right() - 26 - ix, info_h)
            if info.width() < 220:
                info = QRect(px + 26, py + pad, panel.width() - 52, info_h)
            vis = QRect(info.x(), info.bottom() + 6, info.width(), max(36, min(vis_h + 12, ctrl.top() - info.bottom() - 16)))
        self._place(self.panel, panel)
        self._place(self.cover, cover)
        self._place(self.info, info)
        self._place(self.ctrl, ctrl)
        self._place(self.vis, vis)
        self.cover.set_transition(self.ctx.settings.transition_style, self.ctx.settings.transition_ms,
                                  self.ctx.settings.motion_enabled)
        for w in (self.panel, self.cover, self.vis, self.info, self.ctrl):
            w.raise_()
        self.panel.lower()
        if mode == "floating":      # cover above panel for the layered look
            self.cover.raise_()
        self.hint.setGeometry(self._mirror(QRect(panel.x() + 24, panel.center().y() - 26, panel.width() - 48, 52)))
        self.hint.raise_()
        self.panel.setVisible(True)

    # ------------------------------------------------------------------ hooks
    def on_settings(self, key: str) -> None:
        self.vis.timer.setInterval(66 if self.ctx.settings.performance_mode else 33)
        self.vis.fps_interval = 66 if self.ctx.settings.performance_mode else 33
        self._relayout()

    def _cover_badge(self) -> str:
        status = self.ctx.cover_status
        return tr({"online": "player.cover_online", "cache": "player.cover_cache", "manual": "player.cover_manual",
                   "searching": "player.cover_searching", "not_found": "player.cover_not_found",
                   "disabled": "player.cover_disabled"}.get(status, "player.cover_placeholder"))

    def on_cover(self) -> None:
        self.cover.badge_text = self._cover_badge()
        self.cover.glow_color = self.ctx.palette[0]
        self.cover.set_image(self.ctx.cover_image, self.ctx.cover_is_placeholder)
        self.ctrl.seek.set_accent(self.ctx.palette[0])
        self.vis.set_colors(self.ctx.palette[0], self.ctx.palette[1] if len(self.ctx.palette) > 1 else QColor(theme.ACCENT_2))
        self.panel.set_accent(self.ctx.palette[0])

    def on_connection(self, connected: bool) -> None:
        self.on_state()

    def on_state(self) -> None:
        s, ctx = self.ctx.state, self.ctx
        connected = ctx.connected
        playing = s.playback == 1
        has_track = bool(s.title or s.artist)
        c = self.ctrl
        for b in (c.prev, c.next, c.rw, c.ff, c.play):
            b.setEnabled(bool(connected and s.avrc))
        for b in (c.slider, c.vol_icon):
            b.setEnabled(connected)
        c.play.set_kind("pause" if playing else "play")
        c.play.setToolTip(tr("player.pause") if playing else tr("player.play"))
        self.vis.set_playing(playing)
        if not connected:
            self.info.title.setText(tr("player.title_disconnected"))
            self.info.artist.setText(tr("player.sub_disconnected"))
            self.info.album.setText("")
            self.info.source_chip.setText(tr("player.source.none"))
            self.info.state_chip.setText(tr("player.state.offline"))
            self.hint.setText(tr("player.hint_connect"))
            self.hint.setVisible(False)
        else:
            self.info.title.setText(s.title if has_track else tr("player.nothing_playing"))
            self.info.artist.setText(s.artist if has_track else (tr("player.no_phone") if not s.a2dp else ""))
            self.info.album.setText(s.album)
            self.info.source_chip.setText({1: "BLUETOOTH", 2: "AUX"}.get(s.source, tr("player.source.unknown")))
            self.info.state_chip.setText({0: tr("player.state.stopped"), 1: tr("player.state.playing"),
                                          2: tr("player.state.paused")}.get(s.playback, tr("player.state.unknown")))
            self.hint.setVisible(False)
        # position anchor for interpolation
        self._anchor_pos, self._anchor_time = s.position_ms, time.monotonic()
        self._tick()
        if not self.ctrl.slider.isSliderDown() and time.monotonic() - self._last_volume_edit > 1.2:
            if 0 <= s.volume <= 150 and self.ctrl.slider.value() != s.volume:
                self.ctrl.slider.blockSignals(True)
                self.ctrl.slider.setValue(s.volume)
                self.ctrl.slider.blockSignals(False)
            self._update_volume_label(self.ctrl.slider.value())

    def _tick(self) -> None:
        s = self.ctx.state
        pos = self._anchor_pos
        if s.playback == 1 and self.ctx.connected:
            pos += int((time.monotonic() - self._anchor_time) * 1000)
        if s.duration_ms > 0:
            pos = min(pos, s.duration_ms)
        self.ctrl.seek.set_progress(pos if self.ctx.connected else 0, s.duration_ms if self.ctx.connected else 0)
        self.ctrl.cur.setText(fmt_time(pos) if self.ctx.connected else "--:--")
        self.ctrl.total.setText(fmt_time(s.duration_ms) if self.ctx.connected and s.duration_ms else "--:--")

    # --------------------------------------------------------------- actions
    def _cmd(self, action: str) -> None:
        self.ctx.send(command_playback(action))

    def _toggle_play(self) -> None:
        playback = self.ctx.state.playback
        if playback == 1:
            self.ctx.state.playback = 2
            self._cmd("pause")
        elif playback in (0, 2):
            self.ctx.state.playback = 1
            self._cmd("play")
        else:
            self._cmd("toggle")
        self.on_state()

    def _update_volume_label(self, value: int) -> None:
        self.ctrl.vol_label.setText(str(value))
        self.ctrl.vol_icon.set_kind("mute" if value == 0 else "vol")

    def _volume_moved(self, value: int) -> None:
        self._last_volume_edit = time.monotonic()
        self._update_volume_label(value)
        if not self._volume_timer.isActive():
            self._volume_timer.start()

    def _send_volume(self) -> None:
        value = self.ctrl.slider.value()
        if value != self._sent_volume:
            self._sent_volume = value
            self.ctx.send(command_set("volume", value))
