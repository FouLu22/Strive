"""Cat Girl, modelled after the approved concept sheet (alley fighter): teal wrap jacket, cream sash, baggy breeches over
wrapped shins, one slim tail, and two huge clawed paws as her weapon."""
import math

import numpy as np

import cat_head
import figure

TEAL = "0c1216", "151e22 233034 33464a 42585a 566c6b"
CREAM = "4c3024", "8c6448 b48c66 d4b086 ecd0a2 fae6c0"
WRAP = "4c3024", "8c6448 b48c66 d6b48c f0d6aa fcecca"
BROWN = "160c16", "1e1119 331e23 523533 65443f 78564e"
PAW = "22101a", "3a1e1c 5e3226 7e4430 9a5838 b4714a"
DARK = "22101a", "3a1e1c"
CLAW = "2c161c", "8c6444 c89c6c ecce98 fff0cc"
TAIL = "180a12", "26161c 34201f 462a29 583735 6c4a44"
SHOE = "220e14", "3e2020 5a302a 764236 925640 aa6c4c"


def pleat(wave, sharp=.72):
    """Cloth folds are hard: a dark furrow with a lit ridge beside it, and flat cloth between."""
    return -.32 * (wave > sharp) + .10 * (wave < -sharp)


def wedge(c, u, at, to, wide):
    """One fold: it starts broad at (angle, height) `at` and runs out to a point at `to`."""
    t = (u - at[1]) / (to[1] - at[1])
    return (t >= 0) & (t <= 1) & (np.abs(c - at[0] - (to[0] - at[0]) * t) < wide * (1 - t))


def leg_tone(u, b, s):
    """Folds that fall from the crotch and the hip, and gathers that rise from the cuff. c: 0 the inside of the leg, pi the outside."""
    c = np.arccos(np.cos(math.pi - b if s > 0 else b))
    dark = wedge(c, u, (.2, .02), (1.9, .56), .62) | wedge(c, u, (2.9, .16), (1.7, .66), .44)
    for x, top in ((.7, .62), (1.45, .70), (2.25, .58)):
        dark |= wedge(c, u, (x, .93), (x + .15, top), .36)
    return .16 - 1.15 * dark - 1.1 * ((u > .89) & (u < .95)) + .10 * (u >= .95)


def sleeve_tone(u, b):
    return pleat(np.sin(2 * b + 11 * u), .74) - .16 * (u > .80) * (np.sin(3 * b) > .3)


def chest_tone(h, x, front):
    under = -.20 * ((h > 12.2) & (h < 13.6) & (np.abs(x) < 5.6) & front)                    # the shadow under her bust
    pull = pleat(np.sin(1.1 * np.abs(x) + .9 * h), .86) * ((h < 12.6) | ~front)
    return under + pull


def shin_tone(u, b):
    return -.55 * (np.round(u * 12) % 4 < 2)                                    # turns of the wrapping


OUTFIT = dict(flat=dict(plum=.42, coat=.70, guard=.6), leg_n=40, leg_tone=leg_tone, sleeve_tone=sleeve_tone, chest_tone=chest_tone, shin_tone=shin_tone,
              neck="mandarin", sun=False, sleeve="half", guard=None, leg="baggy", shoe="slipper", skirt="short", tails=None, belt="sash", chest="qipao",
              hair=(cat_head.LINE, cat_head.HAIR), streak=(cat_head.LINE, cat_head.HAIR), tailstreak=False, sidelocks=False, soft=("fur",),
              cuff=.42, puff=[6.2, 6.8, 6.8, 6.9, 7.4, 4.2], cut=([0, 180], [5.4, 5.6]), flare=.45, belt_top=12, belt_out=1.5,
              ramp=dict(coat=TEAL, trim=CREAM, sash=CREAM, vio=TEAL, plum=BROWN, skirt=TEAL, boot=SHOE, leather=WRAP, under=CREAM, guard=TAIL, gold=CREAM,
                        hair=(cat_head.LINE, cat_head.HAIR), streak=(cat_head.LINE, cat_head.HAIR), fur=PAW, tip=CLAW, dark=DARK))
STILL = {"south": [(38, 8), (58, 8), (58, 40), (38, 40)], "south-east": [(38, 0), (62, 0), (62, 40), (42, 40)],
         "south-west": [(58, 0), (34, 0), (34, 40), (54, 40)], "north": [(34, 0), (62, 0), (60, 24), (36, 24)]}

