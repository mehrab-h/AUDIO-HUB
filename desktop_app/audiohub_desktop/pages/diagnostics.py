from __future__ import annotations

import time

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QGuiApplication
from PySide6.QtWidgets import (QComboBox, QFileDialog, QHBoxLayout, QPlainTextEdit, QPushButton, QTableWidget,
                               QTableWidgetItem, QVBoxLayout, QWidget, QHeaderView)

from ..i18n import tr
from ..protocol import command_get, command_ping
from ..widgets_base import SectionCard
from .base import Page


class DiagnosticsPage(Page):
    key = "diagnostics"
    MAX_LINES = 1500

    def __init__(self, ctx, parent=None):
        super().__init__(ctx, parent)
        self.lines: list[tuple[str, str]] = []
        self.paused = False
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 4, 24, 20)
        lay.setSpacing(12)
        bar = QHBoxLayout()
        bar.setSpacing(8)
        self.ping = QPushButton()
        self.get = QPushButton()
        self.pause = QPushButton()
        self.pause.setCheckable(True)
        self.clear = QPushButton()
        self.copy = QPushButton()
        self.save = QPushButton()
        self.filter = QComboBox()
        for k in ("all", "traffic", "log", "err"):
            self.filter.addItem(k, k)
        for w in (self.ping, self.get, self.pause, self.clear, self.copy, self.save):
            bar.addWidget(w)
        bar.addStretch(1)
        bar.addWidget(self.filter)
        lay.addLayout(bar)

        self.view = QPlainTextEdit()
        self.view.setReadOnly(True)
        self.view.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        mono = QFont("Consolas")
        mono.setStyleHint(QFont.StyleHint.Monospace)
        mono.setPointSize(10)
        self.view.setFont(mono)
        self.view.setMaximumBlockCount(self.MAX_LINES)
        lay.addWidget(self.view, 3)

        self.card = SectionCard()
        self.table = QTableWidget(0, 2)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.table.setMinimumHeight(150)
        self.card.add(self.table)
        lay.addWidget(self.card, 2)

        self.ping.clicked.connect(lambda: self.ctx.send(command_ping()))
        self.get.clicked.connect(lambda: self.ctx.send(command_get()))
        self.pause.toggled.connect(lambda v: setattr(self, "paused", v))
        self.clear.clicked.connect(self._clear)
        self.copy.clicked.connect(lambda: QGuiApplication.clipboard().setText(self.view.toPlainText()))
        self.save.clicked.connect(self._save)
        self.filter.currentIndexChanged.connect(self._rebuild)
        ctx.log_message.connect(self.add_line)
        self.retranslate()

    def retranslate(self) -> None:
        self.ping.setText("PING")
        self.get.setText("GET")
        self.pause.setText(tr("dg.pause"))
        self.clear.setText(tr("dg.clear"))
        self.copy.setText(tr("dg.copy"))
        self.save.setText(tr("dg.save"))
        for i, k in enumerate(("all", "traffic", "log", "err")):
            self.filter.setItemText(i, tr(f"dg.f.{k}"))
        self.card.set_texts(tr("dg.state"))
        self.table.setHorizontalHeaderLabels([tr("dg.field"), tr("dg.value")])

    def _kind(self, text: str) -> str:
        head = text[:3]
        return "traffic" if head in ("TX ", "RX ") else "err" if head == "ERR" else "log"

    def _visible(self, kind: str) -> bool:
        f = self.filter.currentData()
        return f == "all" or f == kind

    def add_line(self, text: str) -> None:
        if self.paused:
            return
        stamp = time.strftime("%H:%M:%S") + f".{int(time.time() * 1000) % 1000:03d}"
        full = f"{stamp}  {text}"
        self.lines.append((self._kind(text), full))
        del self.lines[:-self.MAX_LINES]
        if self._visible(self._kind(text)):
            self.view.appendPlainText(full)

    def _rebuild(self) -> None:
        self.view.setPlainText("\n".join(t for k, t in self.lines if self._visible(k)))

    def _clear(self) -> None:
        self.lines.clear()
        self.view.clear()

    def _save(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, tr("dg.save"), "audiohub-log.txt", "Text (*.txt)")
        if path:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("\n".join(t for _k, t in self.lines))

    def on_state(self) -> None:
        extra = {k: v for k, v in self.ctx.state.extra.items() if not k.endswith("_hex")}
        extra.update({k.replace("_hex", ""): v for k, v in self.ctx.state.extra.items() if k.endswith("_hex")} and
                     {"title": self.ctx.state.title, "artist": self.ctx.state.artist, "album": self.ctx.state.album})
        self.table.setRowCount(len(extra))
        for r, (k, v) in enumerate(extra.items()):
            self.table.setItem(r, 0, QTableWidgetItem(k))
            self.table.setItem(r, 1, QTableWidgetItem(str(v)))
