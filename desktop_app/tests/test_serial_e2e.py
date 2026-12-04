"""SerialWorker (real pyserial, real QThread) talking to the AHPC simulator over a pseudo-terminal."""
import os
import sys
import threading
import time
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

try:
    import pty
    import serial
except ImportError:      # Windows: the pty based test is skipped there
    pty = None

from PySide6.QtCore import QCoreApplication  # noqa: E402

from audiohub_desktop import serial_worker  # noqa: E402
from audiohub_desktop.protocol import command_playback, command_rgb, command_set  # noqa: E402
from audiohub_desktop.serial_worker import SerialWorker  # noqa: E402
from audiohub_desktop.simulator import AhpcSimulator  # noqa: E402

APP = QCoreApplication.instance() or QCoreApplication([])


def pump(cond, timeout=5.0):
    end = time.time() + timeout
    while time.time() < end:
        APP.processEvents()
        if cond():
            return True
        time.sleep(0.01)
    return False


class FakeDevice(threading.Thread):
    """Plays the S3: reads lines from the pty master and answers like the firmware."""

    def __init__(self, fd, sim, chatty=True, silent=False):
        super().__init__(daemon=True)
        self.fd, self.sim, self.chatty, self.silent = fd, sim, chatty, silent
        self.stop = False

    def run(self):
        buf = b""
        last = time.time()
        while not self.stop:
            import select
            r, _, _ = select.select([self.fd], [], [], 0.05)
            now = time.time()
            self.sim.tick(int((now - last) * 1000))
            last = now
            if not r:
                continue
            try:
                buf += os.read(self.fd, 4096)
            except OSError:
                return
            while b"\n" in buf:
                line, buf = buf.split(b"\n", 1)
                if self.silent:
                    continue
                if self.chatty:
                    os.write(self.fd, b"[S3] link=UP rx=100 tx=90\r\n")     # firmware debug noise
                for reply in self.sim.handle(line.decode("ascii", "replace")):
                    os.write(self.fd, (reply + "\r\n").encode("utf-8"))


@unittest.skipIf(pty is None, "pty not available")
class SerialE2E(unittest.TestCase):
    def open(self, **kw):
        master, slave = pty.openpty()
        self.sim = AhpcSimulator()
        self.dev = FakeDevice(master, self.sim, **kw)
        self.dev.start()
        self.events = {"conn": [], "state": [], "msg": [], "log": [], "err": []}
        self.w = SerialWorker(os.ttyname(slave))
        self.w.connection_changed.connect(lambda c, d: self.events["conn"].append((c, d)))
        self.w.state_received.connect(lambda s: self.events["state"].append(s))
        self.w.protocol_message.connect(lambda k, d: self.events["msg"].append((k, d)))
        self.w.log_received.connect(self.events["log"].append)
        self.w.error_received.connect(self.events["err"].append)
        self.slave = slave
        return self.w

    def tearDown(self):
        self.w.stop()
        self.dev.stop = True
        for fd in (self.dev.fd, self.slave):
            try:
                os.close(fd)
            except OSError:
                pass

    def test_connect_poll_command_and_disconnect(self):
        w = self.open()
        w.start()
        self.assertTrue(pump(lambda: self.events["conn"] and self.events["conn"][0][0]))
        self.assertIn("6.9.11", self.events["conn"][0][1])
        self.assertTrue(pump(lambda: len(self.events["state"]) >= 2))        # polling works
        self.assertEqual(self.events["state"][0]["title"], "Midnight City")
        self.assertTrue(self.events["log"])                                  # debug noise is not parsed as AHPC
        w.send(command_playback("pause"))
        self.assertTrue(pump(lambda: self.sim.play == 2))
        w.send(command_set("volume", 77))
        w.send(command_rgb(True, 3, 50, 5, 120, 4))
        self.assertTrue(pump(lambda: self.sim.volume == 77 and self.sim.rgb.hue == 120))
        self.assertTrue(pump(lambda: self.events["state"][-1]["volume"] == 77))
        acks = [d for k, d in self.events["msg"] if k == "ACK"]
        self.assertTrue(any(a["detail"] == "volume" for a in acks))
        w.send(command_set("volume", 999 if False else 151))                 # firmware answers NACK
        self.assertTrue(pump(lambda: any(k == "NACK" for k, _ in self.events["msg"])))
        w.stop()
        self.assertTrue(pump(lambda: self.events["conn"][-1][0] is False))
        self.assertFalse(w.isRunning())

    def test_silent_device_times_out_with_clear_error(self):
        serial_worker.HANDSHAKE_TIMEOUT_S = 1.0
        try:
            w = self.open(silent=True)
            w.start()
            self.assertTrue(pump(lambda: self.events["conn"] and self.events["conn"][-1] == (False, "No reply"), 4))
            self.assertTrue(self.events["err"])
        finally:
            serial_worker.HANDSHAKE_TIMEOUT_S = 6.0

    def test_device_vanishing_is_detected(self):
        serial_worker.STALE_TIMEOUT_S = 1.0
        try:
            w = self.open()
            w.start()
            self.assertTrue(pump(lambda: self.events["state"]))
            self.dev.silent = True            # stops answering (cable pulled / firmware hung)
            self.assertTrue(pump(lambda: self.events["conn"][-1] == (False, "Timeout"), 5))
        finally:
            serial_worker.STALE_TIMEOUT_S = 6.0

    def test_missing_port_reports_failure(self):
        w = SerialWorker("/dev/does-not-exist-xyz")
        got = []
        w.connection_changed.connect(lambda c, d: got.append((c, d)))
        errs = []
        w.error_received.connect(errs.append)
        w.start()
        self.assertTrue(pump(lambda: got))
        self.assertEqual(got[0], (False, "Connection failed"))
        self.assertTrue(errs)
        w.wait(1000)
        self.master = None
        self.w = w                    # for tearDown
        self.dev = type("D", (), {"stop": True, "fd": -1})()
        self.slave = -1


if __name__ == "__main__":
    unittest.main()
