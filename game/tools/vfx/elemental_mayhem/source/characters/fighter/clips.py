"""What the martial artist does in the arena. One picture of a strike is one tick of the game (1/60 s).

A clip is a function of the picture number that returns (pose, base, turn): the pose of engine/body.py, where she stands
from the middle of the cell (side, 0, forward) and how far she has turned. `way` is how fast she travels, in pixels per picture.
It is never drawn, because the game moves her, but her hair and clothes feel it."""
import math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / 'engine'))
import options                                                                            # sets up the paths and the threads first
import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
import motion
from body import FORE, UP, pose
from motion import FIELDS, K, Track, blend
from solid import unit

O = 6.                                                                                    # ankle height when the foot stands
TAU = 2 * math.pi


# ---- walking and running -----------------------------------------------------------------------------------------
class Gait:
    """One leg of a stride. While the foot stands it goes back exactly as fast as the ground; it rolls over its toes and swings through."""
    def __init__(s, front, back, stance, tip, swing):
        s.front, s.back, s.stance, s.tip = front, back, stance, tip; s.cycle = (front - back) / stance; x, y, t = s.ground(stance)
        k = [(stance, x, y, t)] + swing + [(1., front, O, -7.)]; f = lambda i, a, b: CubicSpline([q[0] for q in k], [q[i] for q in k], bc_type=((1, a), (1, b)))
        s.x, s.y, s.t = f(1, -s.cycle * .5, -s.cycle * .5), f(2, 30., -20.), f(3, 200., 40.)

    def ground(s, f):
        t = f / s.stance; u = max(0., (t - .42) / .58); a = s.tip * u ** 1.25; r = math.radians(a); x = s.front + (s.back - s.front) * t
        if a < 4: return x, O, -7 + 7 * min(1., t / .2)
        return x + 8.4 - (8.4 * math.cos(r) - 7.2 * math.sin(r)), O - 7.2 + 8.4 * math.sin(r) + 7.2 * math.cos(r), a

    def __call__(s, f):
        f %= 1
        return s.ground(f) if f < s.stance else (float(s.x(f)), max(O, float(s.y(f))), float(s.t(f)))


RUN = Gait(19., -26., .3, 54, [(.36, -22.6, 17., 76.), (.43, -23.6, 19.4, 82.), (.50, -18.8, 20., 84.), (.58, -8., 19.6, 76.), (.66, 4.6, 18.4, 50.), (.75, 15.4, 16., 14.), (.83, 20.8, 13.2, -12.), (.92, 22., 9.2, -14.)])
WALK = Gait(16., -22.5, .37, 56, [(.43, -25.5, 14.5, 74.), (.52, -20., 18.5, 82.), (.62, -5., 17.5, 62.), (.72, 9., 13.5, 26.), (.84, 18.5, 10., -4.), (.93, 19.5, 7.8, -9.)])
# hair and sash go to one side each when she runs toward or away from the viewer: straight back they would be hidden or a lump
AIM = {0: (1., .12, -.8), 45: (.1, .16, -1), 315: (-.1, .16, -1), 180: (.22, -.6, -1), 135: (0, -.22, -1), 225: (0, -.22, -1)}
VEIL = {0: (-1., .15, -.8), 180: (-.5, -.3, -1), 135: (.2, .1, -1), 225: (-.2, .1, -1)}


def streaming(yaw, wind): a = AIM.get(yaw, (0, .10, -1)); return dict(wind=wind, aim=a, scarf=VEIL.get(yaw, a), fan=1., away=.6)


def arms(directions):
    """From two directions of each arm to where the hands are, so that every pose can be blended with every other."""
    reach, pole = {}, {}
    for s, (a, b) in directions.items(): a, b = unit(a), unit(b); reach[s] = tuple(a * UP + b * FORE); pole[s] = tuple(a - unit(a + b) * (a @ unit(a + b)) + 1e-3 * np.array([s, -1, -1]))
    return dict(reach=reach, pole=pole)


