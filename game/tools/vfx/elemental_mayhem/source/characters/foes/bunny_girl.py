"""Bunny Girl (a still, to judge her look): a kick fighter on the 3D figure, after her concept sheet (street kicker). A short
puffy white jacket with a hood over a black top, black shorts over leggings, bare fists with blue wraps, a round tail, and
two heavy white boots with blue soles: her weapon. Her head with its long ears is drawn (bunny_head.py)."""
import math

import numpy as np

import bunny_head
import figure

figure.NEW += ["lug", "jacket", "rib", "bootw", "sole", "strap", "crease", "seam"]

JACKET = "23284a", "7078ae 9aa0cc c0c5e2 e2e5f4 fbfbff"
RIB = "23284a", "666ea4 8a92c0 acb3d8 ccd1ea"
LINING = "1c2040", "4a5088 666ea4"
BLACK = "0b0a10", "15141a 201f28 2d2c36 3c3b46 4e4d5a"
BOOT = "23284a", "7078ae 9aa0cc c0c5e2 e2e5f4 fbfbff"
CREASE = "6a3424", "9a5638"
SEAM = "23284a", "7078ae"
LUG = "0a1638", "12296a"
BLUE = "0f2050", "1a3f8c 2a62b8 3f86d6 62a8ee 98ccf8"
WRAP = "14306a", "2a62b8 4a90de 78b6f2 a8d4fa"
SKIN = "6a3424", "8e4e36 b06c48 cc8a5c e4a474 f2b88a f8c89c"
FUR = bunny_head.LINE, bunny_head.HAIR
HAIR = bunny_head.LINE, bunny_head.HAIR


def leg_tone(u, b, s):
    """Tight black cloth: one soft fold from the hip, the hem of the shorts as a line, the leggings a shade lighter below it."""
    return -.5 * ((u > .50) & (u < .56)) + .12 * (u >= .56) + .10 * np.cos(b - .8) * (u < .5)


OUTFIT = dict(flat=dict(plum=.5, coat=.55, jacket=.72, bootw=.78), leg_n=40, leg_tone=leg_tone, limb=1.3,
              neck="mandarin", sun=False, sleeve="none", guard=None, leg="slim", shoe="slipper", skirt="short", tails=None, belt="sash",
              hair=HAIR, streak=HAIR, tailstreak=False, sidelocks=False, soft=("fur",), cuff=.06,
              cut=([0, 180], [3.4, 3.4]), flare=.2, belt_top=11, belt_out=.5,
              ramp=dict(coat=BLACK, trim=BLACK, sash=BLACK, vio=LINING, plum=BLACK, skirt=BLACK, boot=BOOT, leather=SKIN, under=BLACK, guard=BLACK, gold=BLACK,
                        hair=HAIR, streak=HAIR, fur=FUR, tip=BOOT, dark=BLACK, jacket=JACKET, rib=RIB, bootw=BOOT, sole=BLUE, strap=WRAP, skin=SKIN, crease=CREASE, seam=SEAM, lug=LUG))
STILL = {"south": [(38, 16), (58, 16), (58, 48), (38, 48)], "south-east": [(38, 8), (62, 8), (62, 48), (42, 48)],
         "south-west": [(58, 8), (34, 8), (34, 48), (54, 48)], "north": [(34, 8), (62, 8), (60, 32), (36, 32)]}

body, ink = figure.dress(OUTFIT, [], [], [], (0, -2.5, -4.6), bunny_head.VIEWS, bunny_head.KEEP, STILL)
import solid  # noqa: E402
for _thin in ("crease", "seam", "lug"):                                          # thin lines hold their own against the area round them
    ink.WEIGHT[solid.MAT[_thin]] = 2.4
from clips import K, O, quick  # noqa: E402
from solid import rot, unit  # noqa: E402

V = lambda *a: np.array(a, float)
FACING = .80
HS = np.arange(25.)
WIDE = np.interp(HS, [0, 4, 7, 9, 13, 17, 20, 22, 24], [7.4, 6.3, 5.5, 5.4, 6.6, 7.4, 7.6, 6., 3.4])
DEEP = np.interp(HS, [0, 4, 8, 12, 15, 18, 21, 24], [6., 5., 4.1, 4.6, 5.2, 4.9, 4., 2.8])
PUSH = np.interp(HS, [0, 7, 14, 18, 24], [0, 0, .9, .5, 0])


