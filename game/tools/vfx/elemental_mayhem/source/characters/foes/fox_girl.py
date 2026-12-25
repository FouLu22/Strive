"""Fox Girl: three big tails, long copper hair, a plum and gold robe, and blue fire in her hand."""
import copy
import math

import numpy as np

from body import Actor, Motion, cap, floor, frame, hand, limbs, skull, strand, stride, torso
from clay import Clay, V, hexes, rot, smooth, spline, unit
from faces import face

FUR = "6b1a2c 9c2c26 c8481f e96c22 f98f33 ffb552 ffd98c"
MATERIALS = {
    "skin": ("5a2030", "9c4f4a c97a5c eba277 fbc096 ffd9b0 ffe9c9", 1.2),
    "hair": ("4a1026", FUR),
    "fur": ("4a1026", FUR),
    "tip": ("6a4568", "a886ac cdb0c4 ead6d6 fbeee0 fffaf0"),
    "ear": ("4a1026", "4a1730 742a40 a8505a", 1.2),
    "dark": ("240a20", "3a1228 5a1e30 7c3038"),
    "robe": ("2a0c2e", "3c1034 64173e 90204a ba3150 dc5258 f58d74"),
    "lining": ("4a2a52", "8d6a92 bfa0b4 e4cdca f8ead9 fffaf0", 1.2),
    "gold": ("5a2a1e", "8a4720 c27a28 eab040 ffdc74 fff4bc", 1.7),
    "sash": ("1c1238", "2a1c54 3d2c78 5644a0 7a6cc4"),
    "sock": ("4a3a62", "9484a8 c4b4c8 e8dcdc fdf6ea"),
    "clog": ("2a0c1e", "4a1424 7a2630 a83c3c", 1.4),
}
FACE = dict(D="3a1430", w="f3eaf4", P="1c4a9c", I="4cc0f0", s="d88a68", b="8c3420", m="b8505a", r="f5a488")
FLAME = [hexes(c)[0] for c in ("1a2a80", "1f5cd0", "34a4f0", "8ae8ff", "f4ffff")]
BACK = lambda b: (b.hip + b.pel @ V(0, 2.5, -4.4), b.pel)
HEAD = lambda b: (b.head, b.skull)


def MANE(b):
    """Long hair turns with her head and lies along her back."""
    c, h = b.p["chest"], b.p["head"]
    return b.head, frame((c[0] + .35 * h[0], c[1] + .85 * h[1], c[2]))



def edge(a):
    """Where her hair ends round the head: a parted fringe in front, down to the neck behind."""
    a = (a + math.pi) % (2 * math.pi) - math.pi
    fringe = .98 + .10 * abs(math.sin(a * 3.2 + .5)) + .10 * math.cos(a * 2)
    side = 2.25
    t = smooth((abs(a) - 1.02) / .30)
    return fringe + (side - fringe) * t


def tail(clay, actor, t, i, side, up, long, fan):
    b = actor.bones(t)
    ang = math.radians(side * (1 + .5 * fan))
    down = float(b.p["droop"][0])
    up, long = up * (1 - .97 * down), long * (1 - .08 * down)
    # Out and back, then up, with the tip curling over.
    arc = [(0, 0), (.20, -.03), (.42, .06), (.64, .28), (.82, .60), (.93, .92), (.90, 1.16)]
    path = np.array([(math.sin(ang) * r * long, (h * up - .10 * r) * long, -math.cos(ang) * r * long) for r, h in arc])
    path = spline(path, 22)
    path = floor(actor.trail(t, path, BACK, late=.22, pull=.0085, most=1.1, wave=.15, beat=2 / 3, ofs=i * 1.9), 5.5)
    u = np.linspace(0, 1, 30)
    path = spline(path, 30)
    r = 8.6 * np.interp(u, [0, .12, .34, .58, .78, .92, 1], [.26, .46, .80, 1, .84, .42, .02])

    def mat(uu, a):
        return np.where(uu > .70 + .055 * np.sign(np.sin(a * 4 + i)) * np.abs(np.sin(a * 4 + i)) ** .6, "tip", "fur")

    clay.tube(path, r, r * .92, b.pel @ V(1, 0, .2), f"tail{i}", mat, n=26,
              tone=lambda uu, a: .07 * np.sin(a * 5 + uu * 5 + i) + .03 * np.sin(a * 9 - uu * 9), soft=True)