figure.dress(OUTFIT, [], [], [], (0, -2.5, -4.6), cat_head.VIEWS, cat_head.KEEP, STILL, cat_head.EYES_SHUT, cat_head.IN_PAIN)
from clips import K, O, TAU, WALK, blend, knees, pose, quick, var  # noqa: E402
from solid import rot, unit  # noqa: E402

V = lambda *a: np.array(a, float)
HOOK = [(0, 0), (.12, -.22), (.32, -.46), (.58, -.60), (.84, -.54), (1.0, -.34), (.98, -.12), (.84, -.06)]       # her tail at rest: away from her, up


FACING = .80                                                             # the light on a flat shape that looks straight at us


def plate(scene, at, outline, high, name, mat, shade, soft=True):
    """One flat shape of the paw, drawn like a shape of her head: at(x, y, height) puts it in space, shade(x, y) is its light in 0..1."""
    import body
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


def paw(scene, s, wrist, way, see):
    """A furry gauntlet as on the concept sheet: a fluffy cuff worn over the wrist, a round back, four toes and slim curved claws.
    way: where the arm points. see: where we look from. The back of the paw is always turned to us, like her drawn head."""
    deep = 4. + 4. * abs(way @ see)                                      # it hides the hand inside, also when that points at us
    flat = way - see * (way @ see)
    way = unit(flat + V(0, -.25, 0) * (1 - np.linalg.norm(flat)))        # an arm that comes straight at us lets the paw hang a little
    side = np.cross(way, see) * s
    at = lambda x, y, z=0.: wrist + side * x + way * (y - .5) + see * (deep + z)
    lit = np.sign(side @ V(-see[2], 0, see[0]) * -1 or 1.)                # which side of the paw looks to the light
    name = f"paw{s}"

    def fur(x, y):
        """Lit from the upper left, in the shade of the cuff at the top, and parted into four toes at the bottom."""
        if y < 3. + .8 * math.sin(1.9 * x):
            return .24
        toe = min(abs(x - m) for m in (-5.7, -1.9, 1.9, 5.6))
        if 7.8 - .06 * abs(x) < y < 10. - .3 * abs(x) ** .5 and toe < 1.2:
            return .90                                                   # each knuckle catches the light
        if x * lit > 4.4 - .12 * y or y > 10.6:
            return .46
        return .90 if -4.8 < x * lit < .8 and 4.2 < y < 7.6 - .3 * x * lit else .70

    def groove(x, y):
        """Dark lines between the toes, and under the points of the cuff on both sides."""
        toes = any(abs(x - m - .06 * m * (y - 9)) < .62 and y > low for m, low in ((-3.8, 7.6), (0., 6.8), (3.8, 6.6)))
        under = 0 < y - (4.4 - .32 * abs(abs(x) - 3.6) * 1.6) < 1.1 and 1.9 < abs(x) < 6.2
        return "dark" if toes or under else "fur"

    def fluff(x, y):
        if x * lit > 4.6 or y > 1.6 + 1.2 * math.sin(1.9 * x + 1):
            return .46
        return .90 if y < -1. and x * lit < 2. else .70

    plate(scene, at, [(-4.6, -.5), (-6.9, 3.6), (-7.6, 7.6), (-6.8, 11.), (-4.6, 12.2), (-3.7, 11.6), (-1.9, 13.), (0, 12.2), (1.9, 12.8), (3.7, 11.4), (5.4, 11.4), (7.2, 9.6), (7.4, 6.6), (6.6, 3.4), (4.6, -.5)], 0., name, groove, fur)
    cuff = [(-3.4, -4.6), (-7.2, -4.8), (-6., -2.2), (-9.4, -1.), (-7.6, 1.), (-9.2, 4.2), (-5.6, 2.8), (-3.8, 5.), (-1.8, 2.8), (.4, 5.4), (2.2, 2.8), (4.2, 4.8), (5.8, 2.6), (9., 3.8),
            (7.4, .8), (9., -1.6), (6., -2.2), (6.8, -5.), (4.2, -3.8), (2.8, -6.4), (1., -4.4), (-.8, -6.8), (-2.2, -4.4)]
    plate(scene, at, cuff, .6, name, "fur", fluff, soft=False)
    for k, (x, y, long, curl) in enumerate(((-5.6, 9.6, 5.8, 1.7), (-1.9, 10.8, 6.6, 1.4), (1.9, 10.6, 6., 1.), (5.6, 8.4, 4.6, -1.))):
        t = np.linspace(0, 1, 9)
        mid = np.array([(x + curl * (q ** 1.8) * 1.3 - .5 * curl * math.sin(math.pi * q), y + 1. + long * q) for q in t])
        half = 1.3 * np.interp(t, [0, .2, .6, 1], [.8, 1, .72, .12])
        plate(scene, at, [*(mid - np.c_[half, 0 * half]), *(mid + np.c_[half, 0 * half])[::-1]], 2.8, f"claw{s}{k}", "tip",
              lambda u, v, x=x, y=y, long=long, curl=curl: .80 - .34 * ((u - x - curl * max(0., (v - y - 1) / long) ** 1.8 * .9) * lit > .45), soft=False)


