"""A humanoid of clay: bones, a chibi head with a drawn face, hair, tails and cloth that come after her.

`Motion` turns key poses into a pose for any moment. Everything loose asks it where its root was a little earlier, so
hair, tails and hems trail, swing past and settle without a simulation, and a loop closes by itself.
"""
import math

import numpy as np
from scipy.interpolate import PchipInterpolator

from clay import V, limb, rot, smooth, spline, unit

#  Every field of a pose with its rest value. Lengths are pixels, angles degrees.
REST = dict(
    hip=(0, 39, 0),                                   # side, height, forward
    pel=(0, 0, 0), chest=(0, 0, 0), head=(0, 0, 0),   # lean forward, turn, roll
    R=(-4.5, 5, 0, 0, -10), L=(4.5, 5, 0, 0, 10),     # ankle: side, height, forward, heel up, toes out
    aR=(-6, -20, 3), aL=(6, -20, 3),                  # hands from the shoulder: side, up, forward
    eR=(-.7, -.3, -.7), eL=(.7, -.3, -.7),            # where the elbows point
    root=(0, 0, 0), tip=(0, 0, 0),                    # the whole figure moved and turned (forward, round, sideways)
    ears=(0,), flame=(0,), spread=(0,), eyes=(0,),    # ears back, fire in the hand, tails fanned, which eyes
    droop=(0,), knees=(.15,),                         # tails sink to the floor, knees point up (or down: minus)
)
LATE = dict(chest=.012, head=.03, aR=.03, aL=.03, ears=.04)       # seconds a part comes after the hips


class Motion:
    """keys: [(second, {field: value})]. A key keeps what the one before it said."""

    def __init__(self, keys, length, loop=False):
        self.loop, self.length = loop, length
        at, full, now = [], [], dict(REST)
        for t, pose in keys:
            now = {**now, **{k: tuple(np.atleast_1d(v)) for k, v in pose.items()}}
            at.append(t)
            full.append(now)
        self.first, self.last = at[0], at[-1]
        self.curve = {}
        for k in REST:
            y = np.array([f[k] for f in full], float)
            if len(at) == 1:
                self.curve[k] = lambda t, y=y: y[0]
            elif loop:                                 # three rounds, so that it runs smoothly over the seam
                n = len(at) - 1
                tt = np.r_[[a - length for a in at[:n]], at[:n], [a + length for a in at]]
                self.curve[k] = PchipInterpolator(tt, np.concatenate([y[:n], y[:n], y]))
            else:
                self.curve[k] = PchipInterpolator(at, y)
        self.extra = lambda t, p: p                    # breathing and the like, added on top

    def __call__(self, t):
        p = {}
        for k in REST:
            u = t - LATE.get(k, 0)
            u = u % self.length if self.loop else min(max(u, self.first), self.last)
            p[k] = np.array(self.curve[k](u), float)
        return self.extra(t, p)


def frame(angles):
    return rot("y", angles[1]) @ rot("x", angles[0]) @ rot("z", angles[2])