def spine(p):
    """Her back as the figure builds it: at(height, across, front) is a place on her trunk, and the frames at each height."""
    fr = lambda q: rot("y", q[1]) @ rot("x", q[0]) @ rot("z", q[2])
    C, F = [V(*p["hip"]) - fr(p["pel"]) @ V(0, 3, 0)], []
    for i in range(25):
        t = float(body.smooth((i - 2) / 12))
        F.append(fr([body.lerp(a, b, t) for a, b in zip(p["pel"], p["chest"])]))
        if i:
            C.append(C[-1] + F[-1] @ V(0, 1, 0))
    C, F = np.array(C), np.array(F)

    def at(h, x=0., z=0.):
        i, f = min(23, int(h)), h - min(23, int(h))
        return C[i] + (C[i + 1] - C[i]) * f + F[i] @ V(x, 0, z)
    return at, F


def plate(scene, at, outline, high, name, mat, shade, soft=True):
    """One flat shape that is drawn like a shape of her head: at(x, y, height) puts it in space, shade(x, y) is its light in 0..1."""
    p = np.array(outline, float)
    if soft:
        p = body.spline(np.vstack([p, p[:1]]), 81)[:-1]
    else:
        q = np.vstack([p, p[:1]])
        p = np.concatenate([a + (b - a) * np.linspace(0, 1, 5)[:-1, None] for a, b in zip(q, q[1:])])
    mid = p.mean(0)
    rings = np.linspace(.02, 1, 15)
    P = np.array([[at(*(mid + (q - mid) * r), high) for q in p] for r in rings])
    T = np.array([[shade(*(mid + (q - mid) * r)) - FACING for q in p] for r in rings])
    pick = (lambda i, j: mat(*(mid + (p[j] - mid) * rings[i]))) if callable(mat) else mat
    scene.grid(P, name, pick, wrap=True, tone=T)


# -- the jacket --------------------------------------------------------------------------------------------------------
HEM, TOP, GAP = 8.2, 23., 4.6                                            # where the jacket ends and begins on her trunk; half of the opening in front


def jacket(scene, at, F):
    """A short padded shell, open in front, with a ribbed band at the waist and two seams across the back."""
    rows, cols = 26, 49
    hh = np.linspace(HEM, TOP, rows)
    G, T = np.zeros((rows, cols, 3)), np.zeros((rows, cols))
    for i, h in enumerate(hh):
        band = h < HEM + 1.7
        puff = 3.3 - 1.2 * band - .5 * abs(math.sin((h - HEM - 1.7) * math.pi / 5.2)) ** .5 * (not band) - 2.2 * max(0, h - 20.5) / 2.5
        w, d = np.interp(h, HS, WIDE) + puff, np.interp(h, HS, DEEP) + puff + .4
        w = max(w, 8.6 - 2.6 * max(0., h - 21) / 2) if h > 17 else w
        open_ = math.asin(min(.95, GAP / w))
        a = np.linspace(open_, 2 * math.pi - open_, cols)
        front = np.cos(a) > 0
        for j, b in enumerate(a):
            G[i, j] = at(h, w * math.sin(b), d * math.cos(b) + (np.interp(h, HS, PUSH) + 1.1) * front[j])
        seam = (np.abs((h - HEM - 1.7) % 5.2) < .55) & ~band
        under = ((h - HEM - 1.7) % 5.2 > 3.4) & ~band
        T[i] = -.20 * under * ~front - .06 - .45 * seam * ~front - .30 * band * (np.sin(a * 14) > .2) - .10 * band
        T[i, :2] -= .25
        T[i, -2:] -= .25
    scene.grid(G[:, ::-1], "jacket", lambda r, c: "rib" if hh[r] < HEM + 1.7 else "jacket", inside="vio", tone=T[:, ::-1])


