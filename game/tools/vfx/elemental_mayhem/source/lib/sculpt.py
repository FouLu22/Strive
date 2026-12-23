"""CREATURES AT THE MAGE'S DETAIL: a small sculpting tool.

A creature is a list of round cones (a tapered limb with round ends) in its own space: x forward, y to its left, z up, one unit is one
unit of the game, and the ground is z = 0. `render` looks at it from the arena's camera and gives a sprite of flat, stepped colours:
every material has its own ramp, neighbouring parts are separated by a dark line, and the figure has a near-black outline. Nothing is
smoothed: alpha is 0 or 255 and every colour comes from a ramp.

    s = Sculpt()
    s.limb((0, 0, 20), (10, 0, 22), 8, 6, 'fur', group='body', blend=4)        parts of one group melt together
    s.lock([(0, 0, 28), (-5, 0, 31), (-11, 0, 30)], 3, 'mane')                 a lock of hair: its own line round it
    picture = render(s, RAMPS, heading=0, scale=4, size=(96, 80), ground=(48, 65))
"""
import math
import numpy as np
from numba import njit, prange
from scipy import ndimage as nd

INK = (24, 15, 41)                  # the outline of the mage, the wolf and the courtyard
PITCH = math.radians(27)            # how far the camera looks down
LIGHT = np.array([-.46, .72, .52]); LIGHT /= np.linalg.norm(LIGHT)      # in the picture: from the upper left, a little in front


class Ramp:
    """Tones from dark to light. at: the light level (0 to 1) where each next tone begins. streak: how much strands break the tones up."""
    def __init__(self, tones, at=None, streak=0., strands=9, line=None, gloss=None, small=False, gap=3.2):
        self.tones = [tuple(int(t[i:i+2], 16) for i in (0, 2, 4)) if isinstance(t, str) else t for t in tones]
        n = len(self.tones); self.at = at or [.30+.55*i/(n-1) for i in range(n-1)]
        self.streak, self.strands, self.gloss, self.small, self.gap = streak, strands, gloss, small, gap
        self.line = tuple(int(line[i:i+2], 16) for i in (0, 2, 4)) if line else tuple(int(c*.45+k*.55) for c, k in zip(self.tones[0], INK))


class Sculpt:
    def __init__(self): self.p, self.groups, self.mats, self.lines = [], {}, {}, 0

    def limb(self, a, b, ra, rb, mat, group=None, blend=1.5, line=None, turn=0.):
        """group: parts with one name melt together over `blend` units. line: parts with one line number have no line between them."""
        if group is None: group = f'_{len(self.p)}'
        g = self.groups.setdefault(group, len(self.groups)); m = self.mats.setdefault(mat, len(self.mats))
        self.p.append((*a, *b, ra, rb, g, m, (g if line is None else 1000+line), blend, turn)); return self

    def ball(self, a, r, mat, **k): return self.limb(a, (a[0]+1e-3, a[1], a[2]), r, r, mat, **k)

    def chain(self, pts, radii, mat, group=None, blend=1., **k):
        if group is None: group = f'_{len(self.p)}'
        for i in range(len(pts)-1): self.limb(pts[i], pts[i+1], radii[i], radii[i+1], mat, group, blend, **k)
        return self

    def lock(self, pts, r, mat, tip=.25, **k):
        """a tapered lock of hair through the points, thickest a third of the way along"""
        c = curve(pts, max(4, 2*len(pts))); n = len(c)-1
        rad = [r*(max(.0, 1-((i/n-.3)/.7)**1.6) if i/n > .3 else .72+.28*(i/n)/.3)+tip for i in range(n+1)]
        return self.chain(c, rad, mat, **k)


