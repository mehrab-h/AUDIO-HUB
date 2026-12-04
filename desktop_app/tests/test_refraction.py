"""Tests of the Glisse shader port (refraction.py) and its use in GlassPanel."""
import math
import os
import sys
import time
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402

from audiohub_desktop import refraction as rf  # noqa: E402


def gradient_backdrop(w, h):
    """Horizontal red ramp, vertical green ramp, constant blue: every read position is identifiable."""
    xs = np.linspace(0, 1, w, dtype=np.float32)[None, :].repeat(h, 0)
    ys = np.linspace(0, 1, h, dtype=np.float32)[:, None].repeat(w, 1)
    return np.stack([xs, ys, np.full_like(xs, 0.5)], axis=2)


class MathTests(unittest.TestCase):
    def test_pull_curve_matches_glisse_formula(self):
        for x in (0.0, 0.1, 0.25, 0.5, 0.75, 1.0):
            self.assertAlmostEqual(float(rf.pull_curve(np.float32(x))), 1 - math.sqrt((2 - x) * x), places=5)
        self.assertAlmostEqual(float(rf.pull_curve(np.float32(0))), 1.0, places=6)
        self.assertAlmostEqual(float(rf.pull_curve(np.float32(1))), 0.0, places=6)

    def test_depth_is_three_tenths_of_short_side_max_36(self):
        self.assertAlmostEqual(rf.depth_of(100, 400), 30.0)
        self.assertAlmostEqual(rf.depth_of(500, 400), 36.0)
        self.assertAlmostEqual(rf.depth_of(200, 800, density=2.0), 2 * min(0.3 * 100, 36.0))

    def test_squircle_corner_geometry_is_finite_and_distinct(self):
        round_band = rf.build_band(rf.Params(300, 200, 24, corner_shape="round"))
        squircle_band = rf.build_band(rf.Params(300, 200, 24, corner_shape="squircle"))
        self.assertIsNotNone(round_band)
        self.assertIsNotNone(squircle_band)
        self.assertTrue(np.isfinite(squircle_band.base_x).all())
        self.assertTrue(np.isfinite(squircle_band.base_y).all())
        self.assertFalse(np.array_equal(round_band.edge, squircle_band.edge))

    def test_zoom_is_part_of_geometry_cache_key(self):
        normal = rf.build_band(rf.Params(280, 180, 22, zoom=1.0))
        magnified = rf.build_band(rf.Params(280, 180, 22, zoom=1.2))
        self.assertIsNot(normal, magnified)
        self.assertNotEqual(normal.params.key(), magnified.params.key())

    def test_band_covers_only_the_rim(self):
        band = rf.build_band(rf.Params(300, 200, 24))
        self.assertIsNotNone(band)
        self.assertLess(len(band.ys), 300 * 200 * 0.7)
        self.assertTrue(np.all(band.edge > -band.depth))
        # centre pixel is not in the band
        self.assertFalse(np.any((band.ys == 100) & (band.xs == 150)))

    def test_rim_reads_further_in_than_it_is(self):
        """On the straight left edge a pixel on the rim must read from the interior (to the right)."""
        p = rf.Params(300, 200, 24)
        band = rf.build_band(p)
        sel = (band.ys == 100) & (band.xs == 1)
        self.assertEqual(int(sel.sum()), 1)
        i = int(np.nonzero(sel)[0][0])
        expected_pull = band.bend * float(rf.pull_curve(np.float32(-band.edge[i] / band.depth)))
        self.assertGreater(expected_pull, 0.6 * band.bend)   # sqrt profile: steep right at the rim
        self.assertAlmostEqual(float(band.base_x[i]), 1.5 + expected_pull, delta=0.5)
        self.assertAlmostEqual(float(band.base_y[i]), 100.5, delta=0.01)

    def test_bend_dies_out_towards_inner_border_of_bevel(self):
        band = rf.build_band(rf.Params(300, 200, 24))
        deep = band.edge < -0.9 * band.depth
        self.assertTrue(deep.any())
        dx = band.base_x[deep] - (band.xs[deep] + 0.5)
        dy = band.base_y[deep] - (band.ys[deep] + 0.5)
        self.assertLess(float(np.hypot(dx, dy).max()), 0.2 * band.bend)
        self.assertTrue(np.all(band.fade[band.edge < -0.99 * band.depth] < 0.1))

    def test_dispersion_matches_shader_weights_on_left_edge(self):
        """With every channel an x-ramp, each channel's value reveals where it was read."""
        w, h, pad = 300, 200, 20
        ramp = np.linspace(0, 1, w + 2 * pad, dtype=np.float32)
        ramp = ((np.arange(w + 2 * pad, dtype=np.float32) + 0.5) / (w + 2 * pad))[None, :, None].repeat(h + 2 * pad, 0).repeat(3, 2)
        band = rf.build_band(rf.Params(w, h, 24))
        out = rf.refract(band, ramp, (pad, pad))
        i = int(np.nonzero((band.ys == 100) & (band.xs == 1))[0][0])
        px = lambda v: float(v) * (w + 2 * pad) - pad          # back to panel coordinates
        base, sx = float(band.base_x[i]), float(band.spread_x[i])
        self.assertLess(sx, 0)                                  # spread points outward (left)
        # shader: red = (a + 2/3 b + 1/3 c)/2 with a,b,c at 1, 2/3, 1/3 of the spread
        self.assertAlmostEqual(px(out[i, 0]), base + sx * (1 + (2 / 3) ** 2 + (1 / 3) ** 2) / 2, delta=0.05)
        self.assertAlmostEqual(px(out[i, 2]), base - sx * (1 + (2 / 3) ** 2 + (1 / 3) ** 2) / 2, delta=0.05)
        self.assertAlmostEqual(px(out[i, 1]), base, delta=0.05)   # green is symmetric
        self.assertLess(px(out[i, 0]), px(out[i, 1]))
        self.assertLess(px(out[i, 1]), px(out[i, 2]))

    def test_zero_strength_is_identity(self):
        w, h = 160, 120
        bd = gradient_backdrop(w, h)
        band = rf.build_band(rf.Params(w, h, 20, strength=0.0))
        out = rf.refract(band, bd, (0, 0))
        ref = bd[band.ys, band.xs]
        self.assertLess(float(np.abs(out - ref).max()), 0.01)

    def test_render_shapes_and_alpha(self):
        w, h = 200, 120
        band = rf.build_band(rf.Params(w, h, 20))
        glass, rim = rf.render(band, gradient_backdrop(w, h), (0, 0), 0.6)
        self.assertEqual(glass.shape, (h, w, 4))
        self.assertEqual(glass[60, 100, 3], 0)           # interior untouched: live backdrop shows
        self.assertGreater(glass[60, 2, 3], 200)         # rim opaque
        self.assertEqual(glass[0, 0, 3], 0)              # outside the rounded corner
        # premultiplied: colour never exceeds alpha
        self.assertTrue(np.all(glass[..., :3] <= glass[..., 3:4]))
        self.assertTrue(np.all(rim[..., :3] <= rim[..., 3:4]))

    def test_rim_light_key_stronger_than_fill_and_scales_with_highlight(self):
        w, h = 240, 160
        band = rf.build_band(rf.Params(w, h, 24))
        bd = gradient_backdrop(w, h)
        _, rim_hi = rf.render(band, bd, (0, 0), 1.0)
        _, rim_lo = rf.render(band, bd, (0, 0), 0.0)
        left = int(rim_hi[80, 0:3, 3].max())
        right = int(rim_hi[80, w - 3:w, 3].max())
        self.assertGreater(left, 0)
        self.assertGreater(left, right)
        self.assertGreater(int(rim_hi[..., 3].max()), int(rim_lo[..., 3].max()))

    def test_edge_distance_is_exact_on_straight_and_corner(self):
        e = rf._signed_edge(np.array([-100.0, 0.0, 90.0]), np.array([0.0, -50.0, 40.0]), 100, 50, 20)
        self.assertAlmostEqual(float(e[0]), 0.0, places=4)    # on left edge
        self.assertAlmostEqual(float(e[1]), 0.0, places=4)    # on top edge
        # (90,40): corner centre at (80,30) -> 10*sqrt2 - 20 = inside by ~5.86
        self.assertAlmostEqual(float(e[2]), math.hypot(-10, 10) - 20, places=3)

    def test_cache_and_speed(self):
        p = rf.Params(900, 600, 26, density=1.0)
        t0 = time.perf_counter(); band = rf.build_band(p); t1 = time.perf_counter()
        self.assertIs(rf.build_band(p), band)
        bd = gradient_backdrop(1100, 700)
        t2 = time.perf_counter(); rf.render(band, bd, (50, 50), 0.6); t3 = time.perf_counter()
        print(f"\n  [perf] 900x600 panel: geometry {1000*(t1-t0):.0f} ms, render {1000*(t3-t2):.0f} ms, band px {len(band.ys)}")
        self.assertLess(t3 - t2, 1.0)


if __name__ == "__main__":
    unittest.main()