def robe(clay, actor, t, b):
    """A long skirt in one sheet, open over her left leg. It hangs from the hips, comes late and never cuts a leg."""
    n, rows = 64, 16
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    v = np.linspace(0, 1, rows)[:, None]
    past = actor.bones(t - .10)
    lag = np.clip((past.hip + past.p["root"]) - (b.hip + b.p["root"]) - V(0, 0, actor.wind * .10), -7, 7)
    x0, z0 = 6.9 * np.sin(a), 5.6 * np.cos(a)
    flare = 1 + v * (.62 + .10 * np.sin(a * 7 + .6))
    top = b.hip + b.pel @ V(0, 3.2, 0)
    long = 29.
    hang = unit(b.pel @ V(0, -1, 0) * .45 + V(0, -1, 0) * .55)
    base = top + (b.pel @ V(1, 0, 0)) * x0[..., None] * flare[..., None] + (b.pel @ V(0, 0, 1)) * z0[..., None] * flare[..., None]
    g = base + hang * (v * long)[..., None] + lag * (v ** 1.5)[..., None]
    g[..., 0] += .8 * v * np.sin(2 * math.pi * t * actor.fit(2 / 3) + v * 2.2 + 1)
    # Legs push the cloth out.
    for s in (-1, 1):
        for p, q, r0, r1 in ((b.hipjoint[s], b.knee[s], 6.4, 6.0), (b.knee[s], b.ankle[s], 6.0, 4.0)):
            e = q - p
            w = np.clip(((g - p) @ e) / (e @ e), 0, 1)[..., None]
            m = g - (p + e * w)
            d = np.linalg.norm(m, axis=-1, keepdims=True)
            r = r0 + (r1 - r0) * w
            out = unit(np.stack([np.sin(a), 0 * a, np.cos(a)], -1) @ b.pel.T)[None]
            g = np.where(d < r, g + unit(m + out * 1.5) * (r - d), g)
    g = floor(g, 1.4)
    slit = np.abs((np.degrees(a) - 32 + 180) % 360 - 180)[None]
    gap = slit < 3 + 17 * np.clip((v - .16) / .84, 0, 1)
    rim = (slit < 10.5 + 17 * np.clip((v - .16) / .84, 0, 1)) & (v > .12)
    mat = np.where((v > .90) | rim, "gold", "robe") * np.ones((rows, n), object)
    mat = np.where((v > .82) & (v < .90) & ~rim, "robe", mat)
    fold = .10 * np.sin(a * 11 + .5) * v
    clay.grid(g, "robe", mat, fold, wrap=True, inside="lining", skip=gap & (v > .14))


def sleeve(clay, actor, t, b, s):
    """Off the shoulder, wide at the hand, with a hanging pocket that swings after the arm."""
    n, rows = 26, 12
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    u = np.linspace(0, 1, rows)
    path = np.array([b.shoulder[s] * .45 + b.elbow[s] * .55, b.elbow[s], b.hand[s] * .5 + b.elbow[s] * .5, b.hand[s] * .96 + b.elbow[s] * .04])
    path = spline(path, rows)
    along = unit(np.gradient(path, axis=0))
    w = unit(np.cross(along, V(0, 1, .02)))
    d = np.cross(w, along)
    r = np.interp(u, [0, .25, 1], [3.1, 3.5, 4.6])
    ring = path[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * w[:, None] * .82 + np.sin(a)[None, :, None] * d[:, None])
    past = actor.bones(t - .09)
    lag = np.clip((past.hand[s] + past.p["root"]) - (b.hand[s] + b.p["root"]) - V(0, 0, actor.wind * .06), -5, 5)
    flat = 1 - abs(along[-1][1]) * .75                                   # an arm that hangs down has no pocket to show
    low = np.clip(-(ring - path[:, None])[..., 1] / r[:, None], 0, 1) ** .8 * (u ** 1.3)[:, None]
    ring = ring + low[..., None] * (V(0, -9.5 * flat - 1.5, 0) + lag * .8)
    ring = floor(ring, 1.2)
    mat = np.where(u[:, None] > .86, "gold", "robe") * np.ones((rows, n), object)
    clay.grid(ring, f"sleeve{s}", mat, .05 * np.sin(a * 4)[None] * u[:, None], wrap=True, inside="lining")


