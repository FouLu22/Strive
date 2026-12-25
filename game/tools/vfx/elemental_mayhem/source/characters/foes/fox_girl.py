"""Fox Girl: copper hair and three big tails, a plum robe with gold hems over wide trousers, and blue fire in her hand."""
import math

import numpy as np

import figure
import fox_head

FUR = "4a1420", "6a1e22 8a2c24 ab3f24 c85628 e0702c f08e38 f8ac50 fcc878"
TIP = "7a5a70", "a08298 bca2ac d4c0c0 e8dad0 f6eee2 fffaf2"
PLUM = "1e0a20", "2e0f2a 401535 551b3f 6a2246 7e2b4c 903650 a04454 ac5259"
NIGHT = "120e24", "1a1632 241e42 2e2852 393362 453e72 524b82 605a92 706aa2"
GOLD = "3c2018", "8a5420 b4782a d49c3c e8bc56 f6da82"
BLUE = "141a3a", "22307a 2f4a9c 3f68ba 5488d2 72aae4"
LINING = "2e1430", "4a2844 5e3850 744c5e 8a626c a07a7c b6948e ccb0a2 dcc6b4"
CREAM5 = "5a4256", "a08a94 c0aca8 dccaba efe4d2 fbf6ea"
OUTFIT = dict(neck="gi", sun=False, sleeve="wide", guard=None, leg="baggy", shoe="tabi", skirt="robe", tails=None, belt="sash", chest="gi",
              hair=(fox_head.LINE, fox_head.HAIR), streak=(fox_head.LINE, fox_head.HAIR), tailstreak=False, sidelocks=False, folds=.36,
              ramp=dict(coat=PLUM, trim=GOLD, sash=BLUE, vio=LINING, plum=NIGHT, skirt=PLUM, boot=CREAM5, leather=CREAM5, under=CREAM5,
                        hair=(fox_head.LINE, fox_head.HAIR), streak=(fox_head.LINE, fox_head.HAIR), fur=FUR, tip=TIP))
# long loose hair down her back: root across, back | steep, to which side | length, width, tone, bow, hook
LOCKS = [(0, -.9, 78, .02, 30, 5.0, -.10, .30, .4), (.9, -.6, 64, .34, 25, 4.4, -.10, .30, -.7), (-.9, -.6, 66, -.34, 26, 4.4, -.10, .30, -.7),
         (.5, -.8, 76, .18, 30, 4.8, -.10, .34, .7), (-.5, -.8, 78, -.18, 32, 4.8, -.12, .34, .6)]
FLICK = [(.40, 1, 9, 2.1, .04, 1.2)]
STILL = {"south": [(40, 10), (56, 10), (56, 37), (40, 37)], "south-east": [(40, 0), (58, 0), (58, 35), (45, 35), (44, 18)],
         "south-west": [(56, 0), (38, 0), (38, 35), (51, 35), (52, 18)], "north": [(36, 0), (61, 0), (58, 24), (39, 24)]}

figure.dress(OUTFIT, LOCKS, FLICK, [], (0, 1.5, -6.2), fox_head.VIEWS, fox_head.KEEP, STILL)
from clips import K, O, TAU, Track, blend, var  # noqa: E402,F401
from solid import rot, unit  # noqa: E402

V = lambda *a: np.array(a, float)
#        to which side, which way it curls, length, thickness, when it answers. A fan to both sides from the front and from behind, one above the other from the side
ARC = dict(high=[(0, 0), (.20, -.05), (.42, .02), (.60, .18), (.71, .41), (.76, .66), (.92, .87)],
           mid=[(0, 0), (.20, -.05), (.44, -.02), (.66, .10), (.82, .30), (.88, .52), (1.02, .70)],
           low=[(0, 0), (.18, -.12), (.40, -.26), (.62, -.32), (.82, -.24), (.94, -.06), (1.06, .10)])
TAILS = {"wide": [(56, "high", 47, 7.6, 0.), (-76, "low", 40, 6.2, 3.7), (80, "low", 38, 5.8, 1.9)],
         "tall": [(-16, "high", 48, 7.6, 0.), (0, "mid", 42, 6.2, 3.7), (22, "low", 38, 5.8, 1.9)]}


