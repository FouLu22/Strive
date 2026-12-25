"""Clay: simple 3D shapes that end as pixel art, for every enemy that is not the mage.

A `Clay` collects tubes, balls and sheets. `picture` lights it from the upper left, shrinks it to game pixels, gives
every material a few colours, and draws dark lines where one form covers another. Renderer: ../fighter/engine/solid.py.
X is the figure's left, Y is up, Z is the way it faces. One unit is one pixel of the finished picture (half a game unit).
"""
import math
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as nd

sys.path.append(str(Path(__file__).resolve().parents[1] / "fighter/engine"))
from solid import SS, Cam, raster, rot, shrink, unit  # noqa: E402,F401

LIGHT = np.array([-.42, -.62, .66]) / np.linalg.norm([-.42, -.62, .66])       # screen: upper left, a little from the front
CROSS = ((0, 1), (0, -1), (1, 0), (-1, 0))


def V(*a):
    return np.array(a, float)


def hexes(text):
    return np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in text.split()], np.uint8)


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def spline(points, n):
    from scipy.interpolate import CubicSpline
    p = np.asarray(points, float)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    return CubicSpline(d, p)(np.linspace(0, d[-1], n))


def limb(a, b, upper, lower, way):
    """Where the joint between a and b goes. `way` is the side it bends to. Returns joint and end (never overstretched)."""
    d = b - a
    size = np.linalg.norm(d)
    reach = min(size, (upper + lower) * .998)
    u = d / (size + 1e-9)
    b = a + u * reach
    x = (upper ** 2 - lower ** 2 + reach ** 2) / (2 * reach)
    w = unit(way - u * (way @ u))
    return a + u * x + w * math.sqrt(max(0, upper ** 2 - x * x)), b


class Clay:
    """`materials`: name -> (line colour, colours from dark to light, weight). Heavy materials win small pixels."""

    def __init__(self, materials):
        self.names = ["none"] + list(materials)
        self.materials = materials
        self.verts, self.tris, self.attrs, self.count, self.parts = [], [], [], 0, {}
        self.plain = set()       # parts that never get a line across themselves (bare arms and legs)
        self.soft = set()        # parts whose inner lines are a shade of their own colour, not dark (hair, fur)

    def grid(self, p, part, mat, tone=0., wrap=False, inside=None, skip=None, soft=False, plain=False):
        """A sheet of rows x cols points. `mat` is a name or an array of names per cell, `skip` leaves cells open."""
        rows, cols = p.shape[:2]
        idx = np.arange(rows * cols).reshape(rows, cols)
        a, b = idx[:-1], idx[1:]
        if wrap:
            a0, a1, b0, b1 = a, np.roll(a, -1, 1), b, np.roll(b, -1, 1)
            dv = np.roll(p, -1, 1) - np.roll(p, 1, 1)
        else:
            a0, a1, b0, b1 = a[:, :-1], a[:, 1:], b[:, :-1], b[:, 1:]
            dv = np.gradient(p, axis=1)
        normal = unit(np.cross(np.gradient(p, axis=0), dv))
        pid = self.parts.setdefault(part, len(self.parts) + 1)
        if soft:
            self.soft.add(pid)
        if plain:
            self.plain.add(pid)
        r, c = a0.shape
        if isinstance(mat, str):
            m = np.full((r, c), self.names.index(mat))
        else:
            m = np.vectorize(self.names.index)(np.asarray(mat)[:r, :c])
        keep = np.ones((r, c), bool) if skip is None else ~np.asarray(skip)[:r, :c]
        tri = np.concatenate([np.stack([q[keep] for q in t], -1) for t in ((a0, b0, a1), (a1, b0, b1))]) + self.count
        inner = -1 if inside is None else self.names.index(inside)
        att = np.stack([np.full((r, c), pid)[keep], m[keep], np.full((r, c), inner)[keep]], -1)
        t = np.broadcast_to(np.asarray(tone, float), (rows, cols))
        self.verts.append(np.concatenate([p.reshape(-1, 3), normal.reshape(-1, 3), t.reshape(-1, 1)], 1))
        self.tris.append(tri)
        self.attrs.append(np.concatenate([att, att]))
        self.count += rows * cols

    def tube(self, path, wide, deep, side, part, mat, n=16, tone=0., **k):
        """A swept ellipse. `side` is the direction of its width. Closed at the ends by tapering the radii."""
        p = np.asarray(path, float)
        t = unit(np.gradient(p, axis=0))
        side = np.broadcast_to(np.asarray(side, float), p.shape)
        w = unit(side - (side * t).sum(-1, keepdims=True) * t)
        d = np.cross(t, w)
        a = np.linspace(0, 2 * math.pi, n, endpoint=False)[::-1]
        wide, deep = (np.broadcast_to(np.asarray(q, float), len(p))[:, None, None] for q in (wide, deep))
        ring = p[:, None] + np.cos(a)[None, :, None] * w[:, None] * wide + np.sin(a)[None, :, None] * d[:, None] * deep
        if callable(tone):
            tone = tone(np.linspace(0, 1, len(p))[:, None], a[None])
        if callable(mat):
            mat = mat(np.linspace(0, 1, len(p))[:, None] * np.ones(n), a[None] * np.ones((len(p), 1)))
        self.grid(ring, part, mat, tone, wrap=True, **k)

    def ball(self, c, r, frame, part, mat, n=12, tone=0., **k):
        e = np.linspace(.02, math.pi - .02, n)[:, None]
        a = np.linspace(0, 2 * math.pi, n + 6, endpoint=False)[::-1][None]
        g = np.stack([np.sin(e) * np.cos(a), np.cos(e) * np.ones_like(a), np.sin(e) * np.sin(a)], -1) * np.asarray(r, float)
        self.grid(np.asarray(c, float) + g @ np.asarray(frame).T, part, mat, tone, wrap=True, **k)

    def moved(self, m, about, to):
        """The whole figure turned by m about a point and put somewhere else."""
        for v in self.verts:
            v[:, :3] = (v[:, :3] - about) @ m.T + to
            v[:, 3:6] = v[:, 3:6] @ m.T