def tail(scene, p, cloth, body, frame):
    root = scene.joints["hip"] + frame @ V(0, 1., -5.6)
    a = math.radians(76 - 52 * min(1., abs(math.sin(math.radians(p["yaw"])))))                # beside her from the front, behind her from the side
    wide = 1.14 if math.cos(math.radians(p["yaw"])) < -.7 else 1.                             # from behind it swings clear of her paw
    path = root + body.spline(wide * np.array([(-math.sin(a) * r, h, -math.cos(a) * r) for r, h in HOOK]) * 33, 34) @ frame.T
    path = cloth("cattail", path, flow=dict(late=9., pull=.22, most=1.2, wave=.14, beat=.10, ofs=0.))
    path[:, 1] = np.maximum(path[:, 1], 2.)
    u = np.linspace(0, 1, len(path))
    r = 1.6 * np.interp(u, [0, .3, .8, .96, 1], [1.4, 1.1, .92, .85, .3])
    scene.tube(path, r, r, V(.3, 1, .2), "tail", "guard", n=12)


def sash(scene, cloth, frame):
    """The knot and its two ends hang left of the middle."""
    knot = scene.joints["hip"] + frame @ V(3.4, 6.4, 7.6)
    scene.ball(knot, (2.5, 2.3, 1.6), frame, "knot", "sash", n=9)
    low = min(1., scene.joints["hip"][1] / 33.)                           # crouching, they lie across her lap
    for k, (x, long, wide, lean) in enumerate(((-.5, 14., 1.6, .0), (1.2, 19., 2.2, .12))):
        rest = np.array([knot + frame @ V(x + lean * q * long, -q * long * low, .5 + 2.2 * math.sin(1.5 * q)) for q in np.linspace(.08, 1, 12)])
        P = cloth(f"end{k}", rest, flow=dict(late=6., pull=.24, most=1.4, wave=.10, beat=.12, ofs=1.4 * k))
        w = wide * np.interp(np.linspace(0, 1, 12), [0, .25, 1], [.6, .9, 1.15])
        scene.tube(P, w, .55, frame[:, 0], f"end{k}", "sash", n=10, tone=lambda uu, a: -.30 * (np.abs(np.sin(a + .5 * uu)) > .80) * (uu > .2) * (np.cos(a) < .2) - .20 * (uu < .12))


# -- the slash: three claw marks that follow the real way of her paw --------------------------------------------------
MARKS = {1: [], -1: []}
SHINE = [(0xb4, 0x71, 0x4a), (0xec, 0xce, 0x98), (0xff, 0xfa, 0xe6)]


def trail(s, p, wrist, way, see):
    """Remembers where the paw was in the last ticks, as long as this paw is slashing."""
    if p.get("slash") != s:
        MARKS[s].clear()
        return
    MARKS[s].append(wrist + unit(way) * 12. + see * 5.)
    del MARKS[s][:-6]


