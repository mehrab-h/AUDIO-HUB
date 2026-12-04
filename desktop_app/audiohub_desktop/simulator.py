"""Software model of the Audio Hub ESP32-S3 host side (AHPC v1).

It mirrors the behaviour of ``processHostProtocol`` in the S3 firmware
(Stage 6.9.11): lines are matched case-insensitively, ``HELLO`` is sent once
per power cycle, every ``GET`` is answered with a ``STATE`` line and every
command is answered with ``ACK``/``NACK``. It is used by Demo mode, by the
unit tests and by the pty based end-to-end test, so the desktop app can be
verified without hardware.  It is *not* a claim about real hardware behaviour.
"""
from __future__ import annotations

from dataclasses import dataclass

FIRMWARE_VERSION = "6.9.11"

SAMPLE_TRACKS = (
    ("Midnight City", "M83", "Hurry Up, We're Dreaming", 243_000),
    ("Instant Crush", "Daft Punk", "Random Access Memories", 337_000),
    ("شب‌های روشن", "همایون شجریان", "آلبوم نمونه", 214_000),
    ("Nightcall", "Kavinsky", "OutRun", 258_000),
)


def _hex(text: str) -> str:
    return text.encode("utf-8").hex().upper()


@dataclass
class _Rgb:
    enabled: bool = False
    effect: int = 0
    brightness: int = 35
    speed: int = 5
    hue: int = 198
    sensitivity: int = 5


