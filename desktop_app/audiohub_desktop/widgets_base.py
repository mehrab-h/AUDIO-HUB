"""Custom-painted widgets: glass panels, buttons, seek bar, cover, visualizer, ambient background."""
from __future__ import annotations

import math
import random
import time

from PySide6.QtCore import (QEasingCurve, QPoint, QPointF, QRect, QRectF, QSize, Qt, QTimer, QVariantAnimation, Signal)
from PySide6.QtGui import (QBrush, QColor, QFont, QFontMetrics, QImage, QLinearGradient, QPainter,
                           QPainterPath, QPen, QPixmap, QRadialGradient)
from PySide6.QtWidgets import (QAbstractButton, QFrame, QHBoxLayout, QLabel, QLayout, QSizePolicy, QVBoxLayout,
                               QWidget)

from . import refraction, theme
from .artwork import DEFAULT_PALETTE, blur_image, placeholder_cover
from .glass import glass
from .icons import draw_icon


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _qcolor(hex_or_color, alpha: float | None = None) -> QColor:
    c = QColor(hex_or_color)
    if alpha is not None:
        c.setAlphaF(max(0.0, min(1.0, alpha)))
    return c


def _glass_shape_path(rect: QRectF, radius: float, corner_shape: str) -> QPainterPath:
    """Build the same rounded/super-elliptic silhouette used by the refraction edge."""
    path = QPainterPath()
    r = max(0.0, min(float(radius), rect.width() / 2.0, rect.height() / 2.0))
    if corner_shape != "squircle" or r < 1.0:
        path.addRoundedRect(rect, r, r)
        return path

    left, top, right, bottom = rect.left(), rect.top(), rect.right(), rect.bottom()
    # p=4 superellipse (the CSS-style squircle profile used by Glisse).
    exponent = 0.5  # 2 / p
    steps = max(10, min(28, int(r / 1.4)))

    def point(cx: float, cy: float, angle: float) -> QPointF:
        c, sn = math.cos(angle), math.sin(angle)
        x = math.copysign(abs(c) ** exponent, c) if c else 0.0
        y = math.copysign(abs(sn) ** exponent, sn) if sn else 0.0
        return QPointF(cx + r * x, cy + r * y)

    path.moveTo(left + r, top)
    path.lineTo(right - r, top)
    corners = (
        (right - r, top + r, -math.pi / 2, 0),
        (right - r, bottom - r, 0, math.pi / 2),
        (left + r, bottom - r, math.pi / 2, math.pi),
        (left + r, top + r, math.pi, 3 * math.pi / 2),
    )
    for cx, cy, start, end in corners:
        for i in range(1, steps + 1):
            path.lineTo(point(cx, cy, start + (end - start) * i / steps))
        if end < math.pi / 2:
            path.lineTo(right, bottom - r)
        elif end < math.pi:
            path.lineTo(left + r, bottom)
        elif end < 3 * math.pi / 2:
            path.lineTo(left, top + r)
    path.closeSubpath()
    return path


