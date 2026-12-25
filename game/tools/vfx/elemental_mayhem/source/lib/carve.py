"""Carves detailed props from code: simple solid shapes with real surfaces, lit once and shrunk to pixel art.

A `Carving` is a relief six times finer than the picture. Every shape gives a height, a material and a grain (straw,
wood, weave, folds). `shrink` lights it from the upper left with cast shadows and dark crevices, then gives every
game pixel one colour of its material's ramp and draws the dark lines. Coordinates are game pixels; z comes towards you.
`GUIDE_ENVIRONMENT.md` explains when to use this and when to use `Stage`.
"""
from functools import lru_cache

import numpy as np
from scipy import ndimage as nd

FINE = 6
# Dark to light, hue-shifted: violet in the shade, yellow in the light, most colour in the middle.
RAMPS = {
    "straw": "2e1830 55293a 84483a b0743c d29d49 ebc463 fae28f fff6cc",
    "burlap": "2d1b38 523548 7b5555 a27a62 c49f74 dfc391 f3e2ba fff7e0",
    "wood": "1d1232 38203e 583146 7b494a 9d6750 bf8b5c dcb377 f3d9a0",
    "coat": "120f33 1b1f55 24377c 2c579c 3c80b4 5dabc6 95d4d8 d2f3ea",
    "plum": "260d3a 4b1656 7a266e ab3f80 d6658f f194a3 ffc6bf ffe8dc",
    "red": "310a2a 5f1233 951f3a c93a3f ea6249 f98f63 ffbe8c ffe4bd",
    "cream": "3a2647 66496a 947286 bc9a98 dcc0a8 f1dfc0 fff4dc ffffff",
    "gold": "33162f 66303a 9d5434 cd8433 efb142 ffd662 fff09c fffbd8",
    "stone": "1f1840 352b5c 51447b 706297 9184ae b1a4c0 d0c2cc ece0da",
    "rock": "1a1338 332257 55346f 80497f ab6484 d08985 eeb795 fbe3b8",
    "moss": "0d2340 12404f 1b625a 33885b 63af56 9fd15c d6ea78 f7fbb4",
    "bloom": "331452 5f2071 95307f ca4b8d ee749c ffa2ae ffd0c8 fff2e4",
    "glass": "14245e 1c4597 2674cc 35a4e6 66d1f3 a5eff5 dcfcf8 ffffff",
    "flame": "7a2f1c b5501f e07a26 f9a732 ffcd4a ffe67e fff6b8 ffffff",
    "iron": "14102c 241f45 383460 524f7c 74739a 9c9db9 c8c9d6 f0f0f2",
}
RAMPS = {k: np.array([[int(c[i:i + 2], 16) for i in (0, 2, 4)] for c in v.split()], np.uint8) for k, v in RAMPS.items()}
NAMES = list(RAMPS)
LIGHT = np.array([-.52, -.62, .59])


@lru_cache(256)
def _between(length, cell, points):
    """Weights that turn `points` values, `cell` apart, into `length` smooth ones."""
    at = np.arange(length) / cell + 1
    return np.stack([nd.map_coordinates(row, [at], order=3, mode="nearest") for row in np.eye(points)], 1)


def wave(shape, cell, rng, octaves=2):
    """Smooth noise around 0, from -1 to 1. `cell` is (y, x) in fine pixels."""
    out = np.zeros(shape)
    for o in range(octaves):
        cy, cx = max(2, cell[0] / 2 ** o), max(2, cell[1] / 2 ** o)
        grid = rng.uniform(-1, 1, (int(shape[0] / cy) + 4, int(shape[1] / cx) + 4))
        out += _between(shape[0], cy, grid.shape[0]) @ grid @ _between(shape[1], cx, grid.shape[1]).T * .6 ** o
    return np.clip(out, -1, 1)


