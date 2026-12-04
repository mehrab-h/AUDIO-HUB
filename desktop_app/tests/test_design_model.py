import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from audiohub_desktop.design_model import (  # noqa: E402
    LayoutElement, normalize_layout, parse_layout, serialize_layout,
    serialize_widget_definition,
)


class DesignModelTests(unittest.TestCase):
    def test_layout_geometry_is_clamped_to_device_screen(self):
        item = LayoutElement("title", "Track", 500, -30, 600, 400).normalized()
        self.assertEqual(item.x, 0)
        self.assertEqual(item.y, 0)
        self.assertEqual(item.width, 320)
        self.assertEqual(item.height, 240)

    def test_layout_keeps_customization_properties(self):
        encoded = serialize_layout([
            LayoutElement("clock", "Time", 12, 14, 80, 22, "#33aacc", True, 4, 65, 13, 12, 16, "#ffffff", "right")
        ])
        parsed = parse_layout(encoded)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0].z, 4)
        self.assertEqual(parsed[0].opacity, 65)
        self.assertEqual(parsed[0].font_size, 13)
        self.assertEqual(parsed[0].rotation, 12)
        self.assertEqual(parsed[0].border_radius, 16)
        self.assertEqual(parsed[0].text_color, "#ffffff")
        self.assertEqual(parsed[0].align, "right")

    def test_invalid_layout_payload_is_safe(self):
        self.assertEqual(parse_layout("not-json"), [])
        self.assertEqual(parse_layout("{}"), [])

    def test_unknown_widget_kind_falls_back_to_custom(self):
        parsed = parse_layout('[{"kind":"unknown","title":"X","x":0,"y":0,"width":40,"height":20}]')
        self.assertEqual(parsed[0].kind, "custom")

    def test_widget_definition_target_and_components(self):
        definition = serialize_widget_definition("My Widget", "universal", ["text", "shape"])
        self.assertIn('"target":"universal"', definition)
        self.assertIn('"components":["text","shape"]', definition)


if __name__ == "__main__":
    unittest.main()
