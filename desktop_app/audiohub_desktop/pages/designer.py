from __future__ import annotations

import json

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QKeySequence, QPainter, QPen, QShortcut
from PySide6.QtWidgets import (QColorDialog, QComboBox, QFileDialog, QGraphicsObject, QGraphicsScene,
                               QGraphicsView, QHBoxLayout, QInputDialog, QLabel, QLineEdit, QListWidget,
                               QMessageBox, QPushButton, QScrollArea, QSpinBox, QVBoxLayout, QWidget,
                               QGridLayout, QFormLayout)

from .. import theme
from ..design_model import (DEFAULT_PROFILE, DEVICE_WIDGET_KINDS, MAX_ELEMENTS, MIN_H, MIN_W, SCREEN_HEIGHT,
                            SCREEN_WIDTH, LayoutDocument, LayoutElement, default_device_layout, dump_profiles,
                            parse_layout, parse_profiles, serialize_layout)
from ..device_render import preview_data, render_element
from ..i18n import tr
from ..widgets_base import FlowLayout, GlassPanel, IconButton, SectionCard, ToggleSwitch
from .base import Page
from .common import Segmented

HANDLES = ("tl", "t", "tr", "l", "r", "bl", "b", "br")
HS = 7.0      # handle size (scene px)


class ElementItem(QGraphicsObject):
    def __init__(self, canvas: "DeviceCanvas", index: int):
        super().__init__()
        self.canvas, self.index = canvas, index
        self.setAcceptHoverEvents(True)
        self._mode = ""
        self._start = QPointF()
        self._orig = (0.0, 0.0, 0.0, 0.0)
        self.sync()

    @property
    def el(self) -> LayoutElement:
        return self.canvas.doc.elements[self.index]

    def sync(self) -> None:
        self.prepareGeometryChange()
        e = self.el
        self.setPos(e.x, e.y)
        self.setTransformOriginPoint(e.width / 2, e.height / 2)
        self.setRotation(e.rotation)
        self.setOpacity(e.opacity / 100.0 if e.visible else 1.0)
        self.setZValue(self.index)
        self.update()

    def boundingRect(self) -> QRectF:  # noqa: N802
        e = self.el
        return QRectF(-HS, -HS, e.width + 2 * HS, e.height + 2 * HS)

    def _handle_rects(self) -> dict[str, QRectF]:
        e = self.el
        w, h = e.width, e.height
        xs = {"l": 0, "": w / 2, "r": w}
        ys = {"t": 0, "": h / 2, "b": h}
        out = {}
        for name in HANDLES:
            cx = xs["l" if "l" in name else "r" if "r" in name else ""]
            cy = ys["t" if "t" in name else "b" if "b" in name else ""]
            out[name] = QRectF(cx - HS / 2, cy - HS / 2, HS, HS)
        return out

    def paint(self, p: QPainter, _opt, _w=None) -> None:  # noqa: N802
        e = self.el
        r = QRectF(0, 0, e.width, e.height)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        selected = self.canvas.selected == self.index
        if e.visible:
            render_element(p, e, r, self.canvas.data())
        elif selected:
            p.setPen(QPen(QColor(255, 255, 255, 90), 1, Qt.PenStyle.DashLine))
            p.drawRect(r)
        if selected:
            p.setPen(QPen(QColor(theme.ACCENT), 1.2, Qt.PenStyle.DashLine))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRect(r)
            if abs(e.rotation) < 0.01:
                p.setPen(QPen(QColor("white"), 1))
                p.setBrush(QColor(theme.ACCENT))
                for rect in self._handle_rects().values():
                    p.drawRect(rect)

    def shape(self):  # noqa: N802
        from PySide6.QtGui import QPainterPath
        path = QPainterPath()
        path.addRect(QRectF(-HS / 2, -HS / 2, self.el.width + HS, self.el.height + HS))
        return path

    def _hit_handle(self, pos: QPointF) -> str:
        if self.canvas.selected != self.index or abs(self.el.rotation) > 0.01:
            return ""
        for name, rect in self._handle_rects().items():
            if rect.adjusted(-2, -2, 2, 2).contains(pos):
                return name
        return ""

    def hoverMoveEvent(self, e):  # noqa: N802
        h = self._hit_handle(e.pos())
        cur = {"tl": Qt.CursorShape.SizeFDiagCursor, "br": Qt.CursorShape.SizeFDiagCursor,
               "tr": Qt.CursorShape.SizeBDiagCursor, "bl": Qt.CursorShape.SizeBDiagCursor,
               "t": Qt.CursorShape.SizeVerCursor, "b": Qt.CursorShape.SizeVerCursor,
               "l": Qt.CursorShape.SizeHorCursor, "r": Qt.CursorShape.SizeHorCursor}.get(h, Qt.CursorShape.SizeAllCursor)
        self.setCursor(cur)

    def mousePressEvent(self, e):  # noqa: N802
        if e.button() != Qt.MouseButton.LeftButton or not self.el.visible:
            e.ignore()
            return
        self.canvas.select(self.index)
        self._mode = self._hit_handle(e.pos()) or "move"
        self._start = e.scenePos()
        el = self.el
        self._orig = (el.x, el.y, el.width, el.height)
        self.canvas.edit_started.emit()
        e.accept()

    def mouseMoveEvent(self, e):  # noqa: N802
        if not self._mode:
            return
        d = e.scenePos() - self._start
        x, y, w, h = self._orig
        snap = self.canvas.snap and not (e.modifiers() & Qt.KeyboardModifier.AltModifier)
        g = self.canvas.grid_size

        def sn(v: float) -> float:
            return round(v / g) * g if snap else round(v)

        if self._mode == "move":
            nx, ny = sn(x + d.x()), sn(y + d.y())
            nx = max(0.0, min(SCREEN_WIDTH - w, nx))
            ny = max(0.0, min(SCREEN_HEIGHT - h, ny))
            self.canvas.apply_geometry(self.index, nx, ny, w, h)
        else:
            left, top, right, bottom = x, y, x + w, y + h
            if "l" in self._mode:
                left = min(sn(x + d.x()), right - MIN_W)
            if "r" in self._mode:
                right = max(sn(x + w + d.x()), left + MIN_W)
            if "t" in self._mode:
                top = min(sn(y + d.y()), bottom - MIN_H)
            if "b" in self._mode:
                bottom = max(sn(y + h + d.y()), top + MIN_H)
            left, top = max(0.0, left), max(0.0, top)
            right, bottom = min(float(SCREEN_WIDTH), right), min(float(SCREEN_HEIGHT), bottom)
            self.canvas.apply_geometry(self.index, left, top, right - left, bottom - top)

    def mouseReleaseEvent(self, e):  # noqa: N802
        if self._mode:
            self._mode = ""
            self.canvas.edit_finished.emit()