def ear(clay, b, s, back):
    m = b.skull @ rot("z", -s * (17 + 14 * back)) @ rot("x", -26 * back) @ rot("y", s * 18)
    root = b.head + b.skull @ V(s * 6.0, 7.6, -.6)
    u = np.linspace(0, 1, 12)
    h = 12.5
    path = root + (u * h)[:, None] * (m @ V(0, 1, 0)) + (np.sin(u * 1.6) * .9)[:, None] * (m @ V(s, 0, 0))
    wide = 4.7 * (1 - u ** 1.5) + .1
    clay.tube(path, wide, wide * .55, m @ V(1, 0, 0), f"ear{s}", lambda uu, a: np.where(uu > .78, "dark", "fur"), n=12, soft=True)
    inner = path[1:9] + m @ V(0, 0, 1.6)
    clay.tube(inner, wide[1:9] * .55, wide[1:9] * .38, m @ V(1, 0, 0), f"inner{s}", "ear", n=10)


def flame(cam, spot, size, t, beat):
    """Fox fire: a drop of light with a flickering tip, drawn in five blues."""
    x, y, _ = cam(spot)
    x, y = round(float(x)), round(float(y))

    def stamp(z, part, out):
        Y, X = np.mgrid[:out.shape[0], :out.shape[1]].astype(float)
        h = 13.5 * size
        up = (y - Y) / h                                                   # 0 at the hand, 1 at the tip
        lean = 1.6 * np.sin(2 * math.pi * (beat * t) + up * 3.4) * np.clip(up, 0, 1)
        half = 4.4 * size * np.where(up < .28, np.sqrt(np.clip(1 - ((up - .28) / .36) ** 2, 0, 1)), np.clip(1 - (up - .28) / .74, 0, 1) ** 1.15)
        half += .7 * np.sin(up * 11 - 4 * math.pi * beat * t) * (up > .3) * (half > .5)
        d = np.abs(X - x - lean) / np.maximum(half, .01)
        core = 1 - np.hypot((X - x - lean * .5) / (4.4 * size), (up - .24) / .62)
        on = (d < 1) & (up > -.10) & (up < 1.02) & (half > .4)
        step = np.digitize(core, [.02, .30, .55, .76])
        for i, c in enumerate(FLAME):
            g = on & (step == i)
            out[g, :3] = c
            out[g, 3] = 255
    return stamp


