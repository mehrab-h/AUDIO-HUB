"""Main window: shell layout, sidebar (3 modes), header, connection management."""
from __future__ import annotations

from PySide6.QtCore import (QEasingCurve, QPoint, QPropertyAnimation, QRect, QSettings, QSize, Qt, QTimer,
                            QVariantAnimation)
from PySide6.QtGui import QColor, QGuiApplication
from PySide6.QtWidgets import (QApplication, QComboBox, QGraphicsOpacityEffect, QHBoxLayout, QLabel,
                               QMainWindow, QPushButton, QStackedWidget, QVBoxLayout, QWidget)

from . import APP_NAME, __version__, i18n, theme
from .audio_analyzer import LoopbackCapture, loopback_available
from .artwork_fetcher import ArtworkLookupWorker
from .context import AppContext
from .glass import Backdrop, glass
from .i18n import tr
from .pages import PAGE_SPECS
from .pages.base import lead_alignment
from .protocol import command_ping
from .serial_worker import DemoLink, SerialWorker
from .widgets_base import AmbientBackground, GlassPanel, IconButton, NavButton, StatusDot

ESPRESSIF_VID = 0x303A
SIDEBAR_EXPANDED = 236
SIDEBAR_COMPACT = 76
HEADER_H = 72


class Shell(QWidget):
    """Central widget laying out ambient bg, sidebar and content by hand."""

    def __init__(self, ctx: AppContext, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self.ambient = AmbientBackground(self)
        self.backdrop = Backdrop(self.ambient)
        self.ambient.dirty.connect(self.backdrop.invalidate)
        glass.set_backdrop(self.backdrop)
        self.content = QWidget(self)
        self.sidebar = GlassPanel(self, radius=24)
        self.hot = QWidget(self)
        self.hot.setFixedWidth(10)
        self.hot.setMouseTracking(True)
        self.hot.installEventFilter(self)
        self.sidebar.installEventFilter(self)
        self.sidebar_width = SIDEBAR_EXPANDED
        self.reveal = 1.0                       # auto-hide: 0 hidden .. 1 shown
        self._width_anim = QVariantAnimation(self)
        self._width_anim.setDuration(220)
        self._width_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._width_anim.valueChanged.connect(self._on_width)
        self._reveal_anim = QVariantAnimation(self)
        self._reveal_anim.setDuration(200)
        self._reveal_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._reveal_anim.valueChanged.connect(self._on_reveal)
        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.setInterval(450)
        self._hide_timer.timeout.connect(lambda: self._set_reveal(0.0))
        self.mode = "expanded"

    # ---- events ----------------------------------------------------------
    def eventFilter(self, obj, event):  # noqa: N802
        if self.mode == "auto":
            et = event.type()
            if obj is self.hot and et in (event.Type.Enter, event.Type.MouseMove):
                self._hide_timer.stop()
                self._set_reveal(1.0)
            elif obj is self.sidebar and et == event.Type.Enter:
                self._hide_timer.stop()
            elif obj is self.sidebar and et == event.Type.Leave:
                self._hide_timer.start()
            elif obj is self.hot and et == event.Type.Leave and self.reveal > 0 and not self.sidebar.underMouse():
                self._hide_timer.start()
        return super().eventFilter(obj, event)

    def resizeEvent(self, e):  # noqa: N802
        super().resizeEvent(e)
        self.ambient.setGeometry(self.rect())
        self.relayout()

    # ---- sidebar state -----------------------------------------------------
    def set_mode(self, mode: str, animate: bool = True) -> None:
        old = self.mode
        self.mode = mode
        target = {"expanded": SIDEBAR_EXPANDED, "compact": SIDEBAR_COMPACT, "auto": SIDEBAR_EXPANDED}[mode]
        self.hot.setVisible(mode == "auto")
        self._hide_timer.stop()
        if mode == "auto":
            self.sidebar_width = SIDEBAR_EXPANDED
            self._set_reveal(0.0, animate=False if old != "auto" else animate)
        else:
            self.reveal = 1.0
            if animate and glass.motion and self.isVisible() and old != mode:
                self._width_anim.stop()
                self._width_anim.setStartValue(float(self.sidebar_width))
                self._width_anim.setEndValue(float(target))
                self._width_anim.start()
            else:
                self.sidebar_width = target
        self.relayout()

    def _on_width(self, v):
        self.sidebar_width = int(v)
        self.relayout()

    def _on_reveal(self, v):
        self.reveal = float(v)
        self.relayout()

    def _set_reveal(self, target: float, animate: bool = True) -> None:
        if self.mode != "auto":
            return
        if not animate or not glass.motion or not self.isVisible():
            self._reveal_anim.stop()
            self.reveal = target
            self.relayout()
            return
        if abs(self.reveal - target) < 1e-3:
            return
        self._reveal_anim.stop()
        self._reveal_anim.setStartValue(self.reveal)
        self._reveal_anim.setEndValue(target)
        self._reveal_anim.start()

    @property
    def compact_visual(self) -> bool:
        return self.mode == "compact" or (self.mode == "expanded" and self.sidebar_width < 150)

    def relayout(self) -> None:
        W, H = self.width(), self.height()
        gap = 12
        rtl = self.ctx.settings.rtl
        sw = self.sidebar_width
        sb_h = H - 2 * gap
        if self.mode == "auto":
            visible_w = int(sw * self.reveal)
            sx_left = gap - (sw - visible_w) if True else 0
            x = (W - gap - sw + (sw - visible_w)) if rtl else (gap - (sw - visible_w))
            self.sidebar.setGeometry(x, gap, sw, sb_h)
            self.sidebar.setVisible(self.reveal > 0.01)
            content_x0, content_x1 = gap, W - gap
            hx = W - self.hot.width() if rtl else 0
            self.hot.setGeometry(hx, 0, self.hot.width(), H)
            self.hot.raise_()
            self.sidebar.raise_()
        else:
            self.sidebar.setVisible(True)
            if rtl:
                self.sidebar.setGeometry(W - gap - sw, gap, sw, sb_h)
                content_x0, content_x1 = gap, W - gap - sw - gap
            else:
                self.sidebar.setGeometry(gap, gap, sw, sb_h)
                content_x0, content_x1 = gap + sw + gap, W - gap
        self.content.setGeometry(content_x0, gap, max(100, content_x1 - content_x0), sb_h)


class MainWindow(QMainWindow):
    def __init__(self, store: QSettings | None = None):
        super().__init__()
        self.store = store or QSettings("Audio Hub", "Audio Hub Desktop")
        self.ctx = AppContext(self.store)
        self.link = None
        self._connecting = False
        self._capture = None
        self._artwork_workers: dict[str, ArtworkLookupWorker] = {}
        self._forced_artwork_keys: set[str] = set()
        i18n.set_language(self.ctx.settings.language)
        self.setWindowTitle(APP_NAME)
        self.setMinimumSize(1180, 700)
        self.resize(1320, 820)
        self.shell = Shell(self.ctx, self)
        self.setCentralWidget(self.shell)
        self._build_sidebar()
        self._build_content()
        self._wire_context()
        self._restore_geometry()
        self.apply_settings("*")
        self.refresh_ports()
        self.retranslate()
        self.navigate(self.store.value("ui/last_page", "player") if self.store.value("ui/last_page", "player") in self.pages else "player", animate=False)

    # --------------------------------------------------------------- building
    def _build_sidebar(self) -> None:
        sb = self.shell.sidebar
        lay = QVBoxLayout(sb)
        lay.setContentsMargins(10, 18, 10, 14)
        lay.setSpacing(4)
        brand = QHBoxLayout()
        brand.setContentsMargins(8, 0, 8, 0)
        brand.setSpacing(10)
        self.logo = QLabel("A")
        self.logo.setFixedSize(42, 42)
        self.logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.logo.setStyleSheet(
            "border-radius: 13px; font-size: 22px; font-weight: 800; color: white;"
            "background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #28c0e0, stop:1 #3a5fd9);")
        self.brand_text = QVBoxLayout()
        self.brand_text.setSpacing(0)
        self.brand_title = QLabel("Audio Hub")
        self.brand_title.setStyleSheet("font-size: 16px; font-weight: 700;")
        self.brand_sub = QLabel("Desktop")
        self.brand_sub.setProperty("role", "faint")
        self.brand_text.addWidget(self.brand_title)
        self.brand_text.addWidget(self.brand_sub)
        brand.addWidget(self.logo)
        self.brand_wrap = QWidget()
        self.brand_wrap.setLayout(self.brand_text)
        brand.addWidget(self.brand_wrap, 1)
        lay.addLayout(brand)
        lay.addSpacing(16)
        self.nav: dict[str, NavButton] = {}
        for key, icon, _cls in PAGE_SPECS:
            b = NavButton(key, icon, key)
            b.clicked.connect(lambda _=False, k=key: self.navigate(k))
            self.nav[key] = b
            lay.addWidget(b)
        lay.addStretch(1)
        self.foot = QLabel()
        self.foot.setProperty("role", "faint")
        self.foot.setWordWrap(True)
        lay.addWidget(self.foot)

    def _build_content(self) -> None:
        content = self.shell.content
        lay = QVBoxLayout(content)
        lay.setContentsMargins(6, 0, 6, 0)
        lay.setSpacing(6)
        header = QHBoxLayout()
        header.setContentsMargins(8, 4, 8, 0)
        header.setSpacing(10)
        titles = QVBoxLayout()
        titles.setSpacing(0)
        self.kicker = QLabel()
        self.kicker.setProperty("role", "kicker")
        self.kicker.setAlignment(Qt.AlignmentFlag.AlignVCenter)
        self.title = QLabel()
        self.title.setProperty("role", "h1")
        self.title.setAlignment(Qt.AlignmentFlag.AlignVCenter)
        titles.addStretch(1)
        titles.addWidget(self.kicker)
        titles.addWidget(self.title)
        titles.addStretch(1)
        header.addLayout(titles, 1)

        self.status_dot = StatusDot()
        self.status_text = QLabel()
        self.status_text.setProperty("role", "dim")
        self.port_combo = QComboBox()
        self.port_combo.setMinimumWidth(130)
        self.port_combo.setMaximumWidth(260)
        self.port_combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.port_combo.setMinimumContentsLength(10)
        self.port_combo.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.refresh_btn = IconButton("refresh", 38, flat=True)
        self.refresh_btn.clicked.connect(self.refresh_ports)
        self.connect_btn = QPushButton()
        self.connect_btn.setProperty("variant", "primary")
        self.connect_btn.setMinimumWidth(104)
        self.connect_btn.clicked.connect(self.toggle_connection)
        self.demo_btn = QPushButton()
        self.demo_btn.clicked.connect(self.toggle_demo)
        for w in (self.status_dot, self.status_text, self.port_combo, self.refresh_btn, self.connect_btn,
                  self.demo_btn):
            header.addWidget(w, 0, Qt.AlignmentFlag.AlignVCenter)
        header_host = QWidget()
        header_host.setLayout(header)
        header_host.setFixedHeight(HEADER_H)
        lay.addWidget(header_host)

        self.stack = QStackedWidget()
        self.pages: dict[str, QWidget] = {}
        for key, _icon, cls in PAGE_SPECS:
            page = cls(self.ctx)
            self.pages[key] = page
            self.stack.addWidget(page)
        lay.addWidget(self.stack, 1)

        self.toast = QLabel(self.shell)
        self.toast.setProperty("role", "chipAccent")
        self.toast.setStyleSheet(
            f"background: rgba(8,20,38,235); border: 1px solid {theme.rgba(theme.ACCENT, .6)};"
            f"border-radius: 14px; padding: 8px 18px; color: {theme.TEXT}; font-size: 13px;")
        self.toast.hide()
        self._toast_timer = QTimer(self)
        self._toast_timer.setSingleShot(True)
        self._toast_timer.timeout.connect(self.toast.hide)

    def _wire_context(self) -> None:
        ctx = self.ctx
        ctx.set_sender(self._send)
        ctx.state_changed.connect(lambda: [p.on_state() for p in self.pages.values()] and None)
        ctx.state_changed.connect(self._update_status)
        ctx.connection_changed.connect(lambda c, _d: [p.on_connection(c) for p in self.pages.values()] and None)
        ctx.cover_changed.connect(self._on_cover)
        ctx.track_changed.connect(self._on_track_changed)
        ctx.settings_changed.connect(self.apply_settings)
        ctx.notify.connect(self.show_toast)

    # --------------------------------------------------------------- settings
    def apply_settings(self, key: str) -> None:
        s = self.ctx.settings
        if key in ("*", "language"):
            i18n.set_language(s.language)
            QApplication.instance().setLayoutDirection(
                Qt.LayoutDirection.RightToLeft if s.rtl else Qt.LayoutDirection.LeftToRight)
        glass.configure(transparency=s.glass_transparency, highlight=s.edge_highlight,
                        motion=s.motion_enabled, rtl=s.rtl,
                        refraction=s.refraction and not s.performance_mode,
                        refraction_strength=s.refraction_strength,
                        dispersion=s.glass_dispersion, depth=s.glass_depth, zoom=s.glass_zoom,
                        corner_shape=s.glass_corner_shape, variant=s.glass_variant,
                        rim_shine=s.glass_rim_shine, press_stretch=s.glass_press_stretch,
                        blur=s.glass_blur)
        self.shell.ambient.configure(
            mode=s.backdrop_mode, album_backdrop=s.album_backdrop, blur=s.blur, darkness=s.darkness,
            saturation=s.saturation, glow=s.glow, animated=s.ambient_animated,
            transitions=s.motion_enabled, duration=s.transition_ms)
        if key in ("*", "sidebar_mode", "language"):
            self.shell.set_mode(s.sidebar_mode, animate=key == "sidebar_mode")
            for b in self.nav.values():
                b.set_compact(s.sidebar_mode == "compact")
            self._sync_sidebar_labels()
        if key in ("*", "language"):
            self.retranslate()
            self.shell.relayout()
        for page in self.pages.values():
            page.on_settings(key)
        self._on_cover()
        if key in ("*", "visualizer_source"):
            self._sync_loopback()
        if key in ("*", "auto_artwork_lookup"):
            self._sync_artwork_lookup()

    # -------------------------------------------------------------- artwork
    def _sync_artwork_lookup(self) -> None:
        key = self.ctx.current_track_key
        if not self.ctx.settings.auto_artwork_lookup:
            if key:
                self.ctx.set_cover_status(key, "disabled")
            return
        if key and not self.ctx.has_manual_cover:
            self._start_artwork_lookup(force=False)

    def _on_track_changed(self, title: str, artist: str, album: str) -> None:
        if not title and not artist:
            return
        self._start_artwork_lookup(force=False)

    def refresh_artwork(self) -> None:
        if not (self.ctx.state.title or self.ctx.state.artist):
            self.show_toast(tr("toast.no_track_artwork"))
            return
        self.ctx.set_manual_cover(None)
        self._start_artwork_lookup(force=True)

    def _start_artwork_lookup(self, *, force: bool = False) -> None:
        ctx = self.ctx
        key = ctx.current_track_key
        if not key or not (ctx.state.title or ctx.state.artist):
            return
        if ctx.has_manual_cover and not force:
            return
        if not force and not ctx.settings.auto_artwork_lookup:
            ctx.set_cover_status(key, "disabled")
            return
        if key in self._artwork_workers and self._artwork_workers[key].isRunning():
            if force:
                self._forced_artwork_keys.add(key)
            ctx.set_cover_status(key, "searching")
            return
        worker = ArtworkLookupWorker(key, ctx.state.title, ctx.state.artist, ctx.state.album, self)
        self._artwork_workers[key] = worker
        if force:
            self._forced_artwork_keys.add(key)
        ctx.set_cover_status(key, "searching")
        worker.artwork_ready.connect(self._on_artwork_ready)
        worker.artwork_failed.connect(self._on_artwork_failed)
        worker.finished.connect(lambda k=key, w=worker: self._cleanup_artwork_worker(k, w))
        worker.start()

    def _on_artwork_ready(self, key: str, image, source: str) -> None:
        if key == self.ctx.current_track_key and (self.ctx.settings.auto_artwork_lookup or key in self._forced_artwork_keys):
            self.ctx.set_fetched_cover(key, image, source)

    def _on_artwork_failed(self, key: str, message: str) -> None:
        if key == self.ctx.current_track_key and (self.ctx.settings.auto_artwork_lookup or key in self._forced_artwork_keys):
            self.ctx.set_cover_status(key, "not_found")
            self.ctx.log_message.emit(f"ARTWORK  {message}")

    def _cleanup_artwork_worker(self, key: str, worker: ArtworkLookupWorker) -> None:
        if self._artwork_workers.get(key) is worker:
            self._artwork_workers.pop(key, None)
        self._forced_artwork_keys.discard(key)
        worker.deleteLater()

    def _sync_loopback(self) -> None:
        src = self.ctx.settings.visualizer_source
        want = loopback_available() and src in ("loopback", "auto")
        if want and self._capture is None:
            self._capture = LoopbackCapture(48, self)
            self._capture.bands_ready.connect(self._on_bands)
            self._capture.failed.connect(self._on_capture_failed)
            self._capture.start()
        elif not want and self._capture is not None:
            cap, self._capture = self._capture, None
            cap.stop()
        if src == "loopback" and not loopback_available():
            self.show_toast(tr("toast.no_loopback"))

    def _on_bands(self, bands: list) -> None:
        player = self.pages.get("player")
        if player is not None:
            player.vis.feed(bands)

    def _on_capture_failed(self, message: str) -> None:
        self.ctx.log_message.emit(f"ERR  loopback: {message}")
        cap, self._capture = self._capture, None
        if cap is not None:
            cap.deleteLater()
        self.show_toast(tr("toast.loopback_failed"))

    def _sync_sidebar_labels(self) -> None:
        compact = self.ctx.settings.sidebar_mode == "compact"
        self.brand_wrap.setVisible(not compact)
        self.foot.setVisible(not compact)

    def _on_cover(self) -> None:
        self.shell.ambient.set_cover(self.ctx.cover_image, self.ctx.palette)
        for p in self.pages.values():
            p.on_cover()

    # --------------------------------------------------------------- i18n
    def retranslate(self) -> None:
        self.kicker.setText("AUDIO HUB")
        for key, b in self.nav.items():
            b.set_text(tr(f"nav.{key}"))
            if self.ctx.settings.sidebar_mode == "compact":
                b.setToolTip(tr(f"nav.{key}"))
        self.brand_sub.setText(tr("brand.sub"))
        lead = lead_alignment() | Qt.AlignmentFlag.AlignVCenter
        self.kicker.setAlignment(lead)
        self.title.setAlignment(lead)
        self.foot.setText(f"v{__version__}\n115200 · USB CDC · AHPC v1")
        self.refresh_btn.setToolTip(tr("header.refresh"))
        self.title.setText(tr(f"nav.{self.current}") if getattr(self, "current", None) else "")
        for p in self.pages.values():
            p.retranslate()
        self._update_status()
        self._update_buttons()

    # ------------------------------------------------------------- navigation
    current: str | None = None

    def navigate(self, key: str, animate: bool = True) -> None:
        if key not in self.pages:
            return
        first = self.current is None
        self.current = key
        page = self.pages[key]
        self.nav[key].setChecked(True)
        self.title.setText(tr(f"nav.{key}"))
        self.stack.setCurrentWidget(page)
        page.on_activate()
        self.store.setValue("ui/last_page", key)
        if animate and not first and self.ctx.settings.motion_enabled:
            effect = QGraphicsOpacityEffect(page)
            page.setGraphicsEffect(effect)
            anim = QPropertyAnimation(effect, b"opacity", page)
            anim.setDuration(min(240, max(90, self.ctx.settings.transition_ms // 2)))
            anim.setStartValue(0.0)
            anim.setEndValue(1.0)
            anim.setEasingCurve(QEasingCurve.Type.OutCubic)
            anim.finished.connect(lambda p=page: p.setGraphicsEffect(None))
            anim.start()
            self._page_anim = anim

    # -------------------------------------------------------------- connection
    def refresh_ports(self) -> None:
        self.port_combo.blockSignals(True)
        self.port_combo.clear()
        ports = []
        try:
            from serial.tools import list_ports
            ports = sorted(list_ports.comports(), key=lambda p: p.device)
        except Exception:  # noqa: BLE001 - pyserial missing or enumeration failed
            ports = []
        preferred = None
        for p in ports:
            label = f"{p.device} — {p.description}" if p.description and p.description != "n/a" else p.device
            self.port_combo.addItem(label, p.device)
            if p.device == self.ctx.settings.last_port or (preferred is None and getattr(p, "vid", None) == ESPRESSIF_VID):
                preferred = self.port_combo.count() - 1
        if not ports:
            self.port_combo.addItem(tr("header.no_ports"), "")
        elif preferred is not None:
            self.port_combo.setCurrentIndex(preferred)
        self.port_combo.blockSignals(False)
        self._update_buttons()

    def _selected_port(self) -> str:
        return self.port_combo.currentData() or ""

    def _update_buttons(self) -> None:
        running = self.link is not None and self.link.isRunning()
        demo = isinstance(self.link, DemoLink)
        if running and not demo:
            self.connect_btn.setText(tr("header.disconnect"))
            self.connect_btn.setProperty("variant", "danger")
        else:
            self.connect_btn.setText(tr("header.connecting") if self._connecting else tr("header.connect"))
            self.connect_btn.setProperty("variant", "primary")
        self.connect_btn.style().unpolish(self.connect_btn)
        self.connect_btn.style().polish(self.connect_btn)
        self.connect_btn.setEnabled(demo is False and not self._connecting and (running or bool(self._selected_port())))
        self.demo_btn.setText(tr("header.stop_demo") if demo else tr("header.demo"))
        self.demo_btn.setEnabled(not (running and not demo))
        self.port_combo.setEnabled(not running)
        self.refresh_btn.setEnabled(not running)

    def _attach(self, link) -> None:
        link.connection_changed.connect(self._on_connection_changed)
        link.state_received.connect(self._on_state_received)
        link.protocol_message.connect(self._on_protocol_message)
        link.log_received.connect(lambda t: self.ctx.log_message.emit(f"LOG  {t}"))
        link.traffic.connect(lambda d, t: self.ctx.log_message.emit(f"{d}  {t}"))
        link.error_received.connect(self._on_link_error)

    def toggle_connection(self) -> None:
        if self.link is not None and self.link.isRunning() and not isinstance(self.link, DemoLink):
            self._stop_link()
            return
        port = self._selected_port()
        if not port:
            self.show_toast(tr("header.no_ports"))
            return
        self.ctx.set_setting("last_port", port)
        self.link = SerialWorker(port, parent=self)
        self._attach(self.link)
        self._connecting = True
        self._update_buttons()
        self.link.start()

    def toggle_demo(self) -> None:
        if isinstance(self.link, DemoLink):
            self._stop_link()
            return
        self.link = DemoLink(self)
        self._attach(self.link)
        self.ctx.demo = True
        self.link.start()
        self._update_buttons()

    def _stop_link(self) -> None:
        link, self.link = self.link, None
        self._connecting = False
        if link is not None:
            link.stop()
            link.deleteLater()
        self.ctx.demo = False
        self.ctx.set_connection(False, "Disconnected")
        self._update_buttons()

    def _send(self, payload: bytes) -> bool:
        if self.link is None or not self.link.isRunning():
            return False
        self.link.send(payload)
        return True

    def _on_connection_changed(self, connected: bool, detail: str) -> None:
        if self.sender() is not self.link and self.link is not None:
            return
        self._connecting = False
        if not connected:
            link, self.link = self.link, None
            if link is not None:
                link.deleteLater() if not isinstance(link, SerialWorker) else link.finished.connect(link.deleteLater)
            self.ctx.demo = False
        self.ctx.set_connection(connected, detail)
        if connected and self.link is not None:
            self.link.send(command_ping())      # firmware version even if HELLO was sent earlier
        self._update_buttons()

    def _on_state_received(self, data: dict) -> None:
        if self.sender() is self.link:
            self.ctx.apply_state(data)

    def _on_protocol_message(self, kind: str, data: dict) -> None:
        if kind in ("HELLO", "PONG") and self.sender() is self.link:
            self.ctx.state.firmware = str(data.get("firmware", "?"))
            self.ctx.state_changed.emit()
        if kind == "NACK":
            self.show_toast(f"NACK · {data.get('operation', '')} · {data.get('detail', '')}")

    def _on_link_error(self, message: str) -> None:
        self.ctx.log_message.emit(f"ERR  {message}")
        self.show_toast(message)

    # ---------------------------------------------------------------- status
    def _update_status(self) -> None:
        ctx = self.ctx
        if ctx.connected:
            self.status_dot.set_color(theme.OK if not ctx.demo else theme.ACCENT)
            suffix = ""
            if not ctx.state.a2dp:
                suffix = " · " + tr("status.no_phone")
            self.status_text.setText((tr("status.demo") if ctx.demo else tr("status.connected")) + suffix)
        else:
            self.status_dot.set_color(theme.TEXT_FAINT)
            self.status_text.setText(tr("status.offline"))

    def show_toast(self, key_or_text: str) -> None:
        text = tr(f"toast.{key_or_text}") if key_or_text in {"not_connected"} else key_or_text
        self.toast.setText(text)
        self.toast.adjustSize()
        self.toast.move((self.shell.width() - self.toast.width()) // 2, self.shell.height() - self.toast.height() - 24)
        self.toast.show()
        self.toast.raise_()
        self._toast_timer.start(3200)

    # ------------------------------------------------------------- geometry
    def _restore_geometry(self) -> None:
        data = self.store.value("ui/geometry")
        if data:
            try:
                self.restoreGeometry(data)
            except Exception:  # noqa: BLE001
                pass

    def closeEvent(self, event) -> None:  # noqa: N802
        try:
            self.store.setValue("ui/geometry", self.saveGeometry())
            self.store.sync()
        except Exception:  # noqa: BLE001
            pass
        link, self.link = self.link, None
        if link is not None:
            link.stop()
        if self._capture is not None:
            self._capture.stop()
            self._capture = None
        for worker in list(self._artwork_workers.values()):
            if worker.isRunning():
                # urllib has a bounded network timeout; wait for the worker to leave cleanly
                # instead of destroying a live QThread while the window is closing.
                worker.wait(10000)
        self._artwork_workers.clear()
        self._forced_artwork_keys.clear()
        for p in self.pages.values():
            closer = getattr(p, "shutdown", None)
            if closer:
                closer()
        super().closeEvent(event)

    def resizeEvent(self, e):  # noqa: N802
        super().resizeEvent(e)
        if self.toast.isVisible():
            self.toast.move((self.shell.width() - self.toast.width()) // 2, self.shell.height() - self.toast.height() - 24)
