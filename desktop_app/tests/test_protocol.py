import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from audiohub_desktop.protocol import (  # noqa: E402
    command_get, command_playback, command_set, command_rgb, parse_device_line,
)


class ProtocolTests(unittest.TestCase):
    def test_get_command(self):
        self.assertEqual(command_get(), b"AHPC/1|GET\n")

    def test_playback_command_whitelist(self):
        self.assertEqual(command_playback("next"), b"AHPC/1|CMD|next\n")
        with self.assertRaises(ValueError):
            command_playback("arbitrary")

    def test_setting_command(self):
        self.assertEqual(command_set("volume", 150), b"AHPC/1|SET|volume|150\n")
        with self.assertRaises(ValueError):
            command_set("volume", "2|CMD|PLAY")

    def test_rgb_ranges(self):
        self.assertEqual(command_rgb(True, 2, 80, 5, 198, 6), b"AHPC/1|RGB|1|2|80|5|198|6\n")
        with self.assertRaises(ValueError):
            command_rgb(True, 8, 80, 5, 198, 6)

    def test_parse_state_and_utf8_hex(self):
        line = (
            "AHPC/1|STATE|uptime=1000|a2dp=1|avrc=1|play=1|vol=88|pos=123000|dur=240000|"
            "source=1|backlight=210|theme=1|english_font=1|persian_font=2|english_size=1|menu_size=0|"
            "rgb_on=1|rgb_effect=2|rgb_brightness=75|rgb_speed=6|rgb_hue=205|rgb_sensitivity=7|"
            "rgb_hw=0|rgb_leds=0|title_hex=D8B1D985D8B4|artist_hex=4D3833|album_hex=486F6D65"
        )
        kind, state = parse_device_line(line)
        self.assertEqual(kind, "STATE")
        self.assertTrue(state["a2dp"])
        self.assertEqual(state["volume"], 88)
        self.assertEqual(state["title"], "رمش")
        self.assertEqual(state["artist"], "M83")
        self.assertEqual(state["rgb_hue"], 205)

    def test_ignore_debug_output(self):
        self.assertIsNone(parse_device_line("[S3] link=UP rx=100 tx=90"))

    def test_hello_and_ack(self):
        self.assertEqual(parse_device_line("AHPC/1|HELLO|6.9.11|1")[0], "HELLO")
        kind, data = parse_device_line("AHPC/1|ACK|SET|volume")
        self.assertEqual((kind, data["operation"], data["detail"]), ("ACK", "SET", "volume"))


if __name__ == "__main__":
    unittest.main()
