from __future__ import annotations

import time

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QColorDialog, QComboBox, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QListWidget,
                               QListWidgetItem, QPushButton, QVBoxLayout, QWidget, QAbstractItemView)

from ..design_model import (COMPONENT_TYPES, CustomWidgetDef, parse_custom_widgets, serialize_custom_widgets)
from ..i18n import tr
from ..widgets_base import AlbumArt, GlassPanel, SectionCard, Visualizer
from .base import ElidedLabel, Page, scroll_page
from .common import Segmented

# (key, default target, device element kind)
PRESETS = (
    ("clock", "universal", "clock"),
    ("track", "universal", "title"),
    ("cover", "universal", "cover"),
    ("progress", "universal", "progress"),
    ("volume", "universal", "volume"),
    ("rgb", "universal", "rgb"),
    ("connection", "universal", "status"),
    ("visualizer", "universal", "visualizer"),
)


class LiveCard(GlassPanel):
    """A desktop widget card showing live app data."""

    def __init__(self, ctx, kind: str, custom: CustomWidgetDef | None = None, parent=None):
        super().__init__(parent, radius=18)
        self.ctx, self.kind, self.custom = ctx, kind, custom
        self.setMinimumSize(210, 120)
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(16, 14, 16, 14)
        self.lay.setSpacing(4)
        self.head = QLabel()
        self.head.setProperty("role", "kicker")
        self.lay.addWidget(self.head)
        self.main = ElidedLabel()
        self.main.setStyleSheet("font-size:22px; font-weight:700;")
        self.sub = ElidedLabel()
        self.sub.setProperty("role", "dim")
        self.art: AlbumArt | None = None
        self.vis: Visualizer | None = None
        self._custom_labels: list[tuple[dict, QWidget]] = []
        if kind == "cover":
            self.art = AlbumArt()
            self.art.setFixedSize(120, 120)
            self.lay.addWidget(self.art, 0, Qt.AlignmentFlag.AlignHCenter)
        elif kind == "visualizer":
            self.vis = Visualizer(bars=32)
            self.vis.setMinimumHeight(60)
            self.vis.show_tag = False
            self.lay.addWidget(self.vis)
        elif kind == "custom" and custom is not None:
            self._build_custom()
        else:
            self.lay.addWidget(self.main)
            self.lay.addWidget(self.sub)
        self.refresh()

    def _build_custom(self) -> None:
        for comp in self.custom.components:
            t = comp["type"]
            if t == "text":
                w = QLabel(comp["text"] or "Text")
                w.setStyleSheet(f"font-size:16px; font-weight:600; color:{comp['color']};")
            elif t == "shape":
                w = QWidget()
                w.setFixedHeight(14)
                w.setStyleSheet(f"background:{QColor(comp['color']).name(QColor.NameFormat.HexArgb)}; border-radius:7px;")
            elif t == "image":
                w = AlbumArt()
                w.setFixedSize(84, 84)
                self.art = w
            elif t == "visualizer":
                w = Visualizer(bars=24)
                w.setMinimumHeight(44)
                w.show_tag = False
                self.vis = w
            else:                       # track / volume (live data)
                w = ElidedLabel()
                w.setStyleSheet(f"font-size:15px; color:{comp['color']};")
            self._custom_labels.append((comp, w))
            self.lay.addWidget(w)

    def refresh(self) -> None:
        s, c = self.ctx.state, self.ctx.connected
        k = self.kind
        self.head.setText(tr(f"ws.p.{k}") if k != "custom" else (self.custom.name if self.custom else "Custom"))
        if k == "clock":
            self.main.setText(time.strftime("%H:%M"))
            self.sub.setText(time.strftime("%A %d %B"))
        elif k == "track":
            self.main.setText((s.title or tr("player.nothing_playing")) if c else "Audio Hub")
            self.sub.setText(s.artist if c else tr("player.sub_disconnected"))
        elif k == "progress":
            if c and s.duration_ms:
                pct = int(100 * s.position_ms / s.duration_ms)
                self.main.setText(f"{pct}%")
                self.sub.setText(f"{s.position_ms // 60000}:{s.position_ms // 1000 % 60:02d} / {s.duration_ms // 60000}:{s.duration_ms // 1000 % 60:02d}")
            else:
                self.main.setText("—")
                self.sub.setText("")
        elif k == "volume":
            self.main.setText(str(s.volume) if c and s.volume >= 0 else "—")
            self.sub.setText("/ 150")
        elif k == "rgb":
            self.main.setText(tr("ws.on") if c and s.rgb_on else tr("ws.off"))
            self.sub.setText(f"Hue {s.rgb_hue}°" if c else "")
        elif k == "connection":
            self.main.setText(tr("status.connected") if c else tr("status.offline"))
            self.sub.setText(("A2DP ✓" if s.a2dp else "A2DP ✗") if c else "")
        elif k == "cover" and self.art:
            self.art.glow_color = self.ctx.palette[0]
            self.art.badge_text = tr({"online": "player.cover_online", "cache": "player.cover_cache",
                                      "manual": "player.cover_manual", "searching": "player.cover_searching",
                                      "not_found": "player.cover_not_found", "disabled": "player.cover_disabled"}
                                     .get(self.ctx.cover_status, "player.cover_placeholder"))
            self.art.set_image(self.ctx.cover_image, self.ctx.cover_is_placeholder, animate=False)
        if self.vis is not None:
            self.vis.set_playing(c and s.playback == 1)
            self.vis.set_colors(self.ctx.palette[0], self.ctx.palette[-1])
        for comp, w in self._custom_labels:
            if comp["type"] == "track" and isinstance(w, ElidedLabel):
                w.setText(f"{s.title} — {s.artist}" if c and s.title else tr("ws.no_track"))
            elif comp["type"] == "volume" and isinstance(w, ElidedLabel):
                w.setText(f"{tr('player.volume')}: {s.volume}" if c and s.volume >= 0 else tr("player.volume") + ": —")
        if self.art is not None and self.kind == "custom":
            self.art.glow_color = self.ctx.palette[0]
            self.art.badge_text = tr({"online": "player.cover_online", "cache": "player.cover_cache",
                                      "manual": "player.cover_manual", "searching": "player.cover_searching",
                                      "not_found": "player.cover_not_found", "disabled": "player.cover_disabled"}
                                     .get(self.ctx.cover_status, "player.cover_placeholder"))
            self.art.set_image(self.ctx.cover_image, self.ctx.cover_is_placeholder, animate=False)