def curve(pts, n):
    """a smooth line through the points (Catmull-Rom)"""
    p = np.array(pts, float)
    if len(p) == 2: return [tuple(p[0]+(p[1]-p[0])*t) for t in np.linspace(0, 1, n+1)]
    q = np.vstack([2*p[0]-p[1], p, 2*p[-1]-p[-2]]); out = []
    for t in np.linspace(0, len(p)-1-1e-9, n+1):
        i = int(t); u = t-i; a, b, c, d = q[i:i+4]
        out.append(tuple(.5*(2*b+(c-a)*u+(2*a-5*b+4*c-d)*u*u+(3*b-a-3*c+d)*u**3)))
    return out


@njit(fastmath=True, cache=True)
def _dist(px, py, pz, P, n, active):
    """distance to the creature and the part that is nearest"""
    best = 1e9; who = -1; gd = 1e9; gw = -1; gn = 1e9; g = -1.
    for j in range(n):
        i = active[j]; q = P[i]
        bx = q[3]-q[0]; by = q[4]-q[1]; bz = q[5]-q[2]; ax = px-q[0]; ay = py-q[1]; az = pz-q[2]
        h = (ax*bx+ay*by+az*bz)/(bx*bx+by*by+bz*bz); h = 0. if h < 0. else (1. if h > 1. else h)
        ax -= bx*h; ay -= by*h; az -= bz*h; d = math.sqrt(ax*ax+ay*ay+az*az)-(q[6]+(q[7]-q[6])*h)
        if q[8] != g:
            if gd < best: best = gd; who = gw
            g = q[8]; gd = d; gw = i; gn = d
        else:
            k = q[11]; e = max(k-abs(gd-d), 0.)/k if k > 0 else 0.
            if d < gn: gn = d; gw = i
            gd = min(gd, d)-e*e*k*.25
    if gd < best: best = gd; who = gw
    return best, who


@njit(fastmath=True, cache=True)
def _noise(x, y, s):
    def h(i, j):
        v = math.sin(i*127.1+j*311.7+s*74.7)*43758.5453; return v-math.floor(v)
    i = math.floor(x); j = math.floor(y); u = x-i; v = y-j; u = u*u*(3-2*u); v = v*v*(3-2*v)
    return (h(i, j)*(1-u)+h(i+1, j)*u)*(1-v)+(h(i, j+1)*(1-u)+h(i+1, j+1)*u)*v


