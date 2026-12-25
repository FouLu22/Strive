"""Drawn hair for the heads: tapered locks, each lit like a round strand, laid over each other and shrunk to finished pixels.

Coordinates are pixels of the head drawing (96 x 100, y down). A head is a list of layers from back to front; every layer
keeps its own light, so a lock goes softly from dark to light and still ends in a clean edge."""
import math

import numpy as np
from PIL import Image, ImageDraw
from scipy.interpolate import CubicSpline

W, H, SUB = 96, 100, 6
LIGHT = np.array([-.42, -.62, .66]) / np.linalg.norm([-.42, -.62, .66])


def rgb(ramp):
    return np.array([[int(c[i:i + 2], 16) for i in (0, 2, 4)] for c in ramp.split()], np.uint8)


def curve(points, n=60):
    p = np.asarray(points, float)
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    return CubicSpline(d, p)(np.linspace(0, d[-1], n)), np.linspace(0, 1, n)


class Head:
    def __init__(self, middle, round_=(11., 12.)):
        self.middle, self.round = middle, round_
        self.pixels = np.zeros((H, W, 4), np.uint8)
        self.light = np.zeros((H, W))
        self.owner = np.zeros((H, W), int)
        self.ramps = {}
        self.count = 0
        y, x = np.mgrid[0:H * SUB, 0:W * SUB]
        self.X, self.Y = (x + .5) / SUB, (y + .5) / SUB

    def ball(self):
        """The light on the round of the whole head: it ties the single locks together."""
        x, y = (self.X - self.middle[0]) / self.round[0], (self.Y - self.middle[1]) / self.round[1]
        z = np.sqrt(np.clip(1 - x * x - y * y, .05, 1))
        return .55 * (x * LIGHT[0] + y * LIGHT[1]) + .30 * (z - .6)

    def layer(self, mask, value, ramp, line, shade=2, rim=True, only=None, deep=1.):
        """Shrinks one form, throws its short shadow on what lies under it, and closes it with a line where it covers something."""
        cover = mask.reshape(H, SUB, W, SUB).sum((1, 3))
        mean = np.where(mask, value, 0).reshape(H, SUB, W, SUB).sum((1, 3)) / np.maximum(cover, 1)
        on = cover >= SUB * SUB * .48
        if only is not None:
            on &= only
        self.count += 1
        colours = rgb(ramp)
        n = len(colours)
        under = (self.pixels[..., 3] > 0) & ~on
        for dy, dx, g in ((1, 0, .16), (1, 1, .16), (2, 1, .10))[:shade + 1 if shade else 0]:
            hit = under & np.roll(on, (dy, dx), (0, 1)) & (self.owner > 0)
            for k, (r, _) in self.ramps.items():
                g_ = hit & (self.owner == k)
                self.light[g_] -= g * .8 * deep
                self.pixels[g_, :3] = r[np.clip((self.light[g_] * len(r)).astype(int), 0, len(r) - 1)]
            under &= ~hit
        self.light[on] = mean[on]
        self.pixels[on, :3] = colours[np.clip((mean[on] * n).astype(int), 0, n - 1)]
        self.pixels[on, 3] = 255
        self.owner[on] = self.count
        self.ramps[self.count] = (colours, line)
        if rim:                                                           # the shaded edge parts it from the lock below
            pad = np.pad(on, 1)
            low = on & (~pad[2:, 1:-1] | ~pad[1:-1, 2:]) & (np.roll(self.pixels[..., 3], (-1, 0), (0, 1)) > 0)
            self.light[low] -= .24
            self.pixels[low, :3] = colours[np.clip((self.light[low] * n).astype(int), 0, n - 1)]
        return on

    def lock(self, points, widths, ramp, line, tone=0., sheen=.34, shine=.14, only=None, tip=None):
        """One lock: light runs round it and along it, brightest at `sheen` of its length."""
        path, u = curve(points)
        w = np.interp(u, np.linspace(0, 1, len(widths)), widths) / 2
        t = np.gradient(path, axis=0)
        t /= np.hypot(*t.T)[:, None] + 1e-9
        side = np.stack([-t[:, 1], t[:, 0]], 1)
        outline = np.concatenate([path + side * w[:, None], (path - side * w[:, None])[::-1]])
        im = Image.new("L", (W * SUB, H * SUB))
        ImageDraw.Draw(im).polygon([tuple(p * SUB) for p in outline], fill=1)
        mask = np.array(im, bool)
        ys, xs = np.nonzero(mask)
        value = np.zeros(mask.shape)
        if len(ys):
            p = np.stack([self.X[ys, xs], self.Y[ys, xs]], 1)
            k = ((p[:, None] - path[None]) ** 2).sum(-1).argmin(1)
            v = np.clip(((p - path[k]) * side[k]).sum(1) / np.maximum(w[k], .3), -1, 1)
            nx, ny, nz = side[k, 0] * v, side[k, 1] * v, np.sqrt(np.clip(1 - v * v, 0, 1))
            lit = .40 * (nx * LIGHT[0] + ny * LIGHT[1]) + .16 * (nz - .7)
            s = u[k]
            toward = nx * LIGHT[0] + ny * LIGHT[1]                                       # one light plane, one middle, one shaded, and nothing in between
            plane = .15 * np.tanh(4.5 * (toward + .12)) - .10 * np.tanh(6 * np.clip(-toward - .30, 0, 1))
            glow = np.exp(-((s - sheen - .10 * v) / .15) ** 2) * (toward > -.35)
            crease = np.exp(-((v - .15) * w[k] / .42) ** 2) * (w[k] > 2.7) * np.clip((s - .38) / .15, 0, 1)      # a broad lock splits once, towards its tip
            value[ys, xs] = (.46 + tone + plane + .30 * np.maximum(self.ball()[ys, xs], -.16) + shine * 1.5 * glow - .20 * crease
                             - .10 * np.clip((s - .60) / .40, 0, 1) - .14 * np.exp(-(s / .10) ** 2))
        on = self.layer(mask, value, ramp, line, only=only)
        return on

    def ribbon(self, points, widths, ramp, line, tone=0., shine=.36, wide=.13, split=0., only=None):
        """One broad lock in flat planes, as on Kiana: a lit edge, a middle, a shaded side and a dark gap along it. One hard band of
        light crosses it at `shine` of its length (0: none). split: where a thin dark parting starts, 0..1 of the length (0: none)."""
        path, u = curve(points, 90)
        w = np.interp(u, np.linspace(0, 1, len(widths)), widths) / 2
        t = np.gradient(path, axis=0)
        t /= np.hypot(*t.T)[:, None] + 1e-9
        side = np.stack([-t[:, 1], t[:, 0]], 1)
        outline = np.concatenate([path + side * w[:, None], (path - side * w[:, None])[::-1]])
        im = Image.new("L", (W * SUB, H * SUB))
        ImageDraw.Draw(im).polygon([tuple(p * SUB) for p in outline], fill=1)
        mask = np.array(im, bool)
        ys, xs = np.nonzero(mask)
        value = np.zeros(mask.shape)
        p = np.stack([self.X[ys, xs], self.Y[ys, xs]], 1)
        k = ((p[:, None] - path[None]) ** 2).sum(-1).argmin(1)
        v = np.clip(((p - path[k]) * side[k]).sum(1) / np.maximum(w[k], .3), -1, 1)
        way = side[len(side) // 3] @ LIGHT[:2]
        v = v * (1 if way > 0 else -1)                                                   # +1 is the edge that looks to the light, all along the lock
        s, full = u[k], w[k]
        val = np.where(v > .34, .70, np.where(v > -.22, .57, .37))                       # three flat planes
        gap = (1 + v) * full < 1.15                                                       # the last pixel of the shaded side is the gap to the next lock
        val = np.where(gap & (full > 1.6), .10, val)
        if shine:
            bend = shine + .07 * v + .035 * np.sign(np.sin(9 * v + 3 * path[0, 0]))        # the band has a stepped edge: strands, not metal
            val += np.where((np.abs(s - bend) < wide) & (v > -.30), .20, 0) + np.where((np.abs(s - bend) < wide * .45) & (v > .0), .10, 0)
        if split:
            val = np.where((np.abs((v + .02) * full) < .45) & (s > split) & (full > 1.5), .30, val)
        val = val - .16 * (s < .07) - .13 * (s > .80) + tone + .16 * np.clip(self.ball()[ys, xs], -.7, .5)
        value[ys, xs] = np.clip(val, .02, .99)
        return self.layer(mask, value, ramp, line, shade=2, rim=False, only=only, deep=2.2)

    def shape(self, points, ramp, line, light=None, smooth=True, shade=0, rim=False, only=None):
        """A closed form with its own light: light(x, y) in 0..1."""
        p = np.asarray(points, float)
        if smooth:
            q = np.vstack([p, p[:1]])
            d = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
            p = CubicSpline(d, q, bc_type="periodic")(np.linspace(0, d[-1], 160))
        im = Image.new("L", (W * SUB, H * SUB))
        ImageDraw.Draw(im).polygon([tuple(q * SUB) for q in p], fill=1)
        value = np.full(self.X.shape, .6) if light is None else light(self.X, self.Y)
        return self.layer(np.array(im, bool), value, ramp, line, shade=shade, rim=rim, only=only)

    def dots(self, x, y, rows, key):
        for j, row in enumerate(rows):
            for i, c in enumerate(row):
                if c in ". ":
                    continue
                self.pixels[y + j, x + i, :3] = rgb(key[c])[0]
                self.pixels[y + j, x + i, 3] = 255
                self.owner[y + j, x + i] = 0

    def shade_brow(self, skin, tone):
        """The fringe throws a thin shadow on the skin right under it."""
        lit = (self.pixels[..., None, :3] == np.array([rgb(c)[0] for c in skin])).all(-1).any(-1) & (self.owner == 0)
        under = lit & (np.roll(self.owner, 1, 0) > 0)
        self.pixels[under, :3] = rgb(tone)[0]

    def finish(self, down=H):
        """A dark line round everything, in the darkest tone of what it encloses. Below row `down` the tips stay open and run into the long hair."""
        full = self.pixels[..., 3] > 0
        out = self.pixels.copy()
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            near = np.roll(full, (dy, dx), (0, 1)) & ~full & (out[..., 3] == 0)
            who = np.roll(self.owner, (dy, dx), (0, 1))
            for k, (_, line) in self.ramps.items():
                g = near & (who == k)
                out[g, :3], out[g, 3] = rgb(line)[0], 255
        out[down:][~full[down:]] = 0
        return out
