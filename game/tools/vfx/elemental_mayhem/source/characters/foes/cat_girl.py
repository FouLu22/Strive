"""Cat Girl, modelled after the approved concept sheet (alley fighter): teal wrap jacket, cream sash, baggy breeches over
wrapped shins, one slim tail, and two huge clawed paws as her weapon."""
import math

import numpy as np

import cat_head
import figure

TEAL = "0c1216", "151e22 233034 33464a 42585a 566c6b"
CREAM = "4c3024", "8c6448 b48c66 d4b086 ecd0a2 fae6c0"
WRAP = "4c3024", "8c6448 b48c66 d6b48c f0d6aa fcecca"
BROWN = "160c16", "20131c 38232a 4e3233 593b3a 6a4a46"
PAW = "22101a", "3a1e1e 64362a 8c4c34 aa6442 c4825a"
CLAW = "3a1e20", "8c6850 c8a47c f0d8a8 fff2d0"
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
    return -.62 * dark - .80 * ((u > .89) & (u < .95)) + .10 * (u >= .95)


def sleeve_tone(u, b):
    return pleat(np.sin(2 * b + 11 * u), .74) - .16 * (u > .80) * (np.sin(3 * b) > .3)


def chest_tone(h, x, front):
    under = -.20 * ((h > 12.2) & (h < 13.6) & (np.abs(x) < 5.6) & front)                    # the shadow under her bust
    pull = pleat(np.sin(1.1 * np.abs(x) + .9 * h), .86) * ((h < 12.6) | ~front)
    return under + pull


def shin_tone(u, b):
    return -.55 * (np.round(u * 12) % 4 < 2)                                    # turns of the wrapping


OUTFIT = dict(flat=dict(plum=.42, coat=.70, fur=.62, guard=.6), leg_n=40, leg_tone=leg_tone, sleeve_tone=sleeve_tone, chest_tone=chest_tone, shin_tone=shin_tone,
              neck="mandarin", sun=False, sleeve="half", guard=None, leg="baggy", shoe="slipper", skirt="short", tails=None, belt="sash", chest="qipao",
              hair=(cat_head.LINE, cat_head.HAIR), streak=(cat_head.LINE, cat_head.HAIR), tailstreak=False, sidelocks=False, soft=("fur",),
              cuff=.42, puff=[6.2, 6.8, 6.8, 6.9, 7.4, 4.2], cut=([0, 180], [5.4, 5.6]), flare=.45, belt_top=12, belt_out=1.5,
              ramp=dict(coat=TEAL, trim=CREAM, sash=CREAM, vio=TEAL, plum=BROWN, skirt=TEAL, boot=SHOE, leather=WRAP, under=CREAM, guard=TAIL, gold=CREAM,
                        hair=(cat_head.LINE, cat_head.HAIR), streak=(cat_head.LINE, cat_head.HAIR), fur=PAW, tip=CLAW))
STILL = {"south": [(38, 8), (58, 8), (58, 40), (38, 40)], "south-east": [(38, 0), (62, 0), (62, 40), (42, 40)],
         "south-west": [(58, 0), (34, 0), (34, 40), (54, 40)], "north": [(34, 0), (62, 0), (60, 24), (36, 24)]}

figure.dress(OUTFIT, [], [], [], (0, -2.5, -4.6), cat_head.VIEWS, cat_head.KEEP, STILL, cat_head.EYES_SHUT)
from clips import K, O, quick, var  # noqa: E402
from solid import rot, unit  # noqa: E402

V = lambda *a: np.array(a, float)
HOOK = [(0, 0), (.12, -.22), (.32, -.46), (.58, -.60), (.84, -.54), (1.0, -.34), (.98, -.12), (.84, -.06)]       # her tail at rest: away from her, up