class Bones:
    """Joints of one pose, before `root` and `tip`."""
    UPPER, FORE, THIGH, SHIN = 11.4, 11.0, 18.0, 16.6
    HIPS, SHOULDERS, SPINE = 4.0, 7.0, 21.0

    def __init__(self, p):
        self.p = p
        self.hip = p["hip"].copy()
        self.pel, self.chest = frame(p["pel"]), frame(p["chest"])
        # The back: from the pelvis' lean into the chest's.
        self.h = np.linspace(0, self.SPINE + 3, 25)
        step = self.h[1] - self.h[0]
        at, turn = [self.hip - self.pel @ V(0, 2, 0)], []
        for i, h in enumerate(self.h):
            m = frame(p["pel"] + (p["chest"] - p["pel"]) * smooth((h - 2) / 12))
            turn.append(m)
            if i:
                at.append(at[-1] + m @ V(0, step, 0))
        self.spine, self.turn = np.array(at), np.array(turn)
        self.neck = self.at(self.SPINE + 3)
        self.skull = self.chest @ frame(p["head"])
        self.head = self.neck + self.chest @ V(0, 1.2, .4) + self.skull @ V(0, 9.4, .8)
        self.ankle, self.knee, self.hipjoint, self.hand, self.elbow, self.shoulder = {}, {}, {}, {}, {}, {}
        for s, foot, arm, pole in ((-1, "R", "aR", "eR"), (1, "L", "aL", "eL")):
            j = self.hip + self.pel @ V(s * self.HIPS, -1.5, 0)
            f = p[foot]
            way = rot("y", f[4] * .6 + p["pel"][1] * .5) @ V(s * .12, p["knees"][0], 1)
            self.hipjoint[s] = j
            self.knee[s], self.ankle[s] = limb(j, f[:3], self.THIGH, self.SHIN, way)
            q = self.at(self.SPINE - 2, s * self.SHOULDERS, 0)
            self.shoulder[s] = q
            self.elbow[s], self.hand[s] = limb(q, q + self.chest @ p[arm], self.UPPER, self.FORE, self.chest @ p[pole])

    def at(self, h, x=0, z=0):
        i = min(24, max(0, int(round(h / self.h[1]))))
        return self.spine[i] + self.turn[i] @ V(x, h - self.h[i], z)


class Actor:
    """A character in motion: `bones(t)` and `trail` for all that is loose."""

    def __init__(self, motion, wind=0.):
        self.motion, self.wind, self.kept = motion, wind, {}      # wind: how fast the ground goes by, pixels a second

    def bones(self, t):
        key = round(t * 480)
        if key not in self.kept:
            self.kept[key] = Bones(self.motion(key / 480))
        return self.kept[key]

    def fit(self, beat):
        """Waves a second, changed a little in a loop so that whole waves fit into it."""
        n = self.motion.length
        return max(1, round(beat * n)) / n if self.motion.loop else beat

    def trail(self, t, rest, root, late=.16, pull=.010, most=1.6, wave=.08, beat=1., ofs=0., sway=.6, hang=0.):
        """rest: points of the strand in the frame of its root. root(bones) -> (place, frame). The further along, the later
        it follows. `hang`: how much of it simply hangs down. `beat`: waves a second."""
        rest = np.asarray(rest, float)
        step = np.diff(rest, axis=0)
        size = np.linalg.norm(step, axis=1)
        n = len(step)
        u = (np.arange(n) + .5) / n
        out = []
        beat = self.fit(beat)
        side = V(1, 0, 0)
        for i in range(n):
            then = t - late * u[i]
            here, m = self.place(then, root)
            before, _ = self.place(then - .03, root)
            speed = (here - before) / .03 + V(0, 0, self.wind)
            drag = speed * pull * u[i] ** sway
            much = np.linalg.norm(drag)
            drag *= min(1, most / (much + 1e-9))
            d = m @ (step[i] / size[i])
            d = unit(d * (1 - hang * u[i] ** .5) + V(0, -hang * u[i] ** .5, 0))
            phase = 2 * math.pi * (beat * t - .75 * u[i]) + ofs
            d = d - drag + (m @ side) * math.sin(phase) * wave * u[i] ** .7 + V(0, 1, 0) * math.sin(phase + 1.2) * wave * .6 * u[i]
            out.append(unit(d) * size[i])
        start, m = root(self.bones(t))
        return start + m @ rest[0] + np.concatenate([np.zeros((1, 3)), np.cumsum(out, 0)])

    def place(self, t, root):
        """Where a root was, with leaps and turns of the whole figure in it."""
        b = self.bones(t)
        here, m = root(b)
        return here + b.p["root"] * V(1, 1, 1), m


