"""Liquid-glass refraction for glass panels (numpy port of Glisse's shader).

The maths in this module is a port of the fragment shader in
``src/internal/optics.ts`` of Glisse (https://github.com/0kzh/glisse) and of the
constants in ``src/internal/refraction.ts``:

    MIT License
    Copyright (c) 2026 Kelvin Zhang

    Permission is hereby granted, free of charge, to any person obtaining a copy
    of this software and associated documentation files (the "Software"), to deal
    in the Software without restriction, including without limitation the rights
    to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
    copies of the Software, and to permit persons to whom the Software is
    furnished to do so, subject to the following conditions:

    The above copyright notice and this permission notice shall be included in
    all copies or substantial portions of the Software.

    THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
    IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
    FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
    AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
    LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
    OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
    SOFTWARE.

What is ported (kept as in the original, same names for the maths):
  * the bevel: a point ``depth`` px in from the rim, by a share ``x`` of the
    bevel's width, shows what is ``bend * (1 - sqrt((2 - x) * x))`` further in;
  * dispersion: seven readings along the bend, red weighted to the far end,
    blue to the near one, ``split = 0.2 * dispersion``;
  * the rim light: a fine line plus a soft glow, lit from the upper left
    (key) and, less, from the lower right (fill);
  * GLASS constants: strength 2, dispersion 0.6, depth 0.3 of the shorter
    side, at most 36 px.

What differs on purpose:
  * It runs on the CPU with numpy so it behaves the same on every machine and
    can be unit-tested without a GPU.
  * Only the bevel band is computed. Inside the band's inner edge the bend is
    exactly zero, so the live backdrop already behind the panel shows through.
  * Only circular corners (``curve == 2``) and ``zoom == 1`` are supported, as
    the app's panels use rounded rectangles only.
  * Mip-level softening of the readings is left out: the backdrop is already a
    blurred image.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

# --- constants measured by Glisse (refraction.ts) ---------------------------
STRENGTH = 2.0          # GLASS.strength
DISPERSION = 0.6        # GLASS.dispersion
DEPTH = 0.3             # GLASS.depth (share of the shorter side)
MAX_DEPTH = 36.0        # GLASS.maxDepth (px)
SPLIT = 0.2             # optics.ts: split = 0.2 * dispersion
LINE_WIDTH = 1.5        # optics.ts: light.x = 1.5 * density
GLOW_SHARE = 0.07       # optics.ts: light.z = max(1.5*density, 0.07*min(w, h))


@dataclass(frozen=True)
class Params:
    """Everything that decides the *shape* of the refraction for one panel."""
    width: int            # device pixels
    height: int
    radius: float         # device pixels
    density: float = 1.0  # device pixel ratio
    strength: float = STRENGTH
    dispersion: float = DISPERSION
    depth_share: float = DEPTH
    zoom: float = 1.0
    corner_shape: str = "round"

    def key(self) -> tuple:
        return (self.width, self.height, round(self.radius, 2), round(self.density, 3),
                round(self.strength, 3), round(self.dispersion, 3), round(self.depth_share, 3),
                round(self.zoom, 3), self.corner_shape)


@dataclass
class Band:
    """Geometry of the bevel band (cached; independent of the backdrop)."""
    params: Params
    depth: float
    bend: float
    ys: np.ndarray        # row of each band pixel
    xs: np.ndarray        # column of each band pixel
    base_x: np.ndarray    # where the green channel reads, panel coordinates
    base_y: np.ndarray
    spread_x: np.ndarray  # one full split along the bend
    spread_y: np.ndarray
    cover: np.ndarray     # anti-aliased coverage of the rounded rectangle (0..1)
    fade: np.ndarray      # 1 in the band, fading to 0 at its inner border
    far: np.ndarray       # True where the bend is too small to need the seven dispersion readings
    edge: np.ndarray      # signed distance to the rim; negative inside
    rim_ys: np.ndarray    # pixels touched by the rim light (a little wider than the bevel)
    rim_xs: np.ndarray
    rim_lit: np.ndarray   # unscaled rim-light amount x coverage (0..1), see rim_strength


_CACHE: dict[tuple, Band] = {}
_CACHE_LIMIT = 24


def depth_of(width: float, height: float, density: float = 1.0, depth_share: float = DEPTH) -> float:
    """Width of the bevel in device px (``depthOf`` in lens.ts, relative+max)."""
    css_w, css_h = width / density, height / density
    return min(max(0.0, float(depth_share)) * min(css_w, css_h), MAX_DEPTH) * density


def pull_curve(x: np.ndarray) -> np.ndarray:
    """The system's bend profile: 1 at the rim (x = 0), 0 at the band's inner border (x = 1)."""
    x = np.clip(x, 0.0, 1.0)
    return 1.0 - np.sqrt((2.0 - x) * x)


def _signed_edge(fx: np.ndarray, fy: np.ndarray, hw: float, hh: float, r: float,
                 corner_shape: str = "round") -> np.ndarray:
    """Signed distance to a rounded box or a super-elliptic squircle."""
    cx = np.abs(fx) - hw + r
    cy = np.abs(fy) - hh + r
    px, py = np.maximum(cx, 0.0), np.maximum(cy, 0.0)
    if corner_shape == "squircle":
        # p=4 gives a soft square corner; p=2 is the original circular corner.
        outside = np.power(np.power(px, 4) + np.power(py, 4), 0.25)
    else:
        outside = np.hypot(px, py)
    return outside + np.minimum(np.maximum(cx, cy), 0.0) - r


def build_band(params: Params) -> Band | None:
    """Compute the band geometry for a panel (``main()`` of the shader, without the backdrop reads)."""
    key = params.key()
    hit = _CACHE.get(key)
    if hit is not None:
        return hit
    w, h = int(params.width), int(params.height)
    if w < 8 or h < 8:
        return None
    d = params.density
    radius = float(np.clip(params.radius, 0.0, min(w, h) / 2.0))
    depth = depth_of(w, h, d, params.depth_share)
    bend = params.strength * depth
    glow_w = max(LINE_WIDTH * d, GLOW_SHARE * min(w, h))
    line_w = LINE_WIDTH * d
    rim_w = min(max(depth, glow_w * 1.4) + 2.0 * d, min(w, h) / 2.0)   # pixels the rim light may touch
    band_w = min(depth, min(w, h) / 2.0)                                # pixels the bevel bends

    yy, xx = np.mgrid[0:h, 0:w]
    px = xx.astype(np.float32) + 0.5
    py = yy.astype(np.float32) + 0.5
    fx = px - w * 0.5
    fy = py - h * 0.5
    hw, hh = w * 0.5, h * 0.5
    edge_all = _signed_edge(fx, fy, hw, hh, radius, params.corner_shape).astype(np.float32)

    def direction(fx, fy):
        """The way in from the rim, turned smoothly round each corner (``out_`` in the shader)."""
        turn = min(max(radius, depth), min(w, h) / 2.0)
        rx = np.abs(fx) - hw + turn
        ry = np.abs(fy) - hh + turn
        corner = (rx > 0) & (ry > 0)
        norm = np.maximum(np.hypot(rx, ry), 1e-6)
        if params.corner_shape == "squircle":
            gx = np.sign(rx) * np.abs(rx) ** 3
            gy = np.sign(ry) * np.abs(ry) ** 3
            gnorm = np.maximum(np.hypot(gx, gy), 1e-6)
            ox_corner, oy_corner = gx / gnorm, gy / gnorm
        else:
            ox_corner, oy_corner = rx / norm, ry / norm
        ox = np.where(corner, np.sign(fx) * ox_corner, np.where(rx > ry, np.sign(fx), 0.0))
        oy = np.where(corner, np.sign(fy) * oy_corner, np.where(rx > ry, 0.0, np.sign(fy)))
        return ox, oy

    # --- bevel: where the backdrop is bent -------------------------------------------------
    mask = edge_all > -band_w
    ys, xs = np.nonzero(mask)
    bfx, bfy, edge = fx[mask], fy[mask], edge_all[mask]
    ox, oy = direction(bfx, bfy)
    x = np.clip(-edge / max(depth, 1e-3), 0.0, 1.0)
    pull = bend * pull_curve(x)
    base_x = (w * 0.5 + bfx - ox * pull).astype(np.float32)
    base_y = (h * 0.5 + bfy - oy * pull).astype(np.float32)
    split = SPLIT * params.dispersion
    spread_x = (ox * pull * split).astype(np.float32)
    spread_y = (oy * pull * split).astype(np.float32)
    cover = np.clip(0.5 - edge, 0.0, 1.0).astype(np.float32)
    inner = np.clip((band_w + edge) / max(0.25 * band_w, 1e-3), 0.0, 1.0).astype(np.float32)
    far = (spread_x * spread_x + spread_y * spread_y) < 0.04     # the shader's own cut-off

    # --- rim light: line + glow, key from the upper left, fill from the lower right ----------
    rmask = edge_all > -rim_w
    rys, rxs = np.nonzero(rmask)
    redge = edge_all[rmask]
    rox, roy = direction(fx[rmask], fy[rmask])
    line = np.clip(1.0 + redge / line_w, 0.0, 1.0)
    glow = np.clip(1.0 + redge / glow_w, 0.0, 1.0)
    key_l = np.clip(rox * -0.7071 + roy * -0.7071, 0.0, 1.0)
    fill_l = np.clip(rox * 0.7071 + roy * 0.7071, 0.0, 1.0)
    lit = (0.3 + 0.7 * np.maximum(key_l, 0.6 * fill_l)) * np.maximum(line * line, 0.45 * glow * glow)
    rim_lit = (lit * np.clip(0.5 - redge, 0.0, 1.0)).astype(np.float32)

    band = Band(params, depth, bend, ys.astype(np.intp), xs.astype(np.intp), base_x, base_y,
                spread_x, spread_y, cover, inner, far, edge,
                rys.astype(np.intp), rxs.astype(np.intp), rim_lit)
    if len(_CACHE) >= _CACHE_LIMIT:
        _CACHE.pop(next(iter(_CACHE)))
    _CACHE[key] = band
    return band


def sample(tex: np.ndarray, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Bilinear read of an (H, W, 3) float32 texture at pixel coordinates (centres at +0.5), edge-clamped."""
    th, tw = tex.shape[:2]
    fx = np.clip(x - 0.5, 0.0, tw - 1.0)
    fy = np.clip(y - 0.5, 0.0, th - 1.0)
    x0 = np.floor(fx).astype(np.intp)
    y0 = np.floor(fy).astype(np.intp)
    x1 = np.minimum(x0 + 1, tw - 1)
    y1 = np.minimum(y0 + 1, th - 1)
    ax = (fx - x0)[:, None]
    ay = (fy - y0)[:, None]
    top = tex[y0, x0] * (1 - ax) + tex[y0, x1] * ax
    bot = tex[y1, x0] * (1 - ax) + tex[y1, x1] * ax
    return top * (1 - ay) + bot * ay