def hood(scene, at, F):
    """The hood lies as a thick roll on her shoulders and runs out into the two front edges."""
    b = np.radians(np.linspace(-62, 242, 40))
    u = np.linspace(-1, 1, 40)
    drop = np.clip((np.abs(u) - .58) / .42, 0, 1)                        # the ends hang down the chest
    path = np.array([at(21.9 - 5.4 * q ** 1.3 + .9 * math.sin(c) * (1 - q), body.lerp(8.6 * math.cos(c), math.copysign(6.4, math.cos(c)), q), -7.4 * math.sin(c) - 1.2 + 2.4 * q)
                     for c, q in zip(b, drop)])
    r = np.interp(np.abs(u), [0, .5, .8, 1], [3.9, 3.6, 3.0, 1.8])
    scene.tube(path, r, r * .92, V(0, 1, 0), "hood", "jacket", n=14,
               tone=lambda uu, a: -.30 * (np.abs(np.sin(2 * a + 2.)) > .93) + .04 - .22 * (np.sin(a) < -.75))


def sleeve(scene, s, sh, E, W_):
    """A padded sleeve in three rolls and a tight cuff, that ends well above the wrist."""
    d1, d2 = unit(E - sh), unit(W_ - E)
    path = body.spline([sh - d1 * 2.2, sh + d1 * 4.5, E + unit(sh + W_ - 2 * E) * .6, E + d2 * 3.8, W_ - d2 * 4.6], 61)
    side = unit(np.cross(d1, V(0, 0, 1)) + V(.3 * s, 0, 0))
    for k, (i, j, wide) in enumerate(((0, 20, 5.9), (17, 37, 6.1), (34, 53, 5.7))):
        t = np.linspace(-1, 1, j - i + 1)
        r = wide * (.70 + .30 * np.sqrt(1 - .96 * t * t))
        scene.tube(path[i:j + 1], r, r, side, f"puff{s}{k}", "jacket", n=20, tone=lambda uu, a: -.22 * (uu > .62) - .04)
    scene.tube(path[51:], 3.8, 3.8, side, f"cuff{s}", "rib", n=16, inside="vio", tone=lambda uu, a: -.2 * (np.sin(9 * a) > .2) - .10)


# -- fists, boots, tail ------------------------------------------------------------------------------------------------
def fist(scene, s, wrist, way, see, back):
    """A bare fist, turned to us like her drawn head: the knuckles below, the thumb laid across, one line between them;
    above it the wrap round her wrist."""
    flat = way - see * (way @ see)
    way = unit(flat + V(0, -.25, 0) * (1 - np.linalg.norm(flat)))
    side = np.cross(way, see) * s
    at = lambda x, y, z=0.: wrist + side * x + way * y + see * (3.2 + z)
    lit = np.sign(side @ V(-see[2], 0, see[0]) * -1 or 1.)              # which side of the fist looks to the light

    def skin(x, y):
        if y > 5.3 - .25 * abs(x) or x * lit > 1.9:
            return .40
        return .88 if x * lit < -.4 and y < 3.2 else .70

    plate(scene, at, [(-2.3, -.6), (-3.0, 1.2), (-3.3, 3.4), (-2.9, 5.4), (-1.6, 6.5), (.6, 6.7), (2.3, 6.1), (3.1, 4.4), (3.1, 2.), (2.4, -.6)], 0., f"fist{s}", "skin", skin)
    if not back:                                                         # the thumb lies across the fingers: one line under it, one beside it
        plate(scene, at, [(-2.9 * s, 2.7), (1.6 * s, 3.3), (1.6 * s, 4.5), (-2.9 * s, 3.9)], .6, f"fist{s}", "crease", lambda x, y: .5, soft=False)
    wrap = lambda x, y: .86 - .30 * (x * lit > 1.2)
    band = lambda x, y: "lug" if abs(y + 3.3) < .36 or abs(y + 1.9) < .36 else "strap"
    plate(scene, at, [(-2.8, -4.7), (2.8, -4.7), (3., -.5), (-3., -.5)], .5, f"wrap{s}", band, wrap, soft=False)


