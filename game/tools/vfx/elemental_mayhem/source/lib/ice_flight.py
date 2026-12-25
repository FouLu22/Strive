"""ICE IN FLIGHT AND ON THE GROUND, shared by the ice rocks: Fly (a crystal seen from any side while it flies level), dust (powder snow), patch and split (the frost flower and its cracks).
Built on the pure ice kit in spells/III.py."""
from dirs import *
from sim import tree, tidyq, _gx, _gy
from III import TONE, MIST, SHEET, fog, needle3


class Fly:
    """space round a thing that flies level over the ground: a = forward, b = sideways (right hand side), c = up, in true px -> screen x, y and z toward the viewer.
    So a lance is long in the side view and short, with its point going away or coming closer, to the north and the south"""
    def __init__(s, d):
        n = math.hypot(d.dx, d.dy / K); e = math.cos(math.asin(K)); s.d = d; s.A = np.array([d.dx / n, d.dy / n, d.dy / K / n * e]); s.B = np.array([d.ax, d.ay, d.ay / K * e]); s.C = np.array([0, -e, K])
    def at(s, a, b=0., c=0.): return s.A * a + s.B * b + s.C * c

    def needle(s, lay, x, y, nose, aim, L, w, **k):
        """a crystal whose nose is at nose = (a, b, c) and which points along aim = (a, b, c)"""
        v = s.at(*aim); v = v / np.linalg.norm(v); p = s.at(*nose); needle3(lay, x + p[0], y + p[1], math.atan2(v[1], v[0]), L, w, pitch=-math.asin(clamp(v[2], -.97, .97)), **k)


def dust(lay, G, T, cut=.5, cols=MIST, least=7):
    """powder snow: G = density 0..1, T = noise that moves with it. Ragged patches, light edge top left, dark edge bottom right"""
    m = tidyq(((G > .02) & (G + T * .24 > cut)).astype(np.uint8), least, 5) > 0
    if not m.any(): return
    sh = lambda n: np.roll(np.roll(m, n, 0), n, 1); lay.put(m, cols[1]); lay.put(m & ~sh(-1), cols[0]); lay.put(m & ~sh(2) & sh(-1), cols[2]); lay.put(m & ~sh(1) & sh(-2), cols[3])


@lru_cache(None)
def patchmap(R_=27.):
    """-> (T, vein, lit) like III.sheetmap, but a flower of frost round the point (FX, FY)"""
    r = np.random.default_rng(77); t = np.full((H, W), 999, np.float32); im = np.ones((H, W), np.uint8); ve = im.copy()
    def stem(u, v, a, L, t0, rank):
        n = max(3, int(L / 2)); st = L / n; b = r.uniform(-.3, .3) / n
        for i in range(n):
            u2, v2 = u + math.cos(a) * st, v + math.sin(a) * st
            for j in range(4):
                q = j / 3; X, Y = int(round(FX + lerp(u, u2, q))), int(round(FY + lerp(v, v2, q) * K)); im[Y, X] = 0; t[Y, X] = min(t[Y, X], t0 + st * q)
                if rank == 0 and t0 > 5: ve[Y, X] = 0
            u, v, a, t0 = u2, v2, a + b, t0 + st
            if rank < 2 and i % 3 == 2:
                for sg in (-1, 1): l = L * .42 * (1 - i / n) * r.uniform(.7, 1.2) + 2; l > 3 and stem(u, v, a + sg * r.uniform(.8, 1.1), l, t0, rank + 1)
    for a, l in ((.12, 1.22), (.85, .80), (1.45, .95), (2.35, 1.12), (2.95, .86), (3.65, 1.20), (4.45, .98), (5.05, .74), (5.6, 1.14)): stem(0, 0, a, R_ * l, 0, 0)
    ds, lab = cv2.distanceTransformWithLabels(im, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); ys, xs = np.nonzero(im == 0); near = np.zeros(lab.max() + 1, np.float32); near[lab[ys, xs]] = t[ys, xs]; rho = np.hypot(_gx - FX, (_gy - FY) / K); body = rho < R_ * .76 + 8 * fog(21, 12, 2)
    T = np.where(ds < 2.0, near[lab] + ds, 999); T = np.where(body, np.minimum(T, rho + 2), T); return T.astype(np.float32), ve == 0, rho < R_ * .42 + 6 * fog(22, 13, 2)


def patch(st, reach, gone=0.0):
    Tm, ve, lit_ = patchmap(); on = tidyq(cv2.medianBlur((Tm < reach).astype(np.uint8), 3), 12, 10) > 0; lay = st.ground
    if gone > 0: e = cv2.distanceTransform(on.astype(np.uint8), cv2.DIST_L2, 5) + 7 * fog(23, 9, 2); on = on & (e > -7 + (e.max() + 7) * gone); on = tidyq(on.astype(np.uint8), 14, 10) > 0
    if not on.any(): return
    e = cv2.distanceTransform(on.astype(np.uint8), cv2.DIST_L2, 5); q = np.where(e < 1.3, 0, np.where(e < 2.9, 1, 2)); q[(q == 2) & lit_ & (e > 4)] = 3; q[ve & (q > 0)] += 1
    for i, c in enumerate(SHEET): lay.put(on & (q == i), c)


@lru_cache(None)
def cracks(): return [tree(40 + i, (FX + 5 * math.cos(a), FY + 5 * math.sin(a) * K), (FX + l * math.cos(a), FY + l * math.sin(a) * K), jag=.16, forks=2, wob=0, depth=1) for i, (a, l) in enumerate(((.42, 24), (2.65, 23), (3.5, 24), (4.35, 19), (5.75, 25)))]


def split(st, u, heal=0.0, hot=0.0):
    lay = st.ground; on = lay.on()
    for off, col in ((0, hx('#171430')), (1.4, TONE[3] if hot > .5 else TONE[2])):
        for T in cracks():
            for P, rk in T:
                n = len(P)
                for i in range(min(n - 1, int(math.ceil((n - 1) * clamp(u * (1 if rk == 0 else 1.4) - (0 if rk == 0 else .5)))))):
                    w = (2.2, 1.2)[min(1, rk)] * (1 - .6 * i / n) * (1 - heal) - off
                    if w > .35: lay.line([tuple(P[i]), tuple(P[i + 1])], col, max(1, int(round(w))))
    lay.cut(~on)