# --------------------------------------------------------------------------- #
# Glass panel
# --------------------------------------------------------------------------- #
class GlassPanel(QFrame):
    """Translucent layered surface: tint, vertical sheen, specular rim, soft edge."""

    def __init__(self, parent=None, radius: float = 20, soft: bool = False,
                 variant: str | None = None, interactive: bool = False):
        super().__init__(parent)
        self.radius = radius
        self.soft = soft
        self.variant = variant
        self.interactive = bool(interactive)
        self._glass_hover = 0.0
        self._frost_cache = None
        self.accent: QColor | None = None
        self.refractive = not soft           # Glisse bevel refraction (see refraction.py)
        self._band: tuple | None = None      # (params key, glass QImage, rim QImage, backdrop version)
        self._band_timer = QTimer(self)
        self._band_timer.setSingleShot(True)
        self._band_timer.setInterval(90)
        self._band_timer.timeout.connect(self._rebuild_band)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, False)
        glass.changed.connect(self._on_glass_changed)
        glass.backdrop_changed.connect(self._schedule_band)

    def set_accent(self, color: QColor | None) -> None:
        self.accent = color
        self.update()

    # -- refraction ----------------------------------------------------------
    def _on_glass_changed(self) -> None:
        self._band = None
        self._frost_cache = None
        self._schedule_band()
        self.update()

    def _refraction_params(self) -> "refraction.Params":
        dpr = float(self.devicePixelRatioF())
        return refraction.Params(round(self.width() * dpr), round(self.height() * dpr), self.radius * dpr, dpr,
                                 glass.bend_strength, glass.dispersion_amount, glass.depth_share,
                                 glass.zoom_factor, glass.corner_shape)

    def _refraction_wanted(self) -> bool:
        bd = glass.backdrop
        return bool(self.refractive and glass.refraction and glass.bend_strength > 0.01 and bd is not None
                    and bd.array is not None and self.width() >= 24 and self.height() >= 24)

    def _schedule_band(self) -> None:
        if self._refraction_wanted() and self.isVisible():
            self._band_timer.start()

    def _rebuild_band(self) -> None:
        if not self._refraction_wanted() or not self.isVisible():
            return
        bd = glass.backdrop
        origin = bd.origin_of(self)
        if origin is None:
            return
        params = self._refraction_params()
        band = refraction.build_band(params)
        if band is None:
            return
        glass_rgba, rim_rgba = refraction.render(
            band, bd.array, origin, glass.highlight / 100.0, rim_shine=glass.rim_shine / 100.0)
        h, w = glass_rgba.shape[:2]
        imgs = []
        for arr in (glass_rgba, rim_rgba):
            img = QImage(arr.data, w, h, w * 4, QImage.Format.Format_RGBA8888_Premultiplied).copy()
            img.setDevicePixelRatio(params.density)
            imgs.append(img)
        self._band = (params.key(), imgs[0], imgs[1], bd.version)
        self.update()

    def _current_band(self):
        if self._band is None or not self._refraction_wanted():
            return None
        return self._band if self._band[0] == self._refraction_params().key() else None

    def enterEvent(self, e):  # noqa: N802
        if self.interactive and glass.motion:
            self._glass_hover = 1.0
            self.update()
        super().enterEvent(e)

    def leaveEvent(self, e):  # noqa: N802
        if self.interactive:
            self._glass_hover = 0.0
            self.update()
        super().leaveEvent(e)

    def showEvent(self, e):  # noqa: N802
        super().showEvent(e)
        self._schedule_band()

    def resizeEvent(self, e):  # noqa: N802
        super().resizeEvent(e)
        self._schedule_band()

    def moveEvent(self, e):  # noqa: N802
        super().moveEvent(e)
        self._schedule_band()

    def _backdrop_image(self) -> QImage | None:
        bd = glass.backdrop
        if bd is None or bd.array is None:
            return None
        origin = bd.origin_of(self)
        if origin is None:
            return None
        dpr = float(self.devicePixelRatioF())
        w, h = max(1, round(self.width() * dpr)), max(1, round(self.height() * dpr))
        x0, y0 = int(round(origin[0])), int(round(origin[1]))
        x1, y1 = x0 + w, y0 + h
        arr = bd.array
        if x0 < 0 or y0 < 0 or x1 > arr.shape[1] or y1 > arr.shape[0]:
            return None
        variant = self.variant or glass.variant
        cache_key = (bd.version, w, h, x0, y0, variant, dpr)
        if self._frost_cache is not None and self._frost_cache[0] == cache_key:
            return self._frost_cache[1]
        import numpy as np
        crop = np.ascontiguousarray(np.clip(arr[y0:y1, x0:x1, :3] * 255.0 + 0.5, 0, 255).astype(np.uint8))
        image = QImage(crop.data, w, h, w * 3, QImage.Format.Format_RGB888).copy()
        if variant != "clear" and glass.blur > 0:
            image = blur_image(image, glass.blur)
        image.setDevicePixelRatio(dpr)
        self._frost_cache = (cache_key, image)
        return image

    def paintEvent(self, _event):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        clear = glass.transparency / 100.0
        hl = glass.highlight / 100.0
        k = 0.55 if self.soft else 1.0
        path = _glass_shape_path(r, self.radius, glass.corner_shape)

        band = self._current_band()
        backdrop_image = self._backdrop_image()
        if backdrop_image is not None:
            p.save()
            p.setClipPath(path)
            p.drawImage(QRectF(0, 0, self.width(), self.height()), backdrop_image)
            p.restore()
        if band is not None:   # Glisse bevel: bend the backdrop through the rim before tinting it
            p.drawImage(QPointF(0, 0), band[1])
        # Regular glass frosts the picture and favours legibility; clear glass reveals it.
        variant = self.variant or glass.variant
        if variant == "clear":
            tint = int(255 * (0.12 + 0.08 * (1 - clear)))
        else:
            tint = int(255 * lerp(0.48, 0.16, clear) * (0.7 if self.soft else 1))
        if self.interactive and self._glass_hover > 0:
            tint = max(0, tint - int(18 * self._glass_hover))
        p.fillPath(path, QColor(5, 12, 24, tint))
        # vertical sheen
        sheen = QLinearGradient(r.topLeft(), r.bottomLeft())
        sheen.setColorAt(0, QColor(255, 255, 255, int(255 * (0.05 + 0.10 * (1 - clear) + 0.05 * hl) * k)))
        sheen.setColorAt(0.5, QColor(255, 255, 255, int(255 * (0.025 + 0.03 * (1 - clear)) * k)))
        sheen.setColorAt(1, QColor(255, 255, 255, int(255 * 0.02 * k)))
        p.fillPath(path, sheen)
        if self.accent is not None:
            glow = QRadialGradient(r.topLeft() + QPointF(r.width() * 0.2, 0), r.width() * 0.7)
            c = QColor(self.accent)
            c.setAlpha(int(46 * (0.4 + 0.6 * (1 - clear))))
            glow.setColorAt(0, c)
            c.setAlpha(0)
            glow.setColorAt(1, c)
            p.fillPath(path, glow)
        if band is not None:   # rim light from the shader replaces the painted edge + specular line
            p.drawImage(QPointF(0, 0), band[2])
            p.setPen(QPen(QColor(255, 255, 255, int(255 * 0.05 * k)), 1.0))
            p.drawPath(path)
            p.end()
            return
        # edge: bright at top-left, faint at bottom-right
        edge = QLinearGradient(r.topLeft(), r.bottomRight())
        edge.setColorAt(0, QColor(255, 255, 255, int(255 * (0.18 + 0.45 * hl) * k)))
        edge.setColorAt(0.45, QColor(255, 255, 255, int(255 * (0.08 + 0.10 * hl) * k)))
        edge.setColorAt(1, QColor(255, 255, 255, int(255 * (0.06 + 0.10 * hl) * k)))
        p.setPen(QPen(QBrush(edge), 1.0))
        p.drawPath(path)
        # specular line along the top rim
        if hl > 0.02:
            spec = QLinearGradient(r.left() + self.radius, 0, r.right() - self.radius, 0)
            spec.setColorAt(0, QColor(255, 255, 255, 0))
            spec.setColorAt(0.5, QColor(255, 255, 255, int(255 * 0.55 * hl * k)))
            spec.setColorAt(1, QColor(255, 255, 255, 0))
            p.setPen(QPen(QBrush(spec), 1.2))
            p.drawLine(QPointF(r.left() + self.radius, r.top() + 1.2), QPointF(r.right() - self.radius, r.top() + 1.2))
        p.end()


class SectionCard(GlassPanel):
    """Glass card with a heading, optional description and a vertical body layout."""

    def __init__(self, title: str = "", description: str = "", parent=None, soft: bool = False):
        super().__init__(parent, radius=18, soft=soft)
        self.root = QVBoxLayout(self)
        self.root.setContentsMargins(20, 18, 20, 18)
        self.root.setSpacing(10)
        self.title_label = QLabel(title)
        self.title_label.setProperty("role", "h2")
        self.desc_label = QLabel(description)
        self.desc_label.setProperty("role", "dim")
        self.desc_label.setWordWrap(True)
        self.root.addWidget(self.title_label)
        self.root.addWidget(self.desc_label)
        self.desc_label.setVisible(bool(description))
        self.title_label.setVisible(bool(title))

    def set_texts(self, title: str, description: str = "") -> None:
        self.title_label.setText(title)
        self.title_label.setVisible(bool(title))
        self.desc_label.setText(description)
        self.desc_label.setVisible(bool(description))

    def add(self, widget_or_layout) -> None:
        if isinstance(widget_or_layout, QWidget):
            self.root.addWidget(widget_or_layout)
        else:
            self.root.addLayout(widget_or_layout)