def boot(scene, p, s, frame):
    """A heavy boot: two padded rolls round the shin, a blue strap, a broad round foot and a thick blue sole with lugs."""
    x, y, z, up, out = p["ank"][s]
    H = scene.joints["hip"] + frame @ V(4.2 * s, -1.5, 0)
    way = rot("y", out * .8 + p["pel"][1] * .5 + p["knee"][s]) @ V(0, .15, 1.)
    Kn, A = body.limb(H, V(x, y, z), body.THIGH, body.SHIN, way)
    foot = rot("y", out + p["pel"][1] * .3) @ rot("x", up)
    shin = unit(Kn - A)
    scene.tube([Kn + shin * 1., A + shin * 9.], [3.5, 3.2], [3.6, 3.3], foot[:, 0], f"shin{s}", "skin", n=14)
    # the strap, and over it two padded rolls
    axis = lambda q: A + shin * q + foot[:, 2] * (.9 - .08 * q)
    scene.tube([axis(q) for q in np.linspace(5.0, 8.6, 6)], 6.1, 6.1, foot[:, 0], f"strap{s}", "sole", n=22, tone=lambda uu, a: -.10 + .22 * (np.abs(uu - .5) < .3))
    for k, c in enumerate((10.3, 12.9)):
        t = np.linspace(-1., 1., 11)
        r = 4.9 + 1.7 * np.sqrt(1 - .94 * t * t) - .4 * k
        scene.tube([axis(c + 1.6 * q) for q in t], r, r, foot[:, 0], f"roll{s}{k}", "bootw", n=22, tone=lambda uu, a: -.38 * (uu < .34) - .02)
    # the foot
    q = np.linspace(0, 1, 21)
    fw = np.interp(q, [0, .06, .25, .60, .85, 1], [3.0, 5.4, 5.9, 6.6, 6.0, 2.6])
    fh = np.interp(q, [0, .06, .25, .45, .70, .92, 1], [2.0, 3.0, 3.3, 3.3, 3.2, 2.7, 1.4])
    scene.tube([A + foot @ V(0, h - 3.0, -6.6 + 18.6 * k) for k, h in zip(q, fh)], fw, fh, foot[:, 0], f"shoe{s}", "bootw", n=22, square=.82,
               tone=lambda uu, a: .04 * (uu > .55) - .06 - .34 * (np.abs(uu - .52) < .03) * (np.sin(a) > -.2))
    lug = lambda uu, a: -.14 + 0 * a
    scene.tube([A + foot @ V(0, -4.5, -7.2 + 19.8 * k) for k in q], fw + .8, 1.5, foot[:, 0], f"sole{s}", lambda i, c: "lug" if i % 3 == 1 and 1 < i < 19 else "sole", n=16, square=.5, tone=lug)
    scene.tube([A + foot @ V(0, -3.5, -7.3 + 20. * k) for k in q], fw + 1., .62, foot[:, 0], f"welt{s}", "sole", n=16, square=.5, tone=lambda uu, a: .2 + 0 * a)


def scut(scene, frame):
    """Her tail: a ball of fur with tufts round its edge."""
    c = scene.joints["hip"] + frame @ V(0, 2.6, -8.4)
    scene.ball(c, (4.6, 4.4, 4.2), frame, "scut", "fur", n=12, tone=lambda e, a: .10 - .22 * (np.sin(3 * a + 2 * e) > .55))
    for k in range(7):
        a = k * math.tau / 7 + .4
        scene.ball(c + frame @ V(4.1 * math.cos(a), 3.9 * math.sin(a), -.6), (1.5, 1.5, 1.5), frame, "scut", "fur", n=7)


def parts(scene, hc, p, cloth, body_):
    frame = rot("y", p["pel"][1]) @ rot("x", p["pel"][0] * .5) @ rot("z", p["pel"][2])
    a = math.radians(p["yaw"])
    see = V(-math.sin(a), 0, math.cos(a))
    at, F = spine(p)
    jacket(scene, at, F)
    hood(scene, at, F)
    scut(scene, frame)
    for s in (1, -1):
        sh = at(20.6, 7.9 * s)
        E, W_ = body.limb(sh, sh + V(*p["reach"][s]), body.UP, body.FORE, unit(V(*p["pole"][s])))
        sleeve(scene, s, sh, E, W_)
        boot(scene, p, s, frame)
        fist(scene, s, scene.joints[f"hand{s}"], unit(scene.joints[f"palm{s}"] - scene.joints[f"hand{s}"]), see, math.cos(a) < -.5)


def light(*a):
    pass


STAND = K((0, 37.8, 0), 1, (-.5, O, 11.6, 0, 12), (.5, O, 11.6, 0, 12), (2.2, -19.4, 7.6), (2.2, -19.4, 7.6), eR=(-1, -.2, -.7), eL=(1, -.2, -.7))
_STAND = quick(1., (0, STAND), (2, STAND))
CLIPS = {"idle": dict(f=lambda t, yaw: _STAND.pose(0), long=.1, n=1)}
