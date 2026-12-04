"""Desktop-only preferences (never sent to the device)."""
from __future__ import annotations

from dataclasses import dataclass, fields, asdict
from typing import Any

LANGUAGES = ("fa", "en")
SIDEBAR_MODES = ("expanded", "compact", "auto")
PLAYER_LAYOUTS = ("center", "split", "floating")
BACKDROP_MODES = ("album", "signature", "hybrid")
TRANSITION_STYLES = ("fade", "slide", "scale")
VISUALIZER_SOURCES = ("auto", "simulated", "loopback")
GLASS_VARIANTS = ("regular", "clear")
GLASS_CORNER_SHAPES = ("round", "squircle")
GLASS_PRESS_STRETCH = ("normal", "none")

RANGES: dict[str, tuple[int, int]] = {
    "blur": (0, 100),
    "darkness": (0, 100),
    "saturation": (0, 100),
    "glow": (0, 100),
    "transition_ms": (100, 1200),
    "glass_transparency": (0, 100),
    "edge_highlight": (0, 100),
    "refraction_strength": (0, 100),
    "glass_dispersion": (0, 100),
    "glass_depth": (5, 50),
    "glass_zoom": (80, 140),
    "glass_rim_shine": (0, 150),
    "glass_blur": (0, 100),
}

CHOICES: dict[str, tuple[str, ...]] = {
    "language": LANGUAGES,
    "sidebar_mode": SIDEBAR_MODES,
    "player_layout": PLAYER_LAYOUTS,
    "backdrop_mode": BACKDROP_MODES,
    "transition_style": TRANSITION_STYLES,
    "visualizer_source": VISUALIZER_SOURCES,
    "glass_variant": GLASS_VARIANTS,
    "glass_corner_shape": GLASS_CORNER_SHAPES,
    "glass_press_stretch": GLASS_PRESS_STRETCH,
}


@dataclass
class DesktopSettings:
    language: str = "fa"
    sidebar_mode: str = "expanded"
    player_layout: str = "center"
    backdrop_mode: str = "hybrid"
    album_backdrop: bool = True
    blur: int = 70
    darkness: int = 55
    saturation: int = 80
    glow: int = 60
    animations: bool = True
    ambient_motion: bool = True
    transition_ms: int = 450
    transition_style: str = "fade"
    glass_transparency: int = 55
    edge_highlight: int = 60
    refraction: bool = True
    refraction_strength: int = 50
    glass_dispersion: int = 60
    glass_depth: int = 30
    glass_zoom: int = 100
    glass_rim_shine: int = 100
    glass_blur: int = 32
    glass_variant: str = "regular"
    glass_corner_shape: str = "round"
    glass_press_stretch: str = "normal"
    performance_mode: bool = False
    visualizer_source: str = "auto"
    auto_artwork_lookup: bool = True
    last_port: str = ""

    def sanitized(self) -> "DesktopSettings":
        """Return a copy whose every field is valid (clamped / defaulted)."""
        defaults = DesktopSettings()
        clean: dict[str, Any] = {}
        for f in fields(self):
            value = getattr(self, f.name)
            default = getattr(defaults, f.name)
            if f.name in CHOICES:
                clean[f.name] = value if value in CHOICES[f.name] else default
            elif f.name in RANGES:
                low, high = RANGES[f.name]
                try:
                    clean[f.name] = max(low, min(high, int(value)))
                except (TypeError, ValueError):
                    clean[f.name] = default
            elif isinstance(default, bool):
                clean[f.name] = _to_bool(value, default)
            else:
                clean[f.name] = str(value) if value is not None else default
        return DesktopSettings(**clean)

    @property
    def motion_enabled(self) -> bool:
        return self.animations and not self.performance_mode

    @property
    def ambient_animated(self) -> bool:
        return self.motion_enabled and self.ambient_motion

    @property
    def rtl(self) -> bool:
        return self.language == "fa"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "DesktopSettings":
        known = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in data.items() if k in known}).sanitized()

    # QSettings persistence ---------------------------------------------------
    @classmethod
    def load(cls, store) -> "DesktopSettings":
        raw = {}
        for f in fields(cls):
            value = store.value(f"desktop/{f.name}")
            if value is not None:
                raw[f.name] = value
        return cls.from_dict(raw)

    def save(self, store) -> None:
        for key, value in self.sanitized().to_dict().items():
            store.setValue(f"desktop/{key}", value)
        store.sync()


def _to_bool(value: Any, default: bool) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    if isinstance(value, str):
        text = value.strip().lower()
        if text in {"true", "1", "yes", "on"}:
            return True
        if text in {"false", "0", "no", "off"}:
            return False
    return default