def build(actor, t, cam, yaw):
    """Returns the clay and what is drawn on top of it."""
    clay = Clay(MATERIALS)
    b = actor.bones(t)
    p = b.p
    fan = float(p["spread"][0])
    for i, (side, up, long) in enumerate(((0, 1.0, 40), (-58, .74, 40), (58, .74, 40))):
        tail(clay, actor, t, i, side, up, long, fan)

    limbs(clay, b, legs=True)
    for s in (-1, 1):                                                      # white socks and lacquered clogs
        q = p["R" if s < 0 else "L"]
        f = rot("y", q[4]) @ rot("x", q[3])
        u = np.linspace(0, 1, 5)
        shin = b.ankle[s] + (b.knee[s] - b.ankle[s]) * (u * .34)[:, None]
        clay.tube(shin, 2.6 + .5 * u, 2.6 + .5 * u, f @ V(1, 0, 0), f"foot{s}", "sock")
        clay.ball(b.ankle[s] + f @ V(0, -1.3, 1.9), (2.5, 2.1, 4.3), f, f"foot{s}", "sock", n=10)
        clay.ball(b.ankle[s] + f @ V(0, -3.7, 1.8), (2.9, 1.1, 4.9), f, f"sole{s}", "clog", n=8)

    wide = [(0, 7.0), (3, 6.6), (6.5, 5.3), (9, 5.2), (13, 6.4), (16.5, 7.0), (19, 6.9), (21, 5.2), (22.5, 3.0), (24, 2.7)]
    deep = [(0, 5.8), (4, 5.0), (8, 4.1), (12, 4.6), (15, 5.0), (18, 4.6), (21, 3.4), (22.5, 2.7), (24, 2.5)]

    def cloth(h, x, z):
        low = 16.2 + .035 * x * x if z > 0 else 15.8                       # the neckline lies on the shoulders
        if h > low + 1.2:
            return "skin"
        if h > low:
            return "gold"
        return "robe"

    torso(clay, b, wide, deep, cloth, bust=2.3)
    torso(clay, b, wide, deep, lambda h, x, z: "gold" if abs(h - 7.4) < .9 else "sash", part="sash", lo=4.4, hi=10.4, grow=.9)
    bow = b.at(7.6, 0, -5.4)                                               # the bow of the sash
    for s in (-1, 1):
        clay.ball(bow + b.pel @ V(s * 3.6, .8, -.6), (3.6, 2.4, 1.4), b.pel @ rot("z", s * 18), "bow", "sash", n=8)
    robe(clay, actor, t, b)
    for s in (-1, 1):
        sleeve(clay, actor, t, b, s)
    palm = {s: hand(clay, b, s) for s in (-1, 1)}

    skull(clay, b)
    cap(clay, b, edge, locks=9, seed=.4)
    # Fringe: five locks from the parting, then a long one before each ear.
    for i, (x, dx, w, long) in enumerate(((-9.2, -1.2, 2.2, 10.5), (-4.4, -2.4, 2.6, 6.0), (-.6, .9, 2.3, 4.4), (3.6, 2.6, 2.5, 5.4), (9.2, 1.2, 2.2, 10.5))):
        z = 9.8 - .062 * x * x
        path = [(x * .62, 8.6, z - 2.6), (x * .92, 6.0, z + .3), (x + dx * .6, 6.0 - long * .45, z + .5), (x + dx, 7.4 - long, z - .5)]
        strand(clay, b.head + np.array(path) @ b.skull.T, w, f"fringe{i}", "hair", flat=.4, side=b.skull @ V(1, 0, 0), tone=.03 * (-1) ** i)
    for s in (-1, 1):
        path = np.array([(s * 9.0, 5, .8), (s * 10.6, -2, 1.6), (s * 10.0, -9, 2.2), (s * 8.4, -16, 4.2), (s * 9.2, -22, 4.8)])
        path = actor.trail(t, spline(path, 12), HEAD, late=.10, hang=.8, pull=.006, wave=.06, beat=2 / 3, ofs=s)
        strand(clay, path, 2.5, f"side{s}", "hair", flat=.6, side=b.skull @ V(0, 0, 1))
    # Long hair down the back.
    for i, (x, long, w, late) in enumerate(((0, 37, 4.2, .20), (-3.6, 40, 3.9, .22), (3.6, 40, 3.9, .19), (-7.0, 34, 3.5, .17), (7.0, 34, 3.5, .18), (-9.0, 25, 2.8, .13), (9.0, 25, 2.8, .14))):
        z = -7.6 + abs(x) * .42
        path = np.array([(x * .75, 4.5, z + .8), (x, -3, z - 2.6), (x * 1.12, -long * .45, z - 3.4), (x * 1.18, -long * .75, z - 3.0), (x * 1.0, -long, z - 4.6)])
        path = actor.trail(t, spline(path, 16), MANE, late=late, hang=.35, pull=.008, wave=.07, beat=2 / 3, ofs=.8 * i)
        strand(clay, floor(path, 2.), w, f"back{i}", "hair", flat=.62, side=b.skull @ V(1, 0, 0), tone=.07 * (-1) ** i - .05, belly=.55)
    for s in (-1, 1):
        ear(clay, b, s, float(p["ears"][0]))

    turn = frame(p["tip"])
    to = b.hip + p["root"]
    clay.moved(turn, b.hip, to)
    place = lambda q: turn @ (q - b.hip) + to
    look = yaw + p["chest"][1] + p["head"][1] + p["tip"][1]
    stamps = [face(clay, b, cam, p["eyes"][0], FACE, look, move=place)]
    if p["flame"][0] > .15:
        s = -1
        stamps.append(flame(cam, place(palm[s]) + V(0, 2.5, 0), float(p["flame"][0]), t, actor.fit(4 / 3)))
    return clay, [q for q in stamps if q]


