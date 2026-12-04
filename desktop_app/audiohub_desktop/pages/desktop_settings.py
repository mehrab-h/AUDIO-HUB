from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage
from PySide6.QtWidgets import (QComboBox, QFileDialog, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget)

from ..audio_analyzer import loopback_available
from ..i18n import tr
from ..widgets_base import SectionCard, ToggleSwitch, make_row
from .base import Page, scroll_page
from .common import Segmented, SliderRow


class DesktopSettingsPage(Page):
    key = "desktop"

    def __init__(self, ctx, parent=None):
        super().__init__(ctx, parent)
        self._rows: list[tuple[QLabel, QLabel | None, str, str, QWidget]] = []   # title, hint, keys, control
        inner = QWidget()
        col = QVBoxLayout(inner)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(14)

        self.banner = QLabel()
        self.banner.setProperty("role", "bannerInfo")
        self.banner.setWordWrap(True)
        col.addWidget(self.banner)

        # ---- interface ------------------------------------------------------
        self.c_ui = SectionCard()
        self.language = Segmented(["fa", "en"])
        self.sidebar = Segmented(["expanded", "compact", "auto"])
        self.layout_seg = Segmented(["center", "split", "floating"])
        self._row(self.c_ui, self.language, "ds.language", "ds.language.hint")
        self._row(self.c_ui, self.sidebar, "ds.sidebar", "ds.sidebar.hint")
        self._row(self.c_ui, self.layout_seg, "ds.layout", "ds.layout.hint")
        col.addWidget(self.c_ui)

        # ---- backdrop ---------------------------------------------------------
        self.c_bg = SectionCard()
        self.backdrop = Segmented(["album", "signature", "hybrid"])
        self.album_backdrop = ToggleSwitch()
        self.blur = SliderRow(0, 100, "%")
        self.darkness = SliderRow(0, 100, "%")
        self.saturation = SliderRow(0, 100, "%")
        self.glow = SliderRow(0, 100, "%")
        self._row(self.c_bg, self.backdrop, "ds.backdrop", "ds.backdrop.hint")
        self._row(self.c_bg, self.album_backdrop, "ds.album_backdrop", "ds.album_backdrop.hint")
        self._row(self.c_bg, self.blur, "ds.blur")
        self._row(self.c_bg, self.darkness, "ds.darkness")
        self._row(self.c_bg, self.saturation, "ds.saturation")
        self._row(self.c_bg, self.glow, "ds.glow")
        col.addWidget(self.c_bg)

        # ---- cover ---------------------------------------------------------------
        self.c_cover = SectionCard()
        btns = QHBoxLayout()
        btns.setSpacing(8)
        self.auto_artwork = ToggleSwitch()
        self._row(self.c_cover, self.auto_artwork, "ds.auto_artwork", "ds.auto_artwork.hint")
        self.artwork_status = QLabel()
        self.artwork_status.setProperty("role", "faint")
        self.artwork_status.setWordWrap(True)
        self.c_cover.add(self.artwork_status)
        self.cover_note = QLabel()
        self.cover_note.setProperty("role", "bannerInfo")
        self.cover_note.setWordWrap(True)
        self.c_cover.add(self.cover_note)
        self.load_cover = QPushButton()
        self.clear_cover = QPushButton()
        self.find_artwork = QPushButton()
        btns.addWidget(self.find_artwork)
        btns.addWidget(self.load_cover)
        btns.addWidget(self.clear_cover)
        btns.addStretch(1)
        self.c_cover.add(btns)
        col.addWidget(self.c_cover)

        # ---- motion --------------------------------------------------------------
        self.c_motion = SectionCard()
        self.animations = ToggleSwitch()
        self.ambient_motion = ToggleSwitch()
        self.performance = ToggleSwitch()
        self.t_style = QComboBox()
        for k in ("fade", "slide", "scale"):
            self.t_style.addItem(k, k)
        self.t_ms = SliderRow(100, 1200, " ms")
        self._row(self.c_motion, self.animations, "ds.animations", "ds.animations.hint")
        self._row(self.c_motion, self.ambient_motion, "ds.ambient_motion")
        self._row(self.c_motion, self.performance, "ds.performance", "ds.performance.hint")
        self._row(self.c_motion, self.t_style, "ds.t_style")
        self._row(self.c_motion, self.t_ms, "ds.t_ms")
        col.addWidget(self.c_motion)

        # ---- glass ---------------------------------------------------------------
        self.c_glass = SectionCard()
        self.transparency = SliderRow(0, 100, "%")
        self.edge = SliderRow(0, 100, "%")
        self.refraction = ToggleSwitch()
        self.refraction_strength = SliderRow(0, 100, "%")
        self.dispersion = SliderRow(0, 100, "%")
        self.depth = SliderRow(5, 50, "%")
        self.zoom = SliderRow(80, 140, "%")
        self.rim_shine = SliderRow(0, 150, "%")
        self.glass_blur = SliderRow(0, 100, "%")
        self.corner_shape = Segmented(["round", "squircle"])
        self.glass_variant = Segmented(["regular", "clear"])
        self.press_stretch = Segmented(["normal", "none"])
        self._row(self.c_glass, self.transparency, "ds.transparency", "ds.transparency.hint")
        self._row(self.c_glass, self.edge, "ds.edge", "ds.edge.hint")
        self._row(self.c_glass, self.refraction, "ds.refraction", "ds.refraction.hint")
        self._row(self.c_glass, self.refraction_strength, "ds.refraction_strength")
        self._row(self.c_glass, self.dispersion, "ds.dispersion", "ds.dispersion.hint")
        self._row(self.c_glass, self.depth, "ds.depth", "ds.depth.hint")
        self._row(self.c_glass, self.zoom, "ds.zoom", "ds.zoom.hint")
        self._row(self.c_glass, self.rim_shine, "ds.rim_shine", "ds.rim_shine.hint")
        self._row(self.c_glass, self.glass_blur, "ds.glass_blur", "ds.glass_blur.hint")
        self._row(self.c_glass, self.corner_shape, "ds.corner_shape")
        self._row(self.c_glass, self.glass_variant, "ds.glass_variant")
        self._row(self.c_glass, self.press_stretch, "ds.press_stretch", "ds.press_stretch.hint")
        self.glass_note = QLabel()
        self.glass_note.setProperty("role", "faint")
        self.glass_note.setWordWrap(True)
        self.c_glass.add(self.glass_note)
        col.addWidget(self.c_glass)

        # ---- visualizer ----------------------------------------------------------
        self.c_vis = SectionCard()
        self.vis_source = QComboBox()
        for k in ("auto", "simulated", "loopback"):
            self.vis_source.addItem(k, k)
        self._row(self.c_vis, self.vis_source, "ds.vis_source", "ds.vis_source.hint")
        self.vis_status = QLabel()
        self.vis_status.setProperty("role", "faint")
        self.vis_status.setWordWrap(True)
        self.c_vis.add(self.vis_status)
        col.addWidget(self.c_vis)

        self.reset = QPushButton()
        self.reset.setProperty("variant", "danger")
        wrap = QHBoxLayout()
        wrap.addWidget(self.reset)
        wrap.addStretch(1)
        col.addLayout(wrap)
        col.addStretch(1)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll_page(inner, 880))

        self._wire()
        self.retranslate()
        self.on_settings("*")

    # ---------------------------------------------------------------- helpers
    def _row(self, card: SectionCard, control: QWidget, title_key: str, hint_key: str = "") -> None:
        row, title, hint = make_row("", control, "x" if hint_key else "")
        self._rows.append((title, hint, title_key, hint_key, control))
        card.add(row)

    def _wire(self) -> None:
        s = self.ctx.set_setting
        self.language.changed.connect(lambda k: s("language", k))
        self.sidebar.changed.connect(lambda k: s("sidebar_mode", k))
        self.layout_seg.changed.connect(lambda k: s("player_layout", k))
        self.backdrop.changed.connect(lambda k: s("backdrop_mode", k))
        self.album_backdrop.toggled.connect(lambda v: s("album_backdrop", v))
        self.blur.changed.connect(lambda v: s("blur", v))
        self.darkness.changed.connect(lambda v: s("darkness", v))
        self.saturation.changed.connect(lambda v: s("saturation", v))
        self.glow.changed.connect(lambda v: s("glow", v))
        self.animations.toggled.connect(lambda v: s("animations", v))
        self.ambient_motion.toggled.connect(lambda v: s("ambient_motion", v))
        self.performance.toggled.connect(lambda v: s("performance_mode", v))
        self.t_style.currentIndexChanged.connect(lambda _i: s("transition_style", self.t_style.currentData()))
        self.t_ms.changed.connect(lambda v: s("transition_ms", v))
        self.transparency.changed.connect(lambda v: s("glass_transparency", v))
        self.edge.changed.connect(lambda v: s("edge_highlight", v))
        self.refraction.toggled.connect(lambda v: s("refraction", v))
        self.refraction_strength.changed.connect(lambda v: s("refraction_strength", v))
        self.dispersion.changed.connect(lambda v: s("glass_dispersion", v))
        self.depth.changed.connect(lambda v: s("glass_depth", v))
        self.zoom.changed.connect(lambda v: s("glass_zoom", v))
        self.rim_shine.changed.connect(lambda v: s("glass_rim_shine", v))
        self.glass_blur.changed.connect(lambda v: s("glass_blur", v))
        self.corner_shape.changed.connect(lambda v: s("glass_corner_shape", v))
        self.glass_variant.changed.connect(lambda v: s("glass_variant", v))
        self.press_stretch.changed.connect(lambda v: s("glass_press_stretch", v))
        self.vis_source.currentIndexChanged.connect(lambda _i: s("visualizer_source", self.vis_source.currentData()))
        self.auto_artwork.toggled.connect(lambda value: s("auto_artwork_lookup", value))
        self.load_cover.clicked.connect(self._choose_cover)
        self.clear_cover.clicked.connect(lambda: self.ctx.set_manual_cover(None))
        self.find_artwork.clicked.connect(self._find_artwork)
        self.reset.clicked.connect(self.ctx.reset_settings)

    def _choose_cover(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, tr("ds.pick_image"), "", "Images (*.png *.jpg *.jpeg *.bmp *.webp)")
        if path:
            image = QImage(path)
            if image.isNull():
                self.ctx.notify.emit(tr("ds.bad_image"))
                return
            self.ctx.set_manual_cover(image)

    def _find_artwork(self) -> None:
        window = self.window()
        refresh = getattr(window, "refresh_artwork", None)
        if callable(refresh):
            refresh()

    # --------------------------------------------------------------- i18n
    def retranslate(self) -> None:
        self.banner.setText(tr("ds.banner"))
        for title, hint, tk, hk, control in self._rows:
            label = tr(tk)
            title.setText(label)
            control.setAccessibleName(label)
            if hint is not None and hk:
                description = tr(hk)
                hint.setText(description)
                control.setAccessibleDescription(description)
        self.c_ui.set_texts(tr("ds.card.ui"))
        self.c_bg.set_texts(tr("ds.card.bg"), tr("ds.card.bg.desc"))
        self.c_cover.set_texts(tr("ds.card.cover"))
        self.c_motion.set_texts(tr("ds.card.motion"))
        self.c_glass.set_texts(tr("ds.card.glass"))
        self.c_vis.set_texts(tr("ds.card.vis"))
        self.language.set_labels({"fa": "فارسی", "en": "English"})
        self.sidebar.set_labels({"expanded": tr("ds.sb.expanded"), "compact": tr("ds.sb.compact"),
                                 "auto": tr("ds.sb.auto")})
        self.layout_seg.set_labels({"center": tr("ds.ly.center"), "split": tr("ds.ly.split"),
                                    "floating": tr("ds.ly.floating")})
        self.backdrop.set_labels({"album": tr("ds.bd.album"), "signature": tr("ds.bd.signature"),
                                  "hybrid": tr("ds.bd.hybrid")})
        self.corner_shape.set_labels({"round": tr("ds.corner.round"), "squircle": tr("ds.corner.squircle")})
        self.glass_variant.set_labels({"regular": tr("ds.glass.regular"), "clear": tr("ds.glass.clear")})
        self.press_stretch.set_labels({"normal": tr("ds.press.normal"), "none": tr("ds.press.none")})
        for i, k in enumerate(("fade", "slide", "scale")):
            self.t_style.setItemText(i, tr(f"ds.ts.{k}"))
        for i, k in enumerate(("auto", "simulated", "loopback")):
            self.vis_source.setItemText(i, tr(f"ds.vs.{k}"))
        self.load_cover.setText(tr("ds.load_cover"))
        self.clear_cover.setText(tr("ds.clear_cover"))
        self.find_artwork.setText(tr("ds.search_artwork"))
        self.cover_note.setText(tr("ds.cover_note"))
        self._refresh_artwork_status()
        self.glass_note.setText(tr("ds.glass_note"))
        self.reset.setText(tr("ds.reset"))
        self._refresh_vis_status()

    def _refresh_vis_status(self) -> None:
        if loopback_available():
            self.vis_status.setText(tr("ds.vis_status.available"))
        else:
            self.vis_status.setText(tr("ds.vis_status.unavailable"))

    # ------------------------------------------------------------------ sync
    def on_settings(self, key: str) -> None:
        s = self.ctx.settings
        self.language.set_current(s.language)
        self.sidebar.set_current(s.sidebar_mode)
        self.layout_seg.set_current(s.player_layout)
        self.backdrop.set_current(s.backdrop_mode)
        for sw, v in ((self.album_backdrop, s.album_backdrop), (self.animations, s.animations),
                      (self.ambient_motion, s.ambient_motion), (self.performance, s.performance_mode),
                      (self.refraction, s.refraction), (self.auto_artwork, s.auto_artwork_lookup)):
            sw.blockSignals(True)
            sw.setChecked(v)
            sw.blockSignals(False)
        for row, v in ((self.blur, s.blur), (self.darkness, s.darkness), (self.saturation, s.saturation),
                       (self.glow, s.glow), (self.t_ms, s.transition_ms), (self.transparency, s.glass_transparency),
                       (self.edge, s.edge_highlight), (self.refraction_strength, s.refraction_strength),
                       (self.dispersion, s.glass_dispersion), (self.depth, s.glass_depth),
                       (self.zoom, s.glass_zoom), (self.rim_shine, s.glass_rim_shine),
                       (self.glass_blur, s.glass_blur)):
            row.set_value(v)
        self.corner_shape.set_current(s.glass_corner_shape)
        self.glass_variant.set_current(s.glass_variant)
        self.press_stretch.set_current(s.glass_press_stretch)
        for combo, v in ((self.t_style, s.transition_style), (self.vis_source, s.visualizer_source)):
            combo.blockSignals(True)
            combo.setCurrentIndex(max(0, combo.findData(v)))
            combo.blockSignals(False)
        self.clear_cover.setEnabled(self.ctx.has_manual_cover)
        self.find_artwork.setEnabled(bool(self.ctx.state.title or self.ctx.state.artist))

    def _refresh_artwork_status(self) -> None:
        status = getattr(self.ctx, "cover_status", "placeholder")
        self.artwork_status.setText(tr(f"ds.cover_status.{status}"))

    def on_cover(self) -> None:
        self.clear_cover.setEnabled(self.ctx.has_manual_cover)
        self.find_artwork.setEnabled(bool(self.ctx.state.title or self.ctx.state.artist))
        self._refresh_artwork_status()
