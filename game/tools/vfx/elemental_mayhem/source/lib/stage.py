"""Environment kit: draws scenery from code as the layers that the arena shader lights.

Every pixel gets a material (a colour ramp), a tone, a facing and a height. `Stage.save` writes
  painting.png the painted colours, sunlight-neutral
  relief.png   facing: R left-right, G up-down (8 steps each)
  masks.png    R water depth (0 dry, 1 shore .. 7 deep), G how far wind moves it, B how much it glows
  light.png    R sunlight, G falling water, B height above the floor
The rules behind the choices are in GUIDE_ENVIRONMENT.md.
"""
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as nd
from scipy.spatial import cKDTree

# Dark to light. Shadows lean violet or blue, lights lean yellow, and the middle is the most saturated.
RAMPS = {
    "slab": ["332c56", "4b4272", "655a8b", "8074a0", "9c8fb0", "bcaabb", "e2cdc2"],
    "inlay": ["16325a", "1c4c74", "23708c", "36959c", "66bda9", "a9dfbb"],
    "rock": ["1e1740", "35255c", "553673", "7c4c80", "a96d86", "d49b8c", "f4cd9c"],
    "grass": ["0f2b4a", "144956", "1d6e5a", "39965a", "74bd52", "b8dc5a", "eef58c"],
    "leaf": ["0c2348", "10405c", "146668", "22906f", "51b871", "9ede7a", "e2f79c"],
    "bloom": ["3d1a5e", "6c2478", "a53589", "dd5594", "f985a5", "ffb9b9", "ffe9d6"],
    "gold": ["45203f", "7c3a3c", "b56a35", "e6a23c", "ffd15c", "fff0a6"],
    "wood": ["23163c", "40264d", "643c53", "8e5b59", "bb8767", "e3b981"],
    "gem": ["2a2a8c", "2c58c8", "2f97ea", "58d3f5", "aef6f7", "f4ffff"],
    "bed": ["1b2d63", "23457c", "2f6590", "478a9f", "74b0a8", "a8cfae"],
    "ink": ["120d2c", "1a1338", "241a48"],
}
RAMPS = {k: np.array([[int(c[i:i + 2], 16) for i in (0, 2, 4)] for c in v], np.uint8) for k, v in RAMPS.items()}
NAMES = list(RAMPS)


def noise(shape, cell, rng, octaves=3):
    """Smooth noise from 0 to 1, features about `cell` pixels wide (a number, or (y, x))."""
    cy, cx = cell if isinstance(cell, tuple) else (cell, cell)
    out, amp, total = np.zeros(shape), 1.0, 0.0
    for _ in range(octaves):
        grid = rng.random((int(shape[0] / cy) + 4, int(shape[1] / cx) + 4))
        yy, xx = np.mgrid[:shape[0], :shape[1]]
        out += amp * nd.map_coordinates(grid, [yy / cy + 1, xx / cx + 1], order=3, mode="nearest")
        total += amp
        amp *= 0.5
        cy, cx = max(1.5, cy / 2), max(1.5, cx / 2)
    out = out / total
    return np.clip((out - out.min()) / (out.max() - out.min()), 0, 1)