def run(f, yaw, low=1.):
    """The ninja run: chest far forward, both arms relaxed behind her. `low` 1 is the sprint, less is the first strides."""
    b = lambda late: math.cos(2 * TAU * (f - .11 - late)); s, c = math.cos(TAU * f), math.cos(TAU * (f - .15)); an = {}
    for e, o in ((-1, 0.), (1, .5)): x, y, t = RUN(f + o); an[e] = (e * 3.6, y + .2, x - 1.5, t, 4 * e)
    back = {e: ((.58 * e, -.34 - .05 * b(.1), -1), (.30 * e, -.14 - .08 * b(.16) + .04 * e * s, -1)) for e in (1, -1)}
    return pose(hip=(-.9 * c, 36.4 - 1.3 * b(0), 0), pel=(34 * low, 9 * s, 3 * c), chest=(56 * low + 1.5 * b(.05), -6 * s, -2 * c), ank=an, knee={1: 4, -1: -4}, **arms(back), grip={1: 1., -1: 1.}, head=(0, -4.6 * low - .5 * b(.06), 4.5 * low), phase=f, gust=.8, **streaming(yaw, 1.))


def walk(f, yaw):
    """At her pace a walk would patter, so she jogs lightly: longer steps and fewer of them, a moment with both feet in the air, bent elbows, a soft upright back."""
    b = lambda late=0.: math.cos(2 * TAU * (f - .12 - late)); s = lambda late=0.: math.cos(TAU * (f - late)); an = {}      # b: 1 is lowest. s: 1 the right foot is in front
    for e, o in ((-1, 0.), (1, .5)): x, y, t = WALK(f + o); an[e] = (e * 3.6, y, x, t, 4 * e)
    over = math.cos(TAU * (f - .16)); sw = s(.06)
    swing = {e: (e * (5.4 - 1.8 * e * sw), -14. + 3.4 * e * sw, .5 + e * 13. * sw) for e in (1, -1)}
    return pose(hip=(-1. * over, 35.8 - 2.3 * b(), 0), pel=(9, 11 * s(.02), -3 * over), chest=(17 + 1.6 * b(.05), -10 * s(.05), 1.6 * over), ank=an, knee={1: 3, -1: -3}, reach=swing, pole={e: (e * .55, -.55, -1.) for e in (1, -1)}, grip={1: .45, -1: .45}, head=(0, -1.6 - .5 * b(.07), 1.6), phase=f, gust=.7, wind=.35, aim=AIM.get(yaw, (0, .1, -1)), scarf=VEIL.get(yaw, (0, .1, -1)))


# ---- everything that is drawn from key poses -----------------------------------------------------------------------
def quick(lag, *keys, hits=()):
    """A Track whose arms and chest follow after `lag` of their usual delay: blows in a game are faster than in a film.
    hits: (time, pose, how long she stays, power, bows). A blow speeds up until it lands and then stops dead. It lands one picture before the tick that hurts, so that the arm, which comes last, is there in time."""
    t = Track({k: v * lag for k, v in motion.LAG.items()})
    for k in sorted([*keys, *hits], key=lambda q: q[0]): t.hit(k[0], k[1], *k[2:]) if len(k) > 2 else t.at(*k)
    return t.bake()


var = lambda q, **k: blend(q, q, 0, **k)
stand = K((0, 38), 1, (-1, O, 8.5, 0, 14), (1, O, 8.5, 0, 14), (1, -21.5, 6), (1, -21.5, 6), gR=.6, gL=.6)
breath = var(stand, hip=(0, 37.4, 0), chest=(2.2, 0, 0), aR=(1.4, -21.2, -6.2), aL=(1.4, -21.2, 6.2))
# her fighting stance: side on, the left hand open in front, the right fist at her ribs
guard = K((-1, 35.2), 3, (-12, O, 6, 0, 32), (11, O, 5), (6, -11, 1), (15, -4, -1.6), twist=-27, gL=2., gR=0.)
guardb = var(guard, hip=(-1.8, 33.4, .5), chest=(6.6, -31, 0), aL=(14.2, -6.2, -2.4), aR=(6.2, -9.8, -1.8))
guardc = var(guardb, hip=(-1.7, 33.7, .4), chest=(5.8, -30, 0), aL=(14.1, -6.9, -2.6), aR=(6.4, -9.3, -2))      # the hands still sink when the hips already rise