def light(picture, scene, p, see, t):
    """Three pale bands side by side along the way of the paw, pointed at both ends. From behind they pass on her far side."""
    import body
    for s, past in MARKS.items():
        if len(past) < 3:
            continue
        P = np.array([see(q)[:2] for q in past], float)
        if np.linalg.norm(P[-1] - P[0]) < 14:
            continue
        u = np.linspace(0, 1, 70)
        away = math.cos(math.radians(p["yaw"])) < -.7
        behind = (picture[..., 3] > 0) & away
        if away:                                                         # an arc around the far side of her, from the raised paw to the other hip
            a = np.radians(15 - 200 * (t / .135 - .55 * (1 - u)))
            line = np.c_[picture.shape[1] / 2 - s * 42 * np.cos(a), picture.shape[0] * .47 + 25 * np.sin(a) + 9 * (t / .135 - .55 * (1 - u))]
        else:
            line = body.spline(P + np.arange(len(P))[:, None] * 1e-3, 70)
        go = np.gradient(line, axis=0)
        across = np.c_[-go[:, 1], go[:, 0]] / np.maximum(np.linalg.norm(go, axis=1), 1e-6)[:, None]
        out = np.sign(across[35] @ (line[35] - np.array([picture.shape[1] / 2, picture.shape[0] * .55]))) or 1.
        line = line + across * out * (0. if away else 3.) * np.sin(math.pi * u)[:, None]
        Y, X = np.mgrid[:picture.shape[0], :picture.shape[1]].astype(float)
        for k in range(3):
            band = line + across * ((k - 1) * 6. * (.45 + .55 * np.sin(math.pi * (.15 + .75 * u))))[:, None]
            half = .9 + 1.7 * np.sin(math.pi * u ** 1.4) ** .8
            gap = np.hypot(X[..., None] - band[:, 0], Y[..., None] - band[:, 1]) / half
            best = gap.min(-1)
            for level, c in zip((1., .74, .42), SHINE):
                on = (best < level) & ~behind
                picture[on, :3], picture[on, 3] = c, 255


def parts(scene, hc, p, cloth, body):
    frame = rot("y", p["pel"][1]) @ rot("x", p["pel"][0] * .5) @ rot("z", p["pel"][2])
    tail(scene, p, cloth, body, frame)
    sash(scene, cloth, frame)
    for s in (1, -1):
        wrist, way = scene.joints[f"hand{s}"], unit(scene.joints[f"palm{s}"] - scene.joints[f"hand{s}"])
        a = math.radians(p["yaw"])
        see = V(-math.sin(a), 0, math.cos(a))
        paw(scene, s, wrist, way, see)
        trail(s, p, wrist, way, see)


# -- movement ------------------------------------------------------------------------------------------------------
STAND = K((0, 37.8, 0), 1, (-.5, O, 9.4, 0, 20), (.5, O, 9.4, 0, 20), (1.6, -19.2, 10.8), (1.6, -19.2, 10.8), eR=(-1, -.3, -.5), eL=(1, -.3, -.5))
BREATH = var(STAND, hip=(0, 36.8, 0), chest=(2.8, 3, 1), aR=(2.4, -18.4, -11.4), aL=(1.2, -18.6, 11.4))
PROWL = K((-2, 24), 28, (-9, O, 11, 14, 32), (9, O, 11, 0, 24), (6, -15, 11), (14, -11, 6), twist=-14, eR=(-1, .3, -.6), eL=(1, .1, -.3), head=(3, -2, 0))
# first blow: the right paw goes up behind her and comes down across
WIND = K((-5, 30.5), -6, (-12, O, 9, 0, 34), (9, O, 8, 0, 8), (-9, 13, 13), (14, -8, 5), twist=-38, eR=(-1, .2, -.5), eL=(1, -.3, 0))
CUT = K((8, 28.5), 26, (-12, O + 2, 8, 30, 26), (18, O, 7, 0, 6), (19, 2, 2), (-8, -12, 10), twist=30, eR=(-1, .3, 0), eL=(1, .2, -.6), head=(2, -1, 0))
END = var(CUT, hip=(10, 27, 0), chest=(32, 46, 0), aR=(11, -15, 7))
# second blow: she is turned already, the left paw is up behind her
WIND2 = K((3, 30), 6, (-10, O, 8, 16, 26), (15, O, 8, 0, 12), (11, -13, 1), (-8, 14, 13), twist=42, eR=(-1, 0, 0), eL=(1, .2, -.5))
CUT2 = K((13, 28.5), 26, (22, O, 7, 0, 6), (-8, O + 2, 8, 34, 22), (-8, -12, 10), (19, 2, 2), twist=-32, eR=(-1, .2, -.6), eL=(1, .3, 0), head=(2, -1, 0))
END2 = var(CUT2, hip=(15, 27, 0), chest=(32, -48, 0), aL=(11, -15, -7))
# seen from the front or from behind the blows go from one side to the other
WIND_WIDE = var(WIND, aR=(-3, 14, -17), aL=(11, -10, 9))
CUT_WIDE = var(CUT, hip=(8, 31.5, 0), R=(-12, O, -9, 0, -30), aR=(16, 1, -10), aL=(-5, -11, 15))
END_WIDE = var(END, hip=(9, 30.5, 0), R=(-12, O, -9, 0, -30), aR=(9, -14, 11), aL=(-5, -11, 15))
WIND2_WIDE = var(WIND2, aL=(-3, 14, 17), aR=(9, -13, 2))
CUT2_WIDE = var(CUT2, hip=(12, 31.5, 0), L=(-8, O, 9, 0, 30), aL=(16, 1, 10), aR=(-5, -11, -15))
END2_WIDE = var(END2, hip=(13, 30.5, 0), L=(-8, O, 9, 0, 30), aL=(9, -14, -11), aR=(-5, -11, -15))
POISE = K((6, 28), 24, (-10, O, 9, 20, 28), (13, O, 9, 0, 14), (4, -4, 17), (15, -9, 7), twist=-22, eR=(-1, .3, -.4), eL=(1, 0, -.2), head=(2, -1, 0))
SPRING = K((-4, 42), 14, (8, 19, 7, -10, 12), (13, 24, 7, -14, 10), (15, -4, 10), (15, -4, 10), eR=(-1, -.2, 0), eL=(1, -.2, 0), head=(1, 0, 0))
HIT = K((-7, 34), -22, (-13, O, 7, 0, 24), (6, O, 7, 0, 8), (9, -9, 15), (10, -8, 15), twist=14, eR=(-1, -.4, -.5), eL=(1, -.4, -.5), head=(-2, -1.5, 0))
LIE = K((-8, 11.5), 80, (-26, O, 8, 84, 6), (-22, O, 9, 84, 8), (13, -7, 13), (10, -7, 16), roll=7, head=(3, -7, 0))