# --------------------------------------------------------------------------- #
# Buttons
# --------------------------------------------------------------------------- #
class _HoverAnim:
    """Mixin: smooth hover/press factor 0..1 (instant when motion is off)."""

    def _init_anim(self):
        self._hover = 0.0
        self._press = 0.0
        self._ha = QVariantAnimation(self)
        self._ha.setDuration(140)
        self._ha.valueChanged.connect(self._set_hover)
        self._pa = QVariantAnimation(self)
        self._pa.setDuration(90)
        self._pa.valueChanged.connect(self._set_press)

    def _set_hover(self, v):
        self._hover = float(v)
        self.update()

    def _set_press(self, v):
        self._press = float(v)
        self.update()

    def _go(self, anim: QVariantAnimation, current: float, target: float, setter):
        if not glass.motion:
            setter(target)
            return
        anim.stop()
        anim.setStartValue(current)
        anim.setEndValue(target)
        anim.start()


class IconButton(_HoverAnim, QAbstractButton):
    clicked_pos = Signal()

    def __init__(self, kind: str, size: int = 44, primary: bool = False, tooltip: str = "", parent=None,
                 flat: bool = False):
        super().__init__(parent)
        self.kind, self.primary, self.flat = kind, primary, flat
        self._size = size
        self.setFixedSize(size, size)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(tooltip)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self._init_anim()
        self._press_origin: QPointF | None = None
        self._press_drag = QPointF()

    def setToolTip(self, text: str) -> None:  # noqa: N802
        super().setToolTip(text)
        if text:
            self.setAccessibleName(text)

    def set_kind(self, kind: str) -> None:
        if kind != self.kind:
            self.kind = kind
            self.update()

    def enterEvent(self, e):  # noqa: N802
        self._go(self._ha, self._hover, 1.0, self._set_hover)
        super().enterEvent(e)

    def leaveEvent(self, e):  # noqa: N802
        self._go(self._ha, self._hover, 0.0, self._set_hover)
        self._go(self._pa, self._press, 0.0, self._set_press)
        super().leaveEvent(e)

    def mousePressEvent(self, e):  # noqa: N802
        if e.button() == Qt.MouseButton.LeftButton:
            self._press_origin = e.position()
            self._press_drag = QPointF()
        self._go(self._pa, self._press, 1.0, self._set_press)
        super().mousePressEvent(e)

    def mouseMoveEvent(self, e):  # noqa: N802
        if self._press_origin is not None and e.buttons() & Qt.MouseButton.LeftButton:
            delta = e.position() - self._press_origin
            length = math.hypot(delta.x(), delta.y())
            if length > max(1.0, self._size * 0.45):
                delta *= (self._size * 0.45) / length
            self._press_drag = delta
            self.update()
        super().mouseMoveEvent(e)

    def mouseReleaseEvent(self, e):  # noqa: N802
        self._go(self._pa, self._press, 0.0, self._set_press)
        self._press_origin = None
        self._press_drag = QPointF()
        self.update()
        super().mouseReleaseEvent(e)

    def sizeHint(self):  # noqa: N802
        return QSize(self._size, self._size)

    def paintEvent(self, _e):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        enabled = self.isEnabled()
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        # Glisse's pressed glass follows a short drag, stretching along it and
        # compressing across it. The alternate mode grows uniformly without stretch.
        drag_len = math.hypot(self._press_drag.x(), self._press_drag.y())
        if glass.press_stretch == "normal":
            angle = math.degrees(math.atan2(self._press_drag.y(), self._press_drag.x())) if drag_len > 0.5 else 0.0
            amount = min(0.075, drag_len / max(1.0, self._size) * 0.22)
            along = 1.0 + self._press * (0.025 + amount)
            across = 1.0 + self._press * (0.025 - amount * 0.65)
        else:
            angle = 0.0
            along = across = 1.0 + 0.035 * self._press
        centre = QRectF(self.rect()).center()
        p.translate(centre)
        p.rotate(angle)
        p.scale(along, across)
        p.rotate(-angle)
        p.translate(-centre)
        if self.primary:
            r = r.adjusted(7, 7, -7, -7)
            g = QLinearGradient(r.topLeft(), r.bottomRight())
            g.setColorAt(0, QColor("#38c8e6") if enabled else QColor(90, 110, 130))
            g.setColorAt(1, QColor("#2f6fe0") if enabled else QColor(70, 90, 110))
            glow = QRadialGradient(r.center(), r.width() * 0.85)
            glow.setColorAt(0.55, QColor(47, 196, 224, int(70 + 70 * self._hover) if enabled else 0))
            glow.setColorAt(1, QColor(47, 196, 224, 0))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(glow)
            p.drawEllipse(r.adjusted(-7, -7, 7, 7))
            p.setBrush(g)
            p.drawEllipse(r)
            p.setPen(QPen(QColor(255, 255, 255, 90), 1))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(r)
            icon_color = QColor("white")
        else:
            if not self.flat or self._hover > 0:
                p.setPen(QPen(QColor(255, 255, 255, int(34 + 50 * self._hover)), 1))
                p.setBrush(QColor(255, 255, 255, int((0 if self.flat else 20) + 36 * self._hover - 14 * self._press)))
                p.drawEllipse(r)
            icon_color = QColor(theme.TEXT) if enabled else QColor(theme.TEXT_FAINT)
            if self.isChecked():
                icon_color = QColor(theme.ACCENT)
        if self.hasFocus():
            p.setPen(QPen(QColor(theme.ACCENT), 2))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(r.adjusted(-2, -2, 2, 2))
        inset = 0.20 if self.width() <= 32 else 0.26
        draw_icon(p, self.kind, r.adjusted(r.width() * inset, r.height() * inset, -r.width() * inset, -r.height() * inset),
                  icon_color, width=1.9)
        p.end()


class ToggleSwitch(_HoverAnim, QAbstractButton):
    def __init__(self, checked: bool = False, parent=None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setChecked(checked)
        self.setFixedSize(46, 26)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self._pos = 1.0 if checked else 0.0
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(160)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._set_pos)
        self.toggled.connect(self._on_toggled)

    def _set_pos(self, v):
        self._pos = float(v)
        self.update()

    def _on_toggled(self, on: bool):
        target = 1.0 if on else 0.0
        if not glass.motion or not self.isVisible():
            self._pos = target
            self.update()
            return
        self._anim.stop()
        self._anim.setStartValue(self._pos)
        self._anim.setEndValue(target)
        self._anim.start()

    def setChecked(self, on: bool) -> None:  # noqa: N802
        super().setChecked(on)
        self._pos = 1.0 if on else 0.0
        self.update()

    def sizeHint(self):  # noqa: N802
        return QSize(46, 26)

    def paintEvent(self, _e):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        t = self._pos
        off, on = QColor(255, 255, 255, 40), QColor(theme.ACCENT)
        c = QColor(int(lerp(off.red(), on.red(), t)), int(lerp(off.green(), on.green(), t)),
                   int(lerp(off.blue(), on.blue(), t)), int(lerp(off.alpha(), 255, t)))
        if not self.isEnabled():
            c.setAlpha(c.alpha() // 2)
        p.setPen(QPen(QColor(255, 255, 255, 60), 1))
        p.setBrush(c)
        p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
        d = r.height() - 6
        x = r.left() + 3 + (r.width() - d - 6) * t
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("white") if self.isEnabled() else QColor(170, 180, 190))
        p.drawEllipse(QRectF(x, r.top() + 3, d, d))
        if self.hasFocus():
            p.setPen(QPen(QColor(theme.ACCENT), 2))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(r.adjusted(-1.5, -1.5, 1.5, 1.5), 14, 14)
        p.end()