# -- movement ------------------------------------------------------------------------------------------------------
STAND = dict(R=(-4.6, 5, -1.5, 0, -14), L=(4.8, 5, 1.5, 0, 14), hip=(.8, 38.4, 0), pel=(0, 4, 3), chest=(-2, -4, -3), head=(0, 0, 0),
             aR=(-8.5, -7, 13), eR=(-.9, -.9, -.3), aL=(7.5, -16.5, 6), eL=(.9, -.2, -.7), flame=1.0, eyes=0, ears=0, spread=0, root=(0, 0, 0))
CAST = dict(R=(-5.5, 5, -9, 14, -26), L=(5, 5, 8, 0, 8), hip=(-1.5, 35.4, -3), pel=(-4, -26, 2), chest=(-9, -46, 3), head=(6, 36, 0),
            aR=(-12.5, 7, 8.7), eR=(-.6, -.9, -.2), aL=(3, -1, 17), eL=(1, -.5, 0), flame=1.35, eyes=1, ears=.4, spread=.25)
THROW = dict(R=(-5, 5, -9, 30, -14), L=(5, 5, 11, 0, 4), hip=(1, 34.2, 6), pel=(8, 18, 0), chest=(20, 34, 0), head=(-12, -28, 0),
             aR=(-2, 3, 21), eR=(-1, -.6, 0), aL=(10, -8, -12), eL=(.8, .2, -.6), flame=0, eyes=1, ears=.7, spread=.1)
CROUCH = dict(R=(-8, 5, -9, 34, -20), L=(8, 5, -5, 26, 20), hip=(0, 19, -9), pel=(44, 0, 0), chest=(60, 0, 0), head=(-50, 0, 0),
              aR=(-7, -20, 5), eR=(-1, .1, -.6), aL=(7, -20, 5), eL=(1, .1, -.6), flame=0, eyes=1, ears=1, spread=.35)
LEAP = dict(R=(-5, 16, -27, 60, -6), L=(5, 21, -19, 50, 6), hip=(0, 31, 4), pel=(56, 0, 0), chest=(66, 0, 0), head=(-54, 0, 0),
            aR=(-6, 13, 17), eR=(-1, -.2, 0), aL=(6, 13, 17), eL=(1, -.2, 0), flame=0, eyes=1, ears=1, spread=-.45)