class AhpcSimulator:
    def __init__(self, *, connected_phone: bool = True, rgb_hw: bool = False):
        self.hello_sent = False
        self.a2dp = connected_phone
        self.avrc = connected_phone
        self.play = 1 if connected_phone else 255
        self.volume = 92
        self.position_ms = 73_000
        self.track_index = 0
        self.source = 1 if connected_phone else 0
        self.backlight = 200
        self.dark = True
        self.english_font = 0
        self.persian_font = 0
        self.english_size = 0
        self.menu_size = 0
        self.rgb = _Rgb()
        self.rgb_hw = rgb_hw
        self.rgb_leds = 0
        self.uptime_ms = 5_000
        self.log: list[str] = []

    # ------------------------------------------------------------------ model
    @property
    def track(self):
        return SAMPLE_TRACKS[self.track_index % len(SAMPLE_TRACKS)]

    def tick(self, delta_ms: int) -> None:
        self.uptime_ms += delta_ms
        if self.play == 1:
            self.position_ms += delta_ms
            if self.position_ms >= self.track[3]:
                self._change_track(1)

    def _change_track(self, step: int) -> None:
        self.track_index = (self.track_index + step) % len(SAMPLE_TRACKS)
        self.position_ms = 0

    # ----------------------------------------------------------------- output
    def state_line(self) -> str:
        title, artist, album, duration = self.track
        parts = [
            f"uptime={self.uptime_ms}", f"a2dp={int(self.a2dp)}", f"avrc={int(self.avrc)}",
            f"play={self.play}", f"vol={self.volume}", f"pos={self.position_ms}",
            f"dur={duration}", f"source={self.source}",
            f"backlight={self.backlight}", f"theme={int(self.dark)}",
            f"english_font={self.english_font}", f"persian_font={self.persian_font}",
            f"english_size={self.english_size}", f"menu_size={self.menu_size}",
            f"rgb_on={int(self.rgb.enabled)}", f"rgb_effect={self.rgb.effect}",
            f"rgb_brightness={self.rgb.brightness}", f"rgb_speed={self.rgb.speed}",
            f"rgb_hue={self.rgb.hue}", f"rgb_sensitivity={self.rgb.sensitivity}",
            f"rgb_hw={int(self.rgb_hw)}", f"rgb_leds={self.rgb_leds}",
            f"title_hex={_hex(title)}", f"artist_hex={_hex(artist)}", f"album_hex={_hex(album)}",
        ]
        return "AHPC/1|STATE|" + "|".join(parts)

    @staticmethod
    def _reply(ok: bool, operation: str, detail: str = "") -> str:
        return f"AHPC/1|{'ACK' if ok else 'NACK'}|{operation}|{detail}"

    @staticmethod
    def _number(text: str, low: int, high: int):
        try:
            value = int(text, 10)
        except ValueError:
            return None
        return value if low <= value <= high else None

    # ---------------------------------------------------------------- handler
    def handle(self, line: str) -> list[str]:
        """Process one request line and return the response lines."""
        raw = line.strip().lower()
        if not raw.startswith("ahpc/1|"):
            return []
        self.log.append(raw)
        parts = raw.split("|")
        operation = parts[1] if len(parts) > 1 else ""
        if not operation:
            return [self._reply(False, "FRAME", "missing_operation")]
        if operation == "get":
            out = []
            if not self.hello_sent:
                out.append(f"AHPC/1|HELLO|{FIRMWARE_VERSION}|1")
                self.hello_sent = True
            out.append(self.state_line())
            return out
        if operation == "ping":
            return [f"AHPC/1|PONG|{FIRMWARE_VERSION}"]
        if operation == "cmd":
            return self._cmd(parts[2:])
        if operation == "set":
            return self._set(parts[2:])
        if operation == "rgb":
            return self._rgb(parts[2:])
        return [self._reply(False, "FRAME", "unknown_operation")]

    def _cmd(self, args: list[str]) -> list[str]:
        if not args:
            return [self._reply(False, "CMD", "missing_action")]
        action = args[0]
        link_ok = self.a2dp and self.avrc
        if action in {"play", "pause", "toggle", "stop", "next", "previous",
                      "seek_forward", "seek_backward"}:
            if not link_ok:
                return [self._reply(False, "CMD", action)]
            if action == "play":
                self.play = 1
            elif action == "pause":
                self.play = 2
            elif action == "toggle":
                self.play = 2 if self.play == 1 else 1
            elif action == "stop":
                self.play, self.position_ms = 0, 0
            elif action == "next":
                self._change_track(1)
            elif action == "previous":
                if self.position_ms > 3000:
                    self.position_ms = 0
                else:
                    self._change_track(-1)
            elif action == "seek_forward":
                self.position_ms = min(self.track[3] - 1, self.position_ms + 10_000)
            else:
                self.position_ms = max(0, self.position_ms - 10_000)
            return [self._reply(True, "CMD", action)]
        return [self._reply(False, "CMD", "unknown_action")]

    def _set(self, args: list[str]) -> list[str]:
        if len(args) != 2:
            return [self._reply(False, "SET", "invalid_arguments")]
        name, value = args
        ranged = {
            "volume": ("volume", 0, 150, "volume_range_0_150"),
            "english_font": ("english_font", 0, 1, "english_font_range_0_1"),
            "persian_font": ("persian_font", 0, 2, "persian_font_range_0_2"),
            "english_size": ("english_size", 0, 2, "english_size_range_0_2"),
            "menu_size": ("menu_size", 0, 1, "menu_size_range_0_1"),
        }
        if name == "backlight":
            number = self._number(value, 0, 255)
            if number is None:
                return [self._reply(False, "SET", "backlight_unavailable_or_invalid")]
            self.backlight = number
            return [self._reply(True, "SET", "backlight")]
        if name == "theme":
            if value not in {"dark", "light"}:
                return [self._reply(False, "SET", "theme_must_be_dark_or_light")]
            self.dark = value == "dark"
            return [self._reply(True, "SET", "theme")]
        if name in ranged:
            attr, low, high, error = ranged[name]
            number = self._number(value, low, high)
            if number is None:
                return [self._reply(False, "SET", error)]
            setattr(self, attr, number)
            return [self._reply(True, "SET", name)]
        return [self._reply(False, "SET", "unknown_setting")]

    def _rgb(self, args: list[str]) -> list[str]:
        if len(args) != 6:
            return [self._reply(False, "RGB", "expected_6_values")]
        limits = ((0, 1), (0, 5), (0, 100), (1, 10), (0, 359), (1, 10))
        values = [self._number(a, lo, hi) for a, (lo, hi) in zip(args, limits)]
        if any(v is None for v in values):
            return [self._reply(False, "RGB", "value_out_of_range")]
        en, effect, bright, speed, hue, sens = values
        self.rgb = _Rgb(bool(en), effect, bright, speed, hue, sens)
        return [self._reply(True, "RGB", "profile")]
