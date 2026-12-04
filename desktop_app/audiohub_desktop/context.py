"""Application context shared by all pages: settings, device state, cover, link."""
from __future__ import annotations

from dataclasses import asdict, fields
from typing import Any, Callable

from PySide6.QtCore import QObject, QSettings, Signal
from PySide6.QtGui import QColor, QImage

from .artwork import DEFAULT_PALETTE, extract_palette, placeholder_cover
from .protocol import DeviceState
from .settings import DesktopSettings


class AppContext(QObject):
    settings_changed = Signal(str)          # key ("*" = everything)
    state_changed = Signal()
    connection_changed = Signal(bool, str)
    cover_changed = Signal()
    track_changed = Signal(str, str, str)
    bands_ready = Signal(list)
    log_message = Signal(str)
    notify = Signal(str)                    # short user-facing toast / status text

    def __init__(self, store: QSettings):
        super().__init__()
        self.store = store
        self.settings = DesktopSettings.load(store)
        self.state = DeviceState()
        self.connected = False
        self.demo = False
        self.detail = ""
        self._sender: Callable[[bytes], bool] | None = None
        self.cover_image = QImage()
        self.cover_is_placeholder = True
        self.cover_source = "placeholder"
        self.cover_status = "placeholder"
        self.palette: list[QColor] = list(DEFAULT_PALETTE)
        self._track_key = ""
        self._manual_cover = QImage()
        self._fetched_cover = QImage()
        self._fetched_track_key = ""
        self._fetched_source = "online"

    # ---- settings ---------------------------------------------------------
    def set_setting(self, key: str, value: Any) -> None:
        if key not in {f.name for f in fields(self.settings)}:
            raise KeyError(key)
        data = asdict(self.settings)
        data[key] = value
        new = DesktopSettings.from_dict(data)
        if getattr(new, key) == getattr(self.settings, key):
            return
        self.settings = new
        self.settings.save(self.store)
        self.settings_changed.emit(key)

    def reset_settings(self) -> None:
        keep_port = self.settings.last_port
        self.settings = DesktopSettings(last_port=keep_port)
        self.settings.save(self.store)
        self.settings_changed.emit("*")

    # ---- transport --------------------------------------------------------
    def set_sender(self, sender: Callable[[bytes], bool] | None) -> None:
        self._sender = sender

    def send(self, payload: bytes) -> bool:
        if not self.connected or self._sender is None:
            self.notify.emit("not_connected")
            return False
        return bool(self._sender(payload))

    # ---- device state -----------------------------------------------------
    def apply_state(self, data: dict[str, Any]) -> None:
        for key, value in data.items():
            if hasattr(self.state, key) and key != "extra":
                setattr(self.state, key, value)
        self.state.extra = data.get("extra", {})
        self.state.connected = True
        self.update_track()
        self.state_changed.emit()

    def set_connection(self, connected: bool, detail: str) -> None:
        self.connected, self.detail = connected, detail
        if not connected:
            self.state = DeviceState()
            self.update_track()
        self.connection_changed.emit(connected, detail)
        self.state_changed.emit()

    # ---- cover ------------------------------------------------------------
    @staticmethod
    def track_key(title: str, artist: str, album: str) -> str:
        return f"{title}|{artist}|{album}"

    def update_track(self) -> None:
        s = self.state
        key = self.track_key(s.title, s.artist, s.album) if (s.title or s.artist) else ""
        if key == self._track_key:
            return
        self._track_key = key
        self._manual_cover = QImage()
        self._fetched_cover = QImage()
        self._fetched_track_key = ""
        self._fetched_source = "online"
        self.cover_source = "placeholder"
        self.cover_status = "searching" if key and self.settings.auto_artwork_lookup else "placeholder"
        self._rebuild_cover()
        self.track_changed.emit(s.title, s.artist, s.album)

    @property
    def current_track_key(self) -> str:
        return self._track_key

    def set_manual_cover(self, image: QImage | None) -> None:
        self._manual_cover = image if image is not None and not image.isNull() else QImage()
        if not self._manual_cover.isNull():
            self.cover_status = "manual"
        elif self._fetched_track_key == self._track_key and not self._fetched_cover.isNull():
            self.cover_status = self._fetched_source
        else:
            self.cover_status = "searching" if self._track_key and self.settings.auto_artwork_lookup else "placeholder"
        self._rebuild_cover()

    def set_cover_status(self, track_key: str, status: str) -> None:
        if track_key != self._track_key or not self._manual_cover.isNull():
            return
        if status == "disabled" and self._fetched_track_key == track_key and not self._fetched_cover.isNull():
            return
        self.cover_status = status
        self.cover_changed.emit()

    def set_fetched_cover(self, track_key: str, image: QImage, source: str = "online") -> None:
        if track_key != self._track_key or image is None or image.isNull() or not self._manual_cover.isNull():
            return
        self._fetched_cover = image
        self._fetched_track_key = track_key
        self._fetched_source = source if source in ("cache", "online") else "online"
        self.cover_source = self._fetched_source
        self.cover_status = self._fetched_source
        self._rebuild_cover()

    @property
    def has_manual_cover(self) -> bool:
        return not self._manual_cover.isNull()

    def _rebuild_cover(self) -> None:
        if not self._manual_cover.isNull():
            image, placeholder, source = self._manual_cover, False, "manual"
            self.cover_status = "manual"
        elif self._fetched_track_key == self._track_key and not self._fetched_cover.isNull():
            image, placeholder, source = self._fetched_cover, False, self._fetched_source
            self.cover_status = self._fetched_source
        else:
            image, placeholder, source = placeholder_cover(self._track_key or "audio-hub"), True, "placeholder"
        self.cover_image, self.cover_is_placeholder, self.cover_source = image, placeholder, source
        self.palette = extract_palette(image, 3)
        self.cover_changed.emit()