load = K((-6, 32.5), -5, (-12, O, 6, 0, 32), (11, O, 5), (4, -11, 2), (4, -7, 0), twist=21, gL=2., gR=0)
jab = K((11, 30.4), 25, (-14, O + 3.5, 6, 38, 24), (25, O, 5), (-10, -12, 5), (22.4, -1.5, -3), twist=-50, gL=2., gR=0, head=(2, 0, 0))
coil = K((0, 31.4), 8, (-12, O + .5, 6, 8, 32), (15, O, 5), (-3, -10, 4), (11, -6, 0), twist=-54, gR=0, gL=0)
cross = K((16, 28), 35, (-15, O + 6, 6, 52, 16), (30, O, 5), (22.4, -1., 4), (-6, -11, 5), twist=56, gR=0, gL=1., head=(3, 0, 0))
# the turn: she stands on the ball of her left foot and comes round on it; first her back, then the heel
B = (4.5, 11.)
def spin(turn, hip, lean, R, aR, aL, roll=0., twist=0., up=0., **k): return K(hip, lean, R, (0, O + .05 * up, 0, up, 0), aR, aL, twist=twist, roll=roll, turn=turn, base=B, **k)
turn0 = spin(-20, (-5, 32.5, -2), 14, (-24, O + 5, 8, 48, 10), (10, -8, 0), (4, -9, 2), twist=20, up=3)
turn1 = spin(-100, (-2, 35, -2), 6, (-14, 17, 9, 40, 0), (6, -8, -1), (8, -7, 0), twist=-20, up=12)
turn2 = spin(-195, (-1, 36.5, -1), 4, (4, 25, 9, 20, 0), (6, -8, 0), (7, -8, 0), twist=-35, up=14)
turn3 = spin(-285, (-1, 37, -2), -10, (10, 32, 13, -10, 0), (0, -11, 5), (12, -4, 0), twist=-30, up=14, roll=6)
cham = spin(-338, (-4, 36., -2), -14, (13, 27, 7, 22, 0), (4, -10, 6), (11, -4, 1), twist=-22, up=12, gR=1.)      # the turn is over first: knee high, foot at the hip, then the heel goes straight out
kick = spin(-354, (0, 37.6, -2), -40, (32, 48, 7, -58, 0), (-17, -7, -4), (12, -3, 2), twist=10, up=10, gL=0., gR=1., head=(1.5, 0, 0), pel=(-24, 6, 0))
kick2 = spin(-362, (-.4, 37.2, -2), -34, (30.5, 45, 5, -56, 0), (-15, -9, -4), (12, -4, 2), twist=16, up=8, gR=1., head=(1.5, 0, 0), pel=(-20, 6, 0))
back = spin(-360, (-1, 35, -1), -6, (11, 24, 6, -5, 0), (-6, -13, 5), (13, -5, 1), twist=4, up=4, gR=.6)
guard360 = var(guard, turn=(-360.,))

READY = quick(0., (0, guard), (12, guardb), (17, guardc), (32, guard))
# Each blow winds up where it can be seen, snaps out in three pictures and then stays out: that held picture is the hit.
jabout = var(jab, hip=(12, 29.9, 0), chest=(27, -52, 0))
JAB = quick(.4, (0, blend(guard, load, .55)), (3.4, load), (14, jabout), (21, blend(jab, guard, .7)), (27, guard), hits=[(6.2, jab, 4.4, 2.)])
CROSS = quick(.4, (0, blend(jab, coil, .5)), (4., coil), (5., var(coil, hip=(-1.4, 30.6, 0), chest=(7, -59, 0))), (17, var(cross, hip=(17, 27.6, 0), chest=(37, 59, 0))), (25, blend(cross, guard, .65, R=(-9, 9, -6, 20, -30))), (31, guard), hits=[(8.2, cross, 5, 2.2)])
KICK = quick(.45, (0, turn0), (5, turn1), (9.6, turn2), (13, turn3), (15.4, cham), (30, kick2), (36, back), (43, guard360), (47, guard360), hits=[(18.2, kick, 7, 2.)])


