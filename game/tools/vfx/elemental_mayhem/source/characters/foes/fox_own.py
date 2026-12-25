"""Fox Girl, second design on the 3D figure: teal short kimono, plum leggings, sleek hair and one great brush of fur."""
import math

import numpy as np

import figure
import fox_own_head as H
TEAL = "071820", "08202a 0d2e3a 143e4c 1b5060 236474 2f7c88 4698a0 72bcbc"
PLUM8 = "140a1c", "1c1028 33203f 4c3262 6c4a86 9068ae"
OBI = "1c0a1e", "38143a 561f50 782e62 9c4474 c46a90"
GOLD = "3c2018", "8a5420 b4782a dca43c f2c85a fce69a"
WINE = "240a18", "3c1024 5a1830 7c2440 9c3450"
CREAM5 = "4c3444", "a08a94 c4b0ac e0cfbc f2e8d6 fffaf0"
FUR = "4a1020", "6e1a1c 922818 b63a18 d4501a ea6a20 f88830 ffaa48 ffcc78"
TIP = "5a3c56", "8a6c88 aa90a8 c8b4bc e0d0cc f2e6da fcf6ea"
OUTFIT = dict(neck="gi", sun=False, sleeve="wide", guard=None, leg="slim", shoe="tabi", skirt="robe", tails=None, belt="obi", chest="gi",
              hair=(H.LINE, H.HAIR), streak=(H.LINE, H.HAIR), tailstreak=False, sidelocks=False, soft=("fur", "tip"),
              folds=.40, pleats=.26, uneven=.6, ease=1.6, creases=1.5, limb=.86, cut=([14, 40, 90, 130, 180], [11, 14, 17, 21, 25]), flare=1.15,
              ramp=dict(coat=TEAL, trim=GOLD, sash=OBI, lace=OBI, vio=WINE, plum=PLUM8, skirt=TEAL, boot=PLUM8, leather=PLUM8, under=CREAM5, gold=GOLD, hair=(H.LINE, H.HAIR), streak=(H.LINE, H.HAIR), fur=FUR, tip=TIP))
LOCKS = [(0, -.9, 82, .0, 40, 6.4, .08, .10, .3), (.9, -.6, 80, .16, 35, 5.6, -.02, .10, -.3), (-.9, -.6, 80, -.16, 36, 5.6, -.02, .10, -.3), (.5, -.8, 82, .08, 40, 5.4, .0, .12, .3), (-.5, -.8, 82, -.08, 39, 5.4, .02, .12, -.3)]
STILL = {"south": [(36, 0), (60, 0), (60, 60), (36, 60)], "south-east": [(36, 0), (62, 0), (62, 60), (36, 60)], "south-west": [(34, 0), (60, 0), (60, 60), (34, 60)], "north": [(34, 0), (62, 0), (62, 60), (34, 60)]}
figure.dress(OUTFIT, LOCKS, [], [], (0, -2.5, -4.6), H.VIEWS, H.KEEP, STILL)
from clips import K, O, var  # noqa: E402
from solid import rot, unit  # noqa: E402
from foxfire import light  # noqa: E402,F401
V = lambda *a: np.array(a, float)
CORE = [(0, 0), (.16, -.10), (.38, -.14), (.60, .0), (.74, .26), (.72, .56), (.80, .80), (.98, 1.0)]        # out, up


def parts(scene, hc, p, cloth, body):
    """The brush: a dark core, and over it rows of long fur locks that overlap like shingles and part at the end."""
    M = rot("y", p["pel"][1]); root = scene.joints["hip"] + M @ V(0, -.5, -5.2); turned = math.sin(math.radians(p["yaw"])); s_ = abs(turned) > .7
    a = math.radians(-8 * turned if s_ else 72)
    P = root + body.spline(np.array([(math.sin(a) * r, h, -math.cos(a) * r) for r, h in CORE]) * 54, 60) @ M.T
    u = np.linspace(0, 1, 60); r = 10.8 * np.interp(u, [0, .10, .30, .55, .72, .88, 1], [.30, .42, .80, 1., .92, .52, .06]); t = unit(np.gradient(P, axis=0))
    see = math.radians(p["yaw"]); ez = V(-math.sin(see), 0, math.cos(see)); w = unit(np.cross(t, ez)); d = np.cross(w, t); d *= np.sign((d @ ez).sum())
    scene.tube(P, r * .82, r * .6, w, "tail0", lambda i, c: "tip" if i > 43 else "fur", n=20, tone=lambda uu, b: -.34 + 0 * uu)
    rng = np.random.default_rng(4); n = 1
    for row, at in enumerate(np.linspace(.02, .82, 10)):
        many = 4 if row % 2 else 3
        for q in range(many):
            v = (-1 + 2 * (q + .5) / many) * 1.0; ang = v * 1.45; i = int(at * 59); L = .24 + .06 * rng.random() - .05 * (at > .6); m = 16
            pts, wd = [], []
            for k in range(m + 1):
                s = k / m; j = min(59., i + s * L * 59); f = lambda X: np.array([np.interp(j, range(60), X[:, c]) for c in range(3)]); rr = np.interp(j, range(60), r)
                over = max(0., i + s * L * 59 - 59) / 59 * 62; lift = .62 + .42 * s ** 1.2 + (.10 + 1.0 * abs(v) ** 2) * s ** 2.2
                pts.append(f(P) + (f(w) * math.sin(ang) + f(d) * math.cos(ang) * .8) * rr * lift + t[-1] * over); wd.append(np.interp(s, [0, .25, .55, .85, 1], [.6, 1, .95, .45, .03]) * (.52 * r[min(59, i + 6)] + 1.2))
            pts = np.array(pts); wd = np.array(wd); tn = .10 * rng.random() - .16; T = .56 + .12 * rng.random()
            mat = lambda rr_, c, i=i, L=L, T=T: "tip" if (i + rr_ / 16 * L * 59) / 59 > T + .09 * abs((c / 12 * 4) % 2 - 1) else "fur"
            side = unit(w[i] * math.cos(ang) - d[i] * math.sin(ang)); scene.tube(pts, wd, wd * .55, side, f"tail{n}", mat, n=12, tone=lambda uu, b, tn=tn: tn - .26 * np.clip(1 - uu / .4, 0, 1) + .14 * np.exp(-((uu - .62) / .16) ** 2)); n += 1


STAND = K((0, 37.4, -1.8), -2, (5, O, 4.5, 0, 14), (-5, O, 8.5, 0, 20), (6, -1, 19), (1.5, -17.5, 12.5), twist=10, roll=7, eR=(-.6, -1, -.5), eL=(.8, -.4, -.6), gR=1., gL=0.)
CLIPS = {"idle": dict(f=lambda t, yaw: (_aside(dict(_p()), yaw), np.zeros(3), 0.), long=1.5, n=12, loop=True)}


def _p():
    from clips import quick
    q = quick(1., (0, STAND), (4, STAND)).pose(2)[0]; q["fire"] = 1.25; return q


def _aside(p, yaw):
    k = max(0., math.sin(math.radians(yaw))); far = max(0., -math.sin(math.radians(yaw))); x, y, z = p["reach"][-1]; p["reach"] = {**p["reach"], -1: (x + 11 * k, y - 3 * k - 3 * far, z + 11 * k + 3 * far)}; return p