def refract(band: Band, backdrop: np.ndarray, origin: tuple[float, float]) -> np.ndarray:
    """What the glass shows in its band: the backdrop bent through the bevel.

    ``backdrop`` is the (H, W, 3) float32 picture behind the window in device px,
    ``origin`` the panel's top-left in it. Returns (N, 3) float32 colours, one per band pixel.
    """
    ox, oy = origin
    zoom = float(np.clip(band.params.zoom, 0.5, 2.0))
    centre_x = ox + band.params.width * 0.5
    centre_y = oy + band.params.height * 0.5
    bx = centre_x + (band.base_x - band.params.width * 0.5) * zoom
    by = centre_y + (band.base_y - band.params.height * 0.5) * zoom
    sx, sy = band.spread_x, band.spread_y
    third = 1.0 / 3.0
    out = np.empty((len(bx), 3), dtype=np.float32)

    near = ~band.far
    if near.any():                       # seven readings along the bend, split per colour
        nbx, nby, nsx, nsy = bx[near], by[near], sx[near], sy[near]

        def at(t: float) -> np.ndarray:  # reading at base + spread * t
            return sample(backdrop, nbx + nsx * t, nby + nsy * t)

        a, b, c = at(1.0), at(2 * third), at(third)
        d = at(0.0)
        e, f, g = at(-third), at(-2 * third), at(-1.0)
        out[near, 0] = (a[:, 0] + b[:, 0] * (2 * third) + c[:, 0] * third) * 0.5
        out[near, 1] = (b[:, 1] * third + c[:, 1] * (2 * third) + d[:, 1] + e[:, 1] * (2 * third) + f[:, 1] * third) / 3.0
        out[near, 2] = (e[:, 2] * third + f[:, 2] * (2 * third) + g[:, 2]) * 0.5
    if band.far.any():                   # |spread| < 0.2 px: one reading, as the shader does
        out[band.far] = sample(backdrop, bx[band.far], by[band.far])
    return out