def glance(i, yaw):
    """In the spin her eyes stay on the enemy while her body turns away, then the head comes round first."""
    return float(np.interp(i, [0, 3.5, 6, 9, 11.5, 15, 19], [0, 26, 44, -48, -54, -22, 0]))


low = K((2, 24), 40, (-14, O + 3, 5, 45, 10), (15, O, 5), (-10, -16, 6), (-10, -16, 6), gR=1., gL=1., head=(3, -2, 0))
dive = K((12, 25), 58, (-26, O + 9, 5, 70, 6), (25, O + 5, 5, 12, 4), (-19, -9, 7), (-19, -9, 7), gR=1., gL=1., head=(5, -4, 0))
reach = K((4, 21), 22, (-22, O + 2, 6, 66, 8), (23, O + 1, 6, -14, 6), (-14, -12, 9), (10, -14, 7), twist=-12, gR=1., gL=1., head=(2, -1, 0))
ride = K((1, 20), -4, (-19, O + 1, 7, 62, 10), (22, O, 6, 0, 8), (-9, -15, 9), (13, -8, 5), twist=-22, gR=1., gL=1.)
DASH = quick(.4, (0, blend(stand, low, .6)), (1, low), (3, dive), (9, dive), (11, reach), (14, ride), (20, blend(ride, guard, .25)), (25, blend(ride, guard, .8)), (30, blend(guard, stand, .4)), (32, stand))

# a hit starts with its strongest picture: thrown back, both arms flung off her body, toes up, eyes shut. The rest is the way home, slower and slower
hit = K((-9, 32.6), -46, (-15, O, 6, 0, 28), (11, O + 5, 6, -26, 8), (-13, -12, 12), (18, 9, 8), twist=26, pel=(-17, 0, 0), gR=1., gL=1., head=(-2.6, .4, 0))
caught = K((-8, 32), 3, (-15, O, 6, 0, 28), (11, O, 5), (5, -13, 5), (12, -9, 2), twist=-14, gL=1.5, gR=.6, head=(-.6, 0, 0))
HURT = quick(.3, (0, hit), (4, var(hit, hip=(-11.4, 32, 0), chest=(-49, 30, 0), aR=(-11, -14, 13), aL=(17.4, 11, 8))), (10, caught), (16, blend(caught, guard, .8)))
def thrown(i, yaw):
    """The hit throws her head round, always to the side where her face can be seen."""
    return float(np.interp(i, [0, 5, 8, 12], [36, 32, 28, 0])) * (1 if yaw >= 180 else -1)


knees = K((-3, 19), 18, (-14, O + 1, 7, 74, 6), (9, O, 7, 10, 8), (6, -20, 6), (8, -19, 6), gR=1., gL=1., head=(2, -2, 0))
down = K((-6, 14.5), 62, (-24, O + 1, 7, 80, 6), (-20, O + 1, 8, 80, 8), (12, -17, 3), (13, -17, 3), gR=1., gL=1., head=(5, -8, 0))
DEATH = quick(.7, (0, blend(stand, hit, .7)), (4, hit), (12, blend(hit, knees, .7)), (18, knees), (27, blend(knees, down, .55)), (34, down), (46, var(down, chest=(65, 0, 0), hip=(-6, 14, 0))))
RISE = quick(.7, (0, down), (5, var(down, chest=(56, 0, 0))), (12, knees), (18, blend(knees, stand, .7)), (24, stand))