class NavButton(_HoverAnim, QAbstractButton):
    """Sidebar entry: icon + label (label hidden in compact mode)."""

    def __init__(self, key: str, icon: str, text: str, parent=None):
        super().__init__(parent)
        self.key, self.icon_kind, self._text = key, icon, text
        self.compact = False
        self.setCheckable(True)
        self.setAutoExclusive(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(46)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self._kb_focus = False
        self._init_anim()

    def focusInEvent(self, e):  # noqa: N802
        self._kb_focus = e.reason() in (Qt.FocusReason.TabFocusReason, Qt.FocusReason.BacktabFocusReason)
        super().focusInEvent(e)

    def set_text(self, text: str) -> None:
        self._text = text
        self.update()

    def set_compact(self, compact: bool) -> None:
        self.compact = compact
        self.setToolTip(self._text if compact else "")
        self.update()

    def enterEvent(self, e):  # noqa: N802
        self._go(self._ha, self._hover, 1.0, self._set_hover)
        super().enterEvent(e)

    def leaveEvent(self, e):  # noqa: N802
        self._go(self._ha, self._hover, 0.0, self._set_hover)
        super().leaveEvent(e)

    def paintEvent(self, _e):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        r = QRectF(self.rect()).adjusted(2, 2, -2, -2)
        rtl = glass.rtl
        checked = self.isChecked()
        if checked or self._hover > 0:
            g = QLinearGradient(r.topLeft(), r.bottomRight())
            if checked:
                g.setColorAt(0, QColor(47, 196, 224, 70))
                g.setColorAt(1, QColor(59, 130, 246, 46))
            else:
                g.setColorAt(0, QColor(255, 255, 255, int(26 * self._hover)))
                g.setColorAt(1, QColor(255, 255, 255, int(14 * self._hover)))
            p.setPen(QPen(QColor(47, 196, 224, 120) if checked else QColor(255, 255, 255, int(30 * self._hover)), 1))
            p.setBrush(g)
            p.drawPath(_glass_shape_path(r, 13, glass.corner_shape))
        if checked:  # active marker on the content-facing edge
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(theme.ACCENT))
            bar = QRectF(r.left() if not rtl else r.right() - 3, r.center().y() - 9, 3, 18)
            p.drawRoundedRect(bar, 1.5, 1.5)
        color = QColor(theme.TEXT) if checked else QColor(theme.TEXT_DIM if self._hover < 0.5 else theme.TEXT)
        icon_size = 22
        pad = 14
        if self.compact:
            icon_rect = QRectF(r.center().x() - icon_size / 2, r.center().y() - icon_size / 2, icon_size, icon_size)
        else:
            x = r.right() - pad - icon_size if rtl else r.left() + pad
            icon_rect = QRectF(x, r.center().y() - icon_size / 2, icon_size, icon_size)
        draw_icon(p, self.icon_kind, icon_rect, QColor(theme.ACCENT) if checked else color, 1.7)
        if not self.compact:
            f = QFont(self.font())
            f.setPixelSize(14)
            f.setBold(checked)
            p.setFont(f)
            p.setPen(color)
            if rtl:
                tr = QRectF(r.left() + pad, r.top(), icon_rect.left() - r.left() - pad - 10, r.height())
                p.drawText(tr, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight,
                           QFontMetrics(f).elidedText(self._text, Qt.TextElideMode.ElideRight, int(tr.width())))
            else:
                tr = QRectF(icon_rect.right() + 12, r.top(), r.right() - icon_rect.right() - 12 - pad, r.height())
                p.drawText(tr, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                           QFontMetrics(f).elidedText(self._text, Qt.TextElideMode.ElideRight, int(tr.width())))
        if self.hasFocus() and self._kb_focus:
            p.setPen(QPen(QColor(theme.ACCENT), 1.5))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(r, 13, 13)
        p.end()