class WidgetStudioPage(Page):
    key = "widgets"

    def __init__(self, ctx, parent=None):
        super().__init__(ctx, parent)
        self.board_items: list[dict] = self._load_board()
        self.customs: list[CustomWidgetDef] = parse_custom_widgets(ctx.store.value("widgets/custom"))
        self.draft = CustomWidgetDef("Custom Widget", "desktop", [])
        self.cards: list[LiveCard] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 0, 24, 12)
        root.setSpacing(10)
        self.tabs = Segmented(["library", "board", "creator"])
        tr_row = QHBoxLayout()
        tr_row.addWidget(self.tabs)
        tr_row.addStretch(1)
        root.addLayout(tr_row)
        self.banner = QLabel()
        self.banner.setProperty("role", "bannerInfo")
        self.banner.setWordWrap(True)
        root.addWidget(self.banner)
        from PySide6.QtWidgets import QStackedWidget
        self.stack = QStackedWidget()
        root.addWidget(self.stack, 1)
        self.stack.addWidget(self._build_library())
        self.stack.addWidget(self._build_board())
        self.stack.addWidget(self._build_creator())
        self.tabs.changed.connect(self._tab)
        self.tabs.set_current("library")

        self.timer = QTimer(self)
        self.timer.setInterval(1000)
        self.timer.timeout.connect(self._tick)
        self.timer.start()
        self.retranslate()
        self._render_board()
        self._render_saved()
        self._render_draft()

    # ------------------------------------------------------------------ tabs
    def _tab(self, key: str) -> None:
        self.stack.setCurrentIndex(("library", "board", "creator").index(key))

    def _build_library(self) -> QWidget:
        inner = QWidget()
        g = QGridLayout(inner)
        g.setContentsMargins(0, 0, 0, 0)
        g.setSpacing(12)
        self.lib_cards = []
        for i, (key, target, kind) in enumerate(PRESETS):
            card = SectionCard(soft=True)
            chip = QLabel()
            chip.setProperty("role", "chipAccent")
            desc = QLabel()
            desc.setProperty("role", "dim")
            desc.setWordWrap(True)
            btns = QHBoxLayout()
            add_d = QPushButton()
            add_v = QPushButton()
            add_d.clicked.connect(lambda _=False, k=key: self.add_to_board(k))
            add_v.clicked.connect(lambda _=False, kd=kind: self.add_to_device(kd))
            btns.addWidget(add_d)
            btns.addWidget(add_v)
            card.add(chip)
            card.add(desc)
            card.add(btns)
            self.lib_cards.append((key, target, card, chip, desc, add_d, add_v))
            g.addWidget(card, i // 2, i % 2)
        return scroll_page(inner, 980)

    def _build_board(self) -> QWidget:
        inner = QWidget()
        self.board_lay = QGridLayout(inner)
        self.board_lay.setContentsMargins(0, 0, 0, 0)
        self.board_lay.setSpacing(12)
        self.board_empty = QLabel()
        self.board_empty.setProperty("role", "dim")
        self.board_empty.setWordWrap(True)
        host = QWidget()
        hl = QVBoxLayout(host)
        hl.setContentsMargins(0, 0, 0, 0)
        hl.addWidget(self.board_empty)
        hl.addWidget(inner)
        hl.addStretch(1)
        return scroll_page(host, 1000)

    def _build_creator(self) -> QWidget:
        inner = QWidget()
        lay = QHBoxLayout(inner)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(14)
        left = SectionCard()
        self.c_left = left
        self.name_edit = QLineEdit()
        self.target_combo = QComboBox()
        for k in ("desktop", "device", "universal"):
            self.target_combo.addItem(k, k)
        left.add(self.name_edit)
        left.add(self.target_combo)
        self.comp_buttons: dict[str, QPushButton] = {}
        row = QGridLayout()
        for i, t in enumerate(COMPONENT_TYPES):
            b = QPushButton()
            b.setProperty("variant", "ghost")
            b.clicked.connect(lambda _=False, tt=t: self.add_component(tt))
            self.comp_buttons[t] = b
            row.addWidget(b, i // 3, i % 3)
        left.add(row)
        self.comp_list = QListWidget()
        self.comp_list.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.comp_list.setMinimumHeight(150)
        left.add(self.comp_list)
        self.comp_text = QLineEdit()
        left.add(self.comp_text)
        crow = QHBoxLayout()
        self.comp_color = QPushButton()
        self.comp_up = QPushButton("▲")
        self.comp_down = QPushButton("▼")
        self.comp_del = QPushButton()
        self.comp_del.setProperty("variant", "danger")
        for w in (self.comp_color, self.comp_up, self.comp_down, self.comp_del):
            crow.addWidget(w)
        left.add(crow)
        self.save_btn = QPushButton()
        self.save_btn.setProperty("variant", "primary")
        left.add(self.save_btn)
        lay.addWidget(left, 1)

        right = QVBoxLayout()
        self.c_prev = SectionCard()
        self.preview_host = QVBoxLayout()
        self.c_prev.add(self.preview_host)
        right.addWidget(self.c_prev)
        self.c_saved = SectionCard()
        self.saved_list = QListWidget()
        self.saved_list.setMinimumHeight(110)
        self.c_saved.add(self.saved_list)
        srow = QHBoxLayout()
        self.saved_board = QPushButton()
        self.saved_device = QPushButton()
        self.saved_delete = QPushButton()
        self.saved_delete.setProperty("variant", "danger")
        for w in (self.saved_board, self.saved_device, self.saved_delete):
            srow.addWidget(w)
        self.c_saved.add(srow)
        right.addWidget(self.c_saved)
        right.addStretch(1)
        lay.addLayout(right, 1)

        self.name_edit.textChanged.connect(self._draft_meta)
        self.target_combo.currentIndexChanged.connect(self._draft_meta)
        self.comp_list.currentRowChanged.connect(self._comp_selected)
        self.comp_list.model().rowsMoved.connect(self._rows_moved)
        self.comp_text.editingFinished.connect(self._comp_text_changed)
        self.comp_color.clicked.connect(self._comp_pick_color)
        self.comp_up.clicked.connect(lambda: self.move_component(-1))
        self.comp_down.clicked.connect(lambda: self.move_component(1))
        self.comp_del.clicked.connect(self.remove_component)
        self.save_btn.clicked.connect(self.save_draft)
        self.saved_board.clicked.connect(self._saved_to_board)
        self.saved_device.clicked.connect(self._saved_to_device)
        self.saved_delete.clicked.connect(self._saved_delete)
        return scroll_page(inner, 1100)

    # --------------------------------------------------------------- i18n
    def retranslate(self) -> None:
        self.tabs.set_labels({"library": tr("ws.tab.library"), "board": tr("ws.tab.board"), "creator": tr("ws.tab.creator")})
        self.banner.setText(tr("ws.banner"))
        for key, target, card, chip, desc, add_d, add_v in self.lib_cards:
            card.set_texts(tr(f"ws.p.{key}"))
            chip.setText(tr(f"ws.target.{target}"))
            desc.setText(tr(f"ws.d.{key}"))
            add_d.setText(tr("ws.add_board"))
            add_v.setText(tr("ws.add_device"))
        self.board_empty.setText(tr("ws.board_empty"))
        self.c_left.set_texts(tr("ws.creator"), tr("ws.creator.desc"))
        self.name_edit.setPlaceholderText(tr("ws.name"))
        self.comp_text.setPlaceholderText(tr("ws.comp_text"))
        for i, k in enumerate(("desktop", "device", "universal")):
            self.target_combo.setItemText(i, tr(f"ws.target.{k}"))
        for t, b in self.comp_buttons.items():
            b.setText("+ " + tr(f"ws.c.{t}"))
        self.comp_color.setText(tr("ws.color"))
        self.comp_del.setText(tr("ws.remove"))
        self.save_btn.setText(tr("ws.save"))
        self.c_prev.set_texts(tr("ws.preview"), tr("ws.preview.desc"))
        self.c_saved.set_texts(tr("ws.saved"))
        self.saved_board.setText(tr("ws.add_board"))
        self.saved_device.setText(tr("ws.add_device"))
        self.saved_delete.setText(tr("ws.remove"))
        self._refresh_comp_list()
        self._render_board()

    # ---------------------------------------------------------- desktop board
    def _load_board(self) -> list[dict]:
        import json
        try:
            data = json.loads(self.ctx.store.value("widgets/board") or "[]")
        except (TypeError, ValueError):
            data = []
        return [d for d in data if isinstance(d, dict) and isinstance(d.get("type"), str)][:24]

    def _save_board(self) -> None:
        import json
        self.ctx.store.setValue("widgets/board", json.dumps(self.board_items, ensure_ascii=False))
        self.ctx.store.sync()

    def add_to_board(self, kind: str, custom_name: str = "") -> None:
        if len(self.board_items) >= 24:
            return
        self.board_items.append({"type": kind, "name": custom_name})
        self._save_board()
        self._render_board()

    def remove_from_board(self, index: int) -> None:
        if 0 <= index < len(self.board_items):
            del self.board_items[index]
            self._save_board()
            self._render_board()

    def _render_board(self) -> None:
        for c in self.cards:
            self.board_lay.removeWidget(c)
            c.setParent(None)
            c.deleteLater()
        self.cards = []
        self.board_empty.setVisible(not self.board_items)
        for i, item in enumerate(self.board_items):
            custom = None
            if item["type"] == "custom":
                custom = next((d for d in self.customs if d.name == item.get("name")), None)
                if custom is None:
                    continue
            card = LiveCard(self.ctx, item["type"], custom)
            rm = QPushButton("✕", card)
            rm.setProperty("variant", "ghost")
            rm.setFixedSize(28, 28)
            rm.setToolTip(tr("ws.remove"))
            rm.clicked.connect(lambda _=False, idx=i: self.remove_from_board(idx))
            card.lay.insertWidget(0, rm, 0, Qt.AlignmentFlag.AlignRight)
            self.cards.append(card)
            self.board_lay.addWidget(card, i // 3, i % 3)

    def _tick(self) -> None:
        if self.isVisible():
            for c in self.cards:
                c.refresh()

    def on_state(self) -> None:
        for c in self.cards:
            c.refresh()

    def on_cover(self) -> None:
        for c in self.cards:
            c.refresh()

    def on_connection(self, connected: bool) -> None:
        self.on_state()

    def add_to_device(self, kind: str, title: str | None = None, text: str = "") -> None:
        designer = self.window().pages.get("designer") if self.window() is not self else None
        if designer is None:
            return
        designer.add_element(kind, title, text)
        self.ctx.notify.emit(tr("ws.added_device"))

    # ------------------------------------------------------------ custom creator
    def _draft_meta(self, *_a) -> None:
        self.draft.name = self.name_edit.text()
        self.draft.target = self.target_combo.currentData() or "desktop"
        if hasattr(self, "_preview"):
            self._render_draft()

    def add_component(self, ctype: str) -> None:
        self.draft.components.append({"type": ctype, "text": "", "color": "#2c8eac"})
        self._refresh_comp_list(select=len(self.draft.components) - 1)
        self._render_draft()

    def remove_component(self) -> None:
        r = self.comp_list.currentRow()
        if 0 <= r < len(self.draft.components):
            del self.draft.components[r]
            self._refresh_comp_list(select=min(r, len(self.draft.components) - 1))
            self._render_draft()

    def move_component(self, step: int) -> None:
        r = self.comp_list.currentRow()
        n = r + step
        if 0 <= r < len(self.draft.components) and 0 <= n < len(self.draft.components):
            comps = self.draft.components
            comps[r], comps[n] = comps[n], comps[r]
            self._refresh_comp_list(select=n)
            self._render_draft()

    def _rows_moved(self, _parent, start, _end, _dest, row) -> None:
        comps = self.draft.components
        if 0 <= start < len(comps):
            item = comps.pop(start)
            comps.insert(row - 1 if row > start else row, item)
            self._refresh_comp_list(select=row - 1 if row > start else row)
            self._render_draft()

    def _refresh_comp_list(self, select: int = -1) -> None:
        self.comp_list.blockSignals(True)
        self.comp_list.clear()
        for c in self.draft.components:
            label = tr(f"ws.c.{c['type']}") + (f" — {c['text']}" if c["text"] else "")
            self.comp_list.addItem(QListWidgetItem(label))
        if 0 <= select < self.comp_list.count():
            self.comp_list.setCurrentRow(select)
        self.comp_list.blockSignals(False)
        self._comp_selected(self.comp_list.currentRow())

    def _comp_selected(self, row: int) -> None:
        has = 0 <= row < len(self.draft.components)
        for w in (self.comp_text, self.comp_color, self.comp_up, self.comp_down, self.comp_del):
            w.setEnabled(has)
        if has:
            c = self.draft.components[row]
            self.comp_text.setText(c["text"])
            self.comp_text.setEnabled(c["type"] == "text")
            self.comp_color.setStyleSheet(f"border-left: 14px solid {c['color']};")

    def _comp_text_changed(self) -> None:
        r = self.comp_list.currentRow()
        if 0 <= r < len(self.draft.components):
            self.draft.components[r]["text"] = self.comp_text.text()[:64]
            self._refresh_comp_list(select=r)
            self._render_draft()

    def _comp_pick_color(self) -> None:
        r = self.comp_list.currentRow()
        if 0 <= r < len(self.draft.components):
            col = QColorDialog.getColor(QColor(self.draft.components[r]["color"]), self)
            if col.isValid():
                self.draft.components[r]["color"] = col.name()
                self._comp_selected(r)
                self._render_draft()

    def _render_draft(self) -> None:
        while self.preview_host.count():
            w = self.preview_host.takeAt(0).widget()
            if w:
                w.setParent(None)
                w.deleteLater()
        card = LiveCard(self.ctx, "custom", self.draft.normalized())
        self.preview_host.addWidget(card)
        self._preview = card

    def save_draft(self) -> bool:
        d = self.draft.normalized()
        if not d.components:
            self.ctx.notify.emit(tr("ws.need_components"))
            return False
        self.customs = [c for c in self.customs if c.name != d.name] + [d]
        self.ctx.store.setValue("widgets/custom", serialize_custom_widgets(self.customs))
        self.ctx.store.sync()
        self._render_saved()
        self.ctx.notify.emit(tr("ws.saved_ok"))
        return True

    def _render_saved(self) -> None:
        self.saved_list.clear()
        for d in self.customs:
            self.saved_list.addItem(f"{d.name}  ·  {tr('ws.target.' + d.target)}  ·  {len(d.components)}")

    def _current_saved(self) -> CustomWidgetDef | None:
        r = self.saved_list.currentRow()
        return self.customs[r] if 0 <= r < len(self.customs) else None

    def _saved_to_board(self) -> None:
        d = self._current_saved()
        if d and d.target in ("desktop", "universal"):
            self.add_to_board("custom", d.name)
        elif d:
            self.ctx.notify.emit(tr("ws.target_mismatch"))

    def _saved_to_device(self) -> None:
        d = self._current_saved()
        if d and d.target in ("device", "universal"):
            first_text = next((c["text"] for c in d.components if c["type"] == "text" and c["text"]), d.name)
            self.add_to_device("custom", d.name, first_text)
        elif d:
            self.ctx.notify.emit(tr("ws.target_mismatch"))

    def _saved_delete(self) -> None:
        r = self.saved_list.currentRow()
        if 0 <= r < len(self.customs):
            del self.customs[r]
            self.ctx.store.setValue("widgets/custom", serialize_custom_widgets(self.customs))
            self._render_saved()