def paw(scene, s, wrist, way, back):
    """A gauntlet: a closed ruff of fur points round the wrist, a broad back, four round knuckles, each with a long curved claw.
    way: where the arm points. back: where the back of the hand looks."""
    BIG = 1.2
    back = unit(back - way * (back @ way))
    side = np.cross(way, back)
    name = f"paw{s}"
    at = lambda along, across=0., out=0.: wrist + (way * (along - 1.) + side * across + back * out) * BIG
    u = np.linspace(0, 1, 14)
    scene.tube([at(q) for q in np.linspace(-.5, 8.4, 14)], BIG * np.interp(u, [0, .2, .6, .9, 1], [4.6, 5.8, 6.3, 5.8, 3.]),
               BIG * np.interp(u, [0, .2, .6, .9, 1], [4.2, 4.8, 4.8, 3.6, 2.]), side, name, "fur", n=24, tone=lambda uu, a: -.05 - .55 * (uu > .66))
    for k in range(9):                                                    # the ruff, overlapping the bare wrist
        a = math.pi * (k + .5) / 5
        d = side * math.cos(a) + back * math.sin(a) * .8
        root, m = at(3.4) + d * 4.9 * BIG, np.linspace(0, 1, 7)
        path = [root + d * (2.4 * q * q + .8 * math.sin(math.pi * q)) - way * (6. + 1.8 * (k % 2)) * q for q in m]
        shape = BIG * np.interp(m, [0, .3, .7, 1], [.9, 1, .60, .05])
        scene.tube(path, 2.1 * shape, 1.2 * shape, np.cross(d, way), f"ruff{s}", "fur", n=8, tone=lambda uu, b, k=k: .13 * (k % 2) - .02 - .30 * (uu < .16))
    for k, x in enumerate((-5.6, -1.9, 1.9, 5.6)):
        low = 7.4 - .055 * x * x
        scene.ball(at(low, x, 2.), (1.75, 3.5, 3.2), np.stack([side, way, back], 1), f"toe{s}{k}", "fur", n=12, tone=lambda e, a: .16 + 0 * e)
        m = np.linspace(0, 1, 9)
        path = [at(low + 2. + (6.6 - .06 * x * x) * q, x * (1. - .10 * q * q), 3.6 + 1.7 * math.sin(2.4 * q) - 4.4 * q * q) for q in m]
        shape = 1.5 * np.interp(m, [0, .3, .65, 1], [.9, 1, .66, .10])
        scene.tube(path, shape, shape, side, f"claw{s}{k}", "tip", n=8, tone=lambda uu, b: .18 - .30 * (uu < .12))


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
    for k, (x, long, wide, lean) in enumerate(((-.5, 14., 1.6, .0), (1.2, 19., 2.2, .12))):
        rest = np.array([knot + frame @ V(x + lean * q * long, -q * long, .5 + 2.2 * math.sin(1.5 * q)) for q in np.linspace(.08, 1, 12)])
        P = cloth(f"end{k}", rest, flow=dict(late=6., pull=.24, most=1.4, wave=.10, beat=.12, ofs=1.4 * k))
        w = wide * np.interp(np.linspace(0, 1, 12), [0, .25, 1], [.6, .9, 1.15])
        scene.tube(P, w, .55, frame[:, 0], f"end{k}", "sash", n=10, tone=lambda uu, a: -.30 * (np.abs(np.sin(a + .5 * uu)) > .80) * (uu > .2) * (np.cos(a) < .2) - .20 * (uu < .12))


def parts(scene, hc, p, cloth, body):
    frame = rot("y", p["pel"][1]) @ rot("x", p["pel"][0] * .5) @ rot("z", p["pel"][2])
    tail(scene, p, cloth, body, frame)
    sash(scene, cloth, frame)
    for s in (1, -1):
        wrist, way = scene.joints[f"hand{s}"], unit(scene.joints[f"palm{s}"] - scene.joints[f"hand{s}"])
        see = math.radians(p["yaw"])
        paw(scene, s, wrist, way, V(-math.sin(see) + .3 * s, .25, math.cos(see)))             # the back of the paw is always turned to us, so all four claws count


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