def ramp(t, *keys):
    """A value that goes evenly from key to key: (second, value)."""
    return float(np.interp(t, *zip(*keys)))


def spread(p, yaw):
    """Seen from the front or from behind a foot far back hides behind her trousers: there she stands wider, and less deep."""
    if abs(math.cos(math.radians(yaw))) > .7:
        middle = p["hip"][2] * .5
        p["ank"] = {s: (a[0] * 1.3 + s * 2.5, a[1], middle + (a[2] - middle) * .25, a[3] * .5, *a[4:]) for s, a in p["ank"].items()}
    else:
        far = 1 if math.sin(math.radians(yaw)) > 0 else -1                 # a paw raised on her far side has to come out from behind her head
        x, y, z = p["reach"][far]
        k = min(1., max(0., (y - 4) / 8)) * min(1., max(0., (4 - z) / 8))
        p["reach"] = {**p["reach"], far: (x * (1 - .6 * k), y - 2. * k, z - 9. * k)}
    return p


def clip(long, n, *keys, lag=.6, extra=lambda t: {}, **k):
    """Key poses at seconds, baked at 60 a second."""
    baked = quick(lag, *[(round(t * figure.TICK), q) for t, q in keys])

    def f(t, yaw):
        p, base, turn = baked.pose(min(baked.n - 1, int(round(t * figure.TICK))))
        p.update(extra(t))
        return spread(p, yaw), base, turn * (.4 if yaw == 180 else 1.)     # from behind she has one drawn head: she turns only as far as it holds
    return dict(f=f, long=long, n=n, **k)


def facing(make):
    """A clip, and with it the same clip for when she is seen from the front or from behind."""
    return dict(make(False), wide=make(True))


def stalk(t, yaw):
    """Low and soft, like a cat behind a bird: the paws reach out in turn with the opposite foot."""
    f = t / .56
    b, s, late, feet = math.cos(2 * TAU * (f - .10)), math.cos(TAU * (f - .02)), math.cos(TAU * (f - .10)), {}
    for e, o in ((-1, 0.), (1, .5)):
        x, y, tip = WALK(f + o)
        feet[e] = (e * 5.4, y, x - 2, tip, 12 * e)
    lift = 5.5 if abs(math.cos(math.radians(yaw))) > .7 else 2.6
    reach = {e: (e * (9.5 - 1.5 * e * late), -13. + lift * (.35 + e * late), 7. + 8. * e * late) for e in (1, -1)}
    return (spread(pose(hip=(-1.4 * math.cos(TAU * (f - .18)), 30.4 - 1.7 * b, 0), pel=(12, 9 * s, 3 * s), chest=(25 + b, -11 * late, -2 * s), ank=feet, knee={1: 8, -1: -8}, reach=reach,
                 pole={e: (e, .1, -.5) for e in (1, -1)}, grip={1: 0., -1: 0.}, head=(0, -1.6 - .3 * b, 3.), phase=f, gust=.6, wind=.1), yaw), np.zeros(3), 0.)


