"""Fox Girl: copper hair and three big tails, a plum robe with gold hems over wide trousers, and blue fire in her hand."""
import math

import numpy as np

import figure
import fox_head

FUR = "4a1420", "6a1e22 8a2c24 ab3f24 c85628 e0702c f08e38 f8ac50 fcc878"
TIP = "7a5a70", "a08298 bca2ac d4c0c0 e8dad0 f6eee2 fffaf2"
PLUM = "1c0818", "2a0d22 3d1129 541731 6b1f39 832a40 9a3846 ae494d bd5d57"
NIGHT = "120e24", "1a1632 241e42 2e2852 393362 453e72 524b82 605a92 706aa2"
GOLD = "3c2018", "8a5420 b4782a d49c3c e8bc56 f6da82"
BLUE = "141a3a", "22307a 2f4a9c 3f68ba 5488d2 72aae4"
LINING = "240e24", "34182c 4a273c 5e3a4a"
CREAM5 = "5a4256", "a08a94 c0aca8 dccaba efe4d2 fbf6ea"
OUTFIT = dict(neck="gi", sun=False, sleeve="wide", guard=None, leg="baggy", shoe="tabi", skirt="robe", tails=None, belt="sash", chest="gi",
              hair=(fox_head.LINE, fox_head.HAIR), streak=(fox_head.LINE, fox_head.HAIR), tailstreak=False, sidelocks=False, folds=.46, pleats=.14, uneven=.9, ease=2.4, gather=True,
              ramp=dict(coat=PLUM, trim=GOLD, sash=BLUE, vio=LINING, plum=NIGHT, skirt=PLUM, boot=CREAM5, leather=CREAM5, under=CREAM5,
                        hair=(fox_head.LINE, fox_head.HAIR), streak=(fox_head.LINE, fox_head.HAIR), fur=FUR, tip=TIP))
# long loose hair down her back: root across, back | steep, to which side | length, width, tone, bow, hook
LOCKS = [(0, -.9, 80, .02, 34, 5.2, -.06, .30, .4), (.8, -.6, 70, .26, 30, 4.6, -.06, .30, -.6), (-.8, -.6, 72, -.26, 32, 4.6, -.06, .30, -.6),
         (.4, -.8, 78, .12, 36, 4.4, -.10, .30, .5)]
FLICK = []
STILL = {"south": [(40, 10), (56, 10), (56, 37), (40, 37)], "south-east": [(40, 0), (58, 0), (58, 35), (45, 35), (44, 18)],
         "south-west": [(56, 0), (38, 0), (38, 35), (51, 35), (52, 18)], "north": [(36, 0), (61, 0), (58, 24), (39, 24)]}

figure.dress(OUTFIT, LOCKS, FLICK, [], (0, 1.5, -6.2), fox_head.VIEWS, fox_head.KEEP, STILL, fox_head.EYES_SHUT)
from clips import K, O, TAU, blend, knees, quick, var, walk  # noqa: E402
from solid import rot, unit  # noqa: E402

V = lambda *a: np.array(a, float)
#        to which side, which way it curls, length, thickness, when it answers. A fan to both sides from the front and from behind, one above the other from the side
ARC = dict(high=[(0, 0), (.20, -.05), (.42, .02), (.60, .18), (.71, .41), (.76, .66), (.92, .87)],
           mid=[(0, 0), (.20, -.05), (.44, -.02), (.66, .10), (.82, .30), (.88, .52), (1.02, .70)],
           low=[(0, 0), (.18, -.12), (.40, -.26), (.62, -.32), (.82, -.24), (.94, -.06), (1.06, .10)])
TAILS = {"wide": [(70, "high", 48, 7.6, 0.), (-76, "low", 40, 6.2, 3.7), (80, "low", 38, 5.8, 1.9)],
         "tall": [(-30, "high", 49, 7.6, 0.), (4, "mid", 43, 6.2, 3.7), (30, "low", 39, 5.8, 1.9)]}


