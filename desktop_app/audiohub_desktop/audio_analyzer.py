"""Audio spectrum analysis for the desktop Visualizer.

* :func:`compute_bands` is pure numpy (unit-tested).
* :class:`LoopbackCapture` reads the Windows output mix through WASAPI loopback
  (optional package ``PyAudioWPatch``). It is **experimental**: it could not be
  exercised on Windows in the build environment, so the app falls back to a
  clearly labelled simulated motion whenever it is unavailable.
"""
from __future__ import annotations

import math
import sys

import numpy as np
from PySide6.QtCore import QThread, Signal


def compute_bands(samples: np.ndarray, sample_rate: int, bands: int = 48,
                  f_min: float = 40.0, f_max: float = 14000.0) -> list[float]:
    """Return ``bands`` log-spaced magnitudes normalised to 0..1."""
    if samples.size < 64 or sample_rate <= 0:
        return [0.0] * bands
    x = samples.astype(np.float32)
    x = x - float(np.mean(x))
    window = np.hanning(x.size).astype(np.float32)
    spectrum = np.abs(np.fft.rfft(x * window)) / (x.size / 2.0)
    freqs = np.fft.rfftfreq(x.size, 1.0 / sample_rate)
    f_max = min(f_max, sample_rate / 2.0 - 1)
    edges = np.geomspace(f_min, f_max, bands + 1)
    out: list[float] = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        mask = (freqs >= lo) & (freqs < hi)
        if not mask.any():
            idx = int(np.argmin(np.abs(freqs - (lo + hi) / 2)))
            mag = float(spectrum[idx])
        else:
            mag = float(np.max(spectrum[mask]))
        db = 20.0 * math.log10(max(mag, 1e-6))
        out.append(max(0.0, min(1.0, (db + 70.0) / 60.0)))
    return out


def loopback_available() -> bool:
    if sys.platform != "win32":
        return False
    try:
        import pyaudiowpatch  # type: ignore  # noqa: F401
    except Exception:  # noqa: BLE001
        return False
    return True


class LoopbackCapture(QThread):
    bands_ready = Signal(list)
    failed = Signal(str)

    def __init__(self, bands: int = 48, parent=None):
        super().__init__(parent)
        self._bands = bands
        self._stop = False

    def stop(self) -> None:
        self._stop = True
        self.wait(1500)

    def run(self) -> None:
        try:
            import pyaudiowpatch as pyaudio  # type: ignore
            pa = pyaudio.PyAudio()
            api = pa.get_host_api_info_by_type(pyaudio.paWASAPI)
            device = pa.get_device_info_by_index(api["defaultOutputDevice"])
            if not device.get("isLoopbackDevice"):
                for candidate in pa.get_loopback_device_info_generator():
                    if device["name"] in candidate["name"]:
                        device = candidate
                        break
            channels = max(1, int(device["maxInputChannels"]))
            rate = int(device["defaultSampleRate"])
            stream = pa.open(format=pyaudio.paInt16, channels=channels, rate=rate, input=True,
                             frames_per_buffer=2048, input_device_index=device["index"])
        except Exception as exc:  # noqa: BLE001
            self.failed.emit(str(exc))
            return
        try:
            while not self._stop:
                data = stream.read(2048, exception_on_overflow=False)
                pcm = np.frombuffer(data, dtype=np.int16).astype(np.float32) / 32768.0
                if channels > 1:
                    pcm = pcm.reshape(-1, channels).mean(axis=1)
                self.bands_ready.emit(compute_bands(pcm, rate, self._bands))
        except Exception as exc:  # noqa: BLE001
            self.failed.emit(str(exc))
        finally:
            try:
                stream.stop_stream()
                stream.close()
                pa.terminate()
            except Exception:  # noqa: BLE001
                pass