def stride(period, reach, lift, base, wide=4.4, toes=8, heel=34, bounce=1.4, sway=1.2, hip=37.6):
    """Keys of a walk or run: each foot goes back evenly while it stands, then swings forward through the air."""
    keys = []
    for i in range(9):
        q = i / 8
        pose = dict(base)
        for s, f, ofs in ((-1, "R", 0.), (1, "L", .5)):
            u = (q + ofs) % 1
            if u <= .5:
                z, y, up = reach * (1 - 4 * u), 5, heel * smooth((u - .3) / .2)
            else:
                v = (u - .5) * 2
                z, y, up = reach * (-1 + 2 * smooth(v)), 5 + lift * math.sin(math.pi * v), heel * (1 - v) * 1.1 - 14 * v * (v > .6)
            pose[f] = (s * wide, y + up * .05, z, up, s * toes)
        c, d = math.cos(2 * math.pi * q), math.sin(2 * math.pi * q)
        pose["hip"] = (-sway * d, hip - bounce * math.cos(4 * math.pi * q), 0)
        lean = base.get("pel", (4, 0, 0))[0]
        pose["pel"] = (lean, -9 * c, 2.5 * d)
        pose["chest"] = (base.get("chest", (6, 0, 0))[0], 8 * c, -2 * d)
        swing = base.get("swing", {})
        for f, amount in swing.items():
            a = base[f]
            sign = -1 if f == "aR" else 1
            pose[f] = (a[0], a[1] + abs(c) * abs(amount) * .15, a[2] + sign * c * amount)
        pose.pop("swing", None)
        keys.append((q * period, pose))
    return keys


def floor(points, low=1.):
    """Nothing hangs through the ground: what would, lies on it."""
    p = points.copy()
    p[..., 1] = np.maximum(p[..., 1], low)
    return p


def strand(clay, path, width, part, mat, flat=.55, side=(1, 0, 0), tip=.75, n=8, tone=0., belly=.45):
    """A lock: thickest a little after the root, ending in a point."""
    path = spline(path, max(12, len(path)))
    u = np.linspace(0, 1, len(path))
    w = width * np.where(u < belly, .72 + .28 * np.sin(u / belly * math.pi / 2), np.clip(1 - ((u - belly) / (1 - belly)), 0, 1) ** tip) + .12
    clay.tube(path, w, w * flat, side, part, mat, n=n, tone=tone, soft=True)


def limbs(clay, b, skin="skin", legs=True, thigh=(5.0, 3.5), calf=(3.7, 2.1), arm=(2.7, 2.2, 1.7)):
    for s in (-1, 1):
        x = b.pel @ V(1, 0, 0)
        if legs:
            u = np.linspace(0, 1, 9)
            path = b.hipjoint[s] + (b.knee[s] - b.hipjoint[s]) * u[:, None]
            r = thigh[0] + (thigh[1] - thigh[0]) * u
            clay.tube(path, r, r, x, f"leg{s}", skin, plain=True)
            path = b.knee[s] + (b.ankle[s] - b.knee[s]) * u[:, None]
            r = np.interp(u, [0, .3, 1], [thigh[1] - .1, calf[0], calf[1]])
            clay.tube(path, r, r, x, f"leg{s}", skin, plain=True)
        x = b.chest @ V(0, 0, 1)
        path = np.array([b.shoulder[s], (b.shoulder[s] + b.elbow[s]) / 2, b.elbow[s]])
        clay.tube(spline(path, 7), np.linspace(arm[0], arm[1], 7), np.linspace(arm[0], arm[1], 7), x, f"arm{s}", skin, plain=True)
        path = np.array([b.elbow[s], (b.elbow[s] + b.hand[s]) / 2, b.hand[s]])
        clay.tube(path, [arm[1], arm[1], arm[2]], [arm[1], arm[1], arm[2]], x, f"arm{s}", skin, plain=True)
        clay.ball(b.elbow[s], (arm[1],) * 3, np.eye(3), f"arm{s}", skin, n=8)


