import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from audiohub_desktop.audio_analyzer import compute_bands  # noqa: E402
from audiohub_desktop.design_model import (LayoutDocument, LayoutElement, default_device_layout,  # noqa: E402
                                           dump_profiles, parse_custom_widgets, parse_layout, parse_profiles,
                                           serialize_custom_widgets, CustomWidgetDef, serialize_layout)
from audiohub_desktop.protocol import (command_get, command_playback, command_rgb, command_set,  # noqa: E402
                                       parse_device_line)
from audiohub_desktop.settings import DesktopSettings  # noqa: E402
from audiohub_desktop.simulator import AhpcSimulator  # noqa: E402


class ProtocolSimulatorRoundTrip(unittest.TestCase):
    def setUp(self):
        self.sim = AhpcSimulator()

    def ask(self, payload: bytes):
        out = []
        for line in payload.decode().splitlines():
            out += self.sim.handle(line)
        return [parse_device_line(x) for x in out]

    def test_get_gives_hello_once_then_state(self):
        first = self.ask(command_get())
        self.assertEqual([k for k, _ in first], ["HELLO", "STATE"])
        self.assertEqual([k for k, _ in self.ask(command_get())], ["STATE"])
        self.assertEqual(first[1][1]["title"], "Midnight City")

    def test_persian_title_roundtrip(self):
        self.sim.track_index = 2
        _, st = self.ask(command_get())[-1]
        self.assertEqual(st["title"], "شب‌های روشن")

    def test_every_command_acked(self):
        for a in ("play", "pause", "toggle", "stop", "next", "previous", "seek_forward", "seek_backward"):
            (kind, data), = self.ask(command_playback(a))
            self.assertEqual((kind, data["operation"]), ("ACK", "CMD"), a)

    def test_settings_applied_and_range_nack(self):
        self.ask(command_set("volume", 150))
        self.ask(command_set("theme", "light"))
        self.ask(command_set("backlight", 17))
        st = self.ask(command_get())[-1][1]
        self.assertEqual((st["volume"], st["theme"], st["backlight"]), (150, 0, 17))
        (kind, data), = self.ask(command_set("volume", 151))
        self.assertEqual(kind, "NACK")
        (kind, _), = self.ask(command_set("persian_font", 3))
        self.assertEqual(kind, "NACK")

    def test_rgb(self):
        self.ask(command_rgb(True, 5, 80, 4, 300, 7))
        st = self.ask(command_get())[-1][1]
        self.assertEqual((st["rgb_on"], st["rgb_effect"], st["rgb_hue"], st["rgb_sensitivity"]), (True, 5, 300, 7))

    def test_no_phone_rejects_playback(self):
        sim = AhpcSimulator(connected_phone=False)
        self.assertIn("NACK", sim.handle("AHPC/1|CMD|play")[0])

    def test_position_advances_and_track_changes(self):
        self.sim.position_ms = self.sim.track[3] - 50
        self.sim.tick(100)
        self.assertEqual((self.sim.track_index, self.sim.position_ms), (1, 0))


class SettingsTests(unittest.TestCase):
    def test_clamp_and_defaults(self):
        s = DesktopSettings.from_dict({"blur": 999, "language": "xx", "sidebar_mode": "auto",
                                       "animations": "false", "transition_ms": "abc"})
        self.assertEqual((s.blur, s.language, s.sidebar_mode, s.animations, s.transition_ms),
                         (100, "fa", "auto", False, 450))

    def test_performance_mode_disables_motion(self):
        self.assertFalse(DesktopSettings(performance_mode=True).motion_enabled)
        self.assertTrue(DesktopSettings().ambient_animated)