class StatusDot(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(12, 12)
        self.color = QColor(theme.TEXT_FAINT)

    def set_color(self, color: str) -> None:
        self.color = QColor(color)
        self.update()

    def paintEvent(self, _e):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        g = QRadialGradient(QPointF(6, 6), 6)
        c = QColor(self.color); c.setAlpha(110)
        g.setColorAt(0.4, c)
        c2 = QColor(self.color); c2.setAlpha(0)
        g.setColorAt(1, c2)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(g)
        p.drawEllipse(QRectF(0, 0, 12, 12))
        p.setBrush(self.color)
        p.drawEllipse(QRectF(3, 3, 6, 6))
        p.end()


# --------------------------------------------------------------------------- #
# Player widgets
# --------------------------------------------------------------------------- #
class SeekBar(QWidget):
    """Read-only progress bar (AHPC v1 has no absolute seek). Always drawn left-to-right."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(22)
        self.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.position = 0
        self.duration = 0
        self.accent = QColor(theme.ACCENT)

    def set_progress(self, position_ms: int, duration_ms: int) -> None:
        if (position_ms, duration_ms) != (self.position, self.duration):
            self.position, self.duration = position_ms, duration_ms
            self.update()

    def set_accent(self, color: QColor) -> None:
        self.accent = QColor(color)
        self.update()

    @property
    def fraction(self) -> float:
        if self.duration <= 0:
            return 0.0
        return max(0.0, min(1.0, self.position / self.duration))

    def paintEvent(self, _e):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = self.width(), self.height()
        track = QRectF(2, h / 2 - 3, w - 4, 6)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(255, 255, 255, 40))
        p.drawRoundedRect(track, 3, 3)
        filled = QRectF(track.left(), track.top(), max(0.0, track.width() * self.fraction), track.height())
        if filled.width() > 0:
            g = QLinearGradient(track.left(), 0, track.right(), 0)
            g.setColorAt(0, self.accent)
            g.setColorAt(1, QColor(theme.ACCENT_2))
            p.setBrush(g)
            p.drawRoundedRect(filled, 3, 3)
            knob = QPointF(filled.right(), track.center().y())
            glow = QRadialGradient(knob, 11)
            c = QColor(self.accent); c.setAlpha(120)
            glow.setColorAt(0.3, c)
            c.setAlpha(0)
            glow.setColorAt(1, c)
            p.setBrush(glow)
            p.drawEllipse(knob, 11, 11)
            p.setBrush(QColor("white"))
            p.drawEllipse(knob, 5, 5)
        p.end()


class AlbumArt(QWidget):
    """Rounded cover with soft glow, gloss and cross-fade between covers."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self._image = QImage()
        self._old = QImage()
        self._mix = 1.0
        self._style = "fade"
        self._duration = 450
        self.placeholder = True
        self.badge_text = ""
        self.glow_color = QColor(theme.ACCENT)
        self.tilt = 0.0
        self._anim = QVariantAnimation(self)
        self._anim.setEasingCurve(QEasingCurve.Type.InOutCubic)
        self._anim.valueChanged.connect(self._set_mix)

    def _set_mix(self, v):
        self._mix = float(v)
        self.update()

    def set_transition(self, style: str, ms: int, motion: bool) -> None:
        self._style, self._duration, self._motion = style, ms, motion

    def set_image(self, image: QImage, placeholder: bool = True, animate: bool = True) -> None:
        self.placeholder = placeholder
        if image.isNull():
            return
        motion = getattr(self, "_motion", True) and glass.motion
        if animate and motion and not self._image.isNull() and self.isVisible():
            self._old = self._image
            self._image = image
            self._anim.stop()
            self._anim.setDuration(max(60, self._duration))
            self._anim.setStartValue(0.0)
            self._anim.setEndValue(1.0)
            self._anim.start()
        else:
            self._image = image
            self._old = QImage()
            self._mix = 1.0
        self.update()

    def _draw_cover(self, p: QPainter, img: QImage, r: QRectF, opacity: float, scale: float = 1.0,
                    dx: float = 0.0) -> None:
        if img.isNull() or opacity <= 0:
            return
        p.save()
        p.setOpacity(opacity)
        c = r.center() + QPointF(dx, 0)
        rr = QRectF(0, 0, r.width() * scale, r.height() * scale)
        rr.moveCenter(c)
        clip = QPainterPath()
        radius = max(10.0, min(r.width(), r.height()) * 0.07)
        clip.addRoundedRect(rr, radius, radius)
        p.setClipPath(clip)
        side = min(img.width(), img.height())
        src = QRectF((img.width() - side) / 2, (img.height() - side) / 2, side, side)
        p.drawImage(rr, img, src)
        p.restore()

    def paintEvent(self, _e):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        m = 14.0
        full = QRectF(self.rect())
        r = full.adjusted(m, m, -m, -m)
        if self.tilt:
            p.translate(full.center())
            p.rotate(self.tilt)
            p.translate(-full.center())
        # glow under the cover tinted with the cover colour
        g = QRadialGradient(full.center() + QPointF(0, full.height() * 0.03), full.width() * 0.5)
        c = QColor(self.glow_color); c.setAlpha(95)
        g.setColorAt(0.45, c)
        c.setAlpha(0)
        g.setColorAt(1, c)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(g)
        p.drawEllipse(full)
        t = self._mix
        if t < 1.0 and not self._old.isNull():
            ease = t
            if self._style == "slide":
                self._draw_cover(p, self._old, r, 1 - ease, 1.0, -r.width() * 0.25 * ease)
                self._draw_cover(p, self._image, r, ease, 1.0, r.width() * 0.25 * (1 - ease))
            elif self._style == "scale":
                self._draw_cover(p, self._old, r, 1 - ease, 1.0 + 0.12 * ease)
                self._draw_cover(p, self._image, r, ease, 0.88 + 0.12 * ease)
            else:
                self._draw_cover(p, self._old, r, 1.0)
                self._draw_cover(p, self._image, r, ease)
        else:
            self._draw_cover(p, self._image, r, 1.0)
        radius = max(10.0, min(r.width(), r.height()) * 0.07)
        # gloss + rim
        gloss = QLinearGradient(r.topLeft(), r.bottomRight())
        gloss.setColorAt(0, QColor(255, 255, 255, 70))
        gloss.setColorAt(0.35, QColor(255, 255, 255, 14))
        gloss.setColorAt(0.36, QColor(255, 255, 255, 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(gloss)
        p.drawRoundedRect(r, radius, radius)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(255, 255, 255, 80), 1))
        p.drawRoundedRect(r.adjusted(0.5, 0.5, -0.5, -0.5), radius, radius)
        if self.badge_text and r.width() > 150:
            f = QFont(self.font()); f.setPixelSize(11); f.setBold(True)
            p.setFont(f)
            fm = QFontMetrics(f)
            tw = fm.horizontalAdvance(self.badge_text) + 18
            b = QRectF(r.left() + 10, r.bottom() - 30, tw, 22)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(4, 10, 20, 170))
            p.drawRoundedRect(b, 11, 11)
            p.setPen(QColor(235, 245, 255))
            p.drawText(b, Qt.AlignmentFlag.AlignCenter, self.badge_text)
        p.end()


