"""Cover artwork helpers: placeholder cover, real image blur, palette extraction.

AHPC v1 does not transfer album art yet, so the player shows a deterministic
*placeholder* cover (clearly labelled in the UI). The blur / palette code is real
and is used for placeholder covers and for any image the user loads manually.
"""
from __future__ import annotations

import colorsys
import hashlib

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (QColor, QImage, QLinearGradient, QPainter, QPainterPath,
                           QRadialGradient)

DEFAULT_PALETTE = (QColor("#1a8fb8"), QColor("#3a4fb0"), QColor("#13b8a6"))


def _seed_hues(seed: str) -> tuple[float, float, float]:
    digest = hashlib.sha256(seed.encode("utf-8")).digest()
    h1 = digest[0] / 255.0
    h2 = (h1 + 0.12 + digest[1] / 255.0 * 0.30) % 1.0
    h3 = (h1 + 0.55 + digest[2] / 255.0 * 0.25) % 1.0
    return h1, h2, h3


def placeholder_cover(seed: str, size: int = 512) -> QImage:
    """Deterministic abstract cover generated from the track identity."""
    h1, h2, h3 = _seed_hues(seed or "audio-hub")
    img = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

    def col(h, s, v, a=255):
        r, g, b = colorsys.hsv_to_rgb(h, s, v)
        return QColor(int(r * 255), int(g * 255), int(b * 255), a)

    base = QLinearGradient(0, 0, size, size)
    base.setColorAt(0, col(h1, 0.70, 0.55))
    base.setColorAt(1, col(h2, 0.80, 0.22))
    p.fillRect(QRectF(0, 0, size, size), base)
    for (cx, cy, r, h, a) in ((0.25, 0.28, 0.52, h3, 170), (0.80, 0.78, 0.60, h2, 150),
                              (0.72, 0.18, 0.30, h1, 120)):
        g = QRadialGradient(QPointF(cx * size, cy * size), r * size)
        g.setColorAt(0, col(h, 0.55, 0.95, a))
        g.setColorAt(1, col(h, 0.55, 0.95, 0))
        p.fillRect(QRectF(0, 0, size, size), g)
    # concentric "vinyl" rings
    p.setBrush(Qt.BrushStyle.NoBrush)
    for i in range(5):
        radius = size * (0.12 + 0.08 * i)
        p.setPen(QColor(255, 255, 255, 34 - i * 4))
        p.drawEllipse(QPointF(size * 0.5, size * 0.5), radius, radius)
    # music note glyph
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(255, 255, 255, 215))
    s = size / 512.0
    p.drawEllipse(QRectF(190 * s, 330 * s, 78 * s, 60 * s))
    p.drawEllipse(QRectF(300 * s, 300 * s, 78 * s, 60 * s))
    p.drawRect(QRectF(250 * s, 160 * s, 18 * s, 205 * s))
    p.drawRect(QRectF(360 * s, 130 * s, 18 * s, 205 * s))
    path = QPainterPath()
    path.moveTo(250 * s, 160 * s)
    path.lineTo(378 * s, 128 * s)
    path.lineTo(378 * s, 190 * s)
    path.lineTo(250 * s, 222 * s)
    path.closeSubpath()
    p.drawPath(path)
    p.end()
    return img


def blur_image(image: QImage, strength: int) -> QImage:
    """Real image blur (separable down/up-sampling cascade). strength 0..100."""
    if image.isNull() or strength <= 0:
        return image
    factor = 1 + strength / 6.0                       # 1 .. ~17x reduction
    w = max(4, int(image.width() / factor))
    h = max(4, int(image.height() / factor))
    small = image.scaled(w, h, Qt.AspectRatioMode.IgnoreAspectRatio,
                         Qt.TransformationMode.SmoothTransformation)
    # second pass at half size softens block edges
    tiny = small.scaled(max(3, w // 2), max(3, h // 2), Qt.AspectRatioMode.IgnoreAspectRatio,
                        Qt.TransformationMode.SmoothTransformation)
    return tiny.scaled(image.width(), image.height(), Qt.AspectRatioMode.IgnoreAspectRatio,
                       Qt.TransformationMode.SmoothTransformation)


def extract_palette(image: QImage, count: int = 3) -> list[QColor]:
    """Dominant, vivid colours of an image (hue-bucket histogram)."""
    if image.isNull():
        return list(DEFAULT_PALETTE)[:count]
    small = image.scaled(40, 40, Qt.AspectRatioMode.IgnoreAspectRatio,
                         Qt.TransformationMode.SmoothTransformation).convertToFormat(
        QImage.Format.Format_ARGB32)
    buckets: dict[int, list[float]] = {}
    for y in range(small.height()):
        for x in range(small.width()):
            c = small.pixelColor(x, y)
            if c.alpha() < 40:
                continue
            h, s, v, _ = c.getHsvF()
            if h < 0 or s < 0.18 or v < 0.15:
                continue
            weight = s * v
            b = buckets.setdefault(int(h * 12) % 12, [0.0, 0.0, 0.0, 0.0])
            b[0] += weight
            b[1] += h * weight
            b[2] += s * weight
            b[3] += v * weight
    ranked = sorted(buckets.values(), key=lambda b: -b[0])
    palette: list[QColor] = []
    for w, hs, ss, vs in ranked[:count]:
        palette.append(QColor.fromHsvF(min(1.0, hs / w), min(1.0, ss / w),
                                       max(0.45, min(1.0, vs / w))))
    for fallback in DEFAULT_PALETTE:
        if len(palette) >= count:
            break
        palette.append(QColor(fallback))
    return palette[:count]