def _shifted(a, dy, dx):
    return np.roll(a, (dy, dx), (0, 1))


def picture(clay, cam, stamps=()):
    """RGBA picture. `stamps(z, part, out)` functions draw the face and other single pixels before the outline."""
    H, W = cam.H, cam.W
    p, t, a = np.concatenate(clay.verts), np.concatenate(clay.tris), np.concatenate(clay.attrs)
    q = cam(p[:, :3])
    q[:, :2] *= SS
    normal = np.stack([p[:, 3:6] @ cam.x, -(p[:, 3:6] @ cam.ny), p[:, 3:6] @ unit(cam.z)], -1)
    weight = np.array([1.] + [m[2] if len(m) > 2 else 1. for m in clay.materials.values()])
    z, part, mat, val = raster(q, normal, p[:, 6], t.astype(np.int64), a.astype(np.int64), W * SS, H * SS, LIGHT)
    z, part, mat, val, cover = shrink(z, part, mat, val, weight, SS, H, W)
    on = cover >= .42
    lab, _ = nd.label(on, np.ones((3, 3)))
    on &= np.bincount(lab.ravel())[lab] > 10                                      # no loose crumbs
    part, z = np.where(on, part, 0), np.where(on, z, -1e9)

    # What lies nearer throws a short shadow, away from the light.
    dark = np.zeros((H, W))
    for dy, dx, g in ((1, 0, 1.), (1, 1, 1.), (2, 1, .85), (3, 2, .6), (4, 2, .35), (0, 1, .7)):
        zz, pp = _shifted(z, dy, dx), _shifted(part, dy, dx)
        hit = on & (pp > 0) & (pp != part) & (zz - z > .8 + .5 * max(dy, dx)) & (zz - z < 16)
        dark = np.maximum(dark, np.where(hit, g, 0))
    val = val - .24 * dark
    # Light is evened out inside each part, so that shades form areas.
    total, share = np.zeros((H, W)), np.zeros((H, W))
    for dy, dx, g in ((0, 0, 3), (0, 1, 1), (0, -1, 1), (1, 0, 1), (-1, 0, 1)):
        same = (_shifted(part, dy, dx) == part) & (_shifted(mat, dy, dx) == mat) & on
        total += np.where(same, _shifted(val, dy, dx) * g, 0)
        share += np.where(same, g, 0)
    val = total / np.maximum(share, 1)

    out = np.zeros((H, W, 4), np.uint8)
    line = np.zeros((H, W, 3), np.uint8)
    deep = np.zeros((H, W, 3), np.uint8)
    for i, spec in enumerate(clay.materials.values(), 1):
        g = on & (mat == i)
        ramp = hexes(spec[1])
        cuts = np.linspace(.08, 1.02, len(ramp) + 1)[1:-1] if len(ramp) > 1 else []
        out[g, :3] = ramp[np.digitize(val[g], cuts)]
        line[g] = hexes(spec[0])[0]
        deep[g] = ramp[0]
    out[on, 3] = 255

    # A form that lies behind goes dark along the one in front of it.
    soft = np.isin(part // 2, list(clay.soft))
    plain = np.isin(part // 2, list(clay.plain))
    ink, strand, fold = (np.zeros((H, W), bool) for _ in range(3))
    for dy, dx in CROSS:
        pp, zz, ss = _shifted(part, dy, dx), _shifted(z, dy, dx), _shifted(soft, dy, dx)
        gap = zz - z
        other = on & (pp > 0) & (pp != part)
        strand |= other & soft & ss & (gap > 1.0) & (gap <= 6)
        ink |= other & (gap > np.where(soft & ss, 6, .9))
        fold |= on & (pp == part) & (gap > 4.5) & ~plain
    lab, _ = nd.label(fold, np.ones((3, 3)))
    fold &= np.bincount(lab.ravel())[lab] > 3                                     # a fold is a line, a single dot is dirt
    out[strand | (fold & soft), :3] = deep[strand | (fold & soft)]
    g = ink | (fold & ~soft)
    out[g, :3] = line[g]
    for stamp in stamps:
        stamp(z, part, out)

    # The outline takes the dark colour of what it goes round.
    full = out[..., 3] > 0
    line[full & ~on] = (24, 16, 48)
    lab, _ = nd.label(~full)
    hole = ~full & (np.bincount(lab.ravel())[lab] <= 5)
    best = np.full((H, W), -1e9)
    edge = (nd.binary_dilation(full, nd.generate_binary_structure(2, 1)) & ~full) | hole
    result = out.copy()
    for dy, dx in CROSS:
        zz = _shifted(z, dy, dx)
        g = edge & _shifted(full, dy, dx) & (zz >= best)
        best[g] = zz[g]
        result[g, :3] = np.roll(line, (dy, dx), (0, 1))[g]
        result[g, 3] = 255
    return result