class Visualizer(QWidget):
    """Spectrum bars. Source is either real FFT bands or *simulated* motion (labelled)."""

    BARS = 48

    def __init__(self, parent=None, bars: int = BARS):
        super().__init__(parent)
        self.bars = bars
        self.setMinimumHeight(40)
        self.levels = [0.0] * bars
        self.peaks = [0.0] * bars
        self._target = [0.0] * bars
        self._real: list[float] | None = None
        self._real_at = 0.0
        self.playing = False
        self.show_tag = True
        self.fps_interval = 33
        self.color_a = QColor(theme.ACCENT)
        self.color_b = QColor(theme.ACCENT_2)
        self.tag_text = "SIMULATED"
        self._t0 = time.monotonic()
        self._rng = random.Random(7)
        self._phases = [self._rng.uniform(0, 6.28) for _ in range(bars)]
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.alpha = 1.0

    def set_colors(self, a: QColor, b: QColor) -> None:
        self.color_a, self.color_b = QColor(a), QColor(b)

    def set_playing(self, playing: bool) -> None:
        self.playing = bool(playing)

    def feed(self, bands: list[float]) -> None:
        if not bands:
            return
        n = self.bars
        if len(bands) != n:
            bands = [bands[min(len(bands) - 1, int(i * len(bands) / n))] for i in range(n)]
        self._real = list(bands)
        self._real_at = time.monotonic()

    @property
    def using_real_data(self) -> bool:
        return self._real is not None and time.monotonic() - self._real_at < 0.5

    def showEvent(self, e):  # noqa: N802
        self.timer.start(self.fps_interval)
        super().showEvent(e)

    def hideEvent(self, e):  # noqa: N802
        self.timer.stop()
        super().hideEvent(e)

    def resizeEvent(self, e):  # noqa: N802
        n = max(16, min(96, int(self.width() / 11)))
        if n != self.bars:
            self.bars = n
            self.levels = [0.0] * n
            self.peaks = [0.0] * n
            self._target = [0.0] * n
            self._phases = [self._rng.uniform(0, 6.28) for _ in range(n)]
        super().resizeEvent(e)

    def _simulated(self, now: float) -> list[float]:
        beat = 0.5 + 0.5 * math.sin(now * 2.3)
        out = []
        for i in range(self.bars):
            x = i / max(1, self.bars - 1)
            body = 1.05 * (1 - x) ** 0.55 + 0.18          # louder lows
            wobble = 0.5 + 0.5 * math.sin(now * (2.0 + 3.1 * x) + self._phases[i])
            wobble2 = 0.5 + 0.5 * math.sin(now * (5.0 + 5.0 * x) + self._phases[i] * 1.7)
            out.append(max(0.04, min(1.0, body * (0.25 + 0.55 * wobble + 0.2 * wobble2) * (0.65 + 0.5 * beat))))
        return out

    def _tick(self):
        now = time.monotonic() - self._t0
        if self.playing:
            self._target = self._real if self.using_real_data else self._simulated(now)
        else:
            self._target = [0.03] * self.bars
        for i in range(self.bars):
            t = self._target[i]
            cur = self.levels[i]
            self.levels[i] = cur + (t - cur) * (0.45 if t > cur else 0.16)
            self.peaks[i] = max(self.levels[i], self.peaks[i] - 0.012)
        self.update()

    def paintEvent(self, _e):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setOpacity(self.alpha)
        w, h = self.width(), self.height()
        n = self.bars
        gap = max(2.0, w / n * 0.30)
        bw = max(2.0, (w - gap * (n - 1)) / n)
        grad = QLinearGradient(0, h, 0, 0)
        grad.setColorAt(0, self.color_a)
        grad.setColorAt(1, self.color_b)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(grad)
        base = h - 4
        for i in range(n):
            x = i * (bw + gap)
            bh = max(3.0, self.levels[i] * (h - 8))
            p.drawRoundedRect(QRectF(x, base - bh, bw, bh), bw / 2, bw / 2)
        p.setBrush(QColor(255, 255, 255, 150))
        for i in range(n):
            py = base - max(3.0, self.peaks[i] * (h - 8)) - 3
            if self.peaks[i] > 0.08:
                p.drawRoundedRect(QRectF(i * (bw + gap), py, bw, 2), 1, 1)
        if self.show_tag and not self.using_real_data and self.playing and w > 200:
            f = QFont(self.font()); f.setPixelSize(10); f.setBold(True)
            p.setFont(f)
            p.setOpacity(0.7)
            p.setPen(QColor(theme.TEXT_DIM))
            p.drawText(QRectF(0, 0, w, 14), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop, self.tag_text)
        p.end()