def fallen(wide):
    """Falling towards us she turns to her side, or there would be only a head with two paws."""
    return var(LIE, turn=(52,), head=(3, -10, 0)) if wide else var(LIE, head=(3, -9, 0))


def windup(wide):
    q = WIND_WIDE if wide else WIND
    return clip(.35, 7, (0, blend(STAND, PROWL, .6)), (.07, var(PROWL, hip=(0, 27, 0))), (.21, q), (.35, var(q, hip=(-6, 29.6, 0), chest=(-8, -42, 0))))


def attack(wide):
    start = 0. if wide else .03                                          # from the side the marks begin once the paw has passed her face
    a, c, e = (WIND_WIDE, CUT_WIDE, END_WIDE) if wide else (WIND, CUT, END)
    return clip(.2, 6, (0, blend(a, c, .08)), (.05, c), (.10, e), (.20, var(e, hip=(e["hip"][0] + .6, e["hip"][1] - .5, 0))), lag=.2, way=340., extra=lambda t: dict(slash=-1 if start <= t < .14 else 0))


def windup2(wide):
    e, q = (END_WIDE, WIND2_WIDE) if wide else (END, WIND2)
    return clip(.22, 5, (0, var(e, hip=(6, e["hip"][1] + .5, 0))), (.13, q), (.22, var(q, hip=(2, 29.4, 0), chest=(4, 46, 0))), lag=.4)


def attack2(wide):
    start = 0. if wide else .03
    a, c, e = (WIND2_WIDE, CUT2_WIDE, END2_WIDE) if wide else (WIND2, CUT2, END2)
    return clip(.2, 6, (0, blend(a, c, .08)), (.05, c), (.10, e), (.20, var(e, hip=(e["hip"][0] + .4, e["hip"][1] - .5, 0))), lag=.2, way=340., extra=lambda t: dict(slash=1 if start <= t < .14 else 0))


CLIPS = {
    "idle": clip(1.5, 12, (0, STAND), (.75, BREATH), (1.5, STAND), lag=1., loop=True),
    "move": dict(f=stalk, long=.56, n=10, loop=True, way=124.),
    "feint": clip(.25, 5, (0, PROWL), (.09, POISE), (.14, POISE), (.25, PROWL), lag=.3, way=60.),
    "windup": facing(windup),
    "attack": facing(attack),
    "windup2": facing(windup2),
    "attack2": facing(attack2),
    "hop": clip(.3, 6, (0, var(PROWL, hip=(4, 26, 0))), (.05, var(PROWL, hip=(1, 34, 0), R=(-9, O + 3, -11, 34, -24), aL=(15, -7, 8), aR=(12, -9, -11))), (.13, SPRING), (.20, var(SPRING, hip=(-4, 37, 0), R=(-7, 12, -9, 6, -16), L=(8, 12, 9, -8, 14))), (.25, blend(SPRING, PROWL, .5, hip=(-3, 31, 0), R=(-9, O, -11, 14, -24), L=(9, O, 11, 0, 20))), (.30, var(PROWL, hip=(-2, 27, 0))),
                lag=.3, way=-50.),
    "rest": clip(.6, 9, (0, var(PROWL, hip=(-2, 26, 0))), (.10, var(PROWL, hip=(-4, 20.4, 0))), (.24, var(PROWL, hip=(-3, 21.6, 0))), (.44, blend(PROWL, STAND, .65)), (.60, STAND), came=-50.),
    "hit": clip(5 / 16, 5, (0, HIT), (.05, var(HIT, chest=(-27, 14, 0))), (.16, blend(HIT, STAND, .55)), (.3, STAND), lag=.3, extra=lambda t: dict(shut=2 * (t < .15))),
    "death": facing(lambda wide: clip(1., 12, (0, HIT), (.08, var(HIT, chest=(-27, 14, 0))), (.24, blend(HIT, knees, .7)), (.36, knees), (.58, blend(knees, fallen(wide), .6)), (.72, fallen(wide)), (.92, var(fallen(wide), hip=(-8, 11, 0))),
                  extra=lambda t: dict(shut=2 if t < .36 else 1))),
}