def moved(a, dy, dx):
    """`a` moved by one pixel, with nothing coming in at the border."""
    out = np.zeros_like(a)
    h, w = a.shape
    out[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = a[max(-dy, 0):h - max(dy, 0), max(-dx, 0):w - max(dx, 0)]
    return out


class Carving:
    def __init__(self, w, h, seed=1):
        self.w, self.h, self.rng = w, h, np.random.default_rng(seed)
        shape = (h * FINE, w * FINE)
        yy, xx = np.mgrid[:shape[0], :shape[1]].astype(float)
        self.x, self.y = (xx + .5) / FINE, (yy + .5) / FINE
        self.z = np.full(shape, -1e3)
        self.mat, self.part = np.full(shape, -1), np.full(shape, -1)
        self.dye, self.glow = np.zeros(shape), np.zeros(shape)      # colour of the surface itself, and its own light
        self.normal = np.zeros(shape + (3,))
        self.parts = 0
        self.touches = []      # single game pixels set by hand at the end: x, y, material, step

    def wave(self, cell, octaves=2):
        """`cell` in game pixels: a number, or (y, x)."""
        cy, cx = cell if isinstance(cell, tuple) else (cell, cell)
        return wave(self.x.shape, (cy * FINE, cx * FINE), self.rng, octaves)

    def put(self, mask, z, mat, dye=0.0, glow=0.0, same=False):
        """Adds a surface where it is in front. `same` keeps it part of the shape before it, so no line is drawn."""
        if not same:
            self.parts += 1
        found = nd.find_objects(mask.astype(np.uint8))
        if not found:
            return mask
        near = tuple(slice(max(a.start - 2, 0), a.stop + 2) for a in found[0])      # only the part that changes
        z, dye, glow = (np.broadcast_to(np.asarray(a, float), mask.shape)[near] for a in (z, dye, glow))
        gy, gx = np.gradient(np.where(np.isfinite(z), z, 0), 1 / FINE)
        n = np.dstack([-gx, -gy, np.ones_like(gx)])
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        on = mask[near] & (z > self.z[near])
        self.z[near][on], self.mat[near][on], self.part[near][on] = z[on], NAMES.index(mat), self.parts
        self.normal[near][on], self.dye[near][on], self.glow[near][on] = n[on], dye[on], glow[on]
        whole = np.zeros_like(mask)
        whole[near] = on
        return whole

    # -- shapes ----------------------------------------------------------------------------------------------------
    def paint(self, mask, mat=None, dye=0.0, lift=0.1):
        """Changes the surface that is already there: a carved line, a stain, or another material laid on it."""
        mask = mask & (self.mat >= 0)
        self.z[mask] += lift
        self.dye[mask] = np.broadcast_to(dye, mask.shape)[mask] + (self.dye[mask] if mat is None else 0)
        if mat:
            self.mat[mask] = NAMES.index(mat)

    def ball(self, cx, cy, rx, ry, rz, mat, z=0.0, bump=0.0, dye=0.0, **k):
        d = ((self.x - cx) / rx) ** 2 + ((self.y - cy) / ry) ** 2
        return self.put(d < 1, z + rz * np.sqrt(np.clip(1 - d, 0, 1)) + bump, mat, dye, **k)

    def along(self, a, b):
        """Coordinates on the line from a to b: 0 to 1 along it, and the distance to its right in pixels."""
        dx, dy = b[0] - a[0], b[1] - a[1]
        size = np.hypot(dx, dy)
        px, py = self.x - a[0], self.y - a[1]
        return (px * dx + py * dy) / size ** 2, (px * -dy + py * dx) / size, size

    def rod(self, a, b, r0, r1, mat, z=0.0, bump=0.0, dye=0.0, **k):
        t, s, _ = self.along(a, b)
        r = r0 + (r1 - r0) * np.clip(t, 0, 1)
        return self.put((t >= 0) & (t <= 1) & (np.abs(s) < r), z + np.sqrt(np.clip(r * r - s * s, 0, None)) + bump, mat, dye, **k)

    def log(self, a, b, r0, r1, z=0.0, knots=2, cut=None):
        """A piece of branch with bark, cracks and knots. `cut` draws the sawn face at b, as wide as that number."""
        t, s, size = self.along(a, b)
        grain = np.sin(s * 3.1 + 2.2 * self.wave(9) + 1.4 * np.sin(t * size * .16)) * .5
        crack = (np.sin(s * 1.55 + 1.7 * self.wave((7, 7)) + 1) > .9) * -1.0
        dye = .06 * grain + .1 * crack + .06 * self.wave(6)
        bump = .22 * grain + .5 * crack
        for _ in range(knots):
            kt, ks = self.rng.uniform(.15, .85), self.rng.uniform(-.4, .5) * r0
            d = np.hypot((t - kt) * size / 1.5, s - ks)
            dye = np.where(d < 1.5, np.where(d < .7, -.28, .1), dye)
        on = self.rod(a, b, r0, r1, "wood", z, bump, dye)
        if cut:
            ux, uy = (b[0] - a[0]) / size, (b[1] - a[1]) / size
            u, v = (self.x - b[0]) * ux + (self.y - b[1]) * uy, s
            d = np.hypot(u / cut, v / r1)
            rings = np.cos(d * 13 + self.wave(3)) * .07
            self.put(d < 1, z + r1 + 1 - u * .5, "wood", .3 + rings - .2 * (d > .86))
        return on

    def shape(self, points, soft=0.0):
        """Mask of a closed outline. `soft` frays it by that many pixels."""
        x, y = self.x, self.y
        if soft:
            x, y = x + soft * self.wave(2.2, 3), y + soft * self.wave(2.2, 3)
        inside = np.zeros(x.shape, bool)
        for (x0, y0), (x1, y1) in zip(points, points[1:] + points[:1]):
            if y0 != y1:
                inside ^= ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / (y1 - y0) + x0)
        return inside

    def rope(self, points, r=1.3, z=0.0, mat="burlap", dye=0.0):
        """A twisted rope through `points`."""
        run = 0.0
        self.parts += 1
        for a, b in zip(points, points[1:]):
            t, s, size = self.along(a, b)
            twist = np.sin((t * size + run) * 2.6 + s * 1.9)
            self.rod(a, b, r, r, mat, z, .35 * twist, dye + .09 * twist, same=True)
            run += size

    def grass(self, cx, foot, half, count, tall=(5, 11), z=12.0, flowers=0):
        """A tuft: broad curved blades from the back to the front, with small flowers between them."""
        tips = []
        for i in range(count):
            u = self.rng.uniform(-1, 1)
            x0, y0 = cx + u * half * .8, foot + self.rng.uniform(-1.6, .8) * (1 - abs(u))
            high = self.rng.uniform(*tall) * (1 - .45 * abs(u))
            lean = u * high * .75 + self.rng.uniform(-1.5, 1.5)
            v = np.clip((y0 - self.y) / high, 0, 1)
            mid = x0 + lean * v ** 1.7
            wide = 1.15 * (1 - v ** 1.6) + .22
            s = (self.x - mid) / wide
            on = (np.abs(s) < 1) & (self.y <= y0) & (self.y > y0 - high)
            zz = z + i * .05
            self.put(on, zz - np.abs(s) * .5, "moss", -.3 + .5 * v + self.rng.uniform(-.1, .14) - .12 * (s > .1))
            tips.append((x0 + lean * .8, y0 - high * .82))
        for k in range(flowers):       # five petals and a yellow heart
            x, y = tips[int(self.rng.integers(len(tips)))]
            a = np.arctan2(self.y - y, self.x - x)
            d = np.hypot(self.x - x, self.y - y)
            self.put(d < 1.35 + .45 * np.cos(a * 5 + k), z + 3 + k * .1, "bloom", .2 - .1 * d)
            self.put(d < .6, z + 4 + k * .1, "gold", .3)

    def stones(self, spots, z=6.0, mat="stone"):
        for x, y, r in spots:
            a = np.arctan2(self.y - y, self.x - x)
            k = 1 + .1 * np.cos(3 * a + x) + .06 * np.cos(5 * a + y)
            d = np.hypot((self.x - x) / r, (self.y - y) / (r * .72)) / k
            facet = np.round(a * 1.1 + x) * .22
            self.put(d < 1, z + r * np.sqrt(np.clip(1 - d ** 2.4, 0, 1)), mat, .07 * np.cos(facet * 5) + .07 * self.wave(2))

    def weathered(self, chips=.5, moss=0.0, foot=None):
        """Bump and dye of old cut stone: soft stains, pits, hairline cracks. With `moss`, also where moss sits on it."""
        pits = np.clip(self.wave(1.5, 2) - .5, 0, 1) * chips
        crack = (np.abs(self.wave((9, 6), 2)) < .022) & (self.wave(12) > .1)
        bump = -.8 * pits - .5 * crack + .10 * self.wave(5)
        dye = .06 * self.wave((5, 9)) - .22 * pits - .12 * crack
        damp = np.zeros_like(dye) if foot is None else np.clip(1 - (foot - self.y) / 14, 0, 1)
        return bump, dye - .06 * damp, (self.wave((4, 5), 3) + .9 * damp) > 1.05 - moss

    def turned(self, cx, profile, mat, z=0.0, bump=0.0, dye=0.0, sides=0, **k):
        """A round (or, with `sides`, many-sided) column. `profile` is a list of (y, half width) from the top down.
        Horizontal edges in the profile become ledges that catch light on top and are dark below."""
        ys, rs = zip(*profile)
        r = np.interp(self.y, ys, rs)
        u = np.clip((self.x - cx) / np.maximum(r, .1), -1, 1)
        round_ = np.sqrt(1 - u * u)
        if sides:                            # flat faces, seen from the front
            a = np.arcsin(u)
            face = np.round(a / (np.pi / sides)) * (np.pi / sides)
            round_ = np.cos(face) + np.sin(face) * (np.sin(face) - u) / np.maximum(np.cos(face), .25)
        slope = np.gradient(r, axis=0) * FINE
        ledge = np.clip(slope, -1.5, 1.5) * .10          # wider below: it faces up; narrower below: it faces down
        on = (self.y >= ys[0]) & (self.y < ys[-1]) & (np.abs(self.x - cx) < r)
        return self.put(on, z + r * round_ + bump, mat, dye + ledge, **k)

    # -- light and output --------------------------------------------------------------------------------------------
    def shine(self, reach=9.0):
        """Tone of every fine pixel, 0 to 1."""
        lit = np.clip(self.normal @ LIGHT, 0, 1)
        solid = self.mat >= 0
        z = np.where(solid, self.z, self.z[solid].min() - 4 if solid.any() else 0)
        shade = np.zeros_like(z)
        rows, cols = np.arange(z.shape[0]), np.arange(z.shape[1])
        for k in np.arange(.5, reach, .5):
            dx, dy = LIGHT[0] * k * FINE, LIGHT[1] * k * FINE
            over = z[np.ix_(np.clip(rows + round(dy), 0, len(rows) - 1), np.clip(cols + round(dx), 0, len(cols) - 1))] - (z + LIGHT[2] * k + .55)
            shade = np.maximum(shade, np.clip(over * 1.2, 0, 1) * (1 - .5 * k / reach))
        crevice = np.zeros_like(z)
        for size, power in ((1.0, .10), (3.0, .035)):
            crevice += np.clip(nd.gaussian_filter(z, size * FINE) - z, 0, 4) * power
        back = np.clip(self.normal @ np.array([.7, .45, .55]), 0, 1)       # light that the floor throws back
        tone = .19 + .66 * lit * (1 - .5 * shade) + .12 * back - np.clip(crevice, 0, .3) + self.dye
        return np.where(self.glow > 0, np.maximum(tone, self.glow), tone)

    def shrink(self, line=True, contrast=1.12):
        """Returns ramp index, tone step, alpha, facing and height, one value per game pixel."""
        tone = self.shine()
        blocks = lambda a: a.reshape(self.h, FINE, self.w, FINE).swapaxes(1, 2).reshape(self.h, self.w, -1)
        mat, t, part, z = blocks(self.mat), blocks(tone), blocks(self.part), blocks(self.z)
        alpha = (mat >= 0).mean(2) >= .5
        best = np.zeros((self.h, self.w), int)
        most = np.zeros((self.h, self.w))
        for m in np.unique(mat[mat >= 0]):
            n = (mat == m).sum(2)
            best[n > most], most[n > most] = m, n[n > most]
        own = mat == best[..., None]
        count = np.maximum(own.sum(2), 1)
        mean = (t * own).sum(2) / count
        mean = .5 + (mean - .5) * contrast
        front = np.where(mat >= 0, z, -1e3).max(2)
        which = np.where(own, part, 0).max(2)
        if line:
            # A thin dark line on whatever lies behind an edge.
            for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                other, lift = moved(which, dy, dx), moved(front, dy, dx) - front
                mean -= np.where(alpha & moved(alpha, dy, dx) & (other != which) & (lift > .9), .12, 0)
        glow = (blocks(self.glow) * own).sum(2) / count
        n = blocks(self.normal[..., 0]).mean(2), blocks(self.normal[..., 1]).mean(2)
        step = np.clip((mean * 8).astype(int), 1, 7)
        for px, py, name, value in self.touches:
            best[py, px], step[py, px], alpha[py, px] = NAMES.index(name), value, True
        step = np.where(glow > .5, np.clip((mean * 8).astype(int), 4, 7), step)
        return best, step, alpha, n, glow

    def stand(self, stage, x, y, height=.8, sway=0.0):
        """Puts the prop into a `Stage`, its upper left corner at x, y, with facing and glow for the game's light."""
        import stage as kit
        best, step, alpha, (nx, ny), glow = self.shrink()
        ring = np.zeros_like(alpha)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            near = moved(alpha, dy, dx) & ~alpha & ~ring
            best[near] = moved(best, dy, dx)[near]
            ring |= near
        # The game adds sun and lamps to scenery, so it starts one step darker than a prop that stands on its own.
        step = np.where(glow > .5, step, np.maximum(step - 1, 1))
        step[ring] = 0
        tone, nx, ny, glow = (self._lay(a, stage, x, y) for a in (
            (step + .5) / 8, np.where(ring, 0, nx), np.where(ring, 0, ny), np.where(glow > .5, 1.0, 0)))
        for i in np.unique(best[alpha | ring]):
            mask = self._lay((alpha | ring) & (best == i), stage, x, y).astype(bool)
            stage.put(mask, kit.FINE + NAMES[i], tone, nx, ny, height, sway, glow)

    def _lay(self, a, stage, x, y):
        out = np.zeros((stage.h, stage.w))
        x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + self.w, stage.w), min(y + self.h, stage.h)
        out[y0:y1, x0:x1] = a[y0 - y:y1 - y, x0 - x:x1 - x]
        return out

    def picture(self, outline=True):
        """RGBA pixels with a dark line around them, in the darkest colour of what it surrounds."""
        best, step, alpha, _, _ = self.shrink()
        out = np.zeros((self.h, self.w, 4), np.uint8)
        for i, name in enumerate(NAMES):
            m = alpha & (best == i)
            out[m, :3] = RAMPS[name][step[m]]
        out[alpha, 3] = 255
        if outline:
            for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                near, mat = moved(alpha, dy, dx), moved(best, dy, dx)
                m = near & ~alpha & (out[..., 3] == 0)
                for i in np.unique(mat[m]) if m.any() else []:
                    out[m & (mat == i), :3] = RAMPS[NAMES[i]][0]
                out[m, 3] = 255
        return out
