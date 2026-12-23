"""phase_dash - what her dash leaves behind (game: Kiana._start_dash in the arena). She turns to light and is gone; this is the ribbon she travelled as.
streak_00 to streak_15, one part per heading (0 = right, 4 = down, 8 = left, 12 = up: an analog stick dashes between the eight directions), from her feet at the moment she dashed: pixels burst where she stood, a thin white-hot ribbon snaps out ahead at hip height, stops short, and breaks into shards that shrink away.
The floor between its end and the place where she stands again stays empty: that gap is what makes it a phase. No flash, no star (Lead Designer, 2026-12-23)."""
from dirs import *

ID, NAME, TIER = 'phase_dash', 'Phase dash', 0
WHITE, CREAM, GOLD, LILAC, VIOLET, DEEP = (255, 252, 240), (255, 238, 158), (255, 206, 72), (206, 150, 255), (150, 70, 240), (88, 28, 176)      # phase.LIGHT, the colours of the slices on her body
MS = [33, 33, 33, 33, 33, 33, 34, 34, 34, 34]; LONG, HIP = 27, 17        # px; she stands again about 42 px on and slides to about 72
HEADINGS = [f'streak_{h:02d}' for h in range(16)]
ANIMS = {'reaction': {'dirs': ('any',), 'folder': 'reactions/phase_dash', 'origin': 'caster_feet', 'kind': 'movement_trail', 'phases': {p: (len(MS), MS, False) for p in HEADINGS}}}
VIEW = {'reaction': ((330, 330), lambda dn: (165, 165))}
#        tail, head, half thickness: it opens, holds one beat, then draws back toward the start, so the empty floor grows
RIB = [None, (-2, 17, 2.), (-3, LONG, 3.1), (-3, LONG, 2.7), (-3, LONG-9, 2.), (-3, LONG-15, 1.4), None, None, None, None]


class Heading:
    """the way of one part: the exact angle, where Dir knows only the eight"""
    def __init__(s, phase): a = int(phase[-2:])*math.pi/8; s.dx, s.dy = math.cos(a), math.sin(a)


def along(d): return d.dx, d.dy, -d.dy, d.dx


def field(d):
    x, y, ax, ay = along(d); X, Y = _gx-FX, _gy-FY+HIP; return X*x+Y*y, X*ax+Y*ay


def dash(lay, d, u, v, long, tone, thick=1):
    """one shard: a short straight run of pixels along the way she went"""
    x, y, ax, ay = along(d); n = max(1, int(round(long*max(abs(x), abs(y)))))
    for k in range(thick):
        for j in range(n):
            t = j/max(abs(x), abs(y)); px, py = FX+x*(u+t)+ax*v, FY-HIP+y*(u+t)+ay*v; lay.px(int(round(px))+(k if abs(y) > .9 else 0), int(round(py))+(0 if abs(y) > .9 else k), tone)


def draw(anim, d, phase, f):
    d = Heading(phase); st = Stage(); st.mark('caster_feet', FX, FY); u, v = field(d); lay = st.back
    r = np.random.default_rng(31+int(phase[-2:]))
    if RIB[f]:
        tail, head, w = RIB[f]; t = np.clip((u-tail)/(head-tail), 0, 1); run = (u >= tail) & (u <= head); th = w*np.where(t < .62, .25+.75*(t/.62)**.8, np.sqrt(np.clip((1-t)/.38, 0, 1)))+.35
        q = np.abs(v+.01)
        for k, tone in ((1., VIOLET), (.68, LILAC), (.42, WHITE)): lay.put(run & (q < np.maximum(th*k, .5 if k > .6 or f < 5 else 0)), tone)
        lay.put(run & (q < th) & (v > th*.45) & (u < head*.55), DEEP)
        lay.put(run & (q < .55) & (t < .3), GOLD)
    # where she stood: slices of light that burst back and out, then thin
    for i in range(20):
        g = r.uniform(2, 8); side = r.uniform(-15, 13); far = r.uniform(.6, 1.5); l = r.uniform(2, 6); life = r.integers(4, 8); tone = [WHITE, CREAM, GOLD, GOLD, LILAC, VIOLET, VIOLET, DEEP][int(r.integers(8))]
        if f >= life: continue
        e = 1-(1-f/life)**2; up = 1 if abs(d.dy) < .9 else .62; dash(lay, d, 3-g-13*far*e, side*up*(1+.15*e), max(1, l*(1-f/life)+.6), tone if f < life-2 else (VIOLET if tone in (LILAC, VIOLET, DEEP) else GOLD), 2 if l > 3 and f < life-2 else 1)
    # the end snaps off: shards drift on a little and shrink. None goes past LONG + 4
    if f >= 3:
        for i in range(11):
            born = 3+i % 4; life = r.integers(3, 5); a = LONG-r.uniform(0, 24)*(born > 3); b = r.choice([-1, 1])*r.uniform(1.5, 6); l = r.uniform(3, 7); tone = [WHITE, GOLD, VIOLET, VIOLET, LILAC, DEEP][int(r.integers(6))]; g = f-born
            if 0 <= g < life: dash(lay, d, a-l+4*(1-(1-g/life)**2), b*(1+.25*g), max(1, l*(1-g/life)), tone)
    return st


def meta(anim, d, phase):
    return {'events': [(0, 'release'), (2, 'full_reach')], 'streak_px': LONG, 'ground_footprint': None, 'collision': None, 'next': None}


def timeline(anim, d):
    ring = [(round(100*math.cos(h*math.pi/8)), round(100*math.sin(h*math.pi/8))) for h in range(16)]
    return {'hero': None, 'clips': [{'part': p, 'at': 0, 'pos': q} for p, q in zip(HEADINGS, ring)], 'len': 400, 'moments': [35, 70, 105, 140, 170]}
