"""Her phase dash: a posed frame breaks into slices of light along her heading, travels as a thin ribbon, and closes again.
Worked out on the 128 px game grid and drawn at any scale, so the small sheet and the full-detail page show the same slices."""
import math
import numpy as np

WHITE, CREAM, GOLD, LILAC, VIOLET, DEEP = LIGHT = np.array([(255, 252, 240), (255, 238, 158), (255, 206, 72), (206, 150, 255), (150, 70, 240), (88, 28, 176)], np.uint8)
CELL = 128; Y, X = np.mgrid[0:CELL, 0:CELL]; HIP = (64, 74)


def axes(i):
    """How far each cell lies ahead of her middle, and beside the line she travels; then one step along that line."""
    a = i*math.pi/4; dx, dy = round(math.cos(a)), round(math.sin(a)); n = math.hypot(dx, dy)
    return ((X-HIP[0])*dx+(Y-HIP[1])*dy)/n, (HIP[0]-X)*dy+(Y-HIP[1])*dx, (dx, dy), n


def bands(q, seed):
    """Slices of uneven thickness: the slice every cell belongs to, and a random source that is fixed for the clip."""
    r = np.random.default_rng(seed); edges = np.cumsum(r.choice([2, 2, 3, 3, 4], 160)); return np.searchsorted(edges, q-q.min(), side='right'), r


def broken(c, i, amount, s):
    """`amount` 0 is whole and 1 is all light. The trailing side goes first; its slices slip back and turn to light, and the rest of her stays whole."""
    u, q, (dx, dy), n = axes(i); band, r = bands(q, 11+i); k = band.max()+1; on = c[s//2::s, s//2::s, 3] > 0; us = u[on]; lo, hi = us.min(), us.max()
    own = np.full(k, hi); np.minimum.at(own, band[on], u[on]); own = own if i == 2 else (own+lo)/2      # facing the viewer every slice tears from its own top
    front = own[band]+(hi-lo)*amount+r.uniform(-9, 9, k)[band]; slip = r.choice([0, 0, 1, 2, 3, 5], k)[band]
    sy, sx = np.clip(Y+slip*dy, 0, CELL-1), np.clip(X+slip*dx, 0, CELL-1); us = u+slip*n; moved = us < front+r.choice([3, 6, 10], k, p=[.5, .3, .2])[band]; took = np.where(moved, on[sy, sx], on); solid = took & (us >= front)
    out = np.zeros_like(c); block = lambda m: np.kron(m, np.ones((s, s), bool)); yy, xx = np.mgrid[0:CELL*s, 0:CELL*s]; m = block(moved)
    ys, xs = np.where(m, np.clip(yy+np.kron(slip, np.ones((s, s), int))*dy*s, 0, CELL*s-1), yy), np.where(m, np.clip(xx+np.kron(slip, np.ones((s, s), int))*dx*s, 0, CELL*s-1), xx); keep = block(solid); out[keep] = c[ys, xs][keep]
    # what has left her is drawn as dashes: violet far out, gold and white where they tear off
    light = np.zeros((CELL, CELL), int)
    for b in range(k):
        row = band == b; body = row & on
        if not body.any(): continue
        tail = u[body].min(); f = front[row][0]; at = min(f, u[body].max()); far = tail-r.uniform(2, 17)
        while at > far:
            long = r.uniform(4, 13); gap = r.uniform(3, 9); mid = row & (u <= at) & (u > at-long); t = (f-at)/max(f-far, 1)
            tone = r.choice([1, 2, 3, 4], p=[.3, .2, .2, .3]) if t < .3 else r.choice([3, 4, 5, 6], p=[.25, .15, .4, .2]) if t < .75 else r.choice([3, 5, 6], p=[.2, .5, .3])
            light[mid & ~solid & ((q-q[row].min()) < 3)] = tone
            at -= long+gap
    return paint(out, light, s)


def ribbon(i, head, tail, thick, s, specks=0, seed=0):
    """Only light: a blade that is widest near its leading end. `head` and `tail` are cells ahead of and behind her middle."""
    u, q, _, n = axes(i); q = q/n; t = np.clip((u-tail)/(head-tail), 0, 1); w = thick*np.where(t < .7, (t/.7)**.8, np.sqrt(np.clip((1-t)/.3, 0, 1))); run = (u > tail) & (u < head); d = abs(q+.25)
    light = np.zeros((CELL, CELL), int)
    for k, tone in ((1., 6), (.78, 5), (.55, 4), (.4, 2), (.26, 1)): light[run & (d < w*k)] = tone
    r = np.random.default_rng(70+i*9+seed)
    for _ in range(specks):
        a, b, l, h = r.uniform(tail-6, head-8), r.choice([-1, 1])*r.uniform(thick+1.5, thick+11), r.uniform(2, 6), r.choice([1.1, 1.6]); light[(abs(u-a) < l) & (abs(q-b) < h) & (light == 0)] = r.choice([2, 3, 5, 5, 6])
    return paint(np.zeros((CELL*s, CELL*s, 4), np.uint8), light, s)


def paint(out, light, s):
    light[:3] = light[-3:] = 0; light[:, :3] = light[:, -3:] = 0
    big = np.kron(light, np.ones((s, s), int)); m = big > 0; out[m, :3] = LIGHT[big[m]-1]; out[m, 3] = 255; return out


#         whole body, then how much of her is light; or only light
STEPS = {2: ('break', .2), 3: ('break', .34), 4: ('ribbon', 34, -40, 6.5, 12), 5: ('ribbon', 36, -43, 5.6, 10), 6: ('ribbon', 38, -44, 4.5, 8), 7: ('ribbon', 38, -38, 4., 9), 8: ('ribbon', 37, -30, 3.5, 10), 9: ('ribbon', 36, -22, 3., 10),
         10: ('break', .32), 11: ('break', .2), 12: ('break', .09)}


def frame(c, i, f):
    """The finished cell of dash frame f, from her posed picture in a cell of 128 px times any whole number."""
    step = STEPS.get(f); s = c.shape[0]//CELL
    if step is None: return c      # facing the viewer less of her goes, because her head is on the trailing side
    return broken(c, i, step[1]*(.8, .4, .12, .4)[i] if i < 4 else step[1]*.8, s) if step[0] == 'break' else ribbon(i, *step[1:4], s, step[4], f)