class DesignModelTests(unittest.TestCase):
    def test_default_layout_survives_roundtrip(self):
        els = default_device_layout()
        self.assertEqual(len(parse_layout(serialize_layout(els))), len(els))
        self.assertTrue(any(e.color == "#00000000" for e in parse_layout(serialize_layout(els))))

    def test_no_size_drift_on_repeated_save(self):
        doc = LayoutDocument(default_device_layout())
        before = [(e.width, e.height) for e in doc.elements]
        for _ in range(5):
            doc = LayoutDocument(parse_layout(doc.snapshot()))
        self.assertEqual(before, [(e.width, e.height) for e in doc.elements])

    def test_undo_redo_add_remove_duplicate_layers(self):
        doc = LayoutDocument(default_device_layout())
        n = len(doc.elements)
        i = doc.add("clock")
        doc.duplicate(i)
        doc.remove(0)
        self.assertEqual(len(doc.elements), n + 1)
        self.assertTrue(doc.undo() and doc.undo() and doc.undo())
        self.assertEqual(len(doc.elements), n)
        self.assertFalse(doc.undo())
        self.assertTrue(doc.redo())
        self.assertEqual(len(doc.elements), n + 1)
        self.assertEqual([e.z for e in doc.elements], sorted(e.z for e in doc.elements))

    def test_clamping(self):
        doc = LayoutDocument([LayoutElement("title", "t", 0, 0, 50, 20)])
        doc.update(0, x=9999, width=9999, rotation=999, opacity=-5)
        e = doc.elements[0]
        self.assertEqual((e.x, e.width, e.rotation, e.opacity), (0, 320, 180, 0))

    def test_profiles_and_custom_widgets(self):
        self.assertIn("Default", parse_profiles("garbage"))
        p = parse_profiles(dump_profiles({"A": serialize_layout(default_device_layout())}))
        self.assertEqual(list(p), ["A"])
        d = CustomWidgetDef("W", "universal", [{"type": "text", "text": "x", "color": "#fff"},
                                               {"type": "evil", "text": "", "color": ""}])
        back = parse_custom_widgets(serialize_custom_widgets([d]))
        self.assertEqual(len(back[0].components), 1)
        self.assertEqual(back[0].target, "universal")


class AnalyzerTests(unittest.TestCase):
    def test_tone_lands_in_expected_band(self):
        sr = 44100
        t = np.arange(2048) / sr
        bands = compute_bands(np.sin(2 * np.pi * 1000 * t) * 0.5, sr, 48)
        self.assertAlmostEqual(int(np.argmax(bands)), 26, delta=1)
        self.assertEqual(max(compute_bands(np.zeros(2048), sr)), 0.0)


class I18nCompleteness(unittest.TestCase):
    def test_every_key_used_in_code_is_translated(self):
        from audiohub_desktop.i18n_strings import STRINGS
        used = set()
        for f in (ROOT / "audiohub_desktop").rglob("*.py"):
            if f.name == "i18n_strings.py":
                continue
            used |= set(re.findall(r'\btr\(\s*"([a-z_0-9.]+)"', f.read_text(encoding="utf-8")))
            used |= set(re.findall(r'tr\(f"([a-z_0-9.]+)\{', f.read_text(encoding="utf-8")) and [])
        missing = sorted(k for k in used if k not in STRINGS)
        self.assertEqual(missing, [])

    def test_dynamic_prefixes_complete(self):
        from audiohub_desktop.i18n_strings import STRINGS
        need = [f"nav.{k}" for k in ("home", "player", "rgb", "designer", "widgets", "desktop", "device", "diagnostics")]
        need += [f"dz.kind.{k}" for k in ("cover", "title", "artist", "progress", "clock", "volume", "visualizer", "status", "rgb", "shape", "custom")]
        need += [f"ws.c.{k}" for k in ("text", "shape", "image", "visualizer", "track", "volume")]
        need += [f"ws.p.{k}" for k in ("clock", "track", "cover", "progress", "volume", "rgb", "connection", "visualizer")]
        need += [f"ws.d.{k}" for k in ("clock", "track", "cover", "progress", "volume", "rgb", "connection", "visualizer")]
        need += [f"rgb.fx.{k}" for k in ("static", "breathing", "rainbow", "cycle", "pulse", "meter")]
        need += [f"dg.f.{k}" for k in ("all", "traffic", "log", "err")]
        need += [f"home.m.{k}" for k in ("volume", "backlight", "theme", "position", "uptime", "firmware")]
        need += [f"home.l.{k}" for k in ("a2dp", "avrc", "source", "rgb_hw", "protocol")]
        need += [f"ds.{p}.{k}" for p, ks in (("sb", ("expanded", "compact", "auto")), ("ly", ("center", "split", "floating")),
                 ("bd", ("album", "signature", "hybrid")), ("ts", ("fade", "slide", "scale")), ("vs", ("auto", "simulated", "loopback"))) for k in ks]
        self.assertEqual([k for k in need if k not in STRINGS], [])


if __name__ == "__main__":
    unittest.main()