def tail(scene, i, root, frame, p, cloth):
    """One brush: a full core with clumps in it, and fur points that leave its edge, ending in a pale tip."""
    turned = math.sin(math.radians(p["yaw"]))
    side, arc, long, thick, beat = TAILS["tall" if abs(turned) > .7 else "wide"][i]
    if abs(turned) > .7:
        side *= -math.copysign(1, turned)                                  # the low one is nearest to us
    fan, droop = p.get("fan_", 0.), p.get("droop", 0.)
    a = math.radians(side * (1 + .5 * fan))
    path = np.array([(math.sin(a) * r, h * (1 - droop) - .45 * r * droop, -math.cos(a) * r - .02) for r, h in ARC[arc]]) * long
    import body
    root = root + frame @ V(math.sin(a) * 2.2, dict(high=3.4, mid=-.2, low=-3.2)[arc], 0)
    path = root + body.spline(path, 26) @ frame.T
    path = cloth(f"brush{i}", path, flow=dict(late=8. + i, pull=.20, most=1.1, wave=.16, beat=.11, ofs=beat))
    path[:, 1] = np.maximum(path[:, 1], thick * .8)
    u = np.linspace(0, 1, len(path))
    r = thick * np.interp(u, [0, .10, .30, .55, .76, .92, 1], [.50, .66, .88, 1., .80, .34, .02])
    t = unit(np.gradient(path, axis=0))
    w = unit(np.cross(t, V(.2, .3, 1)))
    d = np.cross(t, w)
    zig = lambda c, n: abs(((c / n * 5 + .3 * i) % 1) - .5) * 2

    def mat(row, c, n=30):
        return "tip" if row / 25 > .66 + .13 * zig(c, n) else "fur"

    clump = lambda uu, b: (.10 * np.cos(3 * b + 5 * uu + i) - .16 * np.clip(np.cos(3 * b + 5 * uu + i + 2.6) - .72, 0, 1) / .28 * (uu > .18) + .06 * np.cos(7 * b - 6 * uu))
    scene.tube(path, r, r * .94, w, f"tail{i}", mat, n=30, tone=clump)
    for j, (at, b, l) in enumerate(((.30, .4, 9), (.40, 2.6, 9), (.50, 4.4, 10), (.58, 1.2, 10), (.66, 3.3, 10), (.72, 5.4, 9))):
        k = int(at * 25)
        out = w[k] * math.cos(b + i) + d[k] * math.sin(b + i)
        if out[1] < -.2:
            continue                                                         # nothing sticks out below
        q = [path[k] + out * r[k] * .55]
        for m in range(8):
            s = (m + .5) / 8
            q.append(q[-1] + unit(t[min(25, k + m // 2)] * (1 - .15 * s) + out * (.50 - .15 * s)) * l / 8)
        s = np.linspace(0, 1, 9)
        scene.tube(np.array(q), 2.5 * np.interp(s, [0, .3, .7, 1], [.8, 1, .55, .05]), 2.1 * np.interp(s, [0, .3, .7, 1], [.8, 1, .55, .05]), w[k], f"tail{i}",
                   "tip" if at > .7 else "fur", n=8, tone=lambda uu, c: .06 - .10 * uu)


def parts(scene, hc, p, cloth, body):
    frame = rot("y", p["pel"][1]) @ rot("x", p["pel"][0]) @ rot("z", p["pel"][2])
    root = scene.joints["hip"] + frame @ V(0, 1.5, -5.)
    for i in range(3):
        tail(scene, i, root, frame, p, cloth)


FLAME = [tuple(int(c[k:k + 2], 16) for k in (0, 2, 4)) for c in ("1a2a80", "1f5cd0", "34a4f0", "8ae8ff", "f4ffff")]


def light(picture, scene, p, see, t):
    """Fox fire over her open hand: a drop of light with a flickering tip, in five blues."""
    size = p.get("fire", 0.)
    if size < .15:
        return
    x, y, _ = see(scene.joints["palm-1"] + V(0, 3.5, 0))
    x, y = round(float(x)), round(float(y))
    Y, X = np.mgrid[:picture.shape[0], :picture.shape[1]].astype(float)
    tall = 13.5 * size
    up = (y - Y) / tall
    lean = 1.6 * np.sin(TAU * 4 / 3 * t + up * 3.4) * np.clip(up, 0, 1)
    half = 4.4 * size * np.where(up < .28, np.sqrt(np.clip(1 - ((up - .28) / .36) ** 2, 0, 1)), np.clip(1 - (up - .28) / .74, 0, 1) ** 1.15)
    half += .7 * np.sin(up * 11 - 2 * TAU * 4 / 3 * t) * (up > .3) * (half > .5)
    edge = np.abs(X - x - lean) / np.maximum(half, .01)
    core = 1 - np.hypot((X - x - lean * .5) / (4.4 * size), (up - .24) / .62)
    on = (edge < 1) & (up > -.10) & (up < 1.02) & (half > .4)
    step = np.digitize(core, [.02, .30, .55, .76])
    for i, c in enumerate(FLAME):
        g = on & (step == i)
        picture[g, :3], picture[g, 3] = c, 255


# -- movement ------------------------------------------------------------------------------------------------------
def aside(p, yaw):
    """Seen from her right the open hand would lie in front of her robe: there she holds it out before her. On the
    other side the fire stays clear of her hair."""
    k, far = (max(0., s * math.sin(math.radians(yaw))) * min(1., p.get("fire", 0.)) for s in (1, -1))
    x, y, z = p["reach"][-1]
    p["reach"] = {**p["reach"], -1: (x + 12 * k, y - 2.5 * k - 5.5 * far, z + 9.5 * k + 2 * far)}
    return p


STAND = K((0, 37.6, -.8), 0, (-1, O, 8.5, 0, 14), (1, O, 8.5, 0, 14), (8, -5, 17), (2, -20.5, 8), twist=6, roll=3, eR=(-.9, -.8, -.4), gR=1., gL=.6)
BREATH = var(STAND, hip=(0, 36.9, -.8), chest=(1.4, 6, 1.5), aR=(8, -4.2, -17), aL=(2.2, -20., 8.4))


def track(*keys):
    """Key poses at seconds, baked at 60 a second."""
    from clips import quick
    return quick(1., *[(round(t * figure.TICK), q) for t, q in keys])


def clip(long, n, *keys, extra=None, **k):
    baked = track(*keys)

    def f(t, yaw):
        p, base, turn = baked.pose(min(baked.n - 1, int(round(t * figure.TICK))))
        p.update(extra(t) if extra else {})
        return aside(p, yaw), base, turn
    return dict(f=f, long=long, n=n, **k)


CLIPS = {"idle": clip(1.5, 12, (0, STAND), (.75, BREATH), (1.5, STAND), extra=lambda t: dict(fire=1.), loop=True)}