@njit(parallel=True, fastmath=True, cache=True)
def _march(P, right, up, back, W, H, scale, gx, gy, light, strands, ground):
    """for every pixel: the part, the depth, the light level, the gloss"""
    n = len(P); who = np.full((H, W), -1, np.int32); depth = np.full((H, W), -1e9); lit = np.zeros((H, W)); gloss = np.zeros((H, W)); face = np.zeros((H, W)); pos = np.zeros((H, W, 3))
    cx = np.empty((n, 4))
    for i in range(n):
        for e in range(2):
            o = e*3; cx[i, e*2] = P[i, o]*right[0]+P[i, o+1]*right[1]+P[i, o+2]*right[2]; cx[i, e*2+1] = P[i, o]*up[0]+P[i, o+1]*up[1]+P[i, o+2]*up[2]
    for y in prange(H):
        act = np.empty(n, np.int64); every = np.arange(n)
        for x in range(W):
            u = (x+.5)/scale-gx; v = gy-(y+.5)/scale; m = 0
            for i in range(n):
                r = max(P[i, 6], P[i, 7])+P[i, 11]*.5+.6
                if min(cx[i, 0], cx[i, 2])-r < u < max(cx[i, 0], cx[i, 2])+r and min(cx[i, 1], cx[i, 3])-r < v < max(cx[i, 1], cx[i, 3])+r: act[m] = i; m += 1
            if m == 0: continue
            t = 90.; hit = False; w = -1
            for _ in range(110):
                px = right[0]*u+up[0]*v+back[0]*t; py = right[1]*u+up[1]*v+back[1]*t; pz = right[2]*u+up[2]*v+back[2]*t
                d, w = _dist(px, py, pz, P, m, act)
                if d < .012: hit = True; break
                t -= d*.9
                if t < -90.: break
            if not hit or (ground and pz < -.05): continue
            e = .06
            nx = _dist(px+e, py, pz, P, m, act)[0]-_dist(px-e, py, pz, P, m, act)[0]
            ny = _dist(px, py+e, pz, P, m, act)[0]-_dist(px, py-e, pz, P, m, act)[0]
            nz = _dist(px, py, pz+e, P, m, act)[0]-_dist(px, py, pz-e, P, m, act)[0]
            l = math.sqrt(nx*nx+ny*ny+nz*nz)+1e-9; nx /= l; ny /= l; nz /= l
            nl = nx*light[0]+ny*light[1]+nz*light[2]
            occ = 0.
            for s in (1.2, 2.8, 5.): occ += max(0., s-_dist(px+nx*s, py+ny*s, pz+nz*s, P, n, every)[0])/s
            shade = 1.; s = 1.
            for _ in range(14):
                d = _dist(px+nx*.3+light[0]*s, py+ny*.3+light[1]*s, pz+nz*.3+light[2]*s, P, n, every)[0]
                shade = min(shade, max(0., .5+2.5*d/s)); s += max(.5, d)
                if s > 26. or shade <= 0.: break
            q = P[w]; bx = q[3]-q[0]; by = q[4]-q[1]; bz = q[5]-q[2]; L = math.sqrt(bx*bx+by*by+bz*bz); bx /= L; by /= L; bz /= L
            # strands run along the part: the angle round it picks the strand
            hx = -by; hy = bx; hz = 0.; k = math.sqrt(hx*hx+hy*hy)
            if k < .05: hx = 1.; hy = 0.; k = 1.
            hx /= k; hy /= k; kx = by*hz-bz*hy; ky = bz*hx-bx*hz; kz = bx*hy-by*hx
            ang = math.atan2(nx*kx+ny*ky+nz*kz, nx*hx+ny*hy+nz*hz); along = (px-q[0])*bx+(py-q[1])*by+(pz-q[2])*bz
            sm = strands[int(q[9])]; st = _noise(ang*sm[1]*max(q[6], q[7])*.32, along*.22+q[12], q[9])-.5
            lit[y, x] = (.5+.5*nl)*(1.-.15*min(occ, 2.2))-.11*(1.-min(1., shade))+sm[0]*st
            hvx = light[0]+back[0]; hvy = light[1]+back[1]; hvz = light[2]+back[2]; l = math.sqrt(hvx*hvx+hvy*hvy+hvz*hvz)
            gloss[y, x] = max(0., (nx*hvx+ny*hvy+nz*hvz)/l); face[y, x] = nx*back[0]+ny*back[1]+nz*back[2]
            who[y, x] = w; depth[y, x] = t; pos[y, x, 0] = px; pos[y, x, 1] = py; pos[y, x, 2] = pz
    return who, depth, lit, gloss, face, pos


def camera(heading, pitch=PITCH):
    """heading: 0 east, 90 south, 180 west, 270 north, as the game counts them. The axes of the picture in the creature's space."""
    a = math.radians(heading); c, s = math.cos(a), math.sin(a)
    # the creature's forward is (c, s) on the floor, with s pointing at the viewer; its left is (s, -c)
    right = np.array([c, s, 0.]); near = np.array([s, -c, 0.]); z = np.array([0, 0, 1.])
    return right, z*math.cos(pitch)-near*math.sin(pitch), near*math.cos(pitch)+z*math.sin(pitch)


