"""Asynchronous online artwork lookup with a persistent local cache."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import urllib.error
import urllib.request

from PySide6.QtCore import QByteArray, QBuffer, QIODevice, QStandardPaths, QThread, Signal, QSize, Qt
from PySide6.QtGui import QImage, QImageReader

from .artwork_lookup import build_search_url, select_artwork_url

MAX_ARTWORK_BYTES = 6 * 1024 * 1024
NETWORK_TIMEOUT_SECONDS = 4.5


def artwork_cache_dir() -> Path:
    root = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.CacheLocation)
    if not root:
        root = os.path.join(os.environ.get("LOCALAPPDATA", str(Path.home())), "AudioHub", "Cache")
    path = Path(root) / "artwork"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _read_url(url: str, *, timeout: float = NETWORK_TIMEOUT_SECONDS, max_bytes: int = MAX_ARTWORK_BYTES) -> bytes:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "AudioHubDesktop/0.3.1 (album artwork lookup)", "Accept": "image/*,application/json"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        length = response.headers.get("Content-Length")
        if length and int(length) > max_bytes:
            raise ValueError("Artwork response is larger than the allowed size")
        data = response.read(max_bytes + 1)
    if not data or len(data) > max_bytes:
        raise ValueError("Artwork response is empty or too large")
    return data


def lookup_artwork_bytes(title: str, artist: str = "", album: str = "") -> bytes:
    """Query iTunes and return the best image bytes or raise a useful error."""
    api_data = _read_url(build_search_url(title, artist, album), max_bytes=1_500_000)
    try:
        results = json.loads(api_data.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("Artwork search returned invalid data") from exc
    url = select_artwork_url(results.get("results", []), title, artist, album)
    if not url:
        raise LookupError("No confident artwork match was found")
    return _read_url(url)


class ArtworkLookupWorker(QThread):
    """Fetch one track's artwork without blocking the Qt UI thread."""

    artwork_ready = Signal(str, object, str)  # track key, QImage, source (cache/online)
    artwork_failed = Signal(str, str)         # track key, error

    def __init__(self, track_key: str, title: str, artist: str, album: str = "", parent=None):
        super().__init__(parent)
        self.track_key = track_key
        self.title = title
        self.artist = artist
        self.album = album

    def run(self) -> None:
        key_digest = hashlib.sha256(self.track_key.encode("utf-8", "replace")).hexdigest()
        cache_path: Path | None = None
        try:
            cache_path = artwork_cache_dir() / f"{key_digest}.png"
        except OSError:
            # A cache permission issue must not prevent a one-time online lookup.
            cache_path = None
        if cache_path is not None and cache_path.is_file():
            cached = QImage(str(cache_path))
            if not cached.isNull():
                self.artwork_ready.emit(self.track_key, cached, "cache")
                return
            try:
                cache_path.unlink(missing_ok=True)
            except OSError:
                pass
        try:
            data = lookup_artwork_bytes(self.title, self.artist, self.album)
            # Inspect dimensions before decoding; scaled decoding avoids needlessly
            # allocating a huge full-resolution bitmap for a small album thumbnail.
            buffer = QBuffer()
            buffer.setData(QByteArray(data))
            if not buffer.open(QIODevice.OpenModeFlag.ReadOnly):
                raise ValueError("Could not open downloaded artwork data")
            reader = QImageReader(buffer)
            reader.setAutoTransform(True)
            dimensions = reader.size()
            if dimensions.isValid():
                if dimensions.width() > 12000 or dimensions.height() > 12000 or dimensions.width() * dimensions.height() > 64_000_000:
                    buffer.close()
                    raise ValueError("Artwork dimensions exceed the safe decode limit")
                if dimensions.width() > 1400 or dimensions.height() > 1400:
                    reader.setScaledSize(dimensions.scaled(QSize(1200, 1200), Qt.AspectRatioMode.KeepAspectRatio))
            image = reader.read()
            image_error = reader.errorString()
            buffer.close()
            if image.isNull():
                raise ValueError(f"Downloaded file is not a supported image: {image_error}")
            if cache_path is not None:
                temporary = cache_path.with_suffix(".tmp")
                if image.save(str(temporary), "PNG"):
                    try:
                        temporary.replace(cache_path)
                    except OSError:
                        temporary.unlink(missing_ok=True)
            self.artwork_ready.emit(self.track_key, image, "online")
        except (urllib.error.URLError, TimeoutError, OSError, ValueError, LookupError) as exc:
            self.artwork_failed.emit(self.track_key, str(exc))
        except Exception as exc:  # noqa: BLE001 - keep worker failures inside the UI boundary
            self.artwork_failed.emit(self.track_key, f"Unexpected artwork error: {exc}")
