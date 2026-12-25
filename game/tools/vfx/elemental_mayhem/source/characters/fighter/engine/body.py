"""Kiana as a simple 3D figure. Sizes measured on the eight standing views the game has. +X is her left, +Z her front, Y the height over the floor."""
import math

import numba as nb
import numpy as np

from outfits import O
from solid import Scene, rot, unit

LOW = {'gi': 3.2, 'mandarin': 1.8}.get(O['neck'], 0.)                                       # a scarf hides her neck; an open collar shows it, so there her head sits lower
UP, FORE, THIGH, SHIN = 11.4, 11., 17.2, 15.6
V = lambda *a: np.array(a, float)
lerp = lambda a, b, t: a + (b - a) * t
smooth = lambda t: (lambda t: t * t * (3 - 2 * t))(np.clip(t, 0, 1))


def pose(**kw):
    p = dict(hip=(0, 38, 0), pel=(0, 0, 0), chest=(0, 0, 0), ank={1: (9.2, 6, -1, 0, 12), -1: (-9.2, 6, -1, 0, -12)}, knee={1: 0., -1: 0.},   # lean, yaw, roll; ankle x y z, heel up, toes out
             arm={1: ((.36, -1, .02), (.32, -1, .22)), -1: ((-.36, -1, .02), (-.32, -1, .22))}, head=(0, 0, 0), wind=0., aim=(-.45, .1, -1.), phase=0., gust=1., drag=0., hop=0.)
    p.update(kw); return p