class DeviceCanvas(QGraphicsView):
    selection_changed = Signal(int)
    edit_started = Signal()
    geometry_edited = Signal(int)
    edit_finished = Signal()
    key_action = Signal(str)

    def __init__(self, doc: LayoutDocument, data_fn, parent=None):
        super().__init__(parent)
        self.doc = doc
        self.data = data_fn
        self.selected = -1
        self.grid_on = True
        self.snap = True
        self.grid_size = 8
        self.items: list[ElementItem] = []
        self._scene = QGraphicsScene(0, 0, SCREEN_WIDTH, SCREEN_HEIGHT, self)
        self.setScene(self._scene)
        self.setFrameShape(QGraphicsView.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        self.setStyleSheet("background: transparent;")
        self.viewport().setAutoFillBackground(False)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setSceneRect(-14, -14, SCREEN_WIDTH + 28, SCREEN_HEIGHT + 28)
        self.setMinimumSize(340, 260)
        self.rebuild()

    # -- structure --------------------------------------------------------
    def rebuild(self) -> None:
        for it in self.items:
            self._scene.removeItem(it)
        self.items = [ElementItem(self, i) for i in range(len(self.doc.elements))]
        for it in self.items:
            self._scene.addItem(it)
        if self.selected >= len(self.items):
            self.selected = len(self.items) - 1
        self._scene.update()

    def sync(self, index: int | None = None) -> None:
        for i, it in enumerate(self.items):
            if index is None or i == index:
                it.sync()
        self._scene.update()

    def refresh_data(self) -> None:
        self._scene.update()

    def select(self, index: int) -> None:
        if index == self.selected:
            return
        self.selected = index
        self._scene.update()
        self.selection_changed.emit(index)

    def apply_geometry(self, index: int, x: float, y: float, w: float, h: float) -> None:
        self.doc.update(index, x=x, y=y, width=w, height=h)
        self.items[index].sync()
        self.geometry_edited.emit(index)

    # -- view ---------------------------------------------------------------
    def resizeEvent(self, e):  # noqa: N802
        super().resizeEvent(e)
        self.fitInView(self.sceneRect(), Qt.AspectRatioMode.KeepAspectRatio)

    def showEvent(self, e):  # noqa: N802
        super().showEvent(e)
        self.fitInView(self.sceneRect(), Qt.AspectRatioMode.KeepAspectRatio)

    def drawBackground(self, p: QPainter, rect: QRectF) -> None:  # noqa: N802
        panel = QRectF(0, 0, SCREEN_WIDTH, SCREEN_HEIGHT)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(255, 255, 255, 18))
        p.drawRoundedRect(panel.adjusted(-9, -9, 9, 9), 14, 14)
        p.setBrush(QColor("#03070d"))
        p.drawRoundedRect(panel.adjusted(-1, -1, 1, 1), 4, 4)
        if self.grid_on:
            g = self.grid_size
            p.setPen(QPen(QColor(255, 255, 255, 14 if g < 10 else 20), 0))
            x = g
            while x < SCREEN_WIDTH:
                p.drawLine(QPointF(x, 0), QPointF(x, SCREEN_HEIGHT))
                x += g
            y = g
            while y < SCREEN_HEIGHT:
                p.drawLine(QPointF(0, y), QPointF(SCREEN_WIDTH, y))
                y += g
            p.setPen(QPen(QColor(47, 196, 224, 50), 0, Qt.PenStyle.DashLine))
            p.drawLine(QPointF(SCREEN_WIDTH / 2, 0), QPointF(SCREEN_WIDTH / 2, SCREEN_HEIGHT))
            p.drawLine(QPointF(0, SCREEN_HEIGHT / 2), QPointF(SCREEN_WIDTH, SCREEN_HEIGHT / 2))

    def mousePressEvent(self, e):  # noqa: N802
        self.setFocus()
        before = self.selected
        super().mousePressEvent(e)
        if self.itemAt(e.position().toPoint()) is None and e.button() == Qt.MouseButton.LeftButton:
            self.select(-1)

    def keyPressEvent(self, e):  # noqa: N802
        k, mods = e.key(), e.modifiers()
        step = 8 if mods & Qt.KeyboardModifier.ShiftModifier else 1
        arrows = {Qt.Key.Key_Left: (-step, 0), Qt.Key.Key_Right: (step, 0),
                  Qt.Key.Key_Up: (0, -step), Qt.Key.Key_Down: (0, step)}
        if k in arrows and self.selected >= 0:
            self.key_action.emit(f"nudge:{arrows[k][0]}:{arrows[k][1]}")
        elif k in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace):
            self.key_action.emit("delete")
        elif k == Qt.Key.Key_D and mods & Qt.KeyboardModifier.ControlModifier:
            self.key_action.emit("duplicate")
        else:
            super().keyPressEvent(e)


