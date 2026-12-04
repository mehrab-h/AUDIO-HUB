"""Vector icons drawn with QPainter (no external assets, crisp at any DPI)."""
from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPolygonF


def _poly(*pts: float) -> QPolygonF:
    return QPolygonF([QPointF(pts[i], pts[i + 1]) for i in range(0, len(pts), 2)])


def draw_icon(p: QPainter, kind: str, rect: QRectF, color: QColor, width: float = 1.8) -> None:
    """Draw ``kind`` in ``rect`` (24×24 design grid)."""
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    side = min(rect.width(), rect.height())
    p.translate(rect.center().x() - side / 2, rect.center().y() - side / 2)
    p.scale(side / 24.0, side / 24.0)
    pen = QPen(color, width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    fill = QColor(color)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)

    def solid():
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(fill)

    k = kind
    if k == "play":
        solid(); p.drawPolygon(_poly(8, 5, 19.5, 12, 8, 19))
    elif k == "pause":
        solid(); p.drawRoundedRect(QRectF(6.5, 5, 4, 14), 1.2, 1.2); p.drawRoundedRect(QRectF(13.5, 5, 4, 14), 1.2, 1.2)
    elif k == "next":
        solid(); p.drawPolygon(_poly(5.5, 5.5, 15, 12, 5.5, 18.5)); p.drawRoundedRect(QRectF(16.5, 5.5, 2.6, 13), 1, 1)
    elif k == "prev":
        solid(); p.drawPolygon(_poly(18.5, 5.5, 9, 12, 18.5, 18.5)); p.drawRoundedRect(QRectF(4.9, 5.5, 2.6, 13), 1, 1)
    elif k == "ff":
        solid(); p.drawPolygon(_poly(3.5, 6, 11.5, 12, 3.5, 18)); p.drawPolygon(_poly(12, 6, 20.5, 12, 12, 18))
    elif k == "rw":
        solid(); p.drawPolygon(_poly(20.5, 6, 12.5, 12, 20.5, 18)); p.drawPolygon(_poly(12, 6, 3.5, 12, 12, 18))
    elif k in {"vol", "mute"}:
        solid(); p.drawPolygon(_poly(4, 9.5, 8, 9.5, 12.5, 5.5, 12.5, 18.5, 8, 14.5, 4, 14.5))
        p.setBrush(Qt.BrushStyle.NoBrush); p.setPen(pen)
        if k == "vol":
            p.drawArc(QRectF(10, 8, 7, 8), -50 * 16, 100 * 16)
            p.drawArc(QRectF(8.5, 4.5, 12, 15), -55 * 16, 110 * 16)
        else:
            p.drawLine(QPointF(15.5, 9.5), QPointF(21, 14.5)); p.drawLine(QPointF(21, 9.5), QPointF(15.5, 14.5))
    elif k == "refresh":
        p.drawArc(QRectF(5, 5, 14, 14), 40 * 16, 270 * 16)
        p.drawPolyline(_poly(15.5, 3.5, 19, 7.5, 14.5, 9))
    elif k == "plug":
        p.drawLine(QPointF(9, 3.5), QPointF(9, 8)); p.drawLine(QPointF(15, 3.5), QPointF(15, 8))
        p.drawRoundedRect(QRectF(6.5, 8, 11, 6), 2, 2); p.drawLine(QPointF(12, 14), QPointF(12, 20.5))
    elif k == "plus":
        p.drawLine(QPointF(12, 5), QPointF(12, 19)); p.drawLine(QPointF(5, 12), QPointF(19, 12))
    elif k == "trash":
        p.drawLine(QPointF(4.5, 7), QPointF(19.5, 7)); p.drawRoundedRect(QRectF(6.5, 7, 11, 13), 2, 2)
        p.drawLine(QPointF(9.5, 4), QPointF(14.5, 4)); p.drawLine(QPointF(10, 10.5), QPointF(10, 16.5)); p.drawLine(QPointF(14, 10.5), QPointF(14, 16.5))
    elif k == "copy":
        p.drawRoundedRect(QRectF(8.5, 8.5, 11, 11), 2, 2); p.drawRoundedRect(QRectF(4.5, 4.5, 11, 11), 2, 2)
    elif k in {"undo", "redo"}:
        if k == "redo":
            p.translate(24, 0); p.scale(-1, 1)
        p.drawArc(QRectF(5, 7, 14, 12), 0, 200 * 16)
        p.drawPolyline(_poly(9, 4.5, 5, 8.5, 9.5, 11))
    elif k == "up":
        p.drawPolyline(_poly(6, 14.5, 12, 8.5, 18, 14.5))
    elif k == "down":
        p.drawPolyline(_poly(6, 9.5, 12, 15.5, 18, 9.5))
    elif k == "eye":
        path = QPainterPath(); path.moveTo(3, 12); path.quadTo(12, 3.5, 21, 12); path.quadTo(12, 20.5, 3, 12); p.drawPath(path)
        p.drawEllipse(QPointF(12, 12), 2.8, 2.8)
    elif k == "eyeoff":
        path = QPainterPath(); path.moveTo(3, 12); path.quadTo(12, 3.5, 21, 12); path.quadTo(12, 20.5, 3, 12); p.drawPath(path)
        p.drawLine(QPointF(4.5, 19.5), QPointF(19.5, 4.5))
    elif k == "grid":
        for gx in (4.5, 12.5):
            for gy in (4.5, 12.5):
                p.drawRoundedRect(QRectF(gx, gy, 7, 7), 1.5, 1.5)
    elif k == "save":
        p.drawRoundedRect(QRectF(4.5, 4.5, 15, 15), 2, 2); p.drawRect(QRectF(8, 4.5, 8, 5)); p.drawRect(QRectF(8, 13.5, 8, 6))
    elif k == "check":
        p.drawPolyline(_poly(5, 12.5, 10, 17.5, 19, 7))
    elif k == "close":
        p.drawLine(QPointF(6, 6), QPointF(18, 18)); p.drawLine(QPointF(18, 6), QPointF(6, 18))
    # ---- navigation icons -------------------------------------------------
    elif k == "home":
        path = QPainterPath(); path.moveTo(4, 11.5); path.lineTo(12, 4.5); path.lineTo(20, 11.5); p.drawPath(path)
        p.drawPolyline(_poly(6.5, 10, 6.5, 19.5, 17.5, 19.5, 17.5, 10)); p.drawRect(QRectF(10, 14, 4, 5.5))
    elif k == "note":
        p.drawLine(QPointF(9, 17.5), QPointF(9, 5.5)); p.drawLine(QPointF(9, 5.5), QPointF(19, 3.8)); p.drawLine(QPointF(19, 3.8), QPointF(19, 15.8))
        solid(); p.drawEllipse(QPointF(6.8, 17.8), 2.8, 2.3); p.drawEllipse(QPointF(16.8, 16), 2.8, 2.3)
    elif k == "spark":
        path = QPainterPath(); path.moveTo(12, 3); path.quadTo(13, 11, 21, 12); path.quadTo(13, 13, 12, 21); path.quadTo(11, 13, 3, 12); path.quadTo(11, 11, 12, 3); p.drawPath(path)
    elif k == "screen":
        p.drawRoundedRect(QRectF(3.5, 5, 17, 11.5), 2, 2); p.drawLine(QPointF(9, 20), QPointF(15, 20)); p.drawLine(QPointF(12, 16.5), QPointF(12, 20))
        p.drawLine(QPointF(7, 10), QPointF(12, 10)); p.drawLine(QPointF(7, 13), QPointF(10, 13))
    elif k == "widgets":
        p.drawRoundedRect(QRectF(4, 4, 7, 7), 1.6, 1.6); p.drawRoundedRect(QRectF(13, 4, 7, 7), 3.5, 3.5)
        p.drawRoundedRect(QRectF(4, 13, 7, 7), 1.6, 1.6); p.drawPolygon(_poly(16.5, 13, 20, 20, 13, 20))
    elif k == "desktop":
        p.drawRoundedRect(QRectF(3, 4.5, 18, 12), 2, 2); p.drawLine(QPointF(8.5, 20), QPointF(15.5, 20)); p.drawLine(QPointF(12, 16.5), QPointF(12, 20))
    elif k == "chip":
        p.drawRoundedRect(QRectF(7, 7, 10, 10), 1.8, 1.8)
        for t in (9.5, 14.5):
            p.drawLine(QPointF(t, 3.5), QPointF(t, 7)); p.drawLine(QPointF(t, 17), QPointF(t, 20.5))
            p.drawLine(QPointF(3.5, t), QPointF(7, t)); p.drawLine(QPointF(17, t), QPointF(20.5, t))
    elif k == "pulse":
        p.drawPolyline(_poly(3, 12, 8, 12, 10.5, 5.5, 13.5, 18.5, 16, 12, 21, 12))
    elif k == "gear":
        p.drawEllipse(QPointF(12, 12), 3.2, 3.2)
        for i in range(8):
            a = i * math.pi / 4
            p.drawLine(QPointF(12 + 6.3 * math.cos(a), 12 + 6.3 * math.sin(a)),
                       QPointF(12 + 8.6 * math.cos(a), 12 + 8.6 * math.sin(a)))
        p.drawEllipse(QPointF(12, 12), 6.3, 6.3)
    elif k == "menu":
        for y in (7, 12, 17):
            p.drawLine(QPointF(5, y), QPointF(19, y))
    elif k == "bt":
        p.drawPolyline(_poly(7, 8, 17, 16, 12, 20.5, 12, 3.5, 17, 8, 7, 16))
    p.restore()