push = K((7, 32.5), 17, (-12, O + 2, 6, 26, 24), (15, O, 5), (-7, -12, 5), (22, 0, 0), twist=-34, gL=1., gR=1., head=(1.5, 0, 0))      # the open palm sends it
FORWARD = quick(.3, (0, blend(guard, push, .4)), (2, push), (11, var(push, hip=(7.6, 32.2, 0))), (15, blend(push, stand, .55)), (20, stand))
sky = K((0, 37.5), -8, (-7, O, 8, 0, 18), (7, O, 7, 0, 12), (5, 19, 8), (7, 19, 8), gR=1., gL=1., head=(-1, 1, 0))
AREA = quick(.4, (0, blend(stand, sky, .3, hip=(0, 34, 0))), (3, sky), (10, var(sky, hip=(0, 38, 0))), (15, blend(sky, stand, .55, aR=(9, -5, -16), aL=(9, -5, 16))), (23, stand))
sign = K((0, 36.4), 1, (-6, O, 7, 0, 22), (6, O, 6, 0, 8), (0, -18, 6), (14, 4, 1), twist=-12, gL=2., gR=.6, eL=(.6, -1, .1))      # two fingers up: she gathers an element
signb = var(sign, hip=(0, 35.8, 0), aL=(13.6, 4.7, 1))
RAISE = quick(.4, (0, blend(stand, sign, .15)), (3, blend(stand, sign, .5, hip=(0, 35.2, 0))), (7, sign), (10, sign))
QUEUE = quick(.4, (0, sign), (3, var(sign, aL=(17, -5, 3), hip=(1, 35, 0), chest=(6, -20, 0))), (6, var(sign, aL=(14, 6, 0))), (11, sign))
CHARGE = quick(.6, (0, sign), (24, signb), (48, sign))
HOLD = quick(.4, (0, push), (4, var(push, hip=(6.6, 32.3, 0), aL=(21.4, 0, 0))), (8, push))
SHOCK = quick(.2, *[(2 * k, var(hit, hip=(-3 + (-1) ** k, 33, .8 * (-1) ** k), chest=(-8 + 5 * (-1) ** k, 10 * (-1) ** k, 0))) for k in range(8)], (16, stand))
IDLE = quick(1., (0, stand), (40, breath), (96, stand))


def track(t):
    n = t.n - 1
    def f(i, yaw):
        a = int(min(i, n)); b = min(a + 1, n); u = min(i, n) - a; p, base, turn = t.pose(a)
        if u > 1e-6: q, base2, turn2 = t.pose(b); p, base, turn = mix(p, q, u), base * (1 - u) + base2 * u, turn * (1 - u) + turn2 * u
        return p, base, turn
    return f


def mix(a, b, t):
    """Between two poses. Each number goes straight from one to the other."""
    if isinstance(a, dict): return {k: mix(a[k], b[k], t) if k in a and k in b else a.get(k, b.get(k)) for k in {**a, **b}}
    if isinstance(a, (tuple, list, np.ndarray)): return tuple(mix(x, y, t) for x, y in zip(a, b))
    return a + (b - a) * t


NONE = np.zeros(3)
still = lambda i=0: STAND_POSE
STAND_POSE = IDLE.pose(0)[0]; BRACE = DASH.pose(14)[0]


def change(a, b, times):
    """A short clip between two poses or strides; `times` says how far it has come in each picture."""
    f = PchipInterpolator(range(len(times)), times)
    return lambda i, yaw: (mix(a(i, yaw), b(i, yaw), float(f(min(i, len(times) - 1)))), NONE, 0.)


brace = lambda hard: lambda i, yaw: {**mix(STAND_POSE, BRACE, hard), 'phase': i / 24.}
stood = lambda i, yaw: {**STAND_POSE, 'phase': i / 24.}
WALKS, RUNS = WALK.cycle / 24, RUN.cycle / 16                                             # pixels per picture