def spline(P, n):
    from scipy.interpolate import CubicSpline
    P = np.asarray(P, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; return CubicSpline(d, P)(np.linspace(0, d[-1], n))


def limb(a, b, l1, l2, way):
    d = b - a; L = np.linalg.norm(d); m = min(L, (l1 + l2) * .998); u = d / L; b = a + u * m; x = (l1 * l1 - l2 * l2 + m * m) / (2 * m); h = math.sqrt(max(0, l1 * l1 - x * x)); w = unit(way - u * (way @ u)); return a + u * x + w * h, b


def stream(root, d0, aim, length, n, stiff, wave, phase, k, side, sag=0., ofs=0.):
    """A lock or a ribbon: it leaves the root the way it is held and turns into the wind; a wave runs through it from the root to the end."""
    ds = length / n; p, d = np.array(root, float), unit(d0); out = [p.copy()]; aim = unit(aim); side = unit(side); up = unit(np.cross(aim, side))
    for i in range(n):
        s = (i + .5) / n; t = 1 - math.exp(-s * stiff); g = aim + V(0, -1, 0) * sag * s
        w = wave * min(1., s * 1.6); e = d0 * (1 - t) + unit(g) * t + side * w * math.sin(phase - k * s + ofs) + up * w * .8 * math.sin(phase - k * s + ofs + 1.1)
        p = p + unit(e) * ds; out.append(p.copy())
    return np.array(out)


#        A full tail in layers, from the short upper locks that stand out to the long lower ones; each arches out and ends in a claw, as in the approved picture.
#        root: across, back | how steeply it leaves, to which side | length, width, tone, S-bow, how the end hooks (+ down, - out and up)
HAIR = [(0, -.9, 56, .04, 54, 4.2, .02, .42, -.55), (.5, -.9, -4, .40, 27, 2.6, .10, .25, 1.), (-.5, -.9, 4, -.44, 28, 2.6, .08, .25, .9), (.1, -1, 16, .08, 35, 3.2, .12, .34, 1.), (.7, -.8, 27, .46, 38, 3.1, .04, .36, .9), (-.7, -.8, 31, -.44, 38, 3.1, .06, .36, 1.),
        (.3, -1, 38, .18, 46, 3.9, .09, .42, .8), (-.3, -1, 44, -.16, 47, 3.9, .05, .42, .7), (.6, -.8, 52, .34, 50, 3.6, -.02, .46, -.6), (-.6, -.8, 57, -.30, 50, 3.6, .0, .46, .6), (.3, -.7, 65, .14, 52, 4.2, -.07, .40, -.7), (-.3, -.7, 70, -.12, 50, 4.2, -.09, .40, .6), (0, -.5, 79, .02, 42, 4.2, -.14, .2, .4)]
#        strands that leave the tail: where, to which side, length, width, tone, how much they hook
FLICK = [(.05, 1, 11, 2., .06, 1.35), (.26, 1, 13, 2.3, .08, 1.2), (.40, -1, 12, 2., .02, 1.), (.48, 1, 14, 2.4, .04, 1.2), (.66, -1, 13, 2.1, .04, 1.1), (.70, 1, 14, 2.3, .06, 1.15)]
#        loose hair of the head itself: root (across, up, front), its way, its end, length, width, tone. It hangs and swings on its own
LOOSE = [(-6.6, 4.5, 1, (-1, .10, -.2), (-.5, -.9, -.1), 9, 1.9, .06), (-6.8, .5, 1.5, (-1, -.25, 0), (-.5, .3, -.2), 9, 1.9, .08), (-6.4, -3.5, 1, (-.7, -.8, 0), (-.9, .1, -.2), 9, 1.7, .02), (6.6, 4, 0, (.9, -.35, -.2), (.2, -1, 0), 13, 2., .06), (6.6, -1, .5, (.5, -1, .1), (.8, -.3, -.2), 14, 1.8, .02), (6., -4, -2, (.3, -1, -.3), (-.2, -1, .1), 11, 1.7, -.04),
         (-4, -5, -5, (-.25, -1, -.5), (-.5, -.4, -.8), 10, 2., -.02), (0, -5, -6, (0, -1, -.6), (.2, -.8, -.7), 11, 2.2, -.05), (4, -5, -5, (.25, -1, -.5), (.6, -.4, -.8), 10, 2., -.02), (1.5, 8, -3, (.5, 1, -.5), (.7, -.5, -1), 8, 1.5, .10), (-2.5, 8, -3, (-.7, .8, -.6), (-.8, -.5, -.8), 8, 1.5, .10)]


HAIRSPIN = 1; TWIST = 80; GUST = .5; LEGS = .85; FLARE = .6
def sheet(Q, L):
    for i in range(1, len(Q)): e = Q[i] - Q[i - 1]; Q[i] = Q[i - 1] + e / (np.linalg.norm(e, axis=-1, keepdims=True) + 1e-9) * L[i - 1]
    return Q


def limits(d, extra):
    """How far each link may turn: as much as at rest and a little more."""
    u = unit(d); a = np.r_[0, np.arccos(np.clip((u[1:] * u[:-1]).sum(1), -1, 1))]; return a + np.radians(extra)


@nb.njit(cache=True)
def chain(Q, L, most, first):
    """Every link keeps its length and turns only so far from the one before it: hair bows, it does not fold up."""
    u = first / math.sqrt((first ** 2).sum() + 1e-12)
    for i in range(1, len(Q)):
        e = Q[i] - Q[i - 1]; e = e / math.sqrt((e ** 2).sum() + 1e-12); c = (e * u).sum()
        co, si = math.cos(most[i - 1]), math.sin(most[i - 1])
        if c < co: w = e - u * c; w = w / math.sqrt((w ** 2).sum() + 1e-12); e = u * co + w * si
        Q[i] = Q[i - 1] + e * L[i - 1]; u = e
    return Q


def carried(rest, now, P):
    """A lock keeps its place in the tail: its distance to the middle strand turns along with that strand."""
    a, b = unit(np.gradient(rest, axis=0)), unit(np.gradient(now, axis=0)); m = len(rest); t = np.linspace(0, m - 1, len(P)); at = lambda X: np.stack([np.interp(t, range(m), X[:, q]) for q in range(3)], 1); ra, rb = at(rest), at(now); a, b = unit(at(a)), unit(at(b)); d = P - ra
    v = np.cross(a, b); c = np.clip((a * b).sum(1, keepdims=True), -.98, 1); return rb + d * c + np.cross(v, d) + v * (v * d).sum(1, keepdims=True) / (1 + c)


class Cloth:
    """Everything loose. It is held to its resting shape firmly at the root and hardly at the end, keeps its length and lives in the world, not on her: when she moves, turns or stops, it comes after."""
    def __init__(s): s.P, s.V, s.at = {}, {}, (np.zeros(3), np.eye(3))

    def place(s, pos, turn):
        s.whirl = max(abs(turn - getattr(s, 'turn', turn)), .82 * getattr(s, 'whirl', 0.)); s.whirl = 0. if s.whirl > 90 else s.whirl; s.turn = turn; s.at = (np.asarray(pos, float), rot('y', turn))

    def flow(s, name, goal, late=7., pull=.34, most=2.3, sway=.42, calm=.55, wave=.10, beat=.15, ofs=0., mate=None):
        """Hair and scarf: every bit points where the root was going a moment ago, the end later than the start. So it streams, swings round in a turn and settles, and cannot fold up or tangle."""
        o, R = s.at; root = o + R @ goal[0]; h = s.P.setdefault(name, dict(p=[root], R=[R], v=[np.zeros(3)], a=np.zeros(3), T=None))
        v = np.clip(root - h['p'][-1], -9, 9); a = h['a'] * .72 + (v - h['v'][-1]) * .16; h['a'] = a; h['p'].append(root); h['v'].append(h['v'][-1] + a + (v - h['v'][-1]) * .12); h['R'].append(R)      # the pull follows her speed like a soft spring: it comes late and swings a little past
        d = np.diff(goal, axis=0); L = np.linalg.norm(d, axis=1, keepdims=True); d = d / (L + 1e-9); n = len(d); u = (np.arange(n) + .5) / n; m = len(h['v']) - 1; w0, w1 = h['R'][-2] if len(h['R']) > 1 else R, R; spin = math.degrees(math.acos(min(1., max(-1., (np.trace(w0.T @ w1) - 1) / 2)))); whirl = h['whirl'] = max(spin, .8 * h.get('whirl', 0.))
        k = np.maximum(0, m - late * u * min(1., TWIST / (whirl * late + 1e-6))); i = np.floor(k).astype(int); f = (k - i)[:, None]; j = np.minimum(i + 1, m); vs, Rs = np.array(h['v'][-40:]), np.array(h['R'][-40:]); c = m + 1 - len(vs)
        i, j = np.maximum(i - c, 0), np.maximum(j - c, 0); w = vs[i] * (1 - f) + vs[j] * f; rest = np.einsum('nij,nj->ni', Rs[i], d) * (1 - f) + np.einsum('nij,nj->ni', Rs[j], d) * f
        w = w - getattr(s, 'gust', np.zeros(3)) * (.35 + .65 * u[:, None])
        g = -w * pull * u[:, None] ** sway; q = np.linalg.norm(g, axis=1, keepdims=True); g = g * np.minimum(1, most / (q + 1e-9)); back = -np.array([R[0, 2], 0, R[2, 2]]) * .35 * np.minimum(1, q)
        m = len(h['p']); up = np.cross(rest, np.array([R[0, 0], 0, R[2, 0]])); g = g + (up * np.sin(beat * m - 5.5 * u + ofs)[:, None] + .7 * np.array([R[0, 0], 0, R[2, 0]]) * np.sin(beat * m - 5.5 * u + ofs + 1.3)[:, None]) * (wave * u[:, None] ** .7)      # a slow wave runs to the tip
        if spin > 5 and h['T'] is not None: far = h['T'] * (1, 0, 1); g = g + far / (np.linalg.norm(far, axis=1, keepdims=True) + .2) * min(1.2, ((spin - 5) / 9) ** 1.3)      # a quick turn throws it outward
        T = unit(rest + g + back); T = T if h['T'] is None else unit(h['T'] * (1 - calm) + T * calm)
        if h['T'] is not None:                                                            # a lock swings over, it never jumps: at most so far in one picture
            O = h['T']; co = np.clip((O * T).sum(1, keepdims=True), -1, 1); w_ = unit(T - O * co); most_ = math.radians(17. + HAIRSPIN * max(0., spin - 4)); T = np.where(co < math.cos(most_), O * math.cos(most_) + w_ * math.sin(most_), T)
        wz = float(smooth((whirl - 6) / 8))
        if wz > 0:                                                                        # in a spin the head drags the hair round: the tail trails a quarter turn behind, out to the side, so that her back stays free, and it never swings across her face
            way_ = R @ (goal[-1] - goal[0]); az = np.arctan2(T[:, 0], T[:, 2]) - math.atan2(way_[0], way_[2]); az = (az + np.pi) % (2 * np.pi) - np.pi; most_ = np.radians(70 + 50 * u); fix = (np.clip(az, -most_, most_) - az) * wz
            T[:, 0], T[:, 2] = T[:, 0] * np.cos(fix) + T[:, 2] * np.sin(fix), T[:, 2] * np.cos(fix) - T[:, 0] * np.sin(fix)
            if h['T'] is not None: O = h['T']; co = np.clip((O * T).sum(1, keepdims=True), -1, 1); w_ = unit(T - O * co); far_ = math.radians(26 + spin); T = np.where(co < math.cos(far_), O * math.cos(far_) + w_ * math.sin(far_), T)
        T[1:-1] = unit(T[:-2] + 5 * T[1:-1] + T[2:])
        if mate and mate in s.P: c = ((.12 + .5 * wz) * u ** (.8 - .4 * wz))[:, None]; T = unit(T * (1 - c) + s.P[mate]['T'] * c)      # the ends stay together: one tail, no spikes
        h['T'] = T; P = np.concatenate([root[None], root + np.cumsum(T * L, 0)]); P = (P - o) @ R; s.log[name] = P.astype(np.float32); return P

    def __call__(s, name, goal, hold=.40, end=.022, shape=.20, damp=.82, steps=3, air=0., bend=None, flow=None, carry=None):
        if flow is not None: s.log = getattr(s, 'log', {}); return s.flow(name, goal, **flow)
        o, R = s.at
        if name == 'skirt' and s.whirl > 4:                                               # a spin opens the trousers like a bell
            f_ = FLARE * float(smooth((s.whirl - 4) / 20)); mid = goal[0].mean(0); t_ = np.linspace(0, 1, len(goal))[:, None, None] ** 1.3; d_ = goal - mid; goal = mid + d_ * (1 + f_ * t_ * np.array([1, 0, 1.])) + t_ * f_ * np.array([0, 9., 0])
        G = o + goal @ R.T
        if name not in s.P: s.P[name], s.V[name] = G.copy(), np.zeros_like(G); return goal
        P, V_ = s.P[name], s.V[name]; n = len(G); u = np.linspace(0, 1, n).reshape((n,) + (1,) * (G.ndim - 1)); k = hold * (end / hold) ** (u ** .55); L = np.linalg.norm(np.diff(G, axis=0), axis=-1, keepdims=True); d = np.diff(G, axis=0); old = P.copy(); root = P[0].copy()
        if carry:                                                                         # when she shoots forward the cloth trails so far and no farther, or the rear leg cuts through it and a loose flap stays behind her hip
            w_ = G[0].mean(0) - root.mean(0); fast = np.linalg.norm(w_); P = P + w_ * max(0., 1 - carry / (fast + 1e-6)); root = P[0].copy()
        for m in range(steps):
            r = root + (G[0] - root) * (m + 1) / steps; V_ = V_ * damp + (G - P) * k * 1.5 / steps; F = (P[:-1] + d - P[1:]) * shape * 1.5 / steps; V_[1:] += F; Q = P + V_ / steps; Q[0] = r
            if name == 'skirt' and np.any(getattr(s, 'gust', 0)): Q = Q + s.gust * GUST * u / steps
            Q = chain(Q, L[:, 0], limits(d, bend), d[0]) if bend and G.ndim == 2 else sheet(Q, L)
            V_ += ((Q - P) * steps - V_) * .3; P = Q                                      # a part of the pull stays as swing: enough to come after, too little to whip over her head
        s.log = getattr(s, 'log', {}); s.log[name] = ((P - o) @ R).astype(np.float32)
        s.P[name], s.V[name] = P, V_; return (P - o) @ R


def clear(P, balls):
    """Hair and scarf stay outside of her."""
    for a, b, r in balls:
        e = b - a; u = np.clip((P - a) @ e / (e @ e + 1e-9), 0, 1)[..., None]; m = P - (a + e * u); D = np.linalg.norm(m, axis=-1, keepdims=True); P = np.where(D < r, P + unit(m + V(0, 0, -1.) * .6) * (r - D), P)
    P = P.copy(); P[..., 1] = np.maximum(P[..., 1], 1.); return P


def blossom(S, P, n, size, petal, heart):
    n = unit(n); a = unit(np.cross(n, V(.3, 1, .1))); b = np.cross(n, a); M = np.stack([a, b, n], 1)
    for j in range(5): w = j * 1.2566 + .3; S.ball(P + (a * math.cos(w) + b * math.sin(w)) * 1.45 * size + n * .25, (1.05 * size, 1.05 * size, .35), M, 'blos', petal, n=6)
    S.ball(P + n * .5, (.75 * size, .75 * size, .4), M, 'blos', heart, n=6)


class Blank:
    """A figure without skin: only its bones are asked for."""
    def __getattr__(s, n):
        if n in ('drawn', 'parts') or n.startswith('__'): raise AttributeError(n)
        return lambda *a, **k: None


def build(p, sim=None):
    S = Blank() if p.get('only') else Scene(); go_ = sim or (lambda name, P, **k: P); ph = p['phase'] * 2 * math.pi; wind = p['wind']; gust = p['gust']
    fr = lambda q: rot('y', q[1]) @ rot('x', q[0]) @ rot('z', q[2]); Mp, Mc = fr(p['pel']), fr(p['chest']); hip = V(*p['hip'])
    # ---- spine: from the hips up, bending from the pelvis' tilt into the chest's
    hs = np.linspace(0, 24, 25); C = [hip - Mp @ V(0, 3, 0)]; F = []
    for i, h in enumerate(hs):
        t = float(smooth((h - 2) / 12)); ang = [lerp(a, b, t) for a, b in zip(p['pel'], p['chest'])]; M = fr(ang); F.append(M)
        if i: C.append(C[-1] + M @ V(0, 1, 0))
    C = np.array(C); F = np.array(F); at = lambda h, x=0, z=0: C[min(24, int(round(h)))] + F[min(24, int(round(h)))] @ V(x, h - min(24, int(round(h))), z)
    prof = np.interp(hs, [0, 4, 7, 9, 13, 17, 20, 22, 24], [7.4, 6.3, 5.5, 5.4, 6.6, 7.4, 7.6, 6., 3.4]); deep = np.interp(hs, [0, 4, 8, 12, 15, 18, 21, 24], [6., 5., 4.1, 4.6, 5.2, 4.9, 4., 2.8]); push = np.interp(hs, [0, 7, 14, 18, 24], [0, 0, .9, .5, 0])
    ring = lambda r0, r1, grow=0.: (C[r0:r1] + F[r0:r1, :, 2] * push[r0:r1, None], prof[r0:r1] + grow, deep[r0:r1] + grow, F[r0:r1, :, 0])
    if O.get('chest'):
        hh = np.linspace(8, 24, 49); f_ = np.linspace(0, 2 * math.pi, 72, endpoint=False); it = lambda A: np.stack([np.interp(hh, hs, A.reshape(25, -1)[:, q]) for q in range(A[0].size)], 1).reshape((49,) + A.shape[1:]); Ch, Fh = it(C), it(F); pw, pd, pp = (np.interp(hh, hs, q) for q in (prof, deep, push))
        X_ = pw[:, None] * np.sin(f_); Z_ = pd[:, None] * np.cos(f_) + pp[:, None] + 2.0 * np.exp(-((hh[:, None] - 15.2) / 2.9) ** 2 - ((np.abs(X_) - 3.) / 2.5) ** 2) * (np.cos(f_) > 0)
        G = Ch[:, None] + X_[..., None] * Fh[:, None, :, 0] + Z_[..., None] * Fh[:, None, :, 2]
        def cut(r, c):
            h, x, front_ = hh[r], X_[r, c], math.cos(f_[c]) > 0
            if not front_: return 'coat'
            if O['chest'] == 'qipao':
                line = 21.6 - .62 * max(0, -x) - .035 * x * x                              # the closing runs from the collar to her right side
                return 'trim' if x <= .4 and abs(h - line) < .75 or x < -5.2 and h < 18 and abs(x + 6.) < .5 else 'coat'
            if O['chest'] == 'shrine':                                                    # white under red with a gold thread, one half over the other
                v = 15.4 + abs(x) * 1.5
                if h > v + 3.3: return 'skin'
                if h > v + 2.1: return 'under'
                if h > v + 1.2: return 'gold'
                if h > v - .9: return 'trim'
                return 'trim' if h <= 15.6 and abs(x + (15.8 - h) * .62) < 1. else 'coat'
            v = 16.4 + abs(x) * 1.55                                                      # two halves cross over each other, the left one on top
            if h > v + 1.7: return 'skin' if h > 18.6 + .3 * abs(x) else 'under'
            if h > v - 1.1: return 'trim'
            return 'trim' if h <= 16.4 and abs(x + (16.8 - h) * .62) < .95 else 'coat'
        S.grid(G, 'chest', cut, wrap=True)
        if O['chest'] == 'qipao':
            for x, h in ((-.6, 20.9), (-3., 19.4), (-5.2, 17.2)): S.tube([at(h + .5, x - .9, np.interp(h, hs, deep) + .9), at(h - .3, x + .9, np.interp(h, hs, deep) + 1.1)], .5, .5, F[18][:, 1], 'button', 'trim', n=6)
    else:
        q = ring(8, 25); S.tube(*q, 'chest', 'coat', n=24)
        for s in (1, -1): S.ball(at(15.2, 3. * s, 3.1), (3.3, 3.2, 2.9), F[15], 'chest', 'coat')          # her figure, under the cloth
    if O['belt'] == 'obi':                                                                # a wide woven belt, gold rims, a red cord with her sun on it, a big bow behind
        q = ring(5, 14, 1.); S.tube(*q, 'belt', lambda r, c: 'gold' if r in (0, 7) else 'trim' if r in (3, 4) else ('sash', 'lace')[(c // 2 + r) % 2], n=40, tone=lambda u, b: .10 * np.cos(9 * u))
        bk = at(10., 0, -7.); sway_ = .5 * math.sin(ph)
        for s in (1, -1):
            for up_l, l_, w_ in ((.44, 12.5, 3.7), (-.40, 10.5, 3.)) :
                d_ = unit(F[9] @ V(s, up_l + .08 * sway_ * s, -.28)); t = np.linspace(0, 1, 9); S.tube([bk + d_ * l_ * q for q in t], 1.3, w_ * np.sin(math.pi * np.clip(t * .82 + .09, 0, 1)) ** .7, F[9][:, 2], 'loop%d%s' % (s, up_l > 0), lambda r, c: 'trim' if r == 7 else 'sash', n=14, tone=lambda u, b: .22 * np.cos(3 * b + 4 * u) - .22 * (1 - u))
        S.ball(bk, (2.2, 2.4, 1.8), F[9], 'loopk', 'gold', n=9)
    elif O['belt'] == 'gold':
        q = ring(6, 14, .8); S.tube(*q, 'belt', lambda r, c: ('gold', 'gold', 'gold', 'belt', 'belt', 'gold', 'gold')[min(r, 6)], n=24); S.ball(at(8, .3, 5.6), (1.9, 1.6, 1.3), F[8], 'knot', 'gold', n=8)
        S.tube([at(12.5, .4, 5.4), at(15, 1.6, 6.8), at(18, 1., 6.3)], .7, .5, F[14][:, 0], 'lace', 'lace', n=8)
    else:
        q = ring(6, 13 if O['skirt'] in ('hakama', 'robe', 'flaps') else 11, .9); S.tube(*q, 'belt', 'sash', n=24, tone=lambda u, b: .16 * np.cos(9 * u) - .04)
        if O['neck'] != 'mandarin': S.ball(at(8, .3, 6.), (2.1, 1.7, 1.5), F[8], 'knot', 'sash', n=8)
    # ---- neck, scarf round it, the sun
    neck = at(24); top = neck + Mc @ V(*p['head']) * .5 + V(0, 5.5, 0) + Mc @ V(0, .6, .6); S.tube([neck - F[24] @ V(0, 3, 0), neck, top], 2.5, 2.5, F[24][:, 0], 'neck', 'skin', n=12)
    if O['neck'] == 'scarf':
        a = np.linspace(0, 2 * math.pi, 33); col = np.array([at(21.6, 6.1 * math.cos(b), 4.9 * math.sin(b) + .4) + F[22] @ V(0, 1.5 - 1.3 * max(0, math.sin(b)) + .3 * math.sin(3 * b), 0) for b in a])
        S.tube(col, 2.5, 2.3, F[22][:, 1], 'collar', 'red', n=12, tone=lambda u, b: .12 * np.sin(2 * b + 9 * u))
    elif O['neck'] == 'mandarin':
        S.tube([neck + F[24] @ V(0, q, .2) for q in np.linspace(-2.6, 2.6, 8)], np.linspace(3.9, 3.3, 8), np.linspace(3.7, 3.2, 8), F[24][:, 0], 'collar', lambda r, c: 'trim' if r >= 5 else 'coat', n=16)
    else:                                                                                 # the band of the jacket lies round the back of the neck
        a = np.linspace(-.25, math.pi + .25, 15); S.tube([at(22.3 + .8 * math.sin(b), 4.7 * math.cos(b), -3.3 * math.sin(b) + .9) for b in a], 1.5, .8, F[22][:, 1], 'collar', 'trim', n=10)
    if O['sun']:
        v_ = math.radians(p.get('yaw', 0)); nz = unit(F[9][:, 2]) if O['sun'] == 'belt' else unit(F[20][:, 2] * .35 + V(-math.sin(v_), .15, math.cos(v_))); nx = unit(np.cross(V(0, 1, 0), nz)); Mb = np.stack([nx, np.cross(nz, nx), nz], 1); b = at(9.5, 0, 7.3) if O['sun'] == 'belt' else at(20.6, 0, 7.7); S.ball(b, (2.5, 2.5, 1.3), Mb, 'sun', 'gold', n=14); S.tube([b + Mb @ V(1.75 * math.cos(a), 1.75 * math.sin(a), 1.25) for a in np.linspace(0, 2 * math.pi, 15)], .42, .42, Mb[:, 2], 'suneye', 'belt', n=6); S.ball(b + Mb @ V(0, 0, 1.5), (1.2, 1.2, .9), Mb, 'suneye', 'gold', n=8, tone=lambda e, a: .25)
        for i in range(8): S.ball(b + Mb @ V(2.7 * math.cos(i * math.pi / 4 + .39), 2.7 * math.sin(i * math.pi / 4 + .39), 0), (.95, .95, .8), Mb, 'sun', 'gold', n=6)
    # ---- legs
    knees, solids = {}, []
    for s in (1, -1):
        x, y, z, up, out = p['ank'][s]; A = V(x, y, z); H = hip + Mp @ V(4.2 * s, -1.5, 0); way = rot('y', out * .8 + p['pel'][1] * .5 + p['knee'][s]) @ V(0, .15, 1.); K, A = limb(H, A, THIGH, SHIN, way); knees[s] = K; n = f'leg{s}'; L = f'boot{s}'
        gather = K + (A - K) * .42; P = spline([H + (H - K) * .08, H + (K - H) * .5, K + unit(K - (H + A) / 2) * -.9, gather], 22); u = np.linspace(0, 1, 22)
        if O['leg'] == 'baggy' and O['shoe'] == 'boot':
            w = np.interp(u, [0, .2, .45, .68, .86, .95, 1], [5.3, 5.7, 5.8, 5.6, 4.9, 4., 3.]); sid = Mp[:, 0]; fold = lambda u, b, s=s: .20 * np.sin(13 * u + 2 * b + s) + .12 * np.sin(3 * b + 5 * u) - .05 - .2 * (u > .88)
            S.tube(P, w, w * .98, sid, n, 'plum', n=18, tone=fold); solids.append((H, K, 6.3)); solids.append((K, gather, 5.4))
            d = unit(A - K); foot = rot('y', out + p['pel'][1] * .3) @ rot('x', up); sh = [K + (A - K) * t for t in np.linspace(.38, 1.06, 13)]
            S.tube(sh, np.interp(range(13), [0, 8, 12], [3.3, 2.8, 3.]), np.interp(range(13), [0, 8, 12], [3.4, 2.9, 3.1]), foot[:, 0], L, lambda r, c: 'orange' if r in (1, 2, 6, 7) else 'leather', n=14)
            t = np.linspace(0, 1, 15); fw = np.interp(t, [0, .1, .3, .7, .9, 1], [1.3, 2.8, 3., 3.3, 2.7, 1.1]); fh = np.interp(t, [0, .1, .3, .5, .8, .95, 1], [1.5, 2.9, 3.1, 2.7, 2.2, 1.6, .8])
            path = np.array([A + foot @ V(0, h - 5.6, -3.8 + 11.2 * q) for q, h in zip(t, fh)]); S.tube(path, fw, fh, foot[:, 0], L, 'boot', n=16, square=.75)
        else:
            sid = Mp[:, 0]; fold = lambda u, b, s=s: .17 * np.sin(11 * u + 2 * b + s) + .10 * np.sin(3 * b + 5 * u) - .04; end = dict(slim=.62, straight=.80, baggy=.5)[O['leg']]; low_e = K + (A - K) * end; P = spline([H + (H - K) * .08, H + (K - H) * .5, K + unit(K - (H + A) / 2) * -.7, low_e], 22)
            w = np.interp(u, [0, .2, .45, .68, .86, 1], dict(slim=[5.2, 5.2, 4.8, 4., 3.6, 3.], straight=[5.3, 5.7, 5.7, 5.4, 5.3, 5.4], baggy=[5.3, 5.6, 5.6, 5.4, 4.6, 3.2])[O['leg']]); S.tube(P, w, w * .98, sid, n, 'plum', n=18, tone=fold); solids.append((H, K, 6.0)); solids.append((K, low_e, 5.2))
            d = unit(A - K); foot = rot('y', out + p['pel'][1] * .3) @ rot('x', up); kind = O['shoe']; a_ = .22 if kind in ('shin', 'high') else .5; sh = [K + (A - K) * t for t in np.linspace(a_, 1.06, 13)]; wide_ = [3.7, 3., 3.1] if kind in ('shin', 'high') else [2.6, 2.3, 2.5]
            S.tube(sh, np.interp(range(13), [0, 8, 12], wide_), np.interp(range(13), [0, 8, 12], wide_), foot[:, 0], L, lambda r, c: {'bare': 'wrap' if r in (7, 8, 10, 11) or r > 11 else 'skin', 'shin': 'trim' if r in (0, 5, 10) else 'leather', 'high': 'trim' if r == 0 else 'leather', 'tabi': 'trim' if r in (6, 9) and O.get('rich') else 'leather'}.get(kind, 'leather'), n=14, tone=lambda u, b: .12 * np.sin(24 * u))
            t = np.linspace(0, 1, 15); g_ = .86 if kind in ('bare', 'slipper', 'tabi') else .95; fw = g_ * np.interp(t, [0, .1, .3, .7, .9, 1], [1.3, 2.8, 3., 3.3, 2.7, 1.1]); fh = g_ * np.interp(t, [0, .1, .3, .5, .8, .95, 1], [1.5, 2.9, 3.1, 2.6, 2.0, 1.5, .8])
            path = np.array([A + foot @ V(0, h - 5.6, -3.6 + 10.6 * q) for q, h in zip(t, fh)]); S.tube(path, fw, fh, foot[:, 0], L, (lambda r, c: 'wrap' if 4 <= r <= 7 else 'skin') if kind == 'bare' else (lambda r, c: 'trim' if r in (7, 10) else 'boot') if O.get('rich') else 'boot', n=16, square=.75)
            if kind == 'tabi': S.tube(path - V(0, 1.2, 0), fw + .5, fh * .5, foot[:, 0], 'sole%d' % s, 'trim', n=12, square=.7)
    # ---- coat: a sheet that hangs from the belt, open in front, slit behind; the wind lifts it and the legs push it out
    kind = O['skirt']; open_ = 14 if kind in ('coat', 'robe') else -3 if kind == 'panels' else 1; cols, rows = 61, 17; th = np.linspace(open_, 360 - open_, cols); base = C[6]; G = np.zeros((rows, cols, 3)); B = F[6]; w3 = unit(V(*p['aim'])) * V(.35, 1, 1)
    r = np.radians(th); c, s_ = np.cos(r), np.sin(r); side, behind = np.abs(s_), np.maximum(0, -c); near = np.minimum(th, 360 - th); L = np.interp(near, [14, 30, 60, 90, 120, 160, 171, 180], [5, 10.5, 18, 22, 22.5, 24, 19, 11])
    if kind != 'coat': L = np.interp(near, *dict(panels=([0, 30, 38, 62, 100, 126, 136, 180], [23, 22, 19, 6, 6, 20, 24, 25]), short=([0, 12, 60, 82, 98, 120, 180], [7.5, 9.5, 10, 7, 7, 10.5, 11]), hakama=([0, 180], [29, 30]), flaps=([0, 26, 36, 50, 62, 112, 126, 138, 150, 180], [19, 17, 7, 7, 16, 16, 7, 7, 18, 20]), robe=([14, 30, 70, 120, 180], [16, 25, 28, 30, 32]))[kind])
    n = np.stack([s_, 0 * c, c], -1) @ B.T; flare = np.radians(np.interp(near, [14, 50, 90, 140, 180], [12, 25, 29, 17, 11])) * dict(coat=1., robe=.92, hakama=.86, panels=.55, short=.9, flaps=.8)[kind]; P = base + np.stack([s_ * 6.6, 0 * c, c * 5.3], -1) @ B.T; G[0] = P; e = lambda v: v[:, None]
    rest = unit(V(0, -1, 0) * e(np.cos(flare)) + n * e(np.sin(flare)) + (B @ V(0, -1, 0) - V(0, -1, 0)) * .25)
    if kind == 'hakama' and p.get('swing', 1.) > 0:                                       # in a wide step the trousers belong to the legs: each side hangs along its own leg, front and back stretch between them like a tent. Standing and kicking they just hang
        run = [unit(solids[q + 1][1] - solids[q][0]) for q in (0, 2)]; w_ = e(np.clip(.5 + .62 * s_, 0, 1)); a1, a2 = V(*p['ank'][1][:3]), V(*p['ank'][-1][:3]); step_ = LEGS * float(smooth((math.hypot(a1[0] - a2[0], a1[2] - a2[2]) - 28) / 14)) * float(1 - smooth((max(a1[1], a2[1]) - 14) / 8)); step_ *= min(1., p.get('swing', 1.) / .55) * (.4 + .6 * float(smooth((hip[1] - 20) / 9))); rest = unit(rest + step_ * ((w_ * run[0] + (1 - w_) * run[1]) - V(0, -1, 0)))
    for i in range(1, rows):
        t = i / (rows - 1); k = e(np.minimum(.93, wind * (.35 + .75 * t) * (.8 + .3 * behind + .1 * side))); wv = (.10 + .30 * wind) * t * gust
        P = P + unit(rest * (1 - k) + unit(w3 + n * .32 + V(0, -.28, 0)) * k + n * wv * e(np.sin(ph - 4.2 * t + th * .045)) + V(0, 1, 0) * wv * .7 * e(np.sin(ph - 4.2 * t + 1.3 + th * .02))) * e(L) / (rows - 1); G[i] = P
    G = go_('skirt', G, carry=4.5 if p.get('swing', 1.) > 0 else None, hold=.55, end=.13 - .07 * p.get('swing', 1.) if kind == 'hakama' else .035, shape=.12, damp=.80 + .05 * p.get('swing', 1.) if kind == 'hakama' else .86)      # wide trousers hold on to the legs, they never fly up like a skirt
    # the legs push it out; the cloth itself goes on where the wind leads it, so it never winds round a leg
    out = th / 180 * math.pi; nn = np.stack([np.sin(out), 0 * out, np.cos(out)], -1) @ B.T
    for _ in range(3):
        for q0, q1, rad in solids:
            e = q1 - q0; u = np.clip((G - q0) @ e / (e @ e), 0, 1)[..., None]; m = G - (q0 + e * u); D = np.linalg.norm(m, axis=-1, keepdims=True); R = rad + 1.1; o = unit(m + nn[None] * 1.5 + V(0, 0, -.8) * wind); G[1:] = np.where(D < R, G + o * (R - D), G)[1:]
        K2 = np.pad(G, ((0, 0), (1, 1), (0, 0)), 'edge'); G2 = (K2[:, :-2] + 2 * K2[:, 1:-1] + K2[:, 2:]) / 4; G2[1:-1] = (G2[:-2] + 2 * G2[1:-1] + G2[2:]) / 4; G[2:] = G2[2:]
    low_ = np.maximum(0, .8 - G[..., 1:2]); G = G + low_ * (V(0, 1, 0) + nn[None] * .5)      # on the floor it spreads instead of sinking in
    fold = np.array([[.24 * max(-1., 1.5 * math.sin(a * .19 + .9 * i / rows + .5 * math.sin(ph))) * min(1, .35 + i / rows) - .04 for a in th] for i in range(rows)])
    mark = lambda r, c: 3 <= r <= 5 and abs(c - (cols - 6) + (r - 3) * 2.2) < 1.35      # the small golden stroke on her hip
    edge = lambda r, c: 'gold' if r >= rows - 2 or c in (0, 1, cols - 3, cols - 2) and r > 1 or mark(r, c) else 'coat'
    if kind != 'coat':
        rim = {'panels': lambda r, c: L[c] > 12 and (r >= rows - 2 or L[c] < 19), 'robe': lambda r, c: r >= rows - 2 or c in (0, 1, cols - 3, cols - 2), 'flaps': lambda r, c: r >= rows - 3 and L[c] > 9, 'hakama': lambda r, c: False, 'short': lambda r, c: False}[kind]; cloth_ = 'skirt' if kind == 'hakama' else 'coat'; edge = (lambda r, c: 'gold' if r == rows - 3 else 'skirt') if O.get('rich') else (lambda r, c: 'trim' if rim(r, c) else cloth_)
        if kind == 'hakama': fold = np.array([[.34 * max(-1., 1.7 * math.sin(a * .30 + .25 * math.sin(ph))) * min(1, .5 + i / rows) - .02 for a in th] for i in range(rows)])
    S.grid(G, 'skirt', edge, inside='vio', tone=fold)
    if O.get('rich'):                                                                     # white blossoms scattered over the cloth
        Ng = unit(np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1))); Ng = Ng * np.sign((Ng * nn[None]).sum(-1, keepdims=True) + 1e-9)
        for a_, r_, z_ in ((38, 11, 1.), (62, 8, .75), (84, 12, 1.), (118, 9, .8), (148, 12, 1.), (182, 10, .8), (212, 12, 1.), (246, 8, .8), (276, 12, 1.), (304, 9, .75), (326, 12, 1.)): c_ = int(np.argmin(abs(th - a_))); blossom(S, G[r_, c_], Ng[r_, c_], z_, 'petal', 'gold')
    # ---- the lining shows under the hem at both sides and behind
    if kind == 'coat':
        keep = [j for j, a in enumerate(th) if 62 < a < 298]; low = G[-3:, keep].copy(); d = unit(low[-1] - low[0]); m = np.array([min(1, (th[j] - 62) / 25, (298 - th[j]) / 25) for j in keep])[:, None]
        lin = np.stack([low[-1] - d * 1.5 + (d * lerp(1, .8, wind) + V(0, -.25, 0)) * q * 5.2 * m * abs(np.sin(np.radians(th[keep])))[:, None] ** .7 - unit(low[-1] - base) * 0 for q in np.linspace(0, 1, 5)]); S.grid(lin - unit(np.gradient(low[-1], axis=0)) * 0, 'lining', 'vio', inside='vio')
    # ---- sash ends in front
    for x, l, m, o in (((-1.5, 14, 'gold', 0.), (.4, 16, 'vio', .9), (2.4, 13, 'gold', 1.7)) if O['belt'] == 'gold' else () if O['neck'] == 'mandarin' else ((-2.2, 13, 'trim', 0.), (2.2, 10.5, 'trim', 1.7)) if O['belt'] == 'obi' else ((-1.8, 15, 'sash', 0.), (2., 13, 'sash', 1.7))):
        d0 = V(0, -1, 0) + B[:, 2] * .12; P = stream(C[6] + B @ V(x, 0, 5.9), d0, V(0, -1, 0) * (1 - wind * .55) + unit(V(*p['aim'])) * wind * .9 + V(np.sign(x) * wind * .5, 0, .25 * wind), l, 12, 3., .12 + .3 * wind, ph, 4., (1, 0, 0), ofs=o)
        P = go_(f'sash{x}', P, hold=.5, end=.03)
        for q0, q1, rad in solids:
            e = q1 - q0; u = np.clip((P - q0) @ e / (e @ e), 0, 1)[:, None]; g = P - (q0 + e * u); D = np.linalg.norm(g, axis=1, keepdims=True); P = np.where(D < rad + 1.5, P + unit(g + V(0, 0, 2.5)) * (rad + 1.5 - D), P)
        for _ in range(3): P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4
        S.tube(P, np.linspace(.6, .95, 13), .4, B[:, 0], f'sash{m}', m, n=8); O['belt'] == 'obi' and S.ball(P[-1], (1.35, 1.5, 1.35), B, f'bell{x}', 'gold', n=8)
    # ---- arms
    hands, palms = {}, {}
    for s in (1, -1):
        sh = at(20.6, 7.9 * s, 0)
        if 'reach' in p and p.get('swing', 1.) > 0:                                            # the shoulder goes with the arm: forward in a blow, up when the hand rises, so the arm grows out of the back and is no stick on a doll
            r_ = V(*p['reach'][s]); q_ = unit(r_); sh = sh + q_ * V(1.2, 1.5, 2.6) * float(smooth((np.linalg.norm(r_) - 13) / 8)) * min(1., max(0., 1.5 + 1.6 * q_[1]))      # not when it just hangs
        if 'reach' in p: K, H_ = limb(sh, sh + V(*p['reach'][s]), UP, FORE, unit(V(*p['pole'][s]))); d1, d2 = unit(K - sh), unit(H_ - K)
        else: d1, d2 = (unit(V(*q)) for q in p['arm'][s])
        E = sh + d1 * UP; W = E + d2 * FORE; n = f'arm{s}'; sid = unit(np.cross(d1, V(0, 0, 1)) + V(.3 * s, 0, 0)); u = np.linspace(0, 1, 9)
        if O['sleeve'] == 'short':
            S.tube([lerp(sh - d1 * 1.8, sh + d1 * 7.4, t) for t in u], np.interp(u, [0, .2, .6, 1], [2., 3.7, 3.9, 4.3]), np.interp(u, [0, .2, .6, 1], [2., 3.6, 3.7, 4.1]), sid, 'sleeve%d' % s, lambda r, c: 'gold' if r >= 7 else 'coat', n=14)
        elif O['sleeve'] in ('cap', 'none'):
            e_ = 3.6 if O['sleeve'] == 'cap' else 1.6; S.tube([lerp(sh - d1 * 1.8, sh + d1 * e_, t) for t in u], np.interp(u, [0, .3, 1], [2., 3.4, 3.7]), np.interp(u, [0, .3, 1], [2., 3.4, 3.6]), sid, 'sleeve%d' % s, lambda r, c: 'trim' if r >= 6 else 'coat', n=14)
        else:
            wide = O['sleeve'] == 'wide'; Q = spline([sh - d1 * 1.8, sh + d1 * 5, E + unit(sh + W - 2 * E) * .3, E + d2 * 4, W - d2 * ((.2 + 1.9 * p.get('swing', 1.) * float(smooth(((d1 @ d2) - .80) / .18)) + 4.2 * float(smooth(d2[1] * 1.15))) if wide else 3.6)], 24); u = np.linspace(0, 1, 24); half = np.interp(u, [0, .15, .5, 1], [2., 3.7, 4.0 if wide else 3.7, 4.1 if wide else 4.3]); drop = np.interp(u, [0, .15, .42, .7, 1], [2., 3.7, 4.3, 6.6, 9.2]) if wide else half
            t_ = unit(np.gradient(Q, axis=0)); hang = np.array([E + d2 * 5 + V(0, -1.2 * q, 0) for q in range(9)]); hang = go_('hang%d' % s, hang, flow=dict(late=4.5, pull=.42 if p.get('swing', 1.) > 0 else .26, most=2.3 if p.get('swing', 1.) > 0 else 1.5, wave=.18 if p.get('swing', 1.) > 0 else .16, beat=.13, ofs=1.7 * s)) if sim else hang; fall_ = unit(hang[-1] - hang[0]) if sim else V(0, -1, 0) * (1 - .45 * wind) + unit(V(*p['aim'])) * (.32 + .5 * wind) + V(.10 * s, 0, 0); h_ = fall_ - t_ * (t_ @ fall_)[:, None]; k_h = np.clip(np.linalg.norm(h_, axis=1) / .85, 0, 1) ** 1.3; drop = half + (drop - half) * k_h * (1 - .30 * (1 - float(d1 @ d2))) * (1 - .45 * float(smooth(-(Mc.T @ d1)[2] * 1.4))); h_ = unit(h_ + 1e-6); Q = Q + h_ * ((drop - half) * .74)[:, None]; sd = np.cross(t_, h_)
            S.tube(Q, half, drop, sd, 'sleeve%d' % s, (lambda r, c: 'trim' if r >= 21 or r == 5 else 'gold' if r == 19 else 'coat') if O.get('rich') else lambda r, c: 'trim' if r >= 21 and wide else 'coat', n=20, inside='vio', tone=lambda u, b, far=.19 * float(smooth((s * math.sin(math.radians(p.get('yaw', 90))) - .2) / .5)) * ('reach' in p and p.get('swing', 1.) > 0): .13 * np.sin(2 * b + 9 * u) + .08 * np.sin(17 * u + b) - far)      # the far sleeve lies in shade, so the two arms do not melt into one white shape
            if O.get('rich'):
                for r_, z_, k_ in ((16, 1.05, .30), (12, .7, -.1)):
                    for w_ in (1, -1): blossom(S, Q[r_] + unit(sd[r_]) * w_ * half[r_] * .96 + h_[r_] * drop[r_] * k_, unit(sd[r_]) * w_, z_, 'rose', 'gold')
        P = spline([sh + d1 * 4, sh + d1 * 9, E + unit(sh + W - 2 * E) * .3, E + d2 * 2.2, W], 20); S.tube(P, np.interp(range(20), [0, 9, 13, 19], [2.5, 2.3, 2.3, 1.7]), np.interp(range(20), [0, 9, 13, 19], [2.5, 2.3, 2.3, 1.7]), sid, n, 'skin', n=12)
        if O['guard'] == 'guard':
            u = np.linspace(0, 1, 12); S.tube([lerp(E + d2 * 1.6, W + d2 * .6, t) for t in u], np.interp(u, [0, .12, .3, 1], [2.95, 2.75, 2.75, 2.25]), np.interp(u, [0, .12, .3, 1], [2.95, 2.75, 2.75, 2.25]), sid, 'guard%d' % s, 'guard', n=14, tone=lambda u, b: .17 * np.sin(u * 21 + 1.2 * np.sin(b)) - .06)
        elif O['guard']:
            a_, tone_ = (E - d1 * 3.4, .05) if O['guard'] == 'long' else (E + d2 * 2.4, .0); Q = spline([a_, E + unit(sh + W - 2 * E) * .3 + d2 * .1, E + d2 * 5, W + d2 * .8], 16) if O['guard'] == 'long' else [lerp(a_, W + d2 * 1.2, t) for t in np.linspace(0, 1, 16)]; S.tube(Q, np.linspace(2.9, 2.2, 16), np.linspace(2.9, 2.2, 16), sid, 'guard%d' % s, lambda r, c: 'trim' if r == 0 and O['guard'] == 'long' else 'guard', n=14, tone=lambda u, b: .20 * np.sin(u * 30 + 1.4 * np.sin(b)) - .02)
        if p.get('only'): S.drawn = getattr(S, 'drawn', []) + [(W, d2, p['grip'][s] if 'grip' in p else p.get('open', 0.))]; continue
        M = np.stack([unit(np.cross(d2, V(0, 0, 1)) + 1e-6), -d2, np.zeros(3)], 1); M[:, 2] = np.cross(M[:, 0], M[:, 1]); hands[s] = W; palms[s] = W + d2 * 4.
        rel = p.get('open', 0.) if 'grip' not in p else p['grip'][s]; drawn = 'reach' in p and p.get('swing', 1.) > 0                      # drawn pixel by pixel in ink.py
        if not drawn: S.ball(W + d2 * 2.7, (2.2, 2.7, 2.5), M, 'hand%d' % s, 'skin')
        if drawn: S.drawn = getattr(S, 'drawn', []) + [(W + d2 * .8, d2, rel)]
        elif .5 < rel < 1.5:
            curl = -.35; f = lambda x, l, r, y=0.: S.tube([W + d2 * 3.6 + M[:, 2] * x, W + d2 * (3.6 + l * .55) + M[:, 2] * x * 1.1 + M[:, 0] * y, W + d2 * (3.6 + l) + M[:, 2] * x * 1.15 + M[:, 0] * (y + curl * s)], [r, r, r * .7], [r, r, r * .7], M[:, 0], 'hand%d' % s, 'skin', n=8)
            f(-1.5, 4.2, 1.); f(-.3, 5.2, 1.05); f(1.4, 5.4, .95); S.tube([W + d2 * 1.8 + M[:, 2] * 1.6, W + d2 * 3.4 + M[:, 2] * 3., W + d2 * 5. + M[:, 2] * 3.4], [1., .95, .7], [1., .95, .7], M[:, 0], 'thumb%d' % s, 'skin', n=8)
        elif rel <= .5:                                                                    # a fist: broader than the wrist, four knuckles in front, the thumb laid across
            S.ball(W + d2 * (4.5 + 1.1 * rel) + M[:, 2] * -.3, (2.6 - .5 * rel, 2.4 + .7 * rel, 3.0 - .3 * rel), M, 'hand%d' % s, 'skin', tone=lambda e, a: .10 - .34 * (np.cos(e) < -.45) * (np.abs(np.sin(e) * np.sin(a)) < .30))
            S.tube([W + d2 * 2.4 + M[:, 2] * 2.5, W + d2 * 4.2 + M[:, 2] * 2.9, W + d2 * 5.6 + M[:, 2] * 1.6], [1.0, 1.1, .8], [1.0, 1.1, .8], M[:, 0], 'thumb%d' % s, 'skin', n=8, tone=lambda u, b: .12 + 0 * u * b)
        else:                                                                             # two fingers up, the rest folded: the sign
            S.ball(W + d2 * 4.1, (2., 1.9, 2.3), M, 'hand%d' % s, 'skin'); S.tube([W + d2 * 4., W + d2 * 7., W + d2 * 10.2], [1.05, 1.05, .8], [1.05, 1.05, .8], M[:, 0], 'fing%d' % s, 'skin', n=8)
    if p.get('only'): return S
    # ---- head: a dark skull behind the drawn face, the tail of hair, two reddish braids, the scarf ends
    hc = neck + V(0, 13.6 - LOW, 0) + V(*p['head']) + unit(Mc @ V(0, 1, 0)) * 0; S.ball(hc + rot('y', p.get('look', 0.)) @ V(0, .3, -1.2), (7.6, 8.6, 8.2), rot('y', p.get('look', 0.)), 'skull', 'hair', n=18, tone=lambda e, a: .20 * np.cos(9 * a + 2.2 * e) - .04)
    solid_body = [(C[4], C[20], 6.2), (hc + V(0, 1, -1), hc + V(0, 1.1, -1), 8.)]
    front = min(1., max(0., (math.cos(math.radians(p.get('yaw', 90))) - .72) / .10)) if 'reach' in p or p.get('fan') else 0.; front = p.get('front', front); behind = max(0., -math.cos(math.radians(p.get('yaw', 90)))); away = p.get('away', 0.)

    def swung(P, way, spread=0.):
        """From the front everything that streams back would stand on her head like a crown, so there it falls to one side, the hair to her left, the scarf to her right. From behind the hair makes room for the hand that strikes."""
        z = P[0, 2] - P[:, 2]; Q = P.copy(); lie = z * front; sn_ = max(0., way * math.sin(math.radians(p.get('yaw', 90)))); Q[:, 0] += way * (.62 + spread + 1.1 * sn_) / math.sqrt(1 - min(.6, sn_) ** 2) * np.maximum(0, lie); Q[:, 2] += lie * .72; Q[:, 1] -= (.10 + 1.1 * spread) * np.maximum(0, lie)
        if way > 0: Q[:, 0] -= away * behind * .38 * np.maximum(0, P[0, 1] - P[:, 1])
        return Q
    aim = unit(V(*p['aim'])); fall = unit(V(-.02, -1, -.35)); go = unit(fall * (1 - wind) + aim * wind); Lk = rot('y', p.get('look', 0.)); looks = lambda P: hc + (np.asarray(P) - hc) @ Lk.T; tie = hc + V(0, 10.6, -5.6); veil = unit(V(*p.get('scarf', p['aim'])))
    middle = None; up_ = V(0, 1, 0)
    for i, (a0, c0, steep, across, l, w0, tn, bow, hook) in enumerate(HAIR):
        n = 28; e_ = math.radians(steep); g = unit(V(across, -math.sin(e_), -math.cos(e_))); P = [tie + V(a0 * 2.6, -.5, c0 * 1.2)]; d0 = unit(V(a0 * .7, .95, c0 * .8)); out = unit(np.cross(g, V(1, 0, 0))); out = -out if out[2] > 0 else out
        end = unit(V(across * .7, -1, -.25)) if hook > 0 else unit(V(across * 1.4 + .1, .15, -1))
        for m in range(n):
            s = (m + .5) / n; t = float(smooth(s / .34)); e = float(smooth((s - .64) / .40)) * abs(hook); S_ = bow * math.sin(7.2 * s + .9 * i) * t * (1 - .5 * e)
            P.append(P[-1] + unit(unit(d0 * (1 - t) + g * t) * (1 - .92 * e) + end * e + (out + V(.4 * math.copysign(1, across), 0, 0)) * S_ + up_ * .10 * math.sin(ph - 5.6 * s + i * .9)) * l * 1.06 / n)
        P = looks(P)
        if sim:
            P = go_(f'lock{i}', P, flow=dict(late=6.5 + 1.1 * math.sin(i * 1.9), mate='lock0' if i else None, pull=.23 + .03 * math.sin(i * 2.7), most=1.15, ofs=i * .55, wave=.13))
        P = swung(clear(P, solid_body), 1, .16 * math.sin(i * 2.4 + 1.)); u = np.linspace(0, 1, n + 1); w0 *= 1 - .24 * max(0., -math.cos(math.radians(p.get('yaw', 90)))); P[:, 0] = P[0, 0] + (P[:, 0] - P[0, 0]) * (1 - .22 * max(0., -math.cos(math.radians(p.get('yaw', 90))))); P = P + (V(math.cos(math.radians(p.get('yaw', 90))), 0, math.sin(math.radians(p.get('yaw', 90))))[None] * ((1.5 + 1.5 * behind) * u ** .8 * np.sin(6.8 * u + 1.5 * (i % 3) + .06 * i - 2 * ph))[:, None]) + up_[None] * (1.5 * (1 - behind) * u ** .8 * np.sin(7.4 * u + 1.5 * (i % 3) + .06 * i - 2 * ph))[:, None]; middle = P if i == 0 else middle; w = w0 * np.interp(u, [0, .1, .3, .58, .82, 1], [.45, .8, 1.16, .98, .44, .05]); S.tube(P, w, w * .8, V(1, .1, .35) + .9 * V(math.sin(i * 2.1), math.cos(i * 1.7), 0), f'lock{i}', (lambda r, c, i=i: 'streak' if (c + 3 * i) % 16 in (2, 3) or i % 4 == 0 and (c + 3 * i) % 16 in (10, 11, 12) else 'hair') if O.get('hair') and O.get('tailstreak', True) else 'hair', n=16, tone=lambda u, b, i=i, tn=tn, rear=max(0., -math.cos(math.radians(p.get('yaw', 90)))) * (p.get('swing', 1.) > 0): 1.5 * tn + .03 + .24 * np.cos(2 * b + i + 2. * u) + .12 * np.cos(5 * b + 2 * i) - .14 * u ** 2 - rear * (.10 + .30 * smooth((u - .12) / .5) + .16 * (i % 3 - 1)))      # from behind the light falls straight on the tail: every third lock and the lower half lie in shadow, or it is one white sheet
    for j, (x, y, z_, d1, d2, l, w0, tn) in enumerate(LOOSE):
        n = 12; P = [hc + V(x, y, z_)]; d1, d2 = unit(V(*d1)), unit(V(*d2))
        for m in range(n): t = float(smooth((m + .5) / n * 1.1 - .1)); P.append(P[-1] + unit(d1 * (1 - t) + d2 * t) * l / n)
        P = looks(P); P = go_(f'loose{j}', P, flow=dict(late=3.4, pull=.17, most=1.3, wave=.20, beat=.13, ofs=.9 * j)) if sim else P; u = np.linspace(0, 1, n + 1); w = w0 * np.interp(u, [0, .2, .5, .8, 1], [.9, 1.1, .95, .5, .1]); S.tube(P, w, w * .8, V(.5, .3, .7), f'lock{60 + j}', 'hair', n=8, tone=lambda u, b, tn=tn: tn + .14 * np.cos(2 * b) - .10 * u)
    P = np.array([hc + V(0, 2 - .8 * m, 2) for m in range(13)]); S.sway = (go_('fringe', P, flow=dict(late=3., pull=.15, most=1., wave=.17, beat=.12)) - P)[-1] if sim else np.zeros(3)
    if O.get('ribbon'):                                                                     # a ribbon round the hair tie: two loops, two long ends that fly with the hair
        kn = tie + V(0, 2.2, .6)
        for s in (1, -1):
            d_ = unit(V(.95 * s, .42, -.12)); t = np.linspace(0, 1, 9); S.tube([kn + d_ * (2 + 9. * q) for q in t], 1., 3. * np.sin(math.pi * np.clip(t * .82 + .09, 0, 1)) ** .7, V(0, .2, 1), 'ribbon%d' % s, 'bow', n=12, tone=lambda u, b: .22 * np.cos(3 * b + 4 * u) - .10 * (1 - u))
            P = stream(kn + V(4.5 * s, .5, 0), unit(V(.9 * s, .1, -.5)), unit(V(.35 * s, -.9, -.5)) * (1 - .5 * wind) + aim * .5 * wind, 21, 16, 2.6, .22, ph, 5., (1, 0, .3), ofs=1.4 * s); P = clear(go_('end%d' % s, P, flow=dict(late=5.5, pull=.28, most=1.5, wave=.24, beat=.14, ofs=1.3 * s)), solid_body); S.tube(P, np.interp(np.linspace(0, 1, len(P)), [0, .2, .85, 1], [.7, 1.3, 1.5, .3]), .6, V(.5, .8, .3), 'end%d' % s, 'bow', n=8, tone=lambda u, b: .18 * np.sin(12 * u))
    T0 = unit(np.gradient(middle, axis=0)); m0 = len(middle) - 1; y_ = math.radians(p.get('yaw', 90)); ex, ey, ez = V(math.cos(y_), 0, math.sin(y_)), V(0, 1, 0), V(-math.sin(y_), 0, math.cos(y_)); fl = lambda v: V(v @ ex, v @ ey); at_ = lambda q, X: np.array([np.interp(min(1, q) * m0, range(m0 + 1), X[:, c]) for c in range(3)])
    for j, (s0, way, l, w0, tn, hook) in enumerate(FLICK):                                 # drawn for the eye, as in the picture: hooks that stand out from the edge of the tail, one after another
        P = [at_(s0, middle) - ez * 2.2]; n = 12; l = l * (1 - .3 * behind) * ((1 + .35 * min(1, 2 * max(0, .95 - abs(math.sin(y_))))) if s0 > .1 else .15 + .85 * abs(math.sin(y_)) ** 2); c0 = fl(at_(s0, middle) - hc - V(0, 6, 0)); t0 = fl(at_(s0 + .08, T0)); side_ = math.tanh(4 * (-t0[1] * c0[0] + t0[0] * c0[1]) / (np.linalg.norm(c0) + 1e-6)); sw = abs(math.sin(y_)) ** .5; sg = way * (1 - sw + sw * side_)
        for q in range(n):
            t = (q + .5) / n; t2 = fl(at_(s0 + .16 * t, T0)); t2 = t2 / (np.linalg.norm(t2) + .15); o = V(-t2[1], t2[0]) * sg; a = math.radians(34 + 64 * hook * t ** 1.5 + 7 * math.sin(ph * 2 - 4 * t + j)); d = o * math.cos(a) + t2 * math.sin(a); P.append(P[-1] + unit(ex * d[0] + ey * d[1] + ez * .02) * l / n)
        P = np.array(P); u = np.linspace(0, 1, n + 1); w = w0 * np.interp(u, [0, .15, .45, .8, 1], [1., 1.1, .95, .5, .1]); S.tube(P, w, w * .8, V(.6, .2, .6), f'lock{90 + j}', 'streak' if O.get('hair') and O.get('tailstreak', True) and j in (2, 4) else 'hair', n=8, tone=lambda u, b, tn=tn: tn + .16 * np.cos(2 * b) - .12 * u)
    if O.get('sidelocks'):                                                                # loose strands before her ears: broad at the root, a soft S, a fine tip; they stream and settle like the rest of her hair
        for s in (1, -1):
            for j, (x_, y_, z_, l_, w_, s_b, late_, pull_) in enumerate(((6.3, -2.2, 3.4, 24., 1.4, 1., 5.4, .20), (6.9, -3.0, 2.0, 17., .95, -1.2, 4.4, .25))):
                P = stream(hc + V(x_ * s, y_, z_ + 2.2 * wind), unit(V(.55 * s, -1, .35)), V((.10 + .10 * j) * s, -1, .12) * (1 - .4 * wind) + aim * .55 * wind + V(.12 * s, .1, 0) * wind, l_, 18, 2.4, .14 + .16 * wind, ph, 4.4, (1, 0, 0), ofs=s + 1.6 * j); u = np.linspace(0, 1, len(P))
                P = P + V(s, 0, 0)[None] * (1.5 * s_b * np.sin(6.0 * u) * u ** .5 * np.interp(u, [0, .3, 1], [0, 1, .9]))[:, None]; P = go_('side%d%d' % (s, j), P, flow=dict(late=late_, pull=pull_, most=1.5, wave=.17, beat=.14, ofs=1.3 * s + 1.9 * j)) if sim else P; P = clear(P, solid_body[:1])
                w = w_ * np.interp(u, [0, .15, .4, .7, 1], [.7, 1., 1., .62, .16]); S.tube(P, w, w * .8, V(1, .1, .4), 'braid%d%d' % (s, j), 'streak', n=10, tone=lambda u, b, j=j: .06 - .10 * j + .22 * np.cos(2 * b + 3 * u + j) - .16 * u ** 2)
    for s in () if 'sidelocks' in O else (1, -1):
        P = stream(hc + V(6.4 * s, -5.5, 3.5 + 2.5 * wind), V(.8 * s, -1, .3), V(.10 * s, -1, .2) * (1 - .4 * wind) + aim * .55 * wind + V(.12 * s, .1, 0) * wind, 17, 16, 2.6, .16 + .22 * wind, ph, 4.4, (1, 0, 0), ofs=s); P = go_('braid%d' % s, P, flow=dict(late=4., pull=.13, most=1.4)); S.tube(P, .72, .72, V(1, 0, 0), 'braid%d' % s, lambda r, c: 'rust' if r % 5 == 4 else 'braid', n=8)
    if not O['tails']: S.joints = {'hand1': hands[1], 'hand-1': hands[-1], 'palm1': palms[1], 'palm-1': palms[-1], 'foot1': V(*p['ank'][1][:3]), 'foot-1': V(*p['ank'][-1][:3]), 'hip': hip, 'chest': at(16), 'neck': neck}; return S, hc
    slim_ = .62 if O['tails'] == 'belt' else 1.; root = at(21.5, -3.2, -4.6) if O['tails'] == 'scarf' else at(8., -1.5, -5.6); sc = unit(veil * (.45 + .55 * wind) + V(-.62, -.05, .1) * (1 - wind))
    for i, (dy, l, o, sp) in enumerate(((.8, 43, 0., -.06 + .32 * wind), (-1.2, 40, 1.3, -.62 + .68 * wind))):
        P = stream(root + V(0, dy, 0), unit(V(-.7, .35 - .8 * i, -.6)), sc + V((-.42 if i else .34) * wind, sp, 0), l, 26, 3.4, (.36 + .16 * wind) * gust, ph, 6.2, (.3, 0, 1), sag=.5 * (1 - wind), ofs=o + 1.6); P = clear(go_(f'tail{i}', P, flow=dict(late=8. + 2 * i, pull=.36, most=1.25, sway=.3, wave=.75, beat=.15, ofs=1.7 * i)), solid_body); sn = math.sin(math.radians(p.get('yaw', 90))); turned = smooth((abs(sn) - .5) / .18); P = swung(P, -(1 - turned) - math.copysign(turned, sn)); u = np.linspace(0, 1, 27); w = np.interp(u, [0, .1, .35, .7, .9, 1], [1.6, 2.8, 3.9, 3.5, 2.1, .15]) * slim_; yv = math.radians(p.get('yaw', 90)); ez = V(-math.sin(yv), 0, math.cos(yv)); flat = min(1., 1.5 * abs(math.cos(yv))); ex = V(math.cos(yv), 0, math.sin(yv)); P = P - ez * 15 * p.get('tuck', 0.); sx = (P - P[0]) @ ex; P = P - ex * (np.maximum(0, sx) * 1.75 * p.get('tuck', 0.) * min(1., 1.6 * behind))[:, None]; P[:, 1] += (1.2 + 1.9 * flat) * u ** .7 * np.sin(6.6 * u - 2 * ph + 1.9 * i)      # the ribbon bows as it flies, and never lies over the leg that kicks
        up = unit(np.cross(unit(np.gradient(P, axis=0)), V(.9, 0, .45))); tw = np.sin(ph - 5.6 * u + o)[:, None] * (.5 + .5 * wind); up = unit(up + V(.6, 0, -.6) * tw); face = unit(np.cross(unit(np.gradient(P, axis=0)), ez)); face = face * np.sign((face * up).sum(1).sum() + 1e-9); up = unit(up * (1 - flat) + face * flat + ez * (.75 * np.sin(5.2 * u - 2 * ph + i))[:, None] * flat); a = np.linspace(-1, 1, 9); G = np.stack([P + up * (w * q)[:, None] for q in a], 1)
        thin = .95 + .95 * abs(math.cos(math.radians(p.get('yaw', 90)))); S.tube(P, np.minimum(w, thin), np.minimum(w, thin), V(.3, 0, 1), f'tail{i}', 'red', n=8, tone=lambda u, b: 0 * u - .12)      # never thinner than a pixel when it turns its edge
        S.grid(G, f'tail{i}', 'red', inside='red', tone=.05 + .27 * np.sin(a * 6.2 + 1. + .8 * i)[None] + .12 * np.sin(ph - 5.6 * u + o + 2.2)[:, None] - .1 * (u < .12)[:, None])
    S.joints = {'hand1': hands[1], 'hand-1': hands[-1], 'palm1': palms[1], 'palm-1': palms[-1], 'foot1': V(*p['ank'][1][:3]), 'foot-1': V(*p['ank'][-1][:3]), 'hip': hip, 'chest': at(16), 'neck': neck}
    return S, hc
