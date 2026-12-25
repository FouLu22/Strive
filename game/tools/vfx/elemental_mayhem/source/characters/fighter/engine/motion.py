"""Key poses in, one pose per picture out (48 a second). Legs and hips lead, the chest answers a moment later, then the arms, then the head; whatever stands on the floor stays on its spot."""
import math

import numpy as np
from scipy.interpolate import PchipInterpolator

from solid import rot, unit

FIELDS = dict(hip=3, turn=1, pel=3, chest=3, R=5, L=5, aR=3, aL=3, eR=3, eL=3, gR=1, gL=1, head=3, base=2)
LAG = dict(hip=0, turn=0, pel=0, R=0, L=0, base=0, chest=1.2, aR=2., aL=2., eR=2., eL=2., gR=1.5, gL=1.5, head=1.5)     # pictures


def K(hip, lean, R, L, aR, aL, twist=0., pel=None, roll=0., turn=0., base=(0, 0), eR=(-.55, -.7, -.6), eL=(.55, -.7, -.6), gR=0., gL=0., head=(0, 0, 0), py=None):
    """hip: (forward, height, side). lean: how far the back tips forward. R, L: her feet (forward, height of the ankle, side, heel up, toes out). aR, aL: her hands, seen from the shoulder (forward, up, outward).
    twist: the chest turns, + brings her right shoulder forward. turn: she herself turns round. eR, eL: where the elbow points. g: 0 fist, 1 open, 2 two fingers."""
    h = tuple(hip) + (0,) * (3 - len(hip)); f = lambda v, s: tuple(v) + ((4.5 * s, 0, 6 * s)[len(v) - 2 - 0:] if len(v) < 5 else ()) if len(v) >= 2 else v
    foot = lambda v, s: (v[0], v[1], (v[2] if len(v) > 2 else 5.) * s, v[3] if len(v) > 3 else 0., (v[4] if len(v) > 4 else 8.) * s)
    pel = (lean * .45, twist * .35 if py is None else py, roll) if pel is None else pel
    return dict(hip=h, turn=(turn,), pel=pel, chest=(lean, twist, roll * .5), R=foot(R, -1), L=foot(L, 1), aR=(aR[0], aR[1], -(aR[2] if len(aR) > 2 else 1.)), aL=(aL[0], aL[1], aL[2] if len(aL) > 2 else 1.), eR=eR, eL=eL, gR=(gR,), gL=(gL,), head=head, base=base)


def blend(a, b, t, **kw):
    q = {k: tuple(x + (y - x) * t for x, y in zip(a[k], b[k])) for k in FIELDS}; q.update({k: v if isinstance(v, tuple) else (v,) for k, v in kw.items()}); return q


class Track:
    def __init__(s): s.keys, s.skid = [], []

    def at(s, t, q, **kw): q = dict(q); q.update({k: v if isinstance(v, (tuple, list)) else (v,) for k, v in kw.items()}); s.keys.append((t, q)); return s

    def bake(s):
        T = np.array([t for t, _ in s.keys], float); n = int(T[-1]) + 1; X = np.arange(n, dtype=float); out = {}
        for k in FIELDS:
            Y = np.array([q[k] for _, q in s.keys], float); t = X - LAG[k]; out[k] = PchipInterpolator(T, Y)(np.clip(t, T[0], T[-1]))
        w = lambda q, f: np.array([q['base'][0], 0, q['base'][1]]) + rot('y', q['turn'][0]) @ np.array([q[f][2], q[f][1], q[f][0]]); feet = {}
        for f in 'RL':
            P = np.array([np.array([out['base'][i, 0], 0, out['base'][i, 1]]) + rot('y', out['turn'][i, 0]) @ np.array([out[f][i, 2], out[f][i, 1], out[f][i, 0]]) for i in range(n)])
            for (t0, a), (t1, b) in zip(s.keys, s.keys[1:]):
                A, B = w(a, f), w(b, f); same = np.hypot(*(A - B)[[0, 2]]) < 1.2 and a[f][1] < 11 and b[f][1] < 11
                if same:
                    for i in range(int(math.ceil(t0)), int(t1) + 1): u = (i - t0) / (t1 - t0); P[i, 0], P[i, 2] = (A + (B - A) * u)[[0, 2]]
                elif a[f][1] < 11 and b[f][1] < 11 and not any(x <= t0 and t1 <= y for x, y in s.skid):      # a step leaves the floor, only a wanted slide stays on it
                    d = np.hypot(*(B - A)[[0, 2]]); I = np.arange(int(math.ceil(t0)), int(t1) + 1); u = (I - t0) / (t1 - t0); P[I, 1] += min(6., 1.5 + d * .3) * np.sin(np.pi * u) ** .8
            P[:, 1] = np.maximum(P[:, 1], 5.6); feet[f] = P
        s.n, s.out, s.feet = n, out, feet; return s

    def pose(s, i):
        o = s.out; turn = o['turn'][i, 0]; base = np.array([o['base'][i, 0], 0, o['base'][i, 1]]); R = rot('y', turn); lo = lambda P: R.T @ (P - base); g = {k: o[k][i] for k in o}
        h = g['hip']; foot = lambda f: (*lo(s.feet[f][i]), g[f][3], g[f][4])
        from body import pose
        p = pose(hip=(h[2], h[1], h[0]), pel=tuple(g['pel']), chest=tuple(g['chest']), ank={-1: foot('R'), 1: foot('L')}, reach={-1: (g['aR'][2], g['aR'][1], g['aR'][0]), 1: (g['aL'][2], g['aL'][1], g['aL'][0])},
                 pole={-1: tuple(g['eR']), 1: tuple(g['eL'])}, grip={-1: g['gR'][0], 1: g['gL'][0]}, head=(g['head'][2], g['head'][1], g['head'][0]), wind=0., aim=(-.45, .1, -1.), scarf=(-.35, .05, -1.), phase=i / 96., gust=.55)
        return p, base, turn
