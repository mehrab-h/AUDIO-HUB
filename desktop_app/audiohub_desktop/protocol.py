"""Audio Hub PC Protocol (AHPC) v1. Newline-delimited UTF-8/ASCII transport."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

PREFIX = "AHPC/1"


@dataclass(slots=True)
class DeviceState:
    connected: bool = False
    firmware: str = "Unknown"
    uptime_ms: int = 0
    a2dp: bool = False
    avrc: bool = False
    playback: int = 255  # 0 stopped, 1 playing, 2 paused, 255 unknown
    volume: int = -1
    position_ms: int = 0
    duration_ms: int = 0
    source: int = 0  # 0 unknown, 1 Bluetooth, 2 AUX
    backlight: int = 200
    theme: int = 1  # 1 dark, 0 light
    english_font: int = 0
    persian_font: int = 0
    english_size: int = 0
    menu_size: int = 0
    rgb_on: bool = False
    rgb_effect: int = 0
    rgb_brightness: int = 35
    rgb_speed: int = 5
    rgb_hue: int = 198
    rgb_sensitivity: int = 5
    rgb_hw: bool = False
    rgb_leds: int = 0
    title: str = ""
    artist: str = ""
    album: str = ""
    extra: dict[str, str] = field(default_factory=dict)


def command_get() -> bytes:
    return f"{PREFIX}|GET\n".encode("ascii")


def command_ping() -> bytes:
    return f"{PREFIX}|PING\n".encode("ascii")


def command_playback(action: str) -> bytes:
    allowed = {"play", "pause", "toggle", "stop", "next", "previous", "seek_forward", "seek_backward"}
    action = action.strip().lower()
    if action not in allowed:
        raise ValueError(f"Unsupported playback command: {action}")
    return f"{PREFIX}|CMD|{action}\n".encode("ascii")


def command_set(name: str, value: str | int) -> bytes:
    allowed = {"volume", "backlight", "theme", "english_font", "persian_font", "english_size", "menu_size"}
    name = name.strip().lower()
    if name not in allowed:
        raise ValueError(f"Unsupported setting: {name}")
    text = str(value).strip().lower()
    if any(ch in text for ch in "|\r\n"):
        raise ValueError("Invalid setting value")
    return f"{PREFIX}|SET|{name}|{text}\n".encode("ascii")


def command_rgb(enabled: bool, effect: int, brightness: int, speed: int, hue: int, sensitivity: int) -> bytes:
    values = (int(enabled), int(effect), int(brightness), int(speed), int(hue), int(sensitivity))
    ranges = ((0, 1), (0, 5), (0, 100), (1, 10), (0, 359), (1, 10))
    for value, (low, high) in zip(values, ranges):
        if not low <= value <= high:
            raise ValueError(f"RGB value {value} outside {low}..{high}")
    return (f"{PREFIX}|RGB|" + "|".join(map(str, values)) + "\n").encode("ascii")


def _decode_hex(value: str) -> str:
    if not value:
        return ""
    try:
        return bytes.fromhex(value).decode("utf-8", errors="replace")
    except (ValueError, UnicodeDecodeError):
        return ""


def parse_device_line(line: str) -> tuple[str, dict[str, Any]] | None:
    """Return (message_kind, parsed_data) for AHPC lines; ignore debug output."""
    raw = line.strip()
    if not raw.startswith(PREFIX + "|"):
        return None
    parts = raw.split("|")
    if len(parts) < 2:
        return None
    kind = parts[1].upper()
    if kind == "HELLO":
        return kind, {"firmware": parts[2] if len(parts) > 2 else "Unknown",
                      "protocol": parts[3] if len(parts) > 3 else "1"}
    if kind == "PONG":
        return kind, {"firmware": parts[2] if len(parts) > 2 else "Unknown"}
    if kind in {"ACK", "NACK"}:
        return kind, {"operation": parts[2] if len(parts) > 2 else "",
                      "detail": parts[3] if len(parts) > 3 else ""}
    if kind != "STATE":
        return kind, {"raw": raw}

    fields: dict[str, str] = {}
    for item in parts[2:]:
        if "=" in item:
            key, value = item.split("=", 1)
            fields[key] = value

    def integer(key: str, default: int = 0) -> int:
        try:
            return int(fields.get(key, str(default)), 10)
        except (TypeError, ValueError):
            return default

    state = {
        "uptime_ms": integer("uptime"),
        "a2dp": bool(integer("a2dp")),
        "avrc": bool(integer("avrc")),
        "playback": integer("play", 255),
        "volume": integer("vol", -1),
        "position_ms": integer("pos"),
        "duration_ms": integer("dur"),
        "source": integer("source"),
        "backlight": integer("backlight", 200),
        "theme": integer("theme", 1),
        "english_font": integer("english_font"),
        "persian_font": integer("persian_font"),
        "english_size": integer("english_size"),
        "menu_size": integer("menu_size"),
        "rgb_on": bool(integer("rgb_on")),
        "rgb_effect": integer("rgb_effect"),
        "rgb_brightness": integer("rgb_brightness", 35),
        "rgb_speed": integer("rgb_speed", 5),
        "rgb_hue": integer("rgb_hue", 198),
        "rgb_sensitivity": integer("rgb_sensitivity", 5),
        "rgb_hw": bool(integer("rgb_hw")),
        "rgb_leds": integer("rgb_leds"),
        "title": _decode_hex(fields.get("title_hex", "")),
        "artist": _decode_hex(fields.get("artist_hex", "")),
        "album": _decode_hex(fields.get("album_hex", "")),
        "extra": fields,
    }
    return kind, state