class Stage:
    def __init__(self, w=960, h=540, seed=7):
        self.w, self.h, self.rng = w, h, np.random.default_rng(seed)
        self.yy, self.xx = np.mgrid[:h, :w].astype(float)
        self.mat = np.zeros((h, w), np.int8)
        self.tone = np.zeros((h, w))
        self.nx, self.ny = np.zeros((h, w)), np.zeros((h, w))
        self.height, self.sway = np.zeros((h, w)), np.zeros((h, w))
        self.water, self.glow = np.zeros((h, w)), np.zeros((h, w))
        self.sun, self.fall = np.ones((h, w)), np.zeros((h, w), bool)
        self.drawn = np.zeros((h, w), bool)   # for a layer with holes in it

    def noise(self, cell, octaves=3):
        return noise((self.h, self.w), cell, self.rng, octaves)

    def put(self, mask, ramp, tone, nx=0.0, ny=0.0, height=0.0, sway=0.0, glow=0.0):
        """Paints `mask`. `tone` runs from 0 (darkest) to 1 (lightest) along the ramp."""
        for buf, v in [(self.tone, tone), (self.nx, nx), (self.ny, ny), (self.height, height),
                       (self.sway, sway), (self.glow, glow)]:
            buf[mask] = v[mask] if isinstance(v, np.ndarray) else v
        self.mat[mask] = NAMES.index(ramp)
        self.water[mask] = 0
        self.fall[mask] = False
        self.drawn |= mask

    def shade(self, mask, amount):
        """Moves the tones already there: negative is darker."""
        self.tone[mask] = np.clip(self.tone[mask] + (amount[mask] if isinstance(amount, np.ndarray) else amount), 0, 1)

    def cells(self, box, size, stretch=(1.0, 1.0), jitter=0.8):
        """Stones that fit together. Returns id, distance to the joint, and the place inside the stone (-1 to 1)."""
        x0, y0, x1, y1 = box
        sy, sx = size * stretch[0], size * stretch[1]
        pts = []
        for j, y in enumerate(np.arange(y0 - sy, y1 + sy, sy)):
            for x in np.arange(x0 - sx, x1 + sx, sx):
                pts.append([(x + (j % 2) * sx / 2 + self.rng.uniform(-.5, .5) * jitter * sx) / stretch[1],
                            (y + self.rng.uniform(-.5, .5) * jitter * sy) / stretch[0]])
        pts = np.array(pts)
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(float)
        warp = noise(yy.shape, 9, self.rng, 2) - .5
        q = np.stack([(xx + warp * 5) / stretch[1], (yy + warp * 4) / stretch[0]], -1)
        d, i = cKDTree(pts).query(q, k=2)
        near = pts[i[..., 0]]
        return i[..., 0], d[..., 1] - d[..., 0], (q[..., 0] - near[..., 0]) / size * 1.6, (q[..., 1] - near[..., 1]) / size * 1.6

    # -- stone -----------------------------------------------------------------------------------------------------
    def boulders(self, mask, size=22, stretch=(1.5, 1.0), ramp="rock", height=.8, face=.55, level=.5):
        """A cliff or bank of rounded stones. Each one is lit from the upper left and dark where it meets the next."""
        ys, xs = np.nonzero(mask)
        box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
        ident, edge, u, v = self.cells(box, size, stretch)
        n = ident.max() + 1
        lift, tilt = self.rng.uniform(-.08, .08, n), self.rng.uniform(-.25, .25, (n, 2))
        # Flat planes, not smooth balls: the direction inside a stone snaps to a few facets.
        a = np.arctan2(v, u)
        r = np.clip(np.hypot(u, v), 0, 1.2)
        k = np.round((a + tilt[ident, 0]) / (np.pi / 3)) * (np.pi / 3) - tilt[ident, 0]
        fx, fy = np.where(r > .42, np.cos(k), tilt[ident, 1]), np.where(r > .42, np.sin(k), -.35)
        tone = level + lift[ident] - .17 * fx - .23 * fy
        tone += .06 * (noise(tone.shape, (3, 9), self.rng, 2) > .62)      # worn strata
        tone = np.where(edge < 2.6, tone - .2, tone)
        tone = np.where(edge < 1.1, .04, tone)
        full = np.zeros_like(self.tone), np.zeros_like(self.tone), np.zeros_like(self.tone)
        for f, val in zip(full, [np.clip(tone, 0, 1), fx * .6, face + fy * .4]):
            f[box[1]:box[3], box[0]:box[2]] = val
        self.put(mask, ramp, full[0], full[1], np.clip(full[2], -1, 1), height)

    def slabs(self, box, course=(38, 60), length=(64, 150), ramp="slab", level=.52):
        """Large worn paving. Calm on purpose: joints are one step darker than the stone, not black, and fade out where
        feet have worn them, so the floor never reads as a brick wall."""
        x0, y0, x1, y1 = box
        tone = np.full((self.h, self.w), level - .16)
        nx, ny = np.zeros_like(tone), np.zeros_like(tone)
        wob, worn = self.noise(16, 2) - .5, self.noise(34, 2)
        y = y0
        while y < y1:
            hgt = int(self.rng.integers(*course))
            if y1 - (y + hgt) < course[0]:
                hgt = y1 - y
            x = x0 - int(self.rng.integers(0, 90))
            while x < x1:
                wid = int(self.rng.integers(*length))
                cut = int(hgt * self.rng.uniform(.38, .62))
                side = int(wid * self.rng.uniform(.35, .65))
                r = self.rng.random()
                if r < .5:
                    parts = [(x, y, wid, hgt)]
                elif r < .75:
                    parts = [(x, y, side, hgt), (x + side, y, wid - side, cut), (x + side, y + cut, wid - side, hgt - cut)]
                else:
                    parts = [(x, y, side, cut), (x, y + cut, side, hgt - cut), (x + side, y, wid - side, hgt)]
                for px, py, pw, ph in parts:
                    left, right = self.xx - px + wob * 4, px + pw - 1 - self.xx + wob * 4
                    up, down = self.yy - py + wob * 4, py + ph - 1 - self.yy + wob * 4
                    ex, ey = np.minimum(left, right), np.minimum(up, down)
                    inside = (ex >= .8) & (ey >= .8) & (ex + ey > 5)
                    t = level + self.rng.choice([-.06, 0, 0, 0, .05])
                    tone[inside] = t
                    low = inside & ((right < 2.2) | (down < 2.4)) & (worn < .56)
                    lit = inside & ((left < 2) | (up < 2)) & (worn < .5)
                    tone[low], nx[low], ny[low] = t - .1, .3, .5
                    tone[lit], nx[lit], ny[lit] = t + .13, -.3, -.5
                x += wid
            y += hgt
        gone = (tone == level - .16) & (worn > .7)
        tone[gone] = level - .04
        stain = self.noise(80, 2)      # a few paler stones and chips, never speckle over the whole floor
        tone += np.where(stain < .3, .05, 0)
        fleck = (self.noise((3, 6), 1) > .88) & (self.noise(40, 2) > .6)
        tone[fleck] -= .1
        mask = (self.xx >= x0) & (self.xx < x1) & (self.yy >= y0) & (self.yy < y1)
        self.put(mask, ramp, np.clip(tone, 0, 1), nx, ny)

    def cracks(self, box, count):
        for _ in range(count):
            x, y = self.rng.integers(box[0], box[2]), self.rng.integers(box[1], box[3])
            a = self.rng.uniform(0, 6.28)
            for i in range(int(self.rng.integers(12, 34))):
                a += self.rng.normal(0, .45)
                x, y = x + np.cos(a), y + np.sin(a) * .8
                ix, iy = int(x), int(y)
                if box[0] <= ix < box[2] and box[1] <= iy < box[3] - 1 and self.mat[iy, ix] == NAMES.index("slab"):
                    self.tone[iy, ix] = .34
                    self.tone[iy + 1, ix] = max(self.tone[iy + 1, ix], .6)

    def blockwork(self, box, course=12, length=(20, 34), ramp="slab", level=.42, face=.7, height=.5):
        """An upright wall of cut stone seen from the front."""
        x0, y0, x1, y1 = box
        for r, y in enumerate(range(y0, y1, course)):
            x = x0 - int(self.rng.integers(0, length[0]))
            while x < x1:
                w = int(self.rng.integers(*length))
                t = level + self.rng.uniform(-.06, .06) - .05 * r
                m = lambda a, b, c, d: ((self.xx >= max(a, x0)) & (self.xx < min(c, x1)) & (self.yy >= b) & (self.yy < min(d, y1)))
                self.put(m(x, y, x + w, y + course), ramp, .06, 0, face, height)
                self.put(m(x, y, x + w - 1, y + course - 1), ramp, t, 0, face, height)
                self.put(m(x, y, x + w - 1, y + 2), ramp, t + .2, -.1, 0, height)
                self.put(m(x, y, x + 2, y + course - 2), ramp, t + .12, -.5, face, height)
                self.put(m(x + 2, y + course - 3, x + w - 1, y + course - 1), ramp, t - .12, 0, .9, height)
                x += w

    def rock(self, cx, cy, rx, ry, ramp="rock", level=.5):
        """One boulder standing on the floor or in water, `cy` at its foot."""
        a = np.arctan2(self.yy - (cy - ry), self.xx - cx)
        wob = 1 + .1 * np.sin(a * 3 + self.rng.uniform(0, 6)) + .06 * np.sin(a * 5 + self.rng.uniform(0, 6))
        d = np.hypot((self.xx - cx) / rx, (self.yy - (cy - ry)) / ry) / wob
        mask = d < 1
        if not mask.any():
            return mask
        self.boulders(mask, max(7, min(rx, ry) * .95), (.9, 1.15), ramp, .5, .25, level)
        u, v = (self.xx - cx) / rx, (self.yy - (cy - ry)) / ry
        self.shade(mask, -.16 * (u * .6 + v * .9))
        rim = mask & ~nd.binary_erosion(mask)
        self.tone[rim & (u + v > -.5)] = 0
        self.shade(rim & (u + v <= -.5), .15)
        return mask

    # -- plants ----------------------------------------------------------------------------------------------------
    LEAVES = {
        "leaf": [["..##.", ".####", "#####", "###..", "#...."], [".##..", "####.", "#####", "..###", "....#"],
                 [".###.", "#####", ".###.", "..#.."]],
        "bloom": [[".##.", "####", "####", ".##."], ["##.##", "#####", ".###.", "#####", "##.##"], [".#.", "###", ".#."]],
        "tuft": [["#...#", "##.##", ".###.", ".###."], ["..#..", ".##..", ".###.", "####."]],
    }

    def foliage(self, blobs, ramp="leaf", kind="leaf", density=.1, height=.7, sway=.6, level=.5, accents=0.0):
        """Bushes and tree crowns. `blobs` are (x, y, rx, ry): each is shaded as one ball, and leaves are stamped on
        it from the back to the front so that every leaf has a dark edge under it."""
        blobs = sorted(blobs, key=lambda b: b[1] + b[3])
        shapes = [np.array([[c == "#" for c in row] for row in s]) for s in self.LEAVES[kind]]
        for bx, by, rx, ry in blobs:
            body = np.hypot((self.xx - bx) / rx, (self.yy - by) / ry) < .9
            self.put(body, ramp, .1, 0, 0, height, sway)
            n = int(rx * ry * 3.14 * density)
            ang, rad = self.rng.uniform(0, 6.283, n), np.sqrt(self.rng.uniform(0, 1, n))
            px, py = bx + np.cos(ang) * rad * rx, by + np.sin(ang) * rad * ry
            for x, y in sorted(zip(px, py), key=lambda p: p[1] - .3 * p[0]):
                u, v = (x - bx) / rx, (y - by) / ry
                lit = level - .27 * u - .42 * v + self.rng.uniform(-.09, .09)
                s = shapes[self.rng.integers(len(shapes))]
                s = s[:, ::-1] if self.rng.random() < .5 else s
                self._stamp(s, int(x) - s.shape[1] // 2, int(y) - s.shape[0] // 2, ramp, np.clip(lit, .08, 1), u, v, height, sway, accents)

    def _stamp(self, s, x, y, ramp, tone, u, v, height, sway, accents):
        h, w = s.shape
        if x < 1 or y < 1 or x + w >= self.w - 1 or y + h >= self.h - 2:
            return
        under = np.s_[y + 1:y + 1 + h, x:x + w]
        at = np.s_[y:y + h, x:x + w]
        for sl, t in [(under, max(0, tone - .34)), (at, tone)]:
            self.mat[sl][s] = NAMES.index(ramp)
            self.tone[sl][s], self.nx[sl][s], self.ny[sl][s] = t, u * .8, v * .8
            self.height[sl][s], self.sway[sl][s], self.water[sl][s], self.glow[sl][s] = height, sway, 0, 0
            self.fall[sl][s] = False
            self.drawn[sl] |= s
        first = np.argwhere(s)[0]
        self.tone[y + first[0], x + first[1]] = min(1, tone + .17)
        if accents and self.rng.random() < accents:
            self.tone[y + 1, x + w // 2] = 1

    def meadow(self, mask, level=.5):
        """Grass that grows over the stone, with blades along its lower edge."""
        n = self.noise(26, 2)
        tone = level + np.where(n > .62, .13, 0) - np.where(n < .34, .13, 0)
        self.put(mask, "grass", tone, 0, 0, .05, .25)
        edge = mask & ~nd.binary_erosion(mask, iterations=2)
        self.shade(edge, -.18)
        ys, xs = np.nonzero(mask)
        pick = self.rng.random(len(ys)) < .035
        for x, y in sorted(zip(xs[pick], ys[pick]), key=lambda p: p[1]):
            self.blade(x, y, int(self.rng.integers(3, 7)), level + self.rng.uniform(-.05, .3))

    def blade(self, x, y, length, tone, ramp="grass", lean=None):
        lean = self.rng.choice([-1, 0, 1]) if lean is None else lean
        for i in range(length):
            px, py = x + (lean if i > length * .5 else 0), y - i
            if 0 <= px < self.w and 0 <= py < self.h:
                self.mat[py, px] = NAMES.index(ramp)
                self.tone[py, px] = np.clip(tone - .28 + .4 * i / length, 0, 1)
                self.sway[py, px], self.height[py, px] = .3 + .4 * i / length, .1
                self.nx[py, px] = self.ny[py, px] = 0
                self.water[py, px] = self.glow[py, px] = 0
                self.drawn[py, px] = True

    def flower(self, x, y, ramp="bloom"):
        for i in range(5):
            self.blade(x, y, 5, .45, lean=0)
        for dx, dy, t in [(0, -6, .95), (-1, -7, .8), (1, -7, .7), (0, -8, .85), (-1, -5, .55), (1, -5, .5)]:
            if 0 <= x + dx < self.w and 0 <= y + dy < self.h:
                self.mat[y + dy, x + dx], self.tone[y + dy, x + dx] = NAMES.index(ramp), t
                self.sway[y + dy, x + dx], self.drawn[y + dy, x + dx] = .6, True

    # -- water, light and output -------------------------------------------------------------------------------------
    def pool(self, mask):
        """Still water. Depth comes from the distance to whatever stands in it, so call this last."""
        d = nd.distance_transform_edt(mask)
        wob = self.noise(18, 2) * 9
        self.water[mask] = np.clip(2 + (d[mask] - 2) / 5.0 - (wob[mask] - 4) / 6, 2, 7)
        self.water[mask & (d <= 2.3)] = 1

    def shadow(self, mask, dx, dy, steps):
        """Casts `mask` down and to the right on lower ground: it only takes the sun away. The colour is the shader's."""
        out = np.zeros_like(mask)
        for i in range(1, steps + 1):
            out |= nd.shift(mask, (dy * i, dx * i), order=0, cval=False)
        self.sun[out & (self.height < .3)] = 0
        return out

    def colours(self):
        out = np.zeros((self.h, self.w, 3), np.uint8)
        for i, name in enumerate(NAMES):
            r, m = RAMPS[name], self.mat == i
            if m.any():
                out[m] = r[np.clip((self.tone[m] * len(r)).astype(int), 0, len(r) - 1)]
        return out

    def tidy(self):
        """Removes lone pixels inside flat stone: they read as noise."""
        for name in ("slab", "rock", "bed"):
            m, n = self.mat == NAMES.index(name), len(RAMPS[name])
            q = np.clip((self.tone * n).astype(int), 0, n - 1)
            alone = m & ~sum((np.roll(q, s, a) == q) & (np.roll(m, s, a)) for s, a in [(1, 0), (-1, 0), (1, 1), (-1, 1)]).astype(bool)
            self.tone[alone] = ((nd.median_filter(q, 3) + .5) / n)[alone]

    def save(self, folder, alpha=False, name="front"):
        folder = Path(folder)
        folder.mkdir(parents=True, exist_ok=True)
        step = lambda a, n: (np.clip(np.round(a * (n - 1)), 0, n - 1) * (255 // (n - 1))).astype(np.uint8)
        rgb = self.colours()
        if alpha:
            a = np.where(self.drawn, 255, 0).astype(np.uint8)
            rgb[a == 0] = 0
            Image.fromarray(np.dstack([rgb, a])).save(folder / (name + ".png"))
            return
        none = np.zeros((self.h, self.w))
        for name, layers in {
            "painting": [rgb],
            "relief": [step(self.nx * .5 + .5, 8), step(self.ny * .5 + .5, 8), step(none, 2)],
            "masks": [step(self.water / 7, 8), step(self.sway, 4), step(self.glow, 4)],
            "light": [step(self.sun, 4), step(self.fall * 1.0, 2), step(self.height, 6)],
        }.items():
            Image.fromarray(layers[0] if len(layers) == 1 else np.dstack(layers)).save(folder / (name + ".png"))