def tail(scene, i, root, frame, p, cloth):
    """One brush: a full core with clumps in it, and fur points that leave its edge, ending in a pale tip."""
    turned = math.sin(math.radians(p["yaw"]))
    side, arc, long, thick, beat = TAILS["tall" if abs(turned) > .7 else "wide"][i]
    if abs(turned) > .7:
        side *= -math.copysign(1, turned)                                  # the low one is nearest to us
    fan, droop, stream = p.get("fan_", 0.), p.get("droop", 0.), p.get("stream", 0.) * (.35 + .65 * abs(math.sin(math.radians(p["yaw"]))))
    a = math.radians(side * (1 + .5 * fan) + 16 * p.get("sway", 0.))
    path = np.array([(math.sin(a) * r, h * (1 - droop) - .45 * r * droop, -math.cos(a) * r - .02) for r, h in ((r * (1 + .15 * stream), h * (1 - .8 * stream)) for r, h in ARC[arc])]) * long
    import body
    root = root + frame @ V(math.sin(a) * 2.6, dict(high=1.8, mid=0, low=-1.8)[arc], 0)
    path = root + body.spline(path, 26) @ frame.T
    path = cloth(f"brush{i}", path, flow=dict(late=8. + i, pull=.20 * (1 - p.get("firm", 0.)), most=1.1, wave=.16, beat=.11, ofs=beat))
    path[:, 1] = np.maximum(path[:, 1], thick * .8)
    u = np.linspace(0, 1, len(path))
    r = thick * np.interp(u, [0, .10, .30, .55, .74, .91, 1], [.44, .58, .82, .98, 1.02, .46, .02])
    t = unit(np.gradient(path, axis=0))
    w = unit(np.cross(t, V(.2, .3, 1)))
    d = np.cross(t, w)
    zig = lambda c, n: abs(((c / n * 5 + .3 * i) % 1) - .5) * 2

    def mat(row, c, n=30):
        return "tip" if row / 25 > .66 + .13 * zig(c, n) else "fur"

    def clump(uu, b):
        """Fur lies in rows of tufts, each with a shadow under its points; the root is in the shade of her robe."""
        points = np.abs(((b / (2 * math.pi) * 5 + .5 * np.floor(uu * 5)) % 1) - .5) * 2
        row = (uu * 5 + .55 * points + .3 * i) % 1
        return .10 * row - .17 * (row < .20) * (uu > .16) * (uu < .92) + .05 * np.cos(3 * b + 4 * uu + i) - .30 * np.clip(1 - uu / .26, 0, 1)

    scene.tube(path, r, r * .94, w, "tail", mat, n=30, tone=clump)
    for j, (at, b, l) in enumerate(((.32, .4, 11), (.44, 2.6, 12), (.55, 4.4, 12), (.64, 1.2, 12))):
        k = int(at * 25)
        out = w[k] * math.cos(b + i) + d[k] * math.sin(b + i)
        if out[1] < .05:
            continue                                                         # nothing sticks out below
        q = [path[k] + out * r[k] * .55]
        for m in range(8):
            s = (m + .5) / 8
            q.append(q[-1] + unit(t[min(25, k + m // 2)] * (1 - .15 * s) + out * (.50 - .15 * s)) * l / 8)
        s = np.linspace(0, 1, 9)
        scene.tube(np.array(q), 3.1 * np.interp(s, [0, .3, .7, 1], [.8, 1, .55, .05]), 2.3 * np.interp(s, [0, .3, .7, 1], [.8, 1, .55, .05]), w[k], "tail",
                   "tip" if at > .7 else "fur", n=8, tone=lambda uu, c: .06 - .10 * uu)


def parts(scene, hc, p, cloth, body):
    frame = rot("y", p["pel"][1]) @ rot("x", p["pel"][0] * .5) @ rot("z", p["pel"][2])
    root = scene.joints["hip"] + frame @ V(0, -.5, -5.2)
    for i in range(3):
        tail(scene, i, root, frame, p, cloth)


FLAME = [tuple(int(c[k:k + 2], 16) for k in (0, 2, 4)) for c in ("1a2a80", "1f5cd0", "34a4f0", "8ae8ff", "f4ffff")]


def light(picture, scene, p, see, t):
    """Fox fire over her open hand: a drop of light with a flickering tip, in five blues."""
    size = p.get("fire", 0.)
    if size < .15:
        return
    x, y, _ = see(scene.joints["palm-1"] * 1.4 - scene.joints["hand-1"] * .4 + V(0, 3.5, 0))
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
    k, far = (max(0., s * math.sin(math.radians(yaw))) * min(1., p.get("fire", 0.)) * p.get("hold", 1.) for s in (1, -1))
    x, y, z = p["reach"][-1]
    high = max(0., math.sin(math.radians(yaw))) * p.get("high", 0.)          # raised, it burns before her brow, not in front of her face
    x, y, z = x + 9 * high, y - 3.5 * high, z + 6 * high
    p["reach"] = {**p["reach"], -1: (x + 12 * k, y - 2.5 * k - 5.5 * far, z + 9.5 * k + 2 * far)}
    if math.cos(math.radians(yaw)) < -.7:                                  # from behind her robe hides a foot that she lifts
        p["ank"] = {s: (a[0], a[1], max(a[2], p["hip"][2] - 5), *a[3:]) for s, a in p["ank"].items()}
    return p


STAND = K((0, 37.6, -.8), 0, (-1, O, 8.5, 0, 14), (1, O, 8.5, 0, 14), (8, -5, 17), (2, -20.5, 8), twist=6, roll=3, eR=(-.9, -.8, -.4), gR=1., gL=.6)
BREATH = var(STAND, hip=(0, 36.9, -.8), chest=(1.4, 6, 1.5), aR=(8, -4.2, -17), aL=(2.2, -20., 8.4))
CAST = K((-5, 34.5), -14, (-10, O, 6, 12, 26), (8, O, 5.5, 0, 6), (13.5, 17, 1), (12, -11, 6), twist=-20, eR=(-.8, -.9, -.4), gR=1., gL=1.)
THROW = K((6, 33.5), 20, (-10, O, 5.5, 32, 14), (12, O, 5.5, 0, 4), (20.5, 3, 1), (-9, -10, 10), twist=36, gR=1., gL=.4)
CROUCH = K((-9, 20.5), 50, (-10, O, 8, 32, 20), (-3, O, 8.5, 20, 22), (9, -18, 5), (9, -18, 5), eR=(-1, .2, -.4), eL=(1, .2, -.4), gR=1., gL=1.)
LEAP = K((4, 42), 62, (-27, 22, 5, 62, 5), (-18, 27, 5.5, 52, 6), (17, 11, 6), (17, 11, 6), eR=(-1, -.2, 0), eL=(1, -.2, 0), gR=1., gL=1.)

HIT = K((-7, 34), -22, (-13, O, 6, 0, 24), (6, O, 6, 0, 8), (7, -13, 13), (8, -12, 13), twist=14, eR=(-1, -.4, -.5), eL=(1, -.4, -.5), gR=1., gL=1., head=(-3, 1, 0))
LIE = K((-8, 11), 82, (-26, O, 7, 84, 6), (-22, O, 8, 84, 8), (15, -9, 9), (12, -9, 12), roll=9, gR=1., gL=1., head=(3, -7, 0))
# seen from the front or from behind a hand sent straight ahead has no width and hides in her hair: there it goes out to the side
CAST_WIDE = var(CAST, aR=(0, 17.5, -13.6), aL=(9, -8, 14))
THROW_WIDE = var(THROW, aR=(13, 5, -17), aL=(-6, -14, 13))
LEAP_WIDE = K((4, 44), 28, (-9, 13, 5.5, 48, 6), (3, 21, 6.5, 24, 8), (9, 6, 19.5), (9, 6, 19.5), eR=(-1, -.3, 0), eL=(1, -.3, 0), gR=1., gL=1.)


def ramp(t, *keys):
    """A value that goes evenly from key to key: (second, value)."""
    return float(np.interp(t, *zip(*keys)))


def clip(long, n, *keys, extra, lag=.7, **k):
    """Key poses at seconds, baked at 60 a second. extra(t): the fire in her hand and what her tails do."""
    baked = quick(lag, *[(round(t * figure.TICK), q) for t, q in keys])

    def f(t, yaw):
        p, base, turn = baked.pose(min(baked.n - 1, int(round(t * figure.TICK))))
        p.update(extra(t))
        return aside(p, yaw), base, turn
    return dict(f=f, long=long, n=n, **k)


def stroll(t, yaw):
    """Kiana's walk, with the flame carried out before her."""
    f = t / .64
    p = walk(f, yaw)
    p["reach"][-1], p["pole"][-1], p["grip"][-1] = (-15, -5.6 + .9 * math.cos(2 * TAU * (f - .2)), 9.), (-.9, -.8, -.4), 1.
    p["fire"], p["wind"] = 1., .10
    return aside(p, yaw), np.zeros(3), 0.


def swish(t):
    """Before she leaps her hips wiggle and her tails with them."""
    return math.sin(TAU * (t - .2) / .14) * min(1., max(0., (t - .16) / .08))


def facing(make, side, wide):
    """A clip, and with it the same clip for when she is seen from the front or from behind."""
    return dict(make(side, False), wide=make(wide, True))


def windup(cast, wide):
    return clip(8 / 18, 8, (0, STAND), (.08, var(STAND, hip=(1, 35.6, 0))), (.27, cast), (.45, var(cast, hip=(-5, 33.8, 0))),
                extra=lambda t: dict(legs="skirt", fire=ramp(t, (0, 1.), (.28, 1.35), (.45, 1.6)), hold=ramp(t, (.05, 1), (.2, 0)), high=ramp(t, (.05, 0), (.2, 1)), fan_=ramp(t, (.05, 0), (.3, .22))))


def attack(throw, wide):
    cast = CAST_WIDE if wide else CAST
    return clip(.4, 8, (0, cast), (.06, throw), (.15, var(throw, hip=(7.5, 33, 0), chest=(24, 40, 0))), (.24, throw), (.42, STAND), lag=.3,
                extra=lambda t: dict(high=ramp(t, (0, 1), (.05, 0)), fire=0. if t < .22 else ramp(t, (.22, .2), (.4, .8)), fan_=ramp(t, (0, .22), (.1, -.1), (.4, 0)), legs="skirt"))


def pounce(leap, wide):
    fall = dict(hip=(4, 39, 0)) if wide else dict(hip=(4, 36, 0), chest=(56, 0, 0), R=(-14, 13, -6, 40, -8), L=(-5, 12, 6, 16, 8))
    tails = (lambda t: dict(fan_=ramp(t, (0, .3), (.1, .1)), firm=.9, legs="plum" if t < .2 else "skirt")) if wide else (lambda t: dict(fan_=-.5, stream=ramp(t, (0, 0), (.08, 1), (.26, 1), (.35, .5))))
    return clip(.35, 7, (0, CROUCH), (.05, var(leap, hip=(8, 37, 0))), (.17, leap), (.26, var(leap, **fall)), (.35, var(CROUCH, hip=(-4, 21, 0))), lag=.3,
                way=0. if wide else 480., came=0., extra=tails)


def land(_, wide):
    return clip(11 / 16, 11, (0, var(CROUCH, hip=(-4, 22, 0))), (.06, var(CROUCH, hip=(-7, 18.4, 0))), (.28, var(CROUCH, hip=(-8, 19.6, 0))), (.48, blend(CROUCH, STAND, .62)), (.68, STAND),
                came=0. if wide else 300., extra=lambda t: dict(fire=ramp(t, (.45, 0), (.68, 1.)), firm=.9 * wide, stream=0. if wide else ramp(t, (0, .5), (.12, 0)), fan_=ramp(t, (0, 0), (.1, .5), (.5, 0))))


CLIPS = {
    "idle": clip(1.5, 12, (0, STAND), (.75, BREATH), (1.5, STAND), extra=lambda t: dict(fire=1.), loop=True),
    "move": dict(f=stroll, long=.64, n=10, loop=True, way=108.),
    "windup": facing(windup, CAST, CAST_WIDE),
    "attack": facing(attack, THROW, THROW_WIDE),
    "crouch": clip(10 / 18, 10, (0, STAND), (.08, var(STAND, hip=(-1, 33, 0))), (.22, CROUCH), (.57, var(CROUCH, hip=(-11, 19.4, 0))),
                   extra=lambda t: dict(fire=ramp(t, (0, 1.), (.10, 0)), sway=swish(t), fan_=ramp(t, (.1, 0), (.25, .3)))),
    "pounce": facing(pounce, LEAP, LEAP_WIDE),
    "land": facing(land, None, None),
    "hit": clip(5 / 16, 5, (0, HIT), (.05, var(HIT, chest=(-27, 14, 0))), (.16, blend(HIT, STAND, .55)), (.3, STAND), lag=.3,
                extra=lambda t: dict(shut=t < .15, legs="skirt", fire=ramp(t, (.12, 0), (.3, .8)), fan_=ramp(t, (0, .5), (.3, 0)))),
    "death": clip(1., 12, (0, HIT), (.08, var(HIT, chest=(-27, 14, 0))), (.24, blend(HIT, knees, .7)), (.36, knees), (.58, blend(knees, LIE, .6)), (.72, LIE), (.92, var(LIE, hip=(-8, 10.6, 0))),
                  extra=lambda t: dict(shut=t < .12 or t > .4, legs="skirt", droop=ramp(t, (.15, 0), (.7, 1.)))),
}