def rim_strength(highlight: float) -> float:
    """Rim light amount for the app's 0..1 'edge highlight' setting (Glisse: 0.13 over a dark page)."""
    return 0.05 + 0.30 * float(np.clip(highlight, 0.0, 1.0))


def render(band: Band, backdrop: np.ndarray, origin: tuple[float, float], highlight: float,
           saturation: float = 1.0, rim_shine: float = 1.0) -> tuple[np.ndarray, np.ndarray]:
    """Return two premultiplied RGBA uint8 images (h, w, 4): the bent backdrop and the rim light."""
    p = band.params
    h, w = int(p.height), int(p.width)
    colour = refract(band, backdrop, origin)
    if saturation != 1.0:
        grey = colour @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
        colour = np.clip(grey[:, None] + (colour - grey[:, None]) * saturation, 0.0, 1.0)
    alpha = band.cover * band.fade
    glass = np.zeros((h, w, 4), dtype=np.uint8)
    glass[band.ys, band.xs, :3] = np.clip(colour * alpha[:, None] * 255.0 + 0.5, 0, 255).astype(np.uint8)
    glass[band.ys, band.xs, 3] = np.clip(alpha * 255.0 + 0.5, 0, 255).astype(np.uint8)
    lit = np.clip(band.rim_lit * rim_strength(highlight) * float(np.clip(rim_shine, 0.0, 1.5)), 0.0, 1.0)
    rim = np.zeros((h, w, 4), dtype=np.uint8)
    v = np.clip(lit * 255.0 + 0.5, 0, 255).astype(np.uint8)
    rim[band.rim_ys, band.rim_xs, 0] = v
    rim[band.rim_ys, band.rim_xs, 1] = v
    rim[band.rim_ys, band.rim_xs, 2] = v
    rim[band.rim_ys, band.rim_xs, 3] = v
    return glass, rim
