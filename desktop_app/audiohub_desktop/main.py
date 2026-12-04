from __future__ import annotations

import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from . import APP_NAME, i18n
from .i18n_strings import register_all
from .theme import app_font, build_qss
from .window import MainWindow


def _arrow_icon() -> str:
    import os, tempfile
    from PySide6.QtCore import QPointF
    from PySide6.QtGui import QColor, QPainter, QPen, QPixmap
    pm = QPixmap(24, 24)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setPen(QPen(QColor("#a3b6cc"), 2.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.drawPolyline([QPointF(6, 9), QPointF(12, 15), QPointF(18, 9)])
    p.end()
    path = os.path.join(tempfile.gettempdir(), "audiohub_chevron.png")
    pm.save(path, "PNG")
    return path.replace("\\", "/")


def create_app(argv=None) -> QApplication:
    app = QApplication.instance() or QApplication(argv or sys.argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName("Audio Hub")
    app.setStyle("Fusion")
    app.setFont(app_font(10))
    app.setStyleSheet(build_qss(_arrow_icon()))
    register_all()
    return app


def main() -> int:
    app = create_app()
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
