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

figure.dress(OUTFIT, [], [], [], (0, -2.5, -4.6), cat_head.VIEWS, cat_head.KEEP, STILL, cat_head.EYES_SHUT)
from clips import K, O, quick, var  # noqa: E402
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
    flat = way - see * (way @ see)
    way = unit(flat + V(0, -.25, 0) * (1 - np.linalg.norm(flat)))        # an arm that comes straight at us lets the paw hang a little
    side = np.cross(way, see) * s
    at = lambda x, y, z=0.: wrist + side * x + way * (y - .5) + see * (4. + z)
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


def parts(scene, hc, p, cloth, body):
    frame = rot("y", p["pel"][1]) @ rot("x", p["pel"][0] * .5) @ rot("z", p["pel"][2])
    tail(scene, p, cloth, body, frame)
    sash(scene, cloth, frame)
    for s in (1, -1):
        wrist, way = scene.joints[f"hand{s}"], unit(scene.joints[f"palm{s}"] - scene.joints[f"hand{s}"])
        a = math.radians(p["yaw"])
        paw(scene, s, wrist, way, V(-math.sin(a), 0, math.cos(a)))


def light(picture, scene, p, cam, t):
    """Nothing shines on her."""


STAND = K((0, 37.8, 0), 1, (-.5, O, 9.4, 0, 20), (.5, O, 9.4, 0, 20), (1.6, -19.2, 10.8), (1.6, -19.2, 10.8), eR=(-1, -.3, -.5), eL=(1, -.3, -.5))
BREATH = var(STAND, hip=(0, 37., 0), chest=(2.4, 0, 0), aR=(1.8, -18.8, -11.2), aL=(1.8, -18.8, 11.2))
_IDLE = quick(1., (0, STAND), (36, BREATH), (72, STAND))
PROWL = K((-2, 20), 30, (-4, O, 19, 14, 42), (6, O, 19, 0, 34), (-17, 7, 11), (15, -15.5, 3), twist=-16, eR=(-.6, .6, -1), eL=(1, .1, -.3), head=(3, -2, 0))
PROWL_WIDE = var(PROWL, aR=(-3, 8, -20.5), aL=(12, -14, -5), L=(4, O, 22, 0, 40))
PROWL_BACK = var(PROWL, aR=(-3, 8, -20.5), aL=(17, -13, 1))
_PROWL, _PROWL_BACK, _PROWL_WIDE = (quick(1., (0, q), (4, q)) for q in (PROWL, PROWL_BACK, PROWL_WIDE))
CLIPS = {"idle": dict(f=lambda t, yaw: _IDLE.pose(int(t * 48) % 72), long=1.5, n=12, loop=True),
         "prowl": dict(f=lambda t, yaw: _PROWL.pose(2), long=1.5, n=2, wide=dict(f=lambda t, yaw: (_PROWL_BACK if yaw == 180 else _PROWL_WIDE).pose(2), long=1.5, n=2))}
