"""Painter for the 320×240 device preview (software simulation, not the firmware renderer)."""
from __future__ import annotations

import math

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QImage, QPainter, QPainterPath, QPen

from .design_model import LayoutElement

SAMPLE = {"title": "Track Title", "artist": "Artist Name", "progress": 0.42, "clock": "21:45",
          "volume": 65, "status": "BT CONNECTED", "hue": 198, "cover": QImage()}


def _flags(align: str) -> int:
    h = {"left": Qt.AlignmentFlag.AlignLeft, "right": Qt.AlignmentFlag.AlignRight}.get(align, Qt.AlignmentFlag.AlignHCenter)
    return int(h | Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignAbsolute)


def render_element(p: QPainter, el: LayoutElement, r: QRectF, data: dict) -> None:
    p.save()
    fill, tcol = QColor(el.color), QColor(el.text_color)
    rad = min(el.border_radius, r.height() / 2, r.width() / 2)

    def box(color=None):
        c = QColor(color or fill)
        if c.alpha() > 0:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(c)
            p.drawRoundedRect(r, rad, rad)

    def text(s: str, rect=None, bold=False):
        f = QFont()
        f.setFamilies(["Segoe UI", "DejaVu Sans", "Arial"])
        f.setPixelSize(int(el.font_size))
        f.setBold(bold)
        p.setFont(f)
        p.setPen(tcol)
        rr = (rect or r).adjusted(4, 0, -4, 0)
        p.drawText(rr, _flags(el.align), QFontMetrics(f).elidedText(s, Qt.TextElideMode.ElideRight, max(1, int(rr.width()))))

    k = el.kind
    if k == "cover":
        img: QImage = data.get("cover") or QImage()
        box()
        if not img.isNull():
            path = QPainterPath()
            path.addRoundedRect(r, rad, rad)
            p.setClipPath(path)
            side = min(img.width(), img.height())
            p.drawImage(r, img, QRectF((img.width() - side) / 2, (img.height() - side) / 2, side, side))
        else:
            text("♪", bold=True)
    elif k in ("title", "artist"):
        box()
        text(el.text or data.get(k, k), bold=(k == "title"))
    elif k == "progress":
        track = QColor(fill)
        track.setAlpha(60)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(track)
        p.drawRoundedRect(r, rad, rad)
        frac = max(0.0, min(1.0, float(data.get("progress", 0))))
        if frac > 0:
            p.setBrush(fill if fill.alpha() else QColor("#2aa9c9"))
            p.drawRoundedRect(QRectF(r.left(), r.top(), max(r.height(), r.width() * frac), r.height()), rad, rad)
    elif k == "clock":
        box()
        text(el.text or data.get("clock", "00:00"), bold=True)
    elif k == "volume":
        box()
        text(el.text or f"VOL {data.get('volume', 0)}", bold=True)
    elif k == "visualizer":
        n = max(6, int(r.width() / 6))
        bw = r.width() / n
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(fill if fill.alpha() else QColor("#2aa9c9"))
        for i in range(n):
            lvl = 0.25 + 0.75 * abs(math.sin(i * 0.9 + 1.3) * math.cos(i * 0.37))
            h = max(2.0, r.height() * lvl)
            p.drawRoundedRect(QRectF(r.left() + i * bw + 1, r.bottom() - h, max(1.0, bw - 2), h), 1.5, 1.5)
    elif k == "status":
        box()
        text(el.text or data.get("status", ""), bold=True)
    elif k == "rgb":
        n = 8
        d = min(r.height(), r.width() / n) * 0.7
        gap = (r.width() - d * n) / max(1, n - 1)
        p.setPen(Qt.PenStyle.NoPen)
        for i in range(n):
            c = QColor.fromHsvF(((data.get("hue", 198) + i * 12) % 360) / 360.0, 0.85, 0.95)
            p.setBrush(c)
            p.drawEllipse(QRectF(r.left() + i * (d + gap), r.center().y() - d / 2, d, d))
    elif k == "shape":
        box()
    else:  # custom text
        box()
        text(el.text or el.title)
    p.restore()


def preview_data(ctx, live: bool) -> dict:
    d = dict(SAMPLE)
    d["cover"] = ctx.cover_image
    import time as _t
    d["clock"] = _t.strftime("%H:%M")
    s = ctx.state
    if live and ctx.connected:
        d["title"] = s.title or "—"
        d["artist"] = s.artist or ""
        d["progress"] = (s.position_ms / s.duration_ms) if s.duration_ms else 0.0
        d["volume"] = max(0, s.volume)
        d["status"] = "BT CONNECTED" if s.a2dp else "BT OFF"
        d["hue"] = s.rgb_hue
    return d
