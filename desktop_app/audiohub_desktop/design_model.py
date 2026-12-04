"""Pure-Python models for the Audio Hub desktop/device visual designers."""
from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from typing import Any, Iterable

SCREEN_WIDTH = 320
SCREEN_HEIGHT = 240

SIDEBAR_MODES = {"expanded", "compact", "auto"}
PLAYER_LAYOUTS = {"floating", "center", "split"}
BACKDROP_MODES = {"album", "signature", "hybrid"}
WIDGET_TARGETS = {"desktop", "device", "universal"}
DEVICE_WIDGET_KINDS = {
    "cover", "title", "artist", "progress", "clock", "volume",
    "visualizer", "status", "rgb", "custom", "shape",
}
MAX_ELEMENTS = 48
MIN_W, MIN_H = 12.0, 8.0


@dataclass
class LayoutElement:
    kind: str
    title: str
    x: float
    y: float
    width: float
    height: float
    color: str = "#2c8eac"
    visible: bool = True
    z: float = 0.0
    opacity: float = 100.0
    font_size: float = 9.0
    rotation: float = 0.0
    border_radius: float = 5.0
    text_color: str = "#f0fbff"
    align: str = "center"
    text: str = ""

    def normalized(self) -> "LayoutElement":
        kind = self.kind if self.kind in DEVICE_WIDGET_KINDS else "custom"
        width = max(MIN_W, min(float(SCREEN_WIDTH), float(self.width)))
        height = max(MIN_H, min(float(SCREEN_HEIGHT), float(self.height)))
        x = max(0.0, min(float(SCREEN_WIDTH) - width, float(self.x)))
        y = max(0.0, min(float(SCREEN_HEIGHT) - height, float(self.y)))
        title = str(self.title or "Widget")[:48]
        color = str(self.color or "#2c8eac")
        if not (len(color) in {4, 7, 9} and color.startswith("#")):
            color = "#2c8eac"
        return LayoutElement(
            kind, title, x, y, width, height, color, bool(self.visible),
            max(-1000.0, min(1000.0, float(self.z))),
            max(0.0, min(100.0, float(self.opacity))),
            max(5.0, min(48.0, float(self.font_size))),
            max(-180.0, min(180.0, float(self.rotation))),
            max(0.0, min(40.0, float(self.border_radius))),
            str(self.text_color or "#f0fbff"),
            self.align if self.align in {"left", "center", "right"} else "center",
            str(self.text or "")[:64],
        )


def normalize_layout(elements: Iterable[dict[str, Any] | LayoutElement]) -> list[LayoutElement]:
    result: list[LayoutElement] = []
    for raw in elements:
        if len(result) >= MAX_ELEMENTS:
            break
        try:
            if isinstance(raw, LayoutElement):
                item = raw
            else:
                item = LayoutElement(
                    kind=str(raw.get("kind", "custom")),
                    title=str(raw.get("title", "Widget")),
                    x=float(raw.get("x", 0)),
                    y=float(raw.get("y", 0)),
                    width=float(raw.get("width", 80)),
                    height=float(raw.get("height", 24)),
                    color=str(raw.get("color", "#2c8eac")),
                    visible=bool(raw.get("visible", True)),
                    z=float(raw.get("z", 0)),
                    opacity=float(raw.get("opacity", 100)),
                    font_size=float(raw.get("font_size", 9)),
                    rotation=float(raw.get("rotation", 0)),
                    border_radius=float(raw.get("border_radius", 5)),
                    text_color=str(raw.get("text_color", "#f0fbff")),
                    align=str(raw.get("align", "center")),
                    text=str(raw.get("text", "")),
                )
            result.append(item.normalized())
        except (TypeError, ValueError, OverflowError):
            continue
    return result


def serialize_layout(elements: Iterable[dict[str, Any] | LayoutElement]) -> str:
    normalized = normalize_layout(elements)
    return json.dumps([asdict(item) for item in normalized], ensure_ascii=False, separators=(",", ":"))


def parse_layout(payload: str | bytes | None) -> list[LayoutElement]:
    if not payload:
        return []
    try:
        data = json.loads(payload)
    except (TypeError, ValueError, json.JSONDecodeError):
        return []
    if not isinstance(data, list):
        return []
    return normalize_layout(item for item in data if isinstance(item, dict))


