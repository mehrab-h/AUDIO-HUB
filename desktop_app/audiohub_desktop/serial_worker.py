"""USB CDC transport (pyserial in a QThread) and the in-process Demo link."""
from __future__ import annotations

import queue
import time
from typing import Callable

from PySide6.QtCore import QObject, QThread, QTimer, Signal

from .protocol import command_get, parse_device_line
from .simulator import AhpcSimulator

POLL_INTERVAL_S = 0.85
HANDSHAKE_TIMEOUT_S = 6.0
STALE_TIMEOUT_S = 6.0


class SerialWorker(QThread):
    """Polls ``AHPC/1|GET`` and forwards parsed device messages.

    All serial I/O happens in this thread; the GUI only calls :meth:`send`.
    """

    connection_changed = Signal(bool, str)      # connected, detail
    state_received = Signal(dict)
    protocol_message = Signal(str, dict)
    log_received = Signal(str)                  # non-AHPC firmware log line
    traffic = Signal(str, str)                  # direction ("TX"/"RX"), text
    error_received = Signal(str)

    def __init__(self, port: str, baudrate: int = 115200, parent=None,
                 opener: Callable[..., object] | None = None):
        super().__init__(parent)
        self.port = port
        self.baudrate = baudrate
        self._opener = opener
        self._stop_requested = False
        self._outgoing: "queue.Queue[bytes]" = queue.Queue()
        self._serial = None

    # -------------------------------------------------------------- public API
    def send(self, payload: bytes) -> None:
        self._outgoing.put(payload)

    def stop(self, timeout_ms: int = 2500) -> None:
        self._stop_requested = True
        if self.isRunning():
            self.wait(timeout_ms)

    # ------------------------------------------------------------------ thread
    def _open(self):
        if self._opener is not None:
            return self._opener(self.port, self.baudrate)
        import serial  # type: ignore
        return serial.Serial(self.port, self.baudrate, timeout=0.08, write_timeout=0.5)

    def _write(self, payload: bytes) -> bool:
        try:
            self._serial.write(payload)
            self.traffic.emit("TX", payload.decode("ascii", "replace").strip())
            return True
        except Exception as exc:  # noqa: BLE001 - report every transport failure
            self.error_received.emit(f"ارسال ناموفق بود / Write failed: {exc}")
            return False

    def run(self) -> None:  # noqa: C901 - single linear loop, kept together
        try:
            self._serial = self._open()
            try:
                self._serial.reset_input_buffer()
            except Exception:  # noqa: BLE001
                pass
        except ImportError:
            self.error_received.emit("pyserial نصب نیست / pyserial is not installed.")
            self.connection_changed.emit(False, "Dependency missing")
            return
        except Exception as exc:  # noqa: BLE001
            self.error_received.emit(f"اتصال به {self.port} ناموفق بود / Cannot open {self.port}: {exc}")
            self.connection_changed.emit(False, "Connection failed")
            return

        started = last_poll = last_rx = time.monotonic()
        protocol_seen = False
        reason = "Disconnected"
        self._write(command_get())
        try:
            while not self._stop_requested:
                while True:
                    try:
                        payload = self._outgoing.get_nowait()
                    except queue.Empty:
                        break
                    if not self._write(payload):
                        reason = "Write error"
                        self._stop_requested = True
                        break

                now = time.monotonic()
                if now - last_poll >= POLL_INTERVAL_S:
                    self._write(command_get())
                    last_poll = now
                if not protocol_seen and now - started > HANDSHAKE_TIMEOUT_S:
                    self.error_received.emit(
                        "پورت باز شد اما Audio Hub پاسخ نداد؛ Firmware 6.9.11 را روی ESP32-S3 بررسی کن. / "
                        "Port opened but no AHPC reply. Check S3 firmware 6.9.11.")
                    reason = "No reply"
                    break
                if protocol_seen and now - last_rx > STALE_TIMEOUT_S:
                    self.error_received.emit("پاسخ دستگاه متوقف شد / Device stopped answering.")
                    reason = "Timeout"
                    break

                try:
                    raw = self._serial.readline()
                except Exception as exc:  # noqa: BLE001
                    self.error_received.emit(f"خطای خواندن USB / USB read error: {exc}")
                    reason = "Read error"
                    break
                if not raw:
                    continue
                line = raw.decode("utf-8", errors="replace").strip()
                if not line:
                    continue
                parsed = parse_device_line(line)
                if parsed is None:
                    self.log_received.emit(line)
                    continue
                kind, data = parsed
                last_rx = time.monotonic()
                self.traffic.emit("RX", line if len(line) < 220 else line[:217] + "…")
                if kind in {"HELLO", "STATE", "PONG"} and not protocol_seen:
                    protocol_seen = True
                    fw = str(data.get("firmware", "")) or "?"
                    self.connection_changed.emit(True, f"Audio Hub · {fw}")
                self.protocol_message.emit(kind, data)
                if kind == "STATE":
                    self.state_received.emit(data)
        finally:
            try:
                if self._serial is not None:
                    self._serial.close()
            except Exception:  # noqa: BLE001
                pass
            self._serial = None
            self.connection_changed.emit(False, reason)


class DemoLink(QObject):
    """Same interface as :class:`SerialWorker`, backed by :class:`AhpcSimulator`."""

    connection_changed = Signal(bool, str)
    state_received = Signal(dict)
    protocol_message = Signal(str, dict)
    log_received = Signal(str)
    traffic = Signal(str, str)
    error_received = Signal(str)

    TICK_MS = 100

    def __init__(self, parent=None, simulator: AhpcSimulator | None = None):
        super().__init__(parent)
        self.port = "DEMO"
        self.sim = simulator or AhpcSimulator()
        self._timer = QTimer(self)
        self._timer.setInterval(self.TICK_MS)
        self._timer.timeout.connect(self._on_tick)
        self._since_poll = 0
        self._running = False

    def isRunning(self) -> bool:  # noqa: N802 - QThread-compatible
        return self._running

    def start(self) -> None:
        self._running = True
        self.connection_changed.emit(True, "Demo · simulated device")
        self._deliver(command_get())
        self._timer.start()

    def stop(self, *_args) -> None:
        if not self._running:
            return
        self._running = False
        self._timer.stop()
        self.connection_changed.emit(False, "Disconnected")

    def send(self, payload: bytes) -> None:
        if self._running:
            self._deliver(payload)

    def _deliver(self, payload: bytes) -> None:
        for request in payload.decode("ascii", "replace").splitlines():
            self.traffic.emit("TX", request)
            for reply in self.sim.handle(request):
                self.traffic.emit("RX", reply if len(reply) < 220 else reply[:217] + "…")
                parsed = parse_device_line(reply)
                if parsed is None:
                    continue
                kind, data = parsed
                self.protocol_message.emit(kind, data)
                if kind == "STATE":
                    self.state_received.emit(data)

    def _on_tick(self) -> None:
        self.sim.tick(self.TICK_MS)
        self._since_poll += self.TICK_MS
        if self._since_poll >= 850:
            self._since_poll = 0
            self._deliver(command_get())