def hand(clay, b, s, mat="skin", size=1., open_=0.):
    d = unit(b.hand[s] - b.elbow[s])
    side = unit(np.cross(d, b.chest @ V(0, 0, 1) + V(.01, .02, 0)))
    m = np.stack([side, d, np.cross(side, d)], 1)
    c = b.hand[s] + d * 2.0 * size
    clay.ball(c, (2.1 * size, (2.6 + open_) * size, 1.8 * size), m, f"hand{s}", mat, n=8)
    clay.ball(c + m @ V(-s * 1.7, -.4, .9) * size, (.9 * size, 1.5 * size, .9 * size), m, f"hand{s}", mat, n=6)
    return c


def torso(clay, b, wide, deep, mat, part="torso", lo=0., hi=None, grow=0., bust=0., tone=0., n=36, **k):
    """wide, deep: [(height, half width)] up the spine. mat(h, x, z) -> material for each spot, or a name."""
    hi = b.h[-1] if hi is None else hi
    h = np.linspace(lo, hi, 34)
    c = np.stack([np.interp(h, b.h, b.spine[:, q]) for q in range(3)], 1)
    m = np.stack([np.interp(h, b.h, b.turn[:, i, j]) for i in range(3) for j in range(3)], 1).reshape(-1, 3, 3)
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    x = np.interp(h, *zip(*wide))[:, None] * np.sin(a) + grow * np.sin(a)
    z = np.interp(h, *zip(*deep))[:, None] * np.cos(a) + grow * np.cos(a)
    z = z + bust * np.exp(-((h[:, None] - b.SPINE * .66) / 2.7) ** 2 - ((np.abs(x) - 3.0) / 2.4) ** 2) * (np.cos(a) > 0)
    g = c[:, None] + x[..., None] * m[:, None, :, 0] + z[..., None] * m[:, None, :, 2]
    if callable(mat):
        hh = h[:, None] * np.ones(n)
        mat = np.array([[mat(hh[i, j], x[i, j], z[i, j]) for j in range(n)] for i in range(len(h))])
    clay.grid(g, part, mat, tone, wrap=True, **k)


def skull(clay, b, r=(9.6, 10.6, 9.6), mat="skin", chin=.62):
    """A round head that narrows to a small chin."""
    e = np.linspace(.02, math.pi - .02, 20)[:, None]
    a = np.linspace(0, 2 * math.pi, 28, endpoint=False)[None]
    y = np.cos(e) * np.ones_like(a)
    slim = 1 - (1 - chin) * smooth((-y + .05) / 1.0)
    fore = np.where(np.cos(a) > 0, 1, .96)
    g = np.stack([np.sin(e) * np.sin(a) * slim, y, np.sin(e) * np.cos(a) * (1 - .22 * smooth(-y)) * fore], -1) * np.asarray(r)
    clay.grid(b.head + g @ b.skull.T, "face", mat, .30, wrap=True)


def cap(clay, b, edge, r=(10.6, 11.6, 10.8), up=.5, back=-.7, mat="hair", locks=0, seed=0., shine=.12):
    """The hair on the head: from the crown down to edge(a) (0 crown, pi chin; a = 0 is the forehead, + her left)."""
    a = np.linspace(-math.pi, math.pi, 72, endpoint=False)
    u = np.linspace(0.01, 1, 18)[:, None]
    low = np.array([edge(q) for q in a])[None]
    e = u * low
    ridge = np.sin(a * locks + seed) * .035 * u if locks else 0
    g = np.stack([np.sin(e) * np.sin(a), np.cos(e), np.sin(e) * np.cos(a)], -1) * np.asarray(r)
    g = g * (1 + ridge[..., None] if locks else 1)
    band = shine * np.exp(-((e - .95) / .20) ** 2) - .10 * smooth((e - 1.5) / .8)
    clay.grid(b.head + (g + V(0, up, back)) @ b.skull.T, "cap", mat, band + (np.sin(a * locks + seed) * .07 * u if locks else 0), wrap=True, soft=True)
