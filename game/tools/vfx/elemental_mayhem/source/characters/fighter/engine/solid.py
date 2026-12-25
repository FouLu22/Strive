"""A small 3D renderer that ends in pixel art. Shapes are swept tubes, ellipsoids and cloth sheets, each triangle knows its part and its material.
X = her left, Y = up, Z = the way she faces. One unit is one pixel of the finished picture."""
import math

import numba as nb
import numpy as np

SS = 5                                                                                    # samples across one finished pixel


def unit(v):
    v = np.asarray(v, float); return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)


def rot(ax, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    return np.array({'x': [[1, 0, 0], [0, c, -s], [0, s, c]], 'y': [[c, 0, s], [0, 1, 0], [-s, 0, c]], 'z': [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[ax], float)


class Scene:
    def __init__(s): s.V, s.T, s.A, s.n, s.parts = [], [], [], 0, {}

    def part(s, name): return s.parts.setdefault(name, len(s.parts) + 1)

    def grid(s, P, part, mat, inside=None, tone=None, wrap=False, group=None):
        """P: rows x cols x 3. mat: a name, or a function (row, col) -> name. tone: rows x cols, added to the light."""
        R, C = P.shape[:2]; idx = np.arange(R * C).reshape(R, C); a = idx[:-1]; b = idx[1:]
        if wrap: a0, a1, b0, b1 = a, np.roll(a, -1, 1), b, np.roll(b, -1, 1)
        else: a0, a1, b0, b1 = a[:, :-1], a[:, 1:], b[:, :-1], b[:, 1:]
        du = np.gradient(P, axis=0) if R > 1 else 0
        dv = (np.roll(P, -1, 1) - np.roll(P, 1, 1)) if wrap else np.gradient(P, axis=1)
        N = unit(np.cross(du, dv)); r, c = a0.shape; pid = s.part(part)
        m = np.array([[MAT[mat(i, j) if callable(mat) else mat] for j in range(c)] for i in range(r)]) if callable(mat) else np.full((r, c), MAT[mat])
        k = MAT[inside] if inside else -1
        t = np.zeros((R, C)) if tone is None else np.broadcast_to(tone, (R, C))
        T = np.concatenate([np.stack([a0, b0, a1], -1).reshape(-1, 3), np.stack([a1, b0, b1], -1).reshape(-1, 3)]) + s.n
        A = np.stack([np.full(r * c, pid), m.ravel(), np.full(r * c, k)], -1)
        s.V.append(np.concatenate([P.reshape(-1, 3), N.reshape(-1, 3), t.reshape(-1, 1)], 1)); s.T.append(T); s.A.append(np.concatenate([A, A])); s.n += R * C

    def tube(s, path, wide, deep, side, part, mat, n=18, tone=None, square=1., inside=None):
        """A swept ellipse. side: the direction of its width (one vector or one per point). tone(u, a): u along 0..1, a round it."""
        P = np.asarray(path, float); t = unit(np.gradient(P, axis=0)); side = np.broadcast_to(np.asarray(side, float), P.shape); w = unit(side - (side * t).sum(-1, keepdims=True) * t); d = np.cross(t, w)
        a = np.linspace(0, 2 * math.pi, n, endpoint=False); wide, deep = (np.broadcast_to(np.asarray(q, float), len(P)) for q in (wide, deep)); f = lambda v: np.sign(v) * np.abs(v) ** square
        G = P[:, None] + f(np.cos(a))[None, :, None] * (w * wide[:, None])[:, None] + f(np.sin(a))[None, :, None] * (d * deep[:, None])[:, None]
        G = G[:, ::-1]                                                                     # so that the outside is the front
        s.grid(G, part, mat, inside=inside, wrap=True, tone=None if tone is None else tone(np.linspace(0, 1, len(P))[:, None], a[::-1][None]))

    def ball(s, c, r, M, part, mat, n=12, tone=None):
        e = np.linspace(.02, math.pi - .02, n); a = np.linspace(0, 2 * math.pi, n + 6, endpoint=False)
        G = np.stack([np.sin(e)[:, None] * np.cos(a), np.cos(e)[:, None] * np.ones_like(a), np.sin(e)[:, None] * np.sin(a)], -1) * np.asarray(r, float)
        s.grid(np.asarray(c, float) + (G @ np.asarray(M).T)[:, ::-1], part, mat, wrap=True, tone=None if tone is None else tone(e[:, None], a[::-1][None]))

    def done(s): return np.concatenate(s.V), np.concatenate(s.T), np.concatenate(s.A)


NAMES = 'none skin coat gold red leather plum vio hair orange boot sole braid rust belt lace guard trim sash under wrap skirt petal rose streak bow wood rope straw'.split(); MAT = {n: i for i, n in enumerate(NAMES)}


class Cam:
    def __init__(s, yaw, pitch=8., W=150, H=120, cx=75., ground=108., slant=None):
        a, p = math.radians(yaw), math.radians(pitch); s.W, s.H, s.cx, s.g = W, H, cx, ground
        right = np.array([math.cos(a), 0, math.sin(a)]); near = np.array([-math.sin(a), 0, math.cos(a)]); up = np.array([0, 1., 0])
        s.x, s.y, s.z = right, up * math.cos(p) - near * math.sin(p), near * math.cos(p) + up * math.sin(p); s.ny = s.y
        if slant is not None: s.y, s.z, s.ny = up - near * slant, near + up * .14, up * math.cos(p) - near * math.sin(p)      # the way the game shows its floor: heights keep their full length, whatever is nearer stands lower on the screen

    def __call__(s, P): P = np.asarray(P, float); return np.stack([s.cx + P @ s.x, s.g - P @ s.y, P @ s.z], -1)


@nb.njit(cache=True, fastmath=True)
def raster(S, N, tone, T, A, W, H, L):
    z = np.full((H, W), -1e9); part = np.zeros((H, W), np.int32); mat = np.zeros((H, W), np.int32); val = np.zeros((H, W))
    for k in range(len(T)):
        i, j, l = T[k]; x0, y0, x1, y1, x2, y2 = S[i, 0], S[i, 1], S[j, 0], S[j, 1], S[l, 0], S[l, 1]; ar = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(ar) < 1e-9: continue
        lo, hi = max(0, int(min(x0, x1, x2) - .5)), min(W - 1, int(max(x0, x1, x2) + .5)); lu, hu = max(0, int(min(y0, y1, y2) - .5)), min(H - 1, int(max(y0, y1, y2) + .5))
        for y in range(lu, hu + 1):
            for x in range(lo, hi + 1):
                px, py = x + .5, y + .5; b = ((px - x0) * (y2 - y0) - (x2 - x0) * (py - y0)) / ar; c = ((x1 - x0) * (py - y0) - (px - x0) * (y1 - y0)) / ar; a = 1 - b - c
                if a < -1e-6 or b < -1e-6 or c < -1e-6: continue
                d = a * S[i, 2] + b * S[j, 2] + c * S[l, 2]
                if d <= z[y, x]: continue
                nx = a * N[i, 0] + b * N[j, 0] + c * N[l, 0]; ny = a * N[i, 1] + b * N[j, 1] + c * N[l, 1]; nz = a * N[i, 2] + b * N[j, 2] + c * N[l, 2]; m = A[k, 1]; back = nz < 0
                if back:
                    if A[k, 2] >= 0: m = A[k, 2]
                    nx, ny, nz = -nx, -ny, -nz
                q = (nx * nx + ny * ny + nz * nz) ** .5 + 1e-9
                z[y, x] = d; part[y, x] = A[k, 0] * 2 + (back and A[k, 2] >= 0); mat[y, x] = m
                val[y, x] = .27 + .70 * (nx * L[0] + ny * L[1] + nz * L[2]) / q + .34 * (nz / q - .80) + a * tone[i] + b * tone[j] + c * tone[l] - (.16 if back and A[k, 2] >= 0 else 0.)
    return z, part, mat, val


@nb.njit(cache=True)
def shrink(z, part, mat, val, weight, SS, H, W):
    """One pixel takes the part that covers most of it (thin trims count more), never a mix of colours."""
    oz = np.full((H, W), -1e9); op = np.zeros((H, W), np.int32); om = np.zeros((H, W), np.int32); ov = np.zeros((H, W)); cov = np.zeros((H, W))
    keys = np.zeros((SS * SS, 2), np.int64); w = np.zeros(SS * SS); v = np.zeros(SS * SS); c = np.zeros(SS * SS); dz = np.zeros(SS * SS)
    for y in range(H):
        for x in range(W):
            n = 0; tot = 0
            for i in range(SS):
                for j in range(SS):
                    yy, xx = y * SS + i, x * SS + j; p = part[yy, xx]
                    if p == 0: continue
                    tot += 1; m = mat[yy, xx]; f = -1
                    for k in range(n):
                        if keys[k, 0] == p and keys[k, 1] == m: f = k; break
                    if f < 0: f = n; keys[f, 0], keys[f, 1] = p, m; w[f] = v[f] = c[f] = dz[f] = 0; n += 1
                    w[f] += weight[m]; v[f] += val[yy, xx]; c[f] += 1; dz[f] += z[yy, xx]
            cov[y, x] = tot / (SS * SS)
            if n == 0: continue
            b = 0
            for k in range(1, n):
                if w[k] > w[b]: b = k
            oz[y, x], op[y, x], om[y, x], ov[y, x] = dz[b] / c[b], keys[b, 0], keys[b, 1], v[b] / c[b]
    return oz, op, om, ov, cov