def clips():
    """name: (motion, pictures, pictures a second)."""
    breath = STAND | dict(hip=(-.4, 37.4, 0), pel=(0, 1, 1), chest=(1, -1, -1), aR=(-8.5, -5.6, 13), aL=(7.8, -15.8, 6.5), head=(2, 3, 2))
    trot = STAND | dict(pel=(6, 0, 0), chest=(10, 0, 0), head=(-7, 0, 0), aL=(8, -15, 0), swing=dict(aL=9.), ears=.3)
    wiggle = [(.24 + i * .07, CROUCH | dict(hip=(1.5 * (-1) ** i, 18.6, -9), pel=(44, 7 * (-1) ** i, 4 * (-1) ** i))) for i in range(5)]
    soft = STAND | dict(flame=.6)
    return {
        "idle": (Motion([(0, STAND), (.75, breath), (1.5, STAND)], 1.5, True), 12, 8),
        "move": (Motion(stride(.64, 15.5, 6.5, trot), .64, True), 10, 15.625),
        "windup": (Motion([(-.02, STAND), (.10, STAND | dict(hip=(0, 35, 0), flame=.8)), (.28, CAST), (.45, CAST | dict(hip=(-1.8, 34.6, -4), flame=1.6))], .5), 8, 18),
        "attack": (Motion([(-.06, CAST | dict(flame=0)), (.05, THROW), (.14, THROW | dict(hip=(1, 33.6, 7.5), chest=(24, 38, 0))), (.24, THROW | dict(eyes=0)), (.42, soft)], .42), 8, 20),
        "crouch": (Motion([(-.02, STAND), (.08, STAND | dict(hip=(0, 34, -2), flame=.2, eyes=1)), (.22, CROUCH)] + wiggle, .6), 10, 18),
        "pounce": (Motion([(-.05, CROUCH), (.05, LEAP | dict(root=(0, 5, 0))), (.17, LEAP | dict(root=(0, 11, 0))), (.27, LEAP | dict(root=(0, 6, 0), R=(-6, 9, -8, 30, -8), L=(6, 9, -2, 10, 8), hip=(0, 30, 2))),
                            (.35, CROUCH | dict(hip=(0, 21, -3), root=(0, 0, 0)))], .35), 7, 20),
        "land": (Motion([(-.05, CROUCH | dict(hip=(0, 24, 0), root=(0, 3, 0))), (.05, CROUCH | dict(hip=(0, 17.5, -4), spread=.8)), (.26, CROUCH | dict(hip=(0, 18.5, -5), head=(-30, 0, 0), eyes=0, ears=.6)),
                          (.46, STAND | dict(hip=(0, 32, -1), chest=(20, 0, 0), flame=0)), (.66, STAND | dict(flame=.5)), (.7, STAND)], .7), 11, 16),
        "hit": (Motion([(-.03, STAND | dict(flame=0)), (.02, STAND | dict(hip=(0, 35, -5), pel=(-10, 9, 0), chest=(-15, 16, 5), head=(12, 6, 6), aR=(-15, 4, 7), aL=(16, 1, 5), flame=0, eyes=2, ears=1, spread=.5)),
                         (.16, STAND | dict(hip=(0, 34, -4), pel=(-6, 6, 0), chest=(-8, 10, 4), head=(18, 0, 4), aR=(-10, -8, 10), aL=(11, -8, 9), flame=0, eyes=2, ears=1)), (.30, STAND | dict(flame=.3))], .30), 5, 16),
        "death": (Motion([(-.03, STAND | dict(flame=0)), (.03, STAND | dict(hip=(0, 35, -5), pel=(-12, 10, 0), chest=(-17, 18, 6), head=(10, 6, 8), aR=(-16, 6, 6), aL=(17, 4, 4), flame=0, eyes=2, ears=1, spread=.5)),
                           (.24, STAND | dict(hip=(0, 28, -4), chest=(2, 6, 4), head=(20, 0, 6), aR=(-9, -12, 8), aL=(9, -12, 8), flame=0, eyes=2, ears=1, R=(-5, 5, -8, 40, -8), L=(5, 5, -8, 40, 8))),
                           (.46, KNEEL | dict(hip=(0, 13.5, -7))), (.66, KNEEL | dict(chest=(32, 6, 4), head=(16, 0, 8))), (.95, KNEEL | dict(chest=(42, 8, 6), head=(14, 0, 12), droop=1))], 1.0), 12, 12),
    }


KNEEL = dict(R=(-5, 3.4, -13, 72, -6), L=(5, 3.4, -13, 72, 6), knees=-.45, hip=(0, 14.5, -6), pel=(4, 0, 0), chest=(20, 4, 2), head=(18, 0, 8), droop=.6, spread=.3,
             aR=(-4, -19, 9), aL=(4, -19, 9), eR=(-1, 0, -.3), eL=(1, 0, -.3), flame=0, eyes=3, ears=1.2, root=(0, 0, 0))
WIND = {"move": 104, "pounce": 330}
CLIPS = clips()


def actor(clip, direction):
    """Her head turns a little to the viewer when she is seen from the side: that is the face to remember."""
    turn = {"east": 42 - 76, "west": 318 - 284}.get(direction, 0)
    motion = copy.copy(CLIPS[clip][0])

    def look(t, p):
        if turn:                                                           # 42 degrees off the viewer, whatever her body does
            p["head"][1] = turn - p["chest"][1]
        return p
    motion.extra = look
    return Actor(motion, WIND.get(clip, 0))
