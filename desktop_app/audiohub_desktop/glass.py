"""Shared glass-material parameters (driven by Desktop Settings) and the refraction backdrop."""
from __future__ import annotations

import numpy as np
from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtGui import QImage


class Backdrop(QObject):
    """A picture of what lies behind the glass (the ambient background), as float RGB in device px.

    It is re-rendered at most every ``interval`` ms after the source reports a change, so that
    animated backgrounds do not make every panel recompute its refraction on every frame.
    """
    changed = Signal()

    def __init__(self, widget, interval: int = 120):
        super().__init__(widget)
        self.widget = widget
        self.version = 0
        self.dpr = 1.0
        self.array: np.ndarray | None = None
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(interval)
        self._timer.timeout.connect(self.refresh)

    def invalidate(self) -> None:
        if not self._timer.isActive():
            self._timer.start()

    def refresh(self) -> None:
        w = self.widget
        try:
            if w is None or w.width() < 2 or w.height() < 2:
                self.array = None
                return
        except RuntimeError:
            self.array = None
            return
        dpr = float(w.devicePixelRatioF())
        img = QImage(max(1, round(w.width() * dpr)), max(1, round(w.height() * dpr)),
                     QImage.Format.Format_RGBA8888)
        img.setDevicePixelRatio(dpr)
        img.fill(0)
        w.render(img)
        buf = img.constBits()
        arr = np.frombuffer(buf, dtype=np.uint8, count=img.bytesPerLine() * img.height())
        arr = arr.reshape(img.height(), img.bytesPerLine())[:, : img.width() * 4].reshape(img.height(), img.width(), 4)
        self.array = arr[:, :, :3].astype(np.float32) / 255.0
        self.dpr = dpr
        self.version += 1
        self.changed.emit()

    def origin_of(self, widget) -> tuple[float, float] | None:
        """Top-left of ``widget`` in backdrop device px, or None when it is not above this backdrop."""
        try:
            host = self.widget.parentWidget()
            if host is None or widget is host or not host.isAncestorOf(widget):
                return None
            p = widget.mapTo(host, widget.rect().topLeft()) - self.widget.pos()
        except RuntimeError:        # the backdrop's widget was deleted
            return None
        return p.x() * self.dpr, p.y() * self.dpr


class GlassStyle(QObject):
    changed = Signal()
    backdrop_changed = Signal()

    def __init__(self):
        super().__init__()
        self.transparency = 55   # 0 = opaque-ish, 100 = very clear
        self.highlight = 60      # edge / specular strength
        self.rim_shine = 100     # Glisse rim-shine multiplier
        self.blur = 32          # Glisse-style frost strength (0 = clear backdrop)
        self.motion = True       # hover/press animations
        self.rtl = True
        self.refraction = True   # Glisse liquid-glass bevel
        self.refraction_strength = 50   # 0..100 -> bend strength 0..4 (50 = Glisse's 2)
        self.dispersion = 60            # 0..100 -> spectral split (Glisse default 0.6)
        self.depth = 30                 # 5..50 -> share of the shorter side
        self.zoom = 100                 # 80..140 -> 1.0 magnification
        self.corner_shape = "round"    # round or squircle
        self.variant = "regular"       # regular frost or clear picture glass
        self.press_stretch = "normal"  # normal or none
        self.backdrop: Backdrop | None = None

    def configure(self, *, transparency: int, highlight: int, motion: bool, rtl: bool,
                  refraction: bool | None = None, refraction_strength: int | None = None,
                  dispersion: int | None = None, depth: int | None = None, zoom: int | None = None,
                  corner_shape: str | None = None, variant: str | None = None,
                  rim_shine: int | None = None, press_stretch: str | None = None,
                  blur: int | None = None) -> None:
        refraction = self.refraction if refraction is None else bool(refraction)
        strength = self.refraction_strength if refraction_strength is None else int(refraction_strength)
        dispersion = self.dispersion if dispersion is None else int(dispersion)
        depth = self.depth if depth is None else int(depth)
        zoom = self.zoom if zoom is None else int(zoom)
        corner_shape = self.corner_shape if corner_shape is None else str(corner_shape)
        variant = self.variant if variant is None else str(variant)
        rim_shine = self.rim_shine if rim_shine is None else int(rim_shine)
        blur = self.blur if blur is None else int(blur)
        press_stretch = self.press_stretch if press_stretch is None else str(press_stretch)
        values = (int(transparency), int(highlight), bool(motion), bool(rtl), refraction, strength,
                  dispersion, depth, zoom, corner_shape, variant, rim_shine, press_stretch, blur)
        current = (self.transparency, self.highlight, self.motion, self.rtl, self.refraction,
                   self.refraction_strength, self.dispersion, self.depth, self.zoom,
                   self.corner_shape, self.variant, self.rim_shine, self.press_stretch, self.blur)
        if values == current:
            return
        (self.transparency, self.highlight, self.motion, self.rtl, self.refraction,
         self.refraction_strength, self.dispersion, self.depth, self.zoom, self.corner_shape,
         self.variant, self.rim_shine, self.press_stretch, self.blur) = values
        self.changed.emit()

    def set_backdrop(self, backdrop: "Backdrop | None") -> None:
        if self.backdrop is backdrop:
            return
        if self.backdrop is not None:
            try:
                self.backdrop.changed.disconnect(self.backdrop_changed)
            except (RuntimeError, TypeError):
                pass
        self.backdrop = backdrop
        if backdrop is not None:
            backdrop.changed.connect(self.backdrop_changed)
        self.backdrop_changed.emit()

    @property
    def bend_strength(self) -> float:
        return 4.0 * self.refraction_strength / 100.0

    @property
    def dispersion_amount(self) -> float:
        return self.dispersion / 100.0

    @property
    def depth_share(self) -> float:
        return self.depth / 100.0

    @property
    def zoom_factor(self) -> float:
        return self.zoom / 100.0


glass = GlassStyle()