class AmbientBackground(QWidget):
    """Full-window backdrop: signature navy, blurred cover, or an adaptive mix."""

    dirty = Signal()          # the picture changed enough for refraction to be recomputed

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self._ticks = 0
        self.mode = "hybrid"
        self.album_backdrop = True
        self.blur = 70
        self.darkness = 55
        self.saturation = 80
        self.glow = 60
        self.animated = True
        self.cover = QImage()
        self.palette_colors = list(DEFAULT_PALETTE)
        self._prev_palette = list(DEFAULT_PALETTE)
        self._palette_mix = 1.0
        self._cache: QPixmap | None = None
        self._cache_key = None
        self._prev_cache: QPixmap | None = None
        self._cover_mix = 1.0
        self._phase = 0.0
        self._motion_transitions = True
        self._duration = 450
        self._fade = QVariantAnimation(self)
        self._fade.setDuration(450)
        self._fade.valueChanged.connect(self._on_fade)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)

    # -- configuration -------------------------------------------------------
    def configure(self, *, mode, album_backdrop, blur, darkness, saturation, glow, animated,
                  transitions: bool, duration: int) -> None:
        self.mode, self.album_backdrop = mode, album_backdrop
        self.blur, self.darkness, self.saturation, self.glow = blur, darkness, saturation, glow
        self.animated, self._motion_transitions, self._duration = animated, transitions, duration
        self._cache = None
        self._sync_timer()
        self.update()
        self.dirty.emit()

    def _sync_timer(self):
        if self.animated and self.isVisible():
            if not self.timer.isActive():
                self.timer.start(42)
        else:
            self.timer.stop()

    def showEvent(self, e):  # noqa: N802
        self._sync_timer()
        super().showEvent(e)

    def hideEvent(self, e):  # noqa: N802
        self.timer.stop()
        super().hideEvent(e)

    def resizeEvent(self, e):  # noqa: N802
        self._cache = None
        super().resizeEvent(e)
        self.dirty.emit()

    def set_cover(self, image: QImage, palette: list[QColor]) -> None:
        self._prev_cache = self._cache
        self._prev_palette = list(self.palette_colors)
        self.cover, self.palette_colors = image, list(palette)
        self._cache = None
        if self._motion_transitions and glass.motion and self.isVisible():
            self._fade.stop()
            self._fade.setDuration(max(60, self._duration))
            self._fade.setStartValue(0.0)
            self._fade.setEndValue(1.0)
            self._fade.start()
        else:
            self._prev_cache = None
            self._cover_mix = self._palette_mix = 1.0
        self.update()
        self.dirty.emit()

    def _on_fade(self, v):
        self._cover_mix = self._palette_mix = float(v)
        if self._cover_mix >= 1.0:
            self._prev_cache = None
        self.update()
        self.dirty.emit()

    def _tick(self):
        self._phase += 0.0045
        self._ticks += 1
        if self._ticks % 14 == 0:      # ~0.6 s: the slow colour blobs barely move between refractions
            self.dirty.emit()
        self.update()

    # -- rendering -----------------------------------------------------------
    def _mixed_palette(self) -> list[QColor]:
        if self._palette_mix >= 1.0:
            return self.palette_colors
        t = self._palette_mix
        out = []
        for a, b in zip(self._prev_palette, self.palette_colors):
            out.append(QColor(int(lerp(a.red(), b.red(), t)), int(lerp(a.green(), b.green(), t)),
                              int(lerp(a.blue(), b.blue(), t))))
        return out

    def _build_static(self) -> QPixmap:
        w, h = max(1, self.width()), max(1, self.height())
        pm = QPixmap(w, h)
        pm.fill(QColor(theme.BG))
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        use_cover = (self.mode == "album" or self.mode == "hybrid") and self.album_backdrop and not self.cover.isNull()
        if use_cover:
            small = self.cover.scaled(160, 160, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            blurred = blur_image(small, self.blur)
            scale = max(w / blurred.width(), h / blurred.height()) * 1.12
            tw, th = blurred.width() * scale, blurred.height() * scale
            alpha = 1.0 if self.mode == "album" else 0.55
            p.setOpacity(alpha)
            p.drawImage(QRectF((w - tw) / 2, (h - th) / 2, tw, th), blurred)
            p.setOpacity(1.0)
        if self.mode == "signature" or self.mode == "hybrid":
            g = QLinearGradient(0, 0, w, h)
            g.setColorAt(0, QColor(8, 28, 56, 255 if self.mode == "signature" else 120))
            g.setColorAt(1, QColor(4, 12, 28, 255 if self.mode == "signature" else 150))
            p.fillRect(0, 0, w, h, g)
        # darkness veil
        p.fillRect(0, 0, w, h, QColor(3, 8, 18, int(255 * (0.25 + 0.7 * self.darkness / 100.0))))
        p.end()
        return pm

    def paintEvent(self, _e):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        key = (self.width(), self.height(), self.mode, self.album_backdrop, self.blur, self.darkness,
               self.cover.cacheKey() if not self.cover.isNull() else 0)
        if self._cache is None or self._cache_key != key:
            self._cache = self._build_static()
            self._cache_key = key
        if self._prev_cache is not None and self._cover_mix < 1.0 and self._prev_cache.size() == self._cache.size():
            p.drawPixmap(0, 0, self._prev_cache)
            p.setOpacity(self._cover_mix)
            p.drawPixmap(0, 0, self._cache)
            p.setOpacity(1.0)
        else:
            p.drawPixmap(0, 0, self._cache)
        # animated colour blobs (signature / hybrid / album tint)
        w, h = self.width(), self.height()
        pal = self._mixed_palette()
        if self.mode == "signature":
            pal = [QColor("#0e8fc0"), QColor("#2a4fb5"), QColor("#12b8b0")]
        elif self.mode == "hybrid":
            sig = [QColor("#0e8fc0"), QColor("#2a4fb5"), QColor("#12b8b0")]
            pal = [QColor((a.red() + b.red()) // 2, (a.green() + b.green()) // 2, (a.blue() + b.blue()) // 2)
                   for a, b in zip(pal, sig)]
        sat = self.saturation / 100.0
        alpha = int(30 + 110 * self.glow / 100.0)
        ph = self._phase
        spots = ((0.18 + 0.05 * math.sin(ph), 0.20 + 0.04 * math.cos(ph * 1.3), 0.45),
                 (0.82 + 0.04 * math.cos(ph * 0.8), 0.62 + 0.05 * math.sin(ph), 0.42),
                 (0.50 + 0.06 * math.sin(ph * 0.6), 1.00, 0.50))
        for color, (cx, cy, rad) in zip(pal, spots):
            hh, ss, vv, _ = color.getHsvF()
            c = QColor.fromHsvF(max(0.0, hh), min(1.0, ss * sat * 1.1), min(1.0, vv), alpha / 255.0)
            gr = QRadialGradient(QPointF(w * cx, h * cy), max(w, h) * rad)
            gr.setColorAt(0, c)
            c0 = QColor(c); c0.setAlpha(0)
            gr.setColorAt(1, c0)
            p.fillRect(0, 0, w, h, gr)
        # soft vignette
        vg = QRadialGradient(QPointF(w / 2, h / 2), max(w, h) * 0.75)
        vg.setColorAt(0.6, QColor(0, 0, 0, 0))
        vg.setColorAt(1, QColor(0, 0, 0, 110))
        p.fillRect(0, 0, w, h, vg)
        p.end()


def make_row(label: str, control: QWidget, hint: str = "", label_width: int = 0) -> tuple[QWidget, QLabel, QLabel | None]:
    """A settings row: title (+ optional hint) on one side, control on the other."""
    row = QWidget()
    lay = QHBoxLayout(row)
    lay.setContentsMargins(0, 2, 0, 2)
    lay.setSpacing(14)
    text = QVBoxLayout()
    text.setSpacing(1)
    title = QLabel(label)
    title.setWordWrap(True)
    text.addWidget(title)
    hint_label = None
    if hint:
        hint_label = QLabel(hint)
        hint_label.setProperty("role", "faint")
        hint_label.setWordWrap(True)
        text.addWidget(hint_label)
    lay.addLayout(text, 1)
    lay.addWidget(control, 0, Qt.AlignmentFlag.AlignVCenter)
    return row, title, hint_label


class GlassSlider(QWidget):
    """Custom slider (QSS sliders composite badly over translucent parents). Always LTR."""

    valueChanged = Signal(int)
    sliderPressed = Signal()
    sliderReleased = Signal()

    def __init__(self, low: int = 0, high: int = 100, value: int = 0, parent=None):
        super().__init__(parent)
        self._min, self._max, self._value = low, high, value
        self._step = 1
        self._down = False
        self._hover = False
        self._gradient: list[tuple[float, QColor]] | None = None
        self.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.setFixedHeight(24)
        self.setMinimumWidth(60)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMouseTracking(True)

    # ---- QSlider-like API ----------------------------------------------------
    def setRange(self, low: int, high: int) -> None:  # noqa: N802
        self._min, self._max = low, max(low + 1, high)
        self._value = max(self._min, min(self._max, self._value))
        self.update()

    def minimum(self) -> int:
        return self._min

    def maximum(self) -> int:
        return self._max

    def value(self) -> int:
        return self._value

    def setSingleStep(self, step: int) -> None:  # noqa: N802
        self._step = max(1, step)

    def isSliderDown(self) -> bool:  # noqa: N802
        return self._down

    def setValue(self, value: int) -> None:  # noqa: N802
        value = max(self._min, min(self._max, int(value)))
        if value != self._value:
            self._value = value
            self.update()
            self.valueChanged.emit(value)

    def set_track_gradient(self, stops: list[tuple[float, QColor]] | None) -> None:
        self._gradient = stops
        self.update()

    # ---- geometry --------------------------------------------------------------
    def _groove(self) -> QRectF:
        return QRectF(9, self.height() / 2 - 3, max(1, self.width() - 18), 6)

    def _x_for(self, value: int) -> float:
        g = self._groove()
        return g.left() + g.width() * (value - self._min) / max(1, self._max - self._min)

    def _value_at(self, x: float) -> int:
        g = self._groove()
        frac = max(0.0, min(1.0, (x - g.left()) / g.width()))
        return int(round(self._min + frac * (self._max - self._min)))

    # ---- events ----------------------------------------------------------------
    def mousePressEvent(self, e):  # noqa: N802
        if e.button() == Qt.MouseButton.LeftButton and self.isEnabled():
            self._down = True
            self.sliderPressed.emit()
            self.setValue(self._value_at(e.position().x()))
            self.update()

    def mouseMoveEvent(self, e):  # noqa: N802
        if self._down:
            self.setValue(self._value_at(e.position().x()))

    def mouseReleaseEvent(self, e):  # noqa: N802
        if self._down:
            self._down = False
            self.update()
            self.sliderReleased.emit()

    def enterEvent(self, e):  # noqa: N802
        self._hover = True
        self.update()
        super().enterEvent(e)

    def leaveEvent(self, e):  # noqa: N802
        self._hover = False
        self.update()
        super().leaveEvent(e)

    def wheelEvent(self, e):  # noqa: N802
        if self.isEnabled():
            self.setValue(self._value + (self._step * (1 if e.angleDelta().y() > 0 else -1)))
            self.sliderReleased.emit()
        e.accept()

    def keyPressEvent(self, e):  # noqa: N802
        k = e.key()
        step = {Qt.Key.Key_Right: self._step, Qt.Key.Key_Up: self._step, Qt.Key.Key_Left: -self._step,
                Qt.Key.Key_Down: -self._step,
                Qt.Key.Key_PageUp: self._step * 10, Qt.Key.Key_PageDown: -self._step * 10}.get(k)
        if step is not None:
            self.setValue(self._value + step)
            self.sliderReleased.emit()
        elif k == Qt.Key.Key_Home:
            self.setValue(self._min); self.sliderReleased.emit()
        elif k == Qt.Key.Key_End:
            self.setValue(self._max); self.sliderReleased.emit()
        else:
            super().keyPressEvent(e)

    def paintEvent(self, _e):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        g = self._groove()
        on = self.isEnabled()
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(255, 255, 255, 46 if on else 26))
        p.drawRoundedRect(g, 3, 3)
        x = self._x_for(self._value)
        if self._gradient:
            lg = QLinearGradient(g.left(), 0, g.right(), 0)
            for pos, col in self._gradient:
                lg.setColorAt(pos, col)
            p.setBrush(lg)
            p.drawRoundedRect(g, 3, 3)
        else:
            fill = QRectF(g.left(), g.top(), max(0.0, x - g.left()), g.height())
            lg = QLinearGradient(g.left(), 0, g.right(), 0)
            lg.setColorAt(0, QColor(theme.ACCENT) if on else QColor(120, 135, 150))
            lg.setColorAt(1, QColor(theme.ACCENT_2) if on else QColor(100, 115, 130))
            p.setBrush(lg)
            p.drawRoundedRect(fill, 3, 3)
        r = 8.5 if (self._hover or self._down) and on else 7.5
        if on:
            glow = QRadialGradient(QPointF(x, g.center().y()), 13)
            c = QColor(theme.ACCENT); c.setAlpha(90 if (self._hover or self._down) else 0)
            glow.setColorAt(0.4, c)
            c.setAlpha(0)
            glow.setColorAt(1, c)
            p.setBrush(glow)
            p.drawEllipse(QPointF(x, g.center().y()), 13, 13)
        p.setPen(QPen(QColor(theme.ACCENT) if on else QColor(110, 125, 140), 2))
        p.setBrush(QColor("white") if on else QColor(175, 185, 195))
        p.drawEllipse(QPointF(x, g.center().y()), r, r)
        if self.hasFocus():
            p.setPen(QPen(QColor(theme.ACCENT), 1.5))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 8, 8)
        p.end()