# name: pictures, function, pixels per picture, and what else there is to say
#   step: pictures of the simulation from one drawn picture to the next | loop | swing: how freely the wide trousers follow her legs, 0 for the run, whose arms and trousers stream behind her
#   look: how far her head turns ahead of her body | closed: when her eyes are shut | gusts: picture, strength: hair and cloth answer a blow that lands
CLIPS = {
    'idle': dict(n=24, f=track(IDLE), step=4, loop=True), 'ready': dict(n=16, f=track(READY), step=2, loop=True),
    'walk': dict(n=24, f=lambda i, yaw: (walk(i / 24, yaw), NONE, 0.), way=WALKS, loop=True),
    'run': dict(n=16, f=lambda i, yaw: (run(i / 16, yaw, .66), NONE, 0.), way=RUNS, loop=True, swing=0.), 'sprint': dict(n=16, f=lambda i, yaw: (run(i / 16, yaw), NONE, 0.), way=RUNS, loop=True, swing=0.),
    'start': dict(n=4, f=change(stood, lambda i, yaw: walk(.03 + i * .055, yaw), [.35, .6, .85, 1]), way=WALKS * .6), 'run_start': dict(n=4, f=change(brace(.35), lambda i, yaw: run(.05 + i * .065, yaw, .66), [.35, .6, .85, 1]), way=RUNS * .6, swing=0.),
    'turn': dict(n=5, f=change(brace(.45), lambda i, yaw: walk(.02 + i * .05, yaw), [0, .16, .45, .78, 1]), way=0.), 'run_turn': dict(n=5, f=change(brace(.8), lambda i, yaw: run(.03 + i * .055, yaw, .66), [0, .16, .45, .78, 1]), way=0., swing=0.),
    'stop': dict(n=5, f=change(brace(.4), stood, [0, .2, .5, .8, .95]), way=0., came=WALKS), 'run_stop': dict(n=5, f=change(brace(.8), stood, [0, .1, .4, .75, .95]), way=0., came=RUNS, swing=0.),
    'dash': dict(n=20, f=track(DASH), way=9., slow=12), 'dash_end': dict(n=8, f=lambda i, yaw: track(DASH)(20 + i * 1.6, yaw), way=0., came=3.),
    'jab': dict(n=28, f=track(JAB)), 'cross': dict(n=32, f=track(CROSS), gusts=[(9, 1.5)]), 'spin_kick': dict(n=48, f=track(KICK), look=glance, gusts=[(19, 2.5)]),
    'hurt': dict(n=8, f=track(HURT), step=2, look=thrown, closed=lambda i: i <= 8), 'death': dict(n=16, f=track(DEATH), step=3, closed=lambda i: i >= 24), 'respawn': dict(n=10, f=track(RISE), step=2.7), 'self_shock': dict(n=8, f=track(SHOCK), step=2),
    'cast_forward': dict(n=12, f=track(FORWARD), step=1.8), 'cast_area': dict(n=14, f=track(AREA), step=1.8), 'cast_raise': dict(n=6, f=track(RAISE), step=2), 'cast_queue': dict(n=8, f=track(QUEUE), step=1.6),
    'cast_charge': dict(n=16, f=track(CHARGE), step=3, loop=True), 'cast_hold': dict(n=2, f=track(HOLD), step=4, loop=True),
}
# How far she turns aside while a blow would point straight at or away from the viewer: to the side of the hand or foot that strikes.
# On the diagonals she turns a little toward her profile, so that her own body does not hide the blow.
STRAIGHT = {'jab': 22, 'cross': -22, 'spin_kick': -54, 'cast_forward': 20, 'cast_hold': 20, 'ready': 12}
DIAGONAL = {45: 13, 135: -14, 225: 14, 315: -13}
TURNS = ('spin_kick',)
BLOWS = ('jab', 'cross', 'spin_kick', 'cast_forward', 'cast_hold')


def aside(name, yaw): return STRAIGHT.get(name, 0) if yaw in (0, 180) else DIAGONAL.get(yaw, 0) if name in BLOWS else -18 if name == 'ready' and yaw == 135 else 0      # from behind her right shoulder the raised guard hand would sit on her nose