def serialize_widget_definition(name: str, target: str, components: Iterable[str]) -> str:
    target = target if target in WIDGET_TARGETS else "desktop"
    clean_components = [str(item)[:40] for item in components if str(item).strip()][:32]
    return json.dumps({
        "name": str(name or "Custom Widget")[:48],
        "target": target,
        "components": clean_components,
        "version": 1,
    }, ensure_ascii=False, separators=(",", ":"))


# --------------------------------------------------------------------------- #
# Editable document with undo / redo
# --------------------------------------------------------------------------- #
GRID_SIZES = (4, 8, 10, 16)

DEFAULT_SIZES = {
    "cover": (96, 96), "title": (190, 26), "artist": (190, 20), "progress": (280, 10),
    "clock": (90, 28), "volume": (80, 20), "visualizer": (140, 44), "status": (96, 20),
    "rgb": (70, 16), "custom": (100, 28), "shape": (80, 40),
}


def default_device_layout() -> list[LayoutElement]:
    """A sensible starting Home screen for the 320×240 panel."""
    return [
        LayoutElement("cover", "Album Cover", 16, 22, 104, 104, "#173a58", True, 1, 100, 9, 0, 10),
        LayoutElement("title", "Track Title", 132, 30, 176, 28, "#00000000", True, 2, 100, 16, 0, 0, "#f0fbff", "left"),
        LayoutElement("artist", "Artist", 132, 62, 176, 20, "#00000000", True, 3, 100, 11, 0, 0, "#9fb6cc", "left"),
        LayoutElement("visualizer", "Visualizer", 132, 90, 176, 38, "#2aa9c9", True, 4, 100, 9, 0, 3),
        LayoutElement("progress", "Progress", 16, 150, 288, 8, "#2aa9c9", True, 5, 100, 9, 0, 4),
        LayoutElement("clock", "Clock", 16, 172, 88, 26, "#00000000", True, 6, 100, 15, 0, 0, "#f0fbff", "left"),
        LayoutElement("status", "BT Status", 112, 174, 108, 22, "#134a3e", True, 7, 100, 10, 0, 11, "#7ff0c8"),
        LayoutElement("volume", "Volume", 228, 174, 76, 22, "#173a58", True, 8, 100, 10, 0, 11),
    ]


class LayoutDocument:
    """Ordered element list with undo/redo (JSON snapshots, bounded)."""

    HISTORY_LIMIT = 100

    def __init__(self, elements: Iterable[LayoutElement | dict[str, Any]] | None = None):
        self.elements: list[LayoutElement] = normalize_layout(elements or [])
        self._undo: list[str] = []
        self._redo: list[str] = []

    # --- history ---------------------------------------------------------
    def snapshot(self) -> str:
        return serialize_layout(self.elements)

    def checkpoint(self) -> None:
        """Record the current state *before* a mutation."""
        snap = self.snapshot()
        if self._undo and self._undo[-1] == snap:
            return
        self._undo.append(snap)
        del self._undo[:-self.HISTORY_LIMIT]
        self._redo.clear()

    @property
    def can_undo(self) -> bool:
        return bool(self._undo)

    @property
    def can_redo(self) -> bool:
        return bool(self._redo)

    def undo(self) -> bool:
        if not self._undo:
            return False
        self._redo.append(self.snapshot())
        self.elements = parse_layout(self._undo.pop())
        return True

    def redo(self) -> bool:
        if not self._redo:
            return False
        self._undo.append(self.snapshot())
        self.elements = parse_layout(self._redo.pop())
        return True

    # --- editing ---------------------------------------------------------
    def _renumber(self) -> None:
        for index, element in enumerate(self.elements):
            element.z = float(index)

    def add(self, kind: str, title: str | None = None) -> int:
        if len(self.elements) >= MAX_ELEMENTS:
            return -1
        self.checkpoint()
        w, h = DEFAULT_SIZES.get(kind, DEFAULT_SIZES["custom"])
        n = len(self.elements)
        item = LayoutElement(kind if kind in DEVICE_WIDGET_KINDS else "custom",
                             title or kind.title(), 20 + (n * 12) % 120, 20 + (n * 10) % 100, w, h,
                             color="#2c8eac", z=n).normalized()
        self.elements.append(item)
        self._renumber()
        return len(self.elements) - 1

    def remove(self, index: int) -> bool:
        if not 0 <= index < len(self.elements):
            return False
        self.checkpoint()
        del self.elements[index]
        self._renumber()
        return True

    def duplicate(self, index: int) -> int:
        if not 0 <= index < len(self.elements) or len(self.elements) >= MAX_ELEMENTS:
            return -1
        self.checkpoint()
        src = self.elements[index]
        copy = LayoutElement(**{**asdict(src), "title": (src.title + " copy")[:48],
                                "x": src.x + 10, "y": src.y + 10}).normalized()
        self.elements.insert(index + 1, copy)
        self._renumber()
        return index + 1

    def move_layer(self, index: int, step: int) -> int:
        """Move an element up (+1, towards front) or down (-1). Returns new index."""
        new = index + step
        if not (0 <= index < len(self.elements) and 0 <= new < len(self.elements)):
            return index
        self.checkpoint()
        self.elements[index], self.elements[new] = self.elements[new], self.elements[index]
        self._renumber()
        return new

    def update(self, index: int, **changes: Any) -> None:
        if not 0 <= index < len(self.elements):
            return
        data = asdict(self.elements[index])
        data.update(changes)
        self.elements[index] = LayoutElement(**data).normalized()