def tidy(index, group, least):
    """tones in patches: a patch smaller than `least` pixels takes the tone that surrounds it most"""
    out = index.copy()
    for g in np.unique(group[group >= 0]):
        inside = group == g
        for tone in np.unique(out[inside]):
            lab, n = nd.label(inside & (out == tone), np.ones((3, 3)))
            if n == 0: continue
            size = np.bincount(lab.ravel())
            for i, box in enumerate(nd.find_objects(lab), 1):
                if size[i] >= least: continue
                b = tuple(slice(max(0, s.start-1), s.stop+1) for s in box); me = lab[b] == i; rim = nd.binary_dilation(me, np.ones((3, 3))) & ~me & inside[b]
                if rim.any(): v = out[b]; v[me] = np.bincount(v[rim]).argmax()
    return out


def render(s, ramps, heading=0, scale=4, size=(96, 80), ground=(48, 65), pitch=PITCH, outline=None, paint=None, floor=True, least=None, light=LIGHT):
    """size and ground in game units: the canvas and where the creature's own origin stands on it. paint(rgba, pixels) may add details
    before the outline; `pixels` holds who, pos, lit and a function that turns a point of the creature into a pixel."""
    P = np.array(sorted(s.p, key=lambda q: q[8]), float); names = {v: k for k, v in s.mats.items()}; R = [ramps[names[i]] for i in range(len(names))]
    right, up, back = camera(heading, pitch); W, H = int(size[0]*scale), int(size[1]*scale); lv = right*light[0]+up*light[1]+back*light[2]
    who, depth, lit, gloss, face, pos = _march(P, right, up, back, W, H, float(scale), float(ground[0]), float(ground[1]), lv, np.array([[r.streak, r.strands] for r in R], float), floor)
    on = who >= 0; mat = np.where(on, P[who, 9], -1).astype(int); line = np.where(on, P[who, 10], -1).astype(int); index = np.zeros((H, W), int)
    for i, r in enumerate(R):
        m = mat == i; index[m] = np.searchsorted(r.at, lit[m])
        if r.gloss: k = m & (gloss > r.gloss); index[k] = len(r.tones)-1
    k = scale/4; least = int((9 if least is None else least)*k*k); small = np.array([r.small for r in R]+[False])
    index = np.where(small[mat], index, tidy(index, np.where(small[mat] | ~on, -1, line*64+mat), least)); rgba = np.zeros((H, W, 4), np.uint8)
    for i, r in enumerate(R): m = mat == i; rgba[m, :3] = np.array(r.tones, np.uint8)[index[m]]
    rgba[on, 3] = 255
    # a line where one part passes in front of another: drawn on the part behind
    cut = np.zeros((H, W), bool); w = max(1, round(scale/4)); gap = np.array([r.gap for r in R]+[9.])[mat]
    for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        for j in range(1, w+1):
            o = np.roll(line, (dy*j, dx*j), (0, 1)); d = np.roll(depth, (dy*j, dx*j), (0, 1)); cut |= on & (o >= 0) & ((o != line) & ((d > depth+.12) | (abs(d-depth) <= .12) & (line > o)) | (o == line) & (d > depth+gap))
    dark = np.array([r.line for r in R]+[INK], np.uint8); rgba[cut, :3] = dark[mat[cut]]
    pixel = lambda p: (float(np.dot(p, right)+ground[0])*scale, float(ground[1]-np.dot(p, up))*scale)
    if paint: paint(rgba, dict(who=who, pos=pos, lit=lit, mat=mat, names=names, pixel=pixel, back=back, depth=depth, scale=scale, face=face))
    return edge(rgba, outline or max(1, round(scale/2)))


def edge(rgba, w):
    """the near-black outline, w pixels wide, outside the drawing; specks and pinholes go first"""
    on = rgba[..., 3] > 0; lab, n = nd.label(on, np.ones((3, 3)))
    if n > 1: size = np.bincount(lab.ravel()); on &= size[lab] >= 12
    lab, n = nd.label(~on); size = np.bincount(lab.ravel()); hole = ~on & (size[lab] < 10); d = nd.distance_transform_edt(~on)
    ring = ~on & (d <= w+.3) | hole; out = np.zeros_like(rgba); out[on] = rgba[on]; out[ring] = (*INK, 255); return out