def swatch_css(color: str) -> str:
    c = QColor(color)
    return (f"background:{c.name(QColor.NameFormat.HexArgb)}; border:2px solid rgba(255,255,255,.55);"
            "border-radius:8px; min-width:44px; max-width:44px; min-height:24px; padding:0;")


class DesignerPage(Page):
    key = "designer"

    def __init__(self, ctx, parent=None):
        super().__init__(ctx, parent)
        self._loading = False
        self.profiles = parse_profiles(ctx.store.value("designer/profiles"))
        self.active = str(ctx.store.value("designer/active", DEFAULT_PROFILE))
        if self.active not in self.profiles:
            self.active = next(iter(self.profiles))
        self.doc = LayoutDocument(parse_layout(self.profiles[self.active]))
        self.live_data = False
        self._save_timer = QTimer(self)
        self._save_timer.setSingleShot(True)
        self._save_timer.setInterval(500)
        self._save_timer.timeout.connect(self.flush)

        root = QHBoxLayout(self)
        root.setContentsMargins(14, 0, 14, 12)
        root.setSpacing(14)

        # ---------------------------------------------------------- canvas side
        left = QVBoxLayout()
        left.setSpacing(8)
        self.mode_banner = QLabel()
        self.mode_banner.setProperty("role", "bannerInfo")
        self.mode_banner.setWordWrap(True)
        left.addWidget(self.mode_banner)

        tb = QHBoxLayout()
        tb.setSpacing(6)
        self.undo_btn = IconButton("undo", 38, flat=True)
        self.redo_btn = IconButton("redo", 38, flat=True)
        self.grid_btn = QPushButton()
        self.grid_btn.setCheckable(True)
        self.grid_btn.setChecked(True)
        self.grid_btn.setProperty("variant", "seg")
        self.snap_btn = QPushButton()
        self.snap_btn.setCheckable(True)
        self.snap_btn.setChecked(True)
        self.snap_btn.setProperty("variant", "seg")
        self.grid_size = QComboBox()
        for g in (4, 8, 10, 16):
            self.grid_size.addItem(f"{g}px", g)
        self.grid_size.setCurrentIndex(1)
        self.live_btn = QPushButton()
        self.live_btn.setCheckable(True)
        self.live_btn.setProperty("variant", "seg")
        for w in (self.undo_btn, self.redo_btn, self.grid_btn, self.grid_size, self.snap_btn, self.live_btn):
            tb.addWidget(w)
        tb.addStretch(1)
        left.addLayout(tb)

        self.canvas = DeviceCanvas(self.doc, lambda: preview_data(self.ctx, self.live_data))
        left.addWidget(self.canvas, 1)

        flow_host = QWidget()
        pr = FlowLayout(flow_host, spacing=6)
        self.profile_combo = QComboBox()
        self.profile_combo.setFixedWidth(150)
        self.save_as_btn = QPushButton()
        self.rename_btn = QPushButton()
        self.delete_profile_btn = QPushButton()
        self.delete_profile_btn.setProperty("variant", "danger")
        self.reset_btn = QPushButton()
        self.export_btn = QPushButton()
        self.import_btn = QPushButton()
        self.live_device = QPushButton()
        self.live_device.setEnabled(False)
        for w in (self.profile_combo, self.save_as_btn, self.rename_btn, self.delete_profile_btn,
                  self.reset_btn, self.export_btn, self.import_btn, self.live_device):
            pr.addWidget(w)
        left.addWidget(flow_host)
        self.hint = QLabel()
        self.hint.setProperty("role", "faint")
        self.hint.setWordWrap(True)
        left.addWidget(self.hint)
        root.addLayout(left, 3)

        # -------------------------------------------------------- inspector side
        side = GlassPanel(radius=20)
        side.setMinimumWidth(300)
        side.setMaximumWidth(340)
        sl = QVBoxLayout(side)
        sl.setContentsMargins(4, 8, 4, 8)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        body = QWidget()
        bl = QVBoxLayout(body)
        bl.setContentsMargins(12, 4, 12, 8)
        bl.setSpacing(8)
        self.add_title = QLabel()
        self.add_title.setProperty("role", "h2")
        bl.addWidget(self.add_title)
        grid = QGridLayout()
        grid.setSpacing(6)
        self.add_buttons: dict[str, QPushButton] = {}
        kinds = ("cover", "title", "artist", "progress", "clock", "volume", "visualizer", "status", "rgb", "shape", "custom")
        for i, k in enumerate(kinds):
            b = QPushButton()
            b.setProperty("variant", "ghost")
            b.setStyleSheet("text-align:center; padding:6px 4px;")
            b.clicked.connect(lambda _=False, kk=k: self.add_element(kk))
            self.add_buttons[k] = b
            grid.addWidget(b, i // 3, i % 3)
        bl.addLayout(grid)
        self.layers_title = QLabel()
        self.layers_title.setProperty("role", "h2")
        bl.addWidget(self.layers_title)
        self.layers = QListWidget()
        self.layers.setMinimumHeight(130)
        self.layers.setMaximumHeight(190)
        bl.addWidget(self.layers)
        lrow = QHBoxLayout()
        self.up_btn = IconButton("up", 34, flat=True)
        self.down_btn = IconButton("down", 34, flat=True)
        self.dup_btn = IconButton("copy", 34, flat=True)
        self.del_btn = IconButton("trash", 34, flat=True)
        for w in (self.up_btn, self.down_btn, self.dup_btn, self.del_btn):
            lrow.addWidget(w)
        lrow.addStretch(1)
        bl.addLayout(lrow)
        self.props_title = QLabel()
        self.props_title.setProperty("role", "h2")
        bl.addWidget(self.props_title)
        self.empty_note = QLabel()
        self.empty_note.setProperty("role", "faint")
        self.empty_note.setWordWrap(True)
        bl.addWidget(self.empty_note)

        self.props = QWidget()
        form = QFormLayout(self.props)
        form.setContentsMargins(0, 0, 0, 0)
        form.setVerticalSpacing(7)
        self.f_name = QLineEdit()
        self.f_text = QLineEdit()
        self.f_kind = QLabel()
        self.f_kind.setProperty("role", "dim")
        self.f_x, self.f_y = self._spin(0, SCREEN_WIDTH), self._spin(0, SCREEN_HEIGHT)
        self.f_w, self.f_h = self._spin(int(MIN_W), SCREEN_WIDTH), self._spin(int(MIN_H), SCREEN_HEIGHT)
        self.f_rot = self._spin(-180, 180)
        self.f_opacity = self._spin(0, 100)
        self.f_radius = self._spin(0, 40)
        self.f_font = self._spin(5, 48)
        self.f_align = Segmented(["left", "center", "right"])
        self.f_fill = QPushButton()
        self.f_nofill = QPushButton()
        self.f_nofill.setCheckable(True)
        self.f_text_color = QPushButton()
        self.f_visible = ToggleSwitch(True)
        self.form_labels: dict[str, QLabel] = {}
        rows = (("kind", self.f_kind), ("name", self.f_name), ("text", self.f_text), ("x", self.f_x), ("y", self.f_y),
                ("w", self.f_w), ("h", self.f_h), ("rot", self.f_rot), ("opacity", self.f_opacity),
                ("radius", self.f_radius), ("font", self.f_font), ("align", self.f_align))
        for key, widget in rows:
            lab = QLabel()
            lab.setProperty("role", "dim")
            self.form_labels[key] = lab
            form.addRow(lab, widget)
        fill_row = QHBoxLayout()
        fill_row.addWidget(self.f_fill)
        fill_row.addWidget(self.f_nofill)
        fill_row.addStretch(1)
        lab = QLabel(); lab.setProperty("role", "dim"); self.form_labels["fill"] = lab
        form.addRow(lab, fill_row)
        lab = QLabel(); lab.setProperty("role", "dim"); self.form_labels["text_color"] = lab
        form.addRow(lab, self.f_text_color)
        lab = QLabel(); lab.setProperty("role", "dim"); self.form_labels["visible"] = lab
        form.addRow(lab, self.f_visible)
        bl.addWidget(self.props)
        bl.addStretch(1)
        scroll.setWidget(body)
        scroll.viewport().setAutoFillBackground(False)
        sl.addWidget(scroll)
        root.addWidget(side, 0)

        self._wire()
        self.retranslate()
        self._reload_profile_combo()
        self._after_structure_change()

    @staticmethod
    def _spin(low: int, high: int) -> QSpinBox:
        s = QSpinBox()
        s.setRange(low, high)
        s.setKeyboardTracking(False)
        s.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        return s

    # ------------------------------------------------------------------ wiring
    def _wire(self) -> None:
        c = self.canvas
        c.selection_changed.connect(self._on_canvas_select)
        c.edit_started.connect(self.doc.checkpoint)
        c.geometry_edited.connect(self._on_geometry)
        c.edit_finished.connect(self._schedule_save)
        c.key_action.connect(self._key_action)
        self.undo_btn.clicked.connect(self.undo)
        self.redo_btn.clicked.connect(self.redo)
        QShortcut(QKeySequence.StandardKey.Undo, self, self.undo).setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        QShortcut(QKeySequence.StandardKey.Redo, self, self.redo).setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self.grid_btn.toggled.connect(self._grid_changed)
        self.snap_btn.toggled.connect(lambda v: setattr(self.canvas, "snap", v))
        self.grid_size.currentIndexChanged.connect(self._grid_changed)
        self.live_btn.toggled.connect(self._live_toggled)
        self.layers.currentRowChanged.connect(self._on_layer_row)
        self.up_btn.clicked.connect(lambda: self.move_layer(1))
        self.down_btn.clicked.connect(lambda: self.move_layer(-1))
        self.dup_btn.clicked.connect(self.duplicate)
        self.del_btn.clicked.connect(self.delete)
        self.profile_combo.activated.connect(self._profile_chosen)
        self.save_as_btn.clicked.connect(self._ask_save_as)
        self.rename_btn.clicked.connect(self._ask_rename)
        self.delete_profile_btn.clicked.connect(self._ask_delete_profile)
        self.reset_btn.clicked.connect(self._reset_layout)
        self.export_btn.clicked.connect(self._export)
        self.import_btn.clicked.connect(self._import)
        for s in (self.f_x, self.f_y, self.f_w, self.f_h):
            s.valueChanged.connect(self._geometry_field)
        for s, attr in ((self.f_rot, "rotation"), (self.f_opacity, "opacity"), (self.f_radius, "border_radius"),
                        (self.f_font, "font_size")):
            s.valueChanged.connect(lambda v, a=attr: self._prop(a, float(v)))
        self.f_name.editingFinished.connect(lambda: self._prop("title", self.f_name.text()))
        self.f_text.editingFinished.connect(lambda: self._prop("text", self.f_text.text()))
        self.f_align.changed.connect(lambda k: self._prop("align", k))
        self.f_visible.toggled.connect(lambda v: self._prop("visible", bool(v)))
        self.f_fill.clicked.connect(lambda: self._pick_color("color"))
        self.f_text_color.clicked.connect(lambda: self._pick_color("text_color"))
        self.f_nofill.toggled.connect(self._nofill)

    # -------------------------------------------------------------------- i18n
    def retranslate(self) -> None:
        self.mode_banner.setText(tr("dz.banner"))
        self.grid_btn.setText(tr("dz.grid"))
        self.snap_btn.setText(tr("dz.snap"))
        self.live_btn.setText(tr("dz.live_data"))
        self.undo_btn.setToolTip(tr("dz.undo"))
        self.redo_btn.setToolTip(tr("dz.redo"))
        self.save_as_btn.setText(tr("dz.save_as"))
        self.rename_btn.setText(tr("dz.rename"))
        self.delete_profile_btn.setText(tr("dz.delete_profile"))
        self.reset_btn.setText(tr("dz.reset"))
        self.export_btn.setText(tr("dz.export"))
        self.import_btn.setText(tr("dz.import"))
        self.live_device.setText(tr("dz.live_device"))
        self.live_device.setToolTip(tr("dz.live_disabled"))
        self.hint.setText(tr("dz.hint"))
        self.add_title.setText(tr("dz.add"))
        self.layers_title.setText(tr("dz.layers"))
        self.props_title.setText(tr("dz.props"))
        self.empty_note.setText(tr("dz.select_first"))
        for k, b in self.add_buttons.items():
            b.setText("+ " + tr(f"dz.kind.{k}"))
        for k, lab in self.form_labels.items():
            lab.setText(tr(f"dz.f.{k}"))
        self.f_align.set_labels({"left": tr("dz.al.left"), "center": tr("dz.al.center"), "right": tr("dz.al.right")})
        self.f_nofill.setText(tr("dz.nofill"))
        for b, k in ((self.up_btn, "dz.front"), (self.down_btn, "dz.back"), (self.dup_btn, "dz.duplicate"),
                     (self.del_btn, "dz.delete")):
            b.setToolTip(tr(k))
        self._refresh_layers()

    # -------------------------------------------------------------- public API
    def selected_index(self) -> int:
        return self.canvas.selected

    def add_element(self, kind: str, title: str | None = None, text: str = "") -> int:
        idx = self.doc.add(kind, title or tr(f"dz.kind.{kind}"))
        if idx < 0:
            self.ctx.notify.emit(tr("dz.limit", n=MAX_ELEMENTS))
            return -1
        if text:
            self.doc.update(idx, text=text)
        self.canvas.selected = idx
        self._after_structure_change()
        return idx

    def duplicate(self) -> None:
        i = self.canvas.selected
        n = self.doc.duplicate(i)
        if n >= 0:
            self.canvas.selected = n
            self._after_structure_change()

    def delete(self) -> None:
        i = self.canvas.selected
        if self.doc.remove(i):
            self.canvas.selected = min(i, len(self.doc.elements) - 1)
            self._after_structure_change()

    def move_layer(self, step: int) -> None:
        i = self.canvas.selected
        if i < 0:
            return
        self.canvas.selected = self.doc.move_layer(i, step)
        self._after_structure_change()

    def undo(self) -> None:
        if self.doc.undo():
            self._after_structure_change()

    def redo(self) -> None:
        if self.doc.redo():
            self._after_structure_change()

    # --------------------------------------------------------------- internals
    def _after_structure_change(self) -> None:
        self.canvas.rebuild()
        self._refresh_layers()
        self._refresh_props()
        self.undo_btn.setEnabled(self.doc.can_undo)
        self.redo_btn.setEnabled(self.doc.can_redo)
        self._schedule_save()

    def _schedule_save(self) -> None:
        self.undo_btn.setEnabled(self.doc.can_undo)
        self.redo_btn.setEnabled(self.doc.can_redo)
        self._save_timer.start()

    def flush(self) -> None:
        self._save_timer.stop()
        self.profiles[self.active] = self.doc.snapshot()
        self.ctx.store.setValue("designer/profiles", dump_profiles(self.profiles))
        self.ctx.store.setValue("designer/active", self.active)
        self.ctx.store.sync()

    def _key_action(self, action: str) -> None:
        if action.startswith("nudge:"):
            _, dx, dy = action.split(":")
            i = self.canvas.selected
            if i < 0:
                return
            self.doc.checkpoint()
            e = self.doc.elements[i]
            self.doc.update(i, x=e.x + int(dx), y=e.y + int(dy))
            self.canvas.sync(i)
            self._refresh_props()
            self._schedule_save()
        elif action == "delete":
            self.delete()
        elif action == "duplicate":
            self.duplicate()

    def _grid_changed(self, *_a) -> None:
        self.canvas.grid_on = self.grid_btn.isChecked()
        self.canvas.grid_size = int(self.grid_size.currentData() or 8)
        self.canvas.viewport().update()

    def _live_toggled(self, on: bool) -> None:
        self.live_data = on
        self.canvas.refresh_data()

    def _refresh_layers(self) -> None:
        self.layers.blockSignals(True)
        self.layers.clear()
        for i in range(len(self.doc.elements) - 1, -1, -1):      # front first
            e = self.doc.elements[i]
            kind_name = tr('dz.kind.' + e.kind) if e.kind in DEVICE_WIDGET_KINDS else e.kind
            label = e.title if e.title.strip().lower() == kind_name.lower() else f"{e.title}  ·  {kind_name}"
            if not e.visible:
                label = "◌ " + label
            self.layers.addItem(label)
            if i == self.canvas.selected:
                self.layers.setCurrentRow(self.layers.count() - 1)
        self.layers.blockSignals(False)

    def _on_layer_row(self, row: int) -> None:
        if row < 0:
            return
        idx = len(self.doc.elements) - 1 - row
        self.canvas.select(idx)

    def _on_canvas_select(self, index: int) -> None:
        self._refresh_layers()
        self._refresh_props()

    def _on_geometry(self, index: int) -> None:
        self._refresh_props()

    def _refresh_props(self) -> None:
        i = self.canvas.selected
        has = 0 <= i < len(self.doc.elements)
        self.props.setVisible(has)
        self.empty_note.setVisible(not has)
        for b in (self.up_btn, self.down_btn, self.dup_btn, self.del_btn):
            b.setEnabled(has)
        if not has:
            return
        e = self.doc.elements[i]
        self._loading = True
        self.f_kind.setText(tr(f"dz.kind.{e.kind}") if e.kind in DEVICE_WIDGET_KINDS else e.kind)
        self.f_name.setText(e.title)
        self.f_text.setText(e.text)
        for s, v in ((self.f_x, e.x), (self.f_y, e.y), (self.f_w, e.width), (self.f_h, e.height),
                     (self.f_rot, e.rotation), (self.f_opacity, e.opacity), (self.f_radius, e.border_radius),
                     (self.f_font, e.font_size)):
            s.setValue(int(round(v)))
        self.f_align.set_current(e.align)
        self.f_fill.setStyleSheet(swatch_css(e.color))
        self.f_text_color.setStyleSheet(swatch_css(e.text_color))
        self.f_nofill.setChecked(QColor(e.color).alpha() == 0)
        self.f_visible.setChecked(e.visible)
        self._loading = False

    def _prop(self, attr: str, value) -> None:
        i = self.canvas.selected
        if self._loading or not 0 <= i < len(self.doc.elements):
            return
        if getattr(self.doc.elements[i], attr) == value:
            return
        self.doc.checkpoint()
        self.doc.update(i, **{attr: value})
        self.canvas.sync(i)
        if attr in ("title", "visible"):
            self._refresh_layers()
        self._schedule_save()
        if attr in ("rotation",):
            self._refresh_props()

    def _geometry_field(self, _v) -> None:
        i = self.canvas.selected
        if self._loading or not 0 <= i < len(self.doc.elements):
            return
        self.doc.checkpoint()
        self.doc.update(i, x=self.f_x.value(), y=self.f_y.value(), width=self.f_w.value(), height=self.f_h.value())
        self.canvas.sync(i)
        self._refresh_props()
        self._schedule_save()

    def _pick_color(self, attr: str) -> None:
        i = self.canvas.selected
        if i < 0:
            return
        cur = QColor(getattr(self.doc.elements[i], attr))
        col = QColorDialog.getColor(cur, self, tr("dz.pick_color"))
        if col.isValid():
            self.set_color(attr, col.name())

    def set_color(self, attr: str, hex_color: str) -> None:
        self._prop(attr, hex_color)
        self._refresh_props()

    def _nofill(self, on: bool) -> None:
        if self._loading or self.canvas.selected < 0:
            return
        cur = QColor(self.doc.elements[self.canvas.selected].color)
        if on:
            self.set_color("color", "#00000000")
        elif cur.alpha() == 0:
            self.set_color("color", "#2c8eac")

    # ---- profiles ------------------------------------------------------------
    def _reload_profile_combo(self) -> None:
        self.profile_combo.blockSignals(True)
        self.profile_combo.clear()
        for name in self.profiles:
            self.profile_combo.addItem(name, name)
        self.profile_combo.setCurrentIndex(max(0, self.profile_combo.findData(self.active)))
        self.profile_combo.blockSignals(False)
        self.delete_profile_btn.setEnabled(len(self.profiles) > 1)

    def switch_profile(self, name: str) -> None:
        if name not in self.profiles or name == self.active:
            return
        self.flush()
        self.active = name
        self.doc = LayoutDocument(parse_layout(self.profiles[name]))
        self.canvas.doc = self.doc
        self.canvas.selected = -1
        self._after_structure_change()
        self.ctx.store.setValue("designer/active", name)

    def save_profile_as(self, name: str) -> bool:
        name = name.strip()[:40]
        if not name:
            return False
        self.flush()
        self.profiles[name] = self.doc.snapshot()
        self.active = name
        self._reload_profile_combo()
        self.flush()
        return True

    def rename_profile(self, name: str) -> bool:
        name = name.strip()[:40]
        if not name or name in self.profiles:
            return False
        self.flush()
        self.profiles = {(name if k == self.active else k): v for k, v in self.profiles.items()}
        self.active = name
        self._reload_profile_combo()
        self.flush()
        return True

    def delete_profile(self) -> bool:
        if len(self.profiles) <= 1:
            return False
        del self.profiles[self.active]
        self.active = next(iter(self.profiles))
        self.doc = LayoutDocument(parse_layout(self.profiles[self.active]))
        self.canvas.doc = self.doc
        self.canvas.selected = -1
        self._reload_profile_combo()
        self._after_structure_change()
        self.flush()
        return True

    def _profile_chosen(self, _i: int) -> None:
        self.switch_profile(self.profile_combo.currentData())

    def _ask_save_as(self) -> None:
        name, ok = QInputDialog.getText(self, tr("dz.save_as"), tr("dz.profile_name"))
        if ok:
            self.save_profile_as(name)

    def _ask_rename(self) -> None:
        name, ok = QInputDialog.getText(self, tr("dz.rename"), tr("dz.profile_name"), text=self.active)
        if ok and not self.rename_profile(name):
            self.ctx.notify.emit(tr("dz.name_taken"))

    def _ask_delete_profile(self) -> None:
        if QMessageBox.question(self, tr("dz.delete_profile"), tr("dz.confirm_delete", name=self.active)) == QMessageBox.StandardButton.Yes:
            self.delete_profile()

    def _reset_layout(self) -> None:
        self.doc.checkpoint()
        self.doc.elements = default_device_layout()
        self.canvas.selected = -1
        self._after_structure_change()

    def _export(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, tr("dz.export"), f"{self.active}.json", "JSON (*.json)")
        if path:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(self.doc.snapshot())

    def _import(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, tr("dz.import"), "", "JSON (*.json)")
        if not path:
            return
        try:
            with open(path, encoding="utf-8") as fh:
                els = parse_layout(fh.read())
        except OSError:
            els = []
        if not els:
            self.ctx.notify.emit(tr("dz.bad_file"))
            return
        self.doc.checkpoint()
        self.doc.elements = els
        self.canvas.selected = -1
        self._after_structure_change()

    # ---- context hooks -----------------------------------------------------------
    def on_state(self) -> None:
        if self.live_data:
            self.canvas.refresh_data()

    def on_cover(self) -> None:
        self.canvas.refresh_data()

    def on_activate(self) -> None:
        self.canvas.setFocus()

    def shutdown(self) -> None:
        self.flush()