# --------------------------------------------------------------------------- #
# Profiles (name -> layout JSON) and custom widget definitions
# --------------------------------------------------------------------------- #
DEFAULT_PROFILE = "Default"


def parse_profiles(payload: str | None) -> dict[str, str]:
    """Decode the stored profile map; always returns at least the default profile."""
    profiles: dict[str, str] = {}
    try:
        data = json.loads(payload) if payload else {}
    except (TypeError, ValueError):
        data = {}
    if isinstance(data, dict):
        for name, layout in data.items():
            if isinstance(name, str) and isinstance(layout, str) and name.strip():
                profiles[name.strip()[:40]] = serialize_layout(parse_layout(layout))
    if not profiles:
        profiles[DEFAULT_PROFILE] = serialize_layout(default_device_layout())
    return profiles


def dump_profiles(profiles: dict[str, str]) -> str:
    return json.dumps(profiles, ensure_ascii=False, separators=(",", ":"))


COMPONENT_TYPES = ("text", "shape", "image", "visualizer", "track", "volume")


@dataclass
class CustomWidgetDef:
    name: str = "Custom Widget"
    target: str = "desktop"
    components: list = None  # list[dict(type, text, color)]

    def __post_init__(self):
        if self.components is None:
            self.components = []

    def normalized(self) -> "CustomWidgetDef":
        comps = []
        for c in list(self.components)[:24]:
            if not isinstance(c, dict) or c.get("type") not in COMPONENT_TYPES:
                continue
            color = str(c.get("color", "#2c8eac"))
            if not (len(color) in {4, 7, 9} and color.startswith("#")):
                color = "#2c8eac"
            comps.append({"type": c["type"], "text": str(c.get("text", ""))[:64], "color": color})
        return CustomWidgetDef(str(self.name or "Custom Widget")[:48].strip() or "Custom Widget",
                               self.target if self.target in WIDGET_TARGETS else "desktop", comps)


def serialize_custom_widgets(defs: Iterable[CustomWidgetDef]) -> str:
    return json.dumps([asdict(d.normalized()) for d in defs], ensure_ascii=False, separators=(",", ":"))


def parse_custom_widgets(payload: str | None) -> list[CustomWidgetDef]:
    try:
        data = json.loads(payload) if payload else []
    except (TypeError, ValueError):
        return []
    out = []
    if isinstance(data, list):
        for item in data:
            if isinstance(item, dict):
                out.append(CustomWidgetDef(str(item.get("name", "")), str(item.get("target", "desktop")),
                                           item.get("components") if isinstance(item.get("components"), list) else []).normalized())
    return out