class FlowLayout(QLayout):
    """Wrapping layout (items flow to the next line instead of being squeezed). RTL aware."""

    def __init__(self, parent=None, spacing: int = 6):
        super().__init__(parent)
        self._items: list = []
        self._space = spacing
        self.setContentsMargins(0, 0, 0, 0)

    def addItem(self, item):  # noqa: N802
        self._items.append(item)

    def count(self):
        return len(self._items)

    def itemAt(self, i):  # noqa: N802
        return self._items[i] if 0 <= i < len(self._items) else None

    def takeAt(self, i):  # noqa: N802
        return self._items.pop(i) if 0 <= i < len(self._items) else None

    def expandingDirections(self):  # noqa: N802
        return Qt.Orientation(0)

    def hasHeightForWidth(self):  # noqa: N802
        return True

    def heightForWidth(self, w):  # noqa: N802
        return self._do(QRect(0, 0, w, 0), dry=True)

    def setGeometry(self, rect):  # noqa: N802
        super().setGeometry(rect)
        self._do(rect, dry=False)

    def sizeHint(self):  # noqa: N802
        return self.minimumSize()

    def minimumSize(self):  # noqa: N802
        s = QSize()
        for it in self._items:
            s = s.expandedTo(it.minimumSize())
        m = self.contentsMargins()
        return s + QSize(m.left() + m.right(), m.top() + m.bottom())

    def _do(self, rect, dry: bool) -> int:
        m = self.contentsMargins()
        area = rect.adjusted(m.left(), m.top(), -m.right(), -m.bottom())
        rtl = glass.rtl
        x, y, line_h = area.x(), area.y(), 0
        for it in self._items:
            hint = it.sizeHint()
            if x > area.x() and x + hint.width() > area.right() + 1:
                x, y, line_h = area.x(), y + line_h + self._space, 0
            if not dry:
                px = (area.right() + 1 - (x - area.x()) - hint.width()) if rtl else x
                it.setGeometry(QRect(QPoint(px, y), hint))
            x += hint.width() + self._space
            line_h = max(line_h, hint.height())
        return y + line_h - rect.y() + m.bottom()
