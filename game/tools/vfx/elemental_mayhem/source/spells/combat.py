"""combat - every effect of a fight that is not a spell: blows, blocks, death puffs, dust, stars, hearts, the small lights of casting and the splinters of a burst rock.
They replaced the PixelFX sheets on 2026-12-25. One catalog, "combat"; each part is an effect of its own and nothing follows it. The game plays them by the names in scripts/vfx/vfx.gd (PARTS).
A blow is white hot at heart, gold at the edge and wine red at the rim, so it belongs to no element. Dust and stone have the violet of the arena's floor.
The game stops for a moment on a hard hit: picture 0 of hit and crit is what the player then looks at, so it is already the full burst.
hit, crit, reap, shard, foxfire, feather, thorn: 8 directions (the way the sparks, the scythe, the splinter or the bolt go). All others 'any'.
Blows, wards and marks are placed by their middle (impact_center), things on the floor by their ground point (target_feet)."""
from dirs import *
from flame import ringfire, burn, splat, FIRE
from fire8 import licks8, embers
from sim import cloud, blob, stone, crystal3, rotm
from mats import stroke as _stroke, bolt, BOLT
from WWW import AQ, FOAM

ID, NAME, TIER = 'combat', 'Combat', 0
C_ = lambda *c: [hx(x) for x in c]
HOT = C_('#4a1230', '#c23a1e', '#f7932a', '#ffd24a', '#fff3b8', '#ffffff')
SPARK = C_('#fff3b8', '#ffd24a', '#f7932a', '#a3301f')
DUST = C_('#6f5fa0', '#968abf', '#c0b6dc', '#ebe4f6')
PUFF = C_('#6a5aa4', '#a79cd2', '#d3cbee', '#f4f0ff', '#ffffff')
ROCK = C_('#1d1638', '#362b5c', '#574a86', '#8577ad', '#b9aed2', '#e6def0')
HEX = C_('#2a1248', '#4b2279', '#7a3aa6', '#b45fcb', '#f3a6e6')          # the imp's smoke
SOUL = C_('#0f2348', '#1f5f8a', '#3fb6b8', '#a4f2dc', '#ffffff')          # the reaper's scythe
WARD = C_('#1b2f7a', '#2f7fe0', '#7fd0ff', '#dcf6ff', '#ffffff')
ICE = C_('#1b3f94', '#2f6fd0', '#58a8ec', '#95d6f8', '#d3f2fd', '#ffffff')
BLOOD = C_('#4a0f2a', '#a31638', '#e0304a', '#ff6b6e', '#ffc9c0', '#ffffff')
INK = hx('#160d2e')
TONE = {'F': (C_('#7a1c1c', '#e8501c', '#ffb02e', '#fff0b0'), (255, 120, 36)), 'I': (C_('#1b3f94', '#3f93e0', '#95d6f8', '#ffffff'), (70, 170, 255)), 'L': (C_('#3a1a78', '#7a35e0', '#b48cff', '#ffffff'), (150, 90, 255)),
        'E': (C_('#4a2c26', '#a8683a', '#e6b45c', '#fff0c0'), (230, 160, 70)), 'W': (C_('#12285e', '#1c78c8', '#54d3e0', '#e2fff8'), (40, 150, 230))}

ANY = 'any'
PH = {'hit': (7, 40, False), 'crit': (10, 40, False), 'reap': (8, 40, False), 'shard': (6, 50, True), 'foxfire': (8, 55, True), 'feather': (6, 50, True), 'thorn': (6, 50, True),
      'tick': (5, 40, False, ANY), 'clang': (10, 45, False, ANY), 'parry': (9, 40, False, ANY), 'block': (10, 40, False, ANY), 'zap': (9, 45, False, ANY),
      'poof': (12, 45, False, ANY), 'slam': (15, 50, False, ANY), 'scuff': (8, 50, False, ANY), 'smoke': (13, 50, False, ANY),
      'alert': (15, 50, False, ANY), 'stun': (18, 50, True, ANY), 'heart': (16, 70, True, ANY), 'mend': (13, 50, False, ANY), 'collect': (11, 45, False, ANY),
      'flare': (11, 50, False, ANY), 'frost': (13, 50, False, ANY), 'splash': (12, 50, False, ANY), 'rock': (8, 50, True, ANY), 'ember_rock': (8, 50, True, ANY), 'heart_bolt': (8, 70, True, ANY)}
for e in 'FILEW':
    for t in (1, 2, 3): PH[f'charge_{e}{t}'] = (8, 40, False, ANY)
ANIMS = {'reaction': {'dirs': tuple(DIRS), 'folder': 'reactions/combat', 'origin': 'impact_center', 'kind': 'combat', 'phases': PH}}
VIEW = {'reaction': ((150, 130), lambda dn: (75, 80))}
FLOOR = ('poof', 'slam', 'scuff', 'smoke', 'heart', 'flare', 'frost', 'splash')      # placed by the ground point
LOOPS = ('heart', 'shard', 'rock', 'ember_rock', 'foxfire', 'feather', 'thorn', 'heart_bolt')      # they lie among the bodies of the arena
AIR = 10                                                             # a splinter flies this high over its shadow


# ------------------------------------------------------------------------------------------------ building blocks
def stroke(lay, pts, ws, col):
    """mats.stroke never gets thinner than a pixel; here a line ends where its width does, so a light heart stays shorter than its dark rim"""
    ws = np.asarray(ws, float); on = np.flatnonzero(ws > .55)
    if len(on) > 1: _stroke(lay, pts[on[0]:on[-1] + 1], ws[on[0]:on[-1] + 1], col)


def burst(lay, x, y, arms, s, cols=HOT, core=5.0, rim=1.5):
    """a hard flash: uneven spikes in nested tones. arms = [(angle, length, half width at the root)]"""
    n = len(cols) - 1
    for i, c in enumerate(cols):
        k = 1 - i / n; g = rim * 2 * k - .4; q = .34 + .66 * k
        for a, l, w in arms:
            L = l * s * q + g; b = w * s * (.35 + .65 * k) + g * .5
            if L < 2: continue
            ux, uy = math.cos(a), math.sin(a); lay.poly([(x - uy * b, y + ux * b), (x + ux * L, y + uy * L), (x + uy * b, y - ux * b), (x - ux * b * .6, y - uy * b * .6)], c)
        r = core * s * (.45 + .55 * k) + g * .6
        if r > .8: lay.disc(x, y, r, r, c)


def sliver(lay, x, y, a, l, w, cols):
    """a flying splinter of light: needle, belly, needle"""
    if l < 1.5 or w < .4: return
    P = [(x + math.cos(a) * l * q, y + math.sin(a) * l * q) for q in np.linspace(-.5, .5, 7)]; b = np.sin(np.linspace(.12, math.pi - .05, 7)) ** .8
    for e, c in cols: stroke(lay, P, np.maximum(0, b * w + e * np.minimum(1, b * 2)), c)


def spray(lay, f, seed, n, x, y, a0, wide, v, life, cols=SPARK, big=2, g=.35, r0=5):
    """sparks on arcs, yellow to dark red"""
    r = np.random.default_rng(seed); E = []
    for i in range(n):
        a = a0 + wide * (2 * (i + r.uniform(.1, .9)) / n - 1); s0 = r.uniform(*v); l = r.uniform(*life); t = f + .4
        if t >= l: continue
        q = (1 - .80 ** t) / .20; vx, vy = math.cos(a) * s0 * .80 ** t, math.sin(a) * s0 * .80 ** t + g * t; E.append((x + math.cos(a) * (r0 + s0 * q), y + math.sin(a) * (r0 + s0 * q) + g * .5 * t * t, vx, vy, t / l, big if i % 2 == 0 else 1))
    embers(lay, E, cols)


def arcs(lay, x, y, rx, ry, w, cols, n=5, seed=0, turn=0., gap=.35, a0=0., a1=2 * math.pi):
    """a torn ring: n uneven strokes that thin out at both ends"""
    if w < .5: return
    r = np.random.default_rng(seed); st_ = (a1 - a0) / n
    for i in range(n):
        s = a0 + turn + st_ * (i + r.uniform(0, gap * .5)); e = s + st_ * (1 - r.uniform(.4, 1) * gap); k = r.uniform(.65, 1.2); t = np.linspace(s, e, 13); b = np.sin(np.linspace(0, math.pi, 13)) ** .6 * w * k; P = [(x + math.cos(q) * rx, y + math.sin(q) * ry) for q in t]
        for g, c in cols: stroke(lay, P, np.maximum(0, b + g * np.minimum(1, b)), c)


def puffs(lay, L, cols, cut=.20, alpha=1., soft=1.4, tear=.35, seed=11):
    """rolling smoke or dust as one lit mass. L = [(x, y, radius, strength)]"""
    F = np.zeros((H, W), np.float32)
    for x, y, R, k in L:
        if R > 1 and k > .04: F += .95 * k * blob(x, y, R, R * .84, .85)
    if not F.any(): return
    n = wavp(seed, _gx / 7, _gy / 6, 32, 32) * .65 + .4 * wavp(seed + 1, _gx / 3.6, _gy / 3.6, 32, 32); lay.alpha = alpha; cloud(lay, np.clip(F * (1 + tear * n), 0, 1), cols, cut=cut, soft=soft, speck=20); lay.alpha = 1.


def billow(lay, L, cols, cx, cy):
    """a cloud of round rolls (x, y, size) under one light: only the rolls that face it get the bright tone"""
    for x, y, s in L:
        if s > .6: lay.disc(x, y, s + 1.1, s * .94 + 1.1, cols[0])
    for g, o, c, reach in ((1, 0, cols[1], -9), (.90, .16, cols[2], -.55), (.62, .34, cols[3], .10)):
        for x, y, s in L:
            if s > .8 and ((cx - x) * .5 + (cy - y) * .9) / 16 > reach: lay.disc(x - s * o, y - s * o, s * g, s * g * .94, c)


@lru_cache(None)
def throw(seed, n, v, vz, size, g):
    """stones on real arcs, one bounce. -> [(size, seed, birth angle, [(x, y, z, turn)])]"""
    r = np.random.default_rng(seed); out = []
    for i in range(n):
        a = 2 * math.pi * (i + r.uniform(-.35, .35)) / n + .4; s = r.uniform(*v); z, up, x, y, ph, nb, T = 4., r.uniform(*vz), FX + math.cos(a) * 7, FY + math.sin(a) * 7 * K, 0., 0, []; vx, vy = math.cos(a) * s, math.sin(a) * s * K
        for _ in range(40):
            T.append((x, y, z, ph)); x += vx; y += vy; z += up; up -= g; ph += .5
            if z <= 0:
                z = 0
                if nb == 0 and up < -2: nb = 1; up *= -.32; vx *= .5; vy *= .5
                else: up = 0; vx *= .3; vy *= .3
        out.append((r.uniform(*size), i + seed, a, T))
    return out


def stones(st, S, f, sink=0., lift=0):
    for s, k, _, T in sorted(S, key=lambda q: q[3][min(39, int(f))][1]):
        x, y, z, ph = T[min(39, int(f))]; R = s * (1 - sink)
        if R < 1: continue
        z += lift * max(0, 1 - f / 5); st.shade(x + 1, y + 1, R * 1.1, R * .5); lay = st.back if y < FY else st.debris
        if R < 2.2: lay.px(x - 1, y - z - 2, INK, 3); lay.px(x - 1, y - z - 2, ROCK[4], 2); lay.px(x - 1, y - z - 2, ROCK[5], 1)
        else: stone(lay, x, y - z - R * .5, R, rotm(k * .7 + ph, .6 + ph * .7, ph * .4), k, ROCK)


def heart(lay, x, y, s, cols=BLOOD, sq=1., light=0.):
    """a plump heart, lit from the upper left. s = half width"""
    X, Y = (_gx - x) / (s * sq), (_gy - y) / s; m = lambda X, Y, g=0.: ((np.hypot(np.abs(X) - .47, Y + .30) < .56 + g) | ((np.abs(X) + np.maximum(0, Y + .02) * .96 < .98 + g * 1.4) & (Y > -.22)))
    b = m(X, Y); lay.put(cv2.dilate(b.astype(np.uint8), np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8)).astype(bool), cols[0]); lay.put(b, cols[1]); lay.put(b & m(X + .16, Y + .18, -.02), cols[2]); lay.put(b & m(X * 1.35 + .30, Y * 1.35 + .30, -.04), cols[3])
    g = b & (np.hypot((X + .48) * 1.1, (Y + .38) * 1.4) < .24); lay.put(g, cols[4 if light < .5 else 5])
    if light > 0: q = X * .8 + Y * .6; lay.put(b & (np.abs(q - (light * 3.2 - 1.6)) < .16), cols[4])


def star5(lay, x, y, R, turn, cols):
    """a small tumbling star with a dark rim"""
    P = lambda R: [(x + math.cos(turn + i * math.pi / 5 - math.pi / 2) * R * (1 if i % 2 == 0 else .48), y + math.sin(turn + i * math.pi / 5 - math.pi / 2) * R * (1 if i % 2 == 0 else .48)) for i in range(10)]
    for g, c in ((1.5, cols[0]), (0, cols[2]), (-1.0, cols[3])): lay.poly(P(R + g), c)
    lay.px(x - R * .25, y - R * .3, cols[4], 2 if R > 4 else 1)


# ------------------------------------------------------------------------------------------------ blows
def hit(st, d, f):
    a = d.ang; lay = st.impact
    if f < 3:
        arms = [(a, 25, 3.6), (a + .55, 14, 2.6), (a - .48, 17, 2.8), (a + 1.45, 12, 2.6), (a - 1.6, 14, 2.6), (a + 2.6, 8, 2.4), (a - 2.75, 10, 2.4)]; burst(lay, FX, FY, arms, (1, .82, .42)[f], core=(4.6, 3.2, 1.6)[f])
    for i, (o, v, l, w) in enumerate(((.0, 6.4, 11, 3.0), (.42, 5.0, 8, 2.4), (-.36, 5.6, 9, 2.6), (.9, 3.7, 6, 2.0), (-.95, 4.2, 7, 2.0))):
        if 1 <= f < 6: q = (1 - .74 ** f) / .26; k = 1 - (f - 1) / 5; r = 9 + v * q; sliver(lay, FX + math.cos(a + o) * r, FY + math.sin(a + o) * r, a + o, l * (.5 + .5 * k), w * k, ((1.8, HOT[1]), (.4, HOT[3]), (-.8, HOT[5])) if f < 4 else ((1.0, HOT[1]), (-.4, HOT[3])))
    spray(st.debris, f, 5, 9, FX, FY, a, 1.0, (2.6, 6.0), (4, 7.5)); w = (1, .7, .4, .2, .1, 0, 0)[f]; st.pool(FX, FY, 26, (255, 190, 90), .34 * w, 1)


def crit(st, d, f):
    a = d.ang; lay = st.impact
    if 1 <= f < 7:                                                    # pressed air, an oval across the blow
        q = 1 - (1 - f / 7) ** 2.2; R = 13 + 19 * q; w = (0, 4.6, 4.2, 3.6, 2.8, 1.9, 1.2)[f]
        for i, (s, e, k) in enumerate(((-1.25, -.15, 1.0), (.10, 1.10, .85), (1.75, 2.55, .55), (3.35, 4.25, .7))):
            t = np.linspace(s, e, 13) + a + .10 * f; b = np.sin(np.linspace(0, math.pi, 13)) ** .7 * w * k; P = [(FX + math.cos(u) * R, FY + math.sin(u) * R) for u in t]
            for g, c in ((1.6, HOT[1]), (0, HOT[3]), (-1.7, HOT[5])): stroke(st.front, P, np.maximum(0, b + g * np.minimum(1, b)), c)
    if f < 4:
        arms = [(a, 44, 5.4), (a + .42, 22, 3.8), (a - .52, 27, 4.2), (a + 1.2, 20, 3.8), (a - 1.35, 25, 4.0), (a + 2.15, 14, 3.4), (a - 2.3, 17, 3.4), (a + math.pi, 21, 3.4)]; burst(lay, FX, FY, arms, (.94, 1.0, .62, .30)[f], core=(8.6, 6.8, 4.2, 2.0)[f], rim=1.9)
    for i, (o, v, l, w) in enumerate(((.05, 10, 19, 4.4), (.46, 7.6, 13, 3.4), (-.40, 8.8, 15, 3.6), (.98, 6.0, 10, 3.0), (-1.05, 6.8, 11, 3.0), (1.9, 4.6, 8, 2.6), (-2.0, 5.0, 8, 2.6), (3.0, 4.4, 8, 2.4))):
        if 1 <= f < 8: q = (1 - .76 ** f) / .24; k = 1 - (f - 1) / 7; r = 12 + v * q; sliver(lay, FX + math.cos(a + o) * r, FY + math.sin(a + o) * r, a + o, l * (.45 + .55 * k), w * k, ((2.0, HOT[1]), (.5, HOT[3]), (-1.0, HOT[5])) if f < 5 else ((1.2, HOT[1]), (-.4, HOT[3])))
    spray(st.debris, f, 8, 20, FX, FY, a, 1.9, (3.0, 9.0), (6, 11), r0=8, g=.45); w = (1, .9, .65, .42, .26, .15, .08, 0, 0, 0)[f]; st.pool(FX, FY, 46, (255, 180, 80), .40 * w, 1)


def tick(st, f):
    if f < 2: burst(st.impact, FX, FY, [(-.5, 9, 1.8), (1.2, 6, 1.6), (2.5, 8, 1.6), (4.0, 7, 1.6)], (1, .6)[f], core=2.4, rim=1.0)
    spray(st.debris, f, 3, 6, FX, FY, -math.pi / 2, 3.1, (1.4, 3.2), (3, 5.5), r0=3, big=1)


def reap(st, d, f):
    """a wide crescent of cold light, drawn from one side of the heading to the other. The sweep lies half down on the floor's angle"""
    a = d.ang; R = 34; back = 14; X, Y = FX - d.dx * back, FY - d.dy * back; head = (-.35, .35, .95, 1.30, 1.42, 1.46, 1.48, 1.5)[f]; tail = (-1.5, -1.42, -1.05, -.45, .10, .55, .90, 1.18)[f]; w = (8, 14, 16, 13, 9.5, 6, 3.6, 2)[f]; lay = st.back if d.away else st.front
    if head - tail < .1: return
    t = np.linspace(tail, head, 27); b = np.sin(np.linspace(0, 1, 27) ** 1.7 * math.pi) ** .75 * w; n = 1 + .10 * wavp(17, t * 5 - f * .8, np.float32(.4), 32, 32).ravel()
    P = lambda r: [(X + math.cos(a + u) * r, Y + math.sin(a + u) * r * .86) for u in t]
    for g, o, c in ((3.4, 0, SOUL[0]), (1.4, 0, SOUL[1]), (-1.2, .8, SOUL[2]), (-4.2, 1.8, SOUL[3]), (-7.2, 2.6, SOUL[4])): stroke(lay, P(R + o), np.maximum(0, b * n + g * np.minimum(1, b / 3)), c) if (b + g).max() > .6 else None
    r = np.random.default_rng(4); E = []
    for i in range(12):                                               # soul sparks fly off the edge
        u = r.uniform(-1.1, 1.4); s = f - (1 + (u + 1.1) * 1.1); l = r.uniform(3, 5.5)
        if 0 <= s < l: q = R + 3 + r.uniform(2, 5) * s; E.append((X + math.cos(a + u + .06 * s) * q, Y + math.sin(a + u + .06 * s) * q * .86 - .6 * s, math.cos(a + u) * 3, math.sin(a + u) * 3, s / l, 2 if i % 2 else 1))
    embers(st.debris, E, (SOUL[4], SOUL[3], SOUL[2], SOUL[1])); st.pool(FX, FY + 10, 40, (60, 200, 200), .26 * w / 13)


def clang(st, f):
    """something heavy runs into stone"""
    r = np.random.default_rng(9); q = 1 - .72 ** (f + .6); k = clamp(1.25 - f / 8.5)
    puffs(st.dissipate, [(FX + math.cos(a) * (6 + r_ * q), FY + 3 + math.sin(a) * (4 + r_ * .62 * q) - 5 * q, s * (.55 + .6 * q), k) for a, r_, s in ((i * 2.4, r.uniform(7, 25), r.uniform(5, 10)) for i in range(16))], DUST, cut=.22, alpha=.72, tear=.6) if f else None
    if f < 3: burst(st.impact, FX, FY, [(-.3, 24, 4), (.6, 15, 3.4), (1.5, 18, 3.4), (2.5, 21, 3.6), (3.5, 16, 3.4), (4.4, 23, 3.8), (5.3, 17, 3.2)], (1, .8, .4)[f], core=(7, 5, 2)[f])
    stones(st, throw(7, 6, (2.2, 4.2), (2.5, 6), (1.4, 3.0), 1.3), f, clamp((f - 6) / 4), lift=6) if f else None
    spray(st.debris, f, 6, 12, FX, FY, -math.pi / 2, 2.6, (3, 7), (4, 8)); st.pool(FX, FY + 8, 34, (255, 190, 100), .3 * max(0, 1 - f / 4))


def parry(st, f):
    """an attack turned aside: a clean ring springs open"""
    if f < 3: burst(st.impact, FX, FY, [(-.62, 25, 3.4), (2.52, 21, 3.2), (.85, 13, 2.8), (-2.2, 14, 2.8), (1.7, 8, 2.2), (-1.4, 10, 2.2)], (1, .95, .5)[f], core=(6.5, 5, 2.4)[f])
    if f: q = 1 - (1 - f / 9) ** 2.4; R = 8 + 16 * q; w = 4.8 * (1 - f / 9) ** .8; arcs(st.front, FX, FY, R, R, w, ((2.0, HOT[1]), (.3, HOT[3]), (-1.6, HOT[5])), 4, 3, f * .10, .18 + .06 * f)
    if 2 <= f < 8: R = 5 + 1.6 * f; arcs(st.front, FX, FY, R, R, 2.0 * (1 - f / 8), ((.8, HOT[2]), (-.8, HOT[4])), 5, 7, -f * .16, .55)
    spray(st.debris, f, 12, 18, FX, FY, 0, math.pi, (2.6, 5.6), (5, 9), r0=8, g=.25); st.pool(FX, FY, 34, (255, 205, 110), .36 * max(0, 1 - f / 6), 1)


def block(st, f):
    """her ward takes the blow: plates of light stand round her for a moment, crack and fly off. Only the rim is drawn, never over her. The middle is 12 px above her feet"""
    r = np.random.default_rng(15); cy = FY - 9; n = 11
    for i in range(n):
        a = 2 * math.pi * i / n + .25; out = max(0, f - 2) * r.uniform(1.6, 3.0); turn = max(0, f - 2) * r.uniform(-.16, .16); k = clamp(1.15 - (f - 2) / 7) if f > 2 else 1; dl = min(3, abs((a + math.pi / 2 + math.pi) % (2 * math.pi) - math.pi)) * .35; g = clamp((f + 1 - dl) / 1.4)
        if g <= 0 or k <= .12: continue
        rx, ry = 20 + out, 28 + out; s = .262 * k * g; P = lambda rr, e: (FX + math.cos(a + turn * .4 + e) * (rx + rr), cy + math.sin(a + turn * .4 + e) * (ry + rr) + .22 * out)
        q = [P(-1.2 * k, -s), P(1.8 * k, -s), P(3.0 * k, 0), P(1.8 * k, s), P(-1.2 * k, s), P(-.2 * k, 0)]; lay = st.back if math.sin(a) < -.2 else st.front; bright = f < 2 or (f == 2 and i % 2)
        lay.poly(q, WARD[3 if bright else 1], WARD[0]); lit = math.cos(a) * -.6 - math.sin(a) * .8 > 0
        e = [P(1.4 * k, -s * .8), P(2.4 * k, 0), P(1.4 * k, s * .8)]; stroke(lay, e, [1.1, 1.3, 1.1], WARD[4 if bright else 3 if lit else 2])
    spray(st.debris, f, 21, 14, FX, cy, 0, math.pi, (2, 4.6), (4, 9), (WARD[4], WARD[3], WARD[2], WARD[1]), r0=26, g=.2); st.pool(FX, FY + 12, 40, (70, 160, 255), .34 * max(0, 1 - f / 7))


def zap(st, f):
    """Water and Lightning do not mix: she gets the charge herself. Origin: 16 px above her feet"""
    r = np.random.default_rng(60 + f // 2); k = 1 - f / 9
    if f == 0: burst(st.flash, FX, FY, [(i * .9 + .2, (16, 11, 19)[i % 3], 2.4) for i in range(7)], 1, C_('#3a1a78', '#7a35e0', '#d9c4ff', '#ffffff'), core=5)
    for i in range(int(round(9 * k))):
        a = r.uniform(0, 6.28); x, y = FX + math.cos(a) * 10, FY + math.sin(a) * 16; l = r.uniform(12, 21) * (.6 + .4 * k); b = a + r.uniform(-.7, .7); bolt(st.debris if i % 2 else st.back, 70 + f // 2 * 9 + i, (x, y), (x + math.cos(b) * l, y + math.sin(b) * l), 1.4 * k + .5, BOLT, 5, .20, 1 if f < 5 else 0, 1., 0 if f < 6 else .5)
    spray(st.debris, f, 31, 10, FX, FY, 0, math.pi, (2, 5), (4, 8), (BOLT[3], BOLT[2], BOLT[1], BOLT[0]), r0=9); st.pool(FX, FY + 16, 38, (150, 90, 255), .4 * k ** 1.5)


# ------------------------------------------------------------------------------------------------ smoke, dust, stone
def poof(st, f):
    """an enemy is gone: a bright pop, a fat cloud that rolls out, breaks into puffs and melts upward"""
    r = np.random.default_rng(2); q = 1 - .66 ** (f + .7); up = 1.15 * f; L = []
    for i in range(16):
        a = i * 2.4 + r.uniform(-.2, .2); R = 24 * math.sqrt((i + .3) / 16); s = r.uniform(5.5, 9.5); b = r.uniform(4.5, 9); k = clamp(1.25 - max(0, f - 2) / b); L.append((FX + math.cos(a) * R * q * (1.1 + .03 * f), FY - 9 + math.sin(a) * R * .76 * q - up * (.4 + .6 * r.random()), s * (.75 + .4 * q) * k))
    if f == 0: burst(st.impact, FX, FY - 9, [(i * .83 + .3, (20, 13, 17, 11)[i % 4], 4) for i in range(8)], 1, [PUFF[0], PUFF[2], PUFF[3], PUFF[4]], core=9); return
    st.shade(FX, FY + 1, 17 * clamp(1.3 - f / 9), 6 * clamp(1.3 - f / 9), .26); billow(st.dissipate, L, PUFF, FX, FY - 9 - .7 * up)
    spray(st.debris, f, 14, 9, FX, FY - 9, -math.pi / 2, 2.4, (3.4, 6.4), (5, 9.5), (PUFF[4], HOT[4], HOT[3], PUFF[1]), r0=9, g=.12)


def slam(st, f):
    """a heavy body or fist lands: the floor cracks, dust runs outward in a low ring, stones hop"""
    g = clamp((f - 8) / 7); r = np.random.default_rng(33); q = 1 - .74 ** (f + .8)
    for i in range(7):                                                # cracks, a dark line with an open heart
        a = 6.2832 * (i + r.uniform(-.25, .25)) / 7; l = r.uniform(20, 33) * min(1, .55 + f * .3); P = [(0, 0)]; o = 0.
        for j in range(1, 5): o += r.uniform(-.26, .26); P.append((math.cos(a + o) * l * j / 4, math.sin(a + o) * l * j / 4 * K))
        P = [(FX + x, FY + y) for x, y in P]; stroke(st.residue, P, np.array([5, 4, 3, 2, .6]) * (1 - g), hx('#33276a')) if g < .9 else None; stroke(st.residue, P[:4], np.array([3, 2.2, 1.4, .3]) * (1 - g), hx('#1d1650')) if g < .7 else None
    L, F = [], []
    for i in range(22):
        a = 6.2832 * (i + r.uniform(-.4, .4)) / 22; R = 8 + r.uniform(26, 38) * q; s = r.uniform(5.5, 9.5) * (.6 + .6 * q); k = clamp(1.2 - max(0, f - 1) / r.uniform(7, 12)); (L if math.sin(a) < 0 else F).append((FX + math.cos(a) * R, FY + math.sin(a) * R * K - 3 - 7 * q, s, k))
    for i in range(6): a = -math.pi / 2 + (i - 2.5) * .34; v = r.uniform(16, 27); L.append((FX + math.cos(a) * v * q, FY - 6 + math.sin(a) * v * q * 1.15, r.uniform(7, 10) * (.6 + .5 * q), clamp(1.15 - max(0, f - 1) / r.uniform(5, 8))))
    puffs(st.back, L, DUST, cut=.21, alpha=.70, tear=.75); puffs(st.dissipate, F, DUST, cut=.21, alpha=.58, seed=14, tear=.75)
    if f < 2: burst(st.impact, FX, FY - 2, [(-2.9, 26, 4), (-2.3, 21, 4), (-1.75, 30, 4.4), (-1.2, 23, 4), (-.7, 28, 4), (-.2, 24, 4)], (1, .75)[f], [DUST[0], DUST[2], DUST[3], (255, 255, 255)], core=(7, 4)[f])
    stones(st, throw(5, 8, (2.6, 4.8), (4.5, 8.5), (2.0, 4.6), 1.35), f, clamp((f - 9) / 5)); st.pool(FX, FY, 44, (190, 160, 255), .24 * max(0, 1 - f / 4))


def scuff(st, f):
    """a rolling boulder grinds the floor"""
    r = np.random.default_rng(41); q = 1 - .7 ** (f + .8); puffs(st.back, [(FX + math.cos(a) * R * q, FY - 3 - 6 * q + math.sin(a) * R * q * .5, s * (.6 + .5 * q), clamp(1.2 - f / b)) for a, R, s, b in ((i * 1.05, r.uniform(6, 13), r.uniform(4, 6.5), r.uniform(5, 7.5)) for i in range(6))], DUST, cut=.22, alpha=.8)
    stones(st, throw(9, 4, (1.6, 3.0), (3, 5), (1.2, 2.1), 1.3), f, clamp((f - 5) / 3))


def smoke(st, f):
    """the imp slips away: dark magic smoke wells up, curls and is sucked back to a point"""
    r = np.random.default_rng(22); q = 1 - .62 ** (f + .8); e = clamp((f - 5) / 7); L = []
    for i in range(17):                                               # round rolls
        a = i * 2.4 + .16 * f; R = 22 * math.sqrt((i + .3) / 17) * q * (1 - .85 * e ** 1.5); k = clamp(1.25 - e * r.uniform(.9, 1.5)); L.append((FX + math.cos(a) * R * 1.1, FY - 14 + math.sin(a) * R * .8 - .8 * f, r.uniform(5.5, 9.5) * (.7 + .35 * q) * k))
    st.shade(FX, FY, 15 * (1 - e), 5 * (1 - e), .3); billow(st.dissipate, L, HEX, FX, FY - 14 - .8 * f)
    if f == 0: burst(st.impact, FX, FY - 13, [(i * .8 + .1, (19, 12, 23, 14)[i % 4], 3.4) for i in range(8)], 1, [HEX[0], HEX[2], HEX[3], HEX[4], (255, 255, 255)], core=7)
    if f:                                                             # sparks circle in, not out
        for i in range(9):
            b = r.uniform(0, 5); l = r.uniform(5, 8); s = (f - b) / l; a = i * .7 + 2.2 * s
            if 0 <= s < 1: R = 27 * (1 - s) ** .8 + 3; x, y = FX + math.cos(a) * R, FY - 17 + math.sin(a) * R * .8; X, Y = FX + math.cos(a - .28) * (R + 3), FY - 17 + math.sin(a - .28) * (R + 3) * .8; stroke(st.debris, [(X, Y), ((x + X) / 2, (y + Y) / 2), (x, y)], [0, 1.4, 2.4], HEX[3]); st.debris.px(x, y, HEX[4], 1)
    st.pool(FX, FY, 34, (200, 70, 220), .28 * max(0, 1 - f / 9))


# ------------------------------------------------------------------------------------------------ marks
def alert(st, f):
    """an angry mark over a boss. Its foot stands on the origin"""
    s = (.45, 1.22, 1.08, .96, 1.0, 1, 1, 1, 1, 1, 1, 1, .96, .7, .3)[f]; wob = (0, 0, .12, -.10, .07, -.04, 0, 0, 0, 0, 0, 0, 0, 0, 0)[f]; c, q = math.cos(wob), math.sin(wob); at = lambda x, y: (FX + (x * c - y * q) * s, FY + (x * q + y * c) * s); lay = st.front
    B = [(-4.4, -25), (4.4, -25), (2.4, -9), (-2.4, -9)]
    for g, c0 in ((2.4, HOT[0]), (1.0, HOT[1]), (0, HOT[3])):
        lay.poly([at(x + g * np.sign(x), y + g * (1 if y > -20 else -1)) for x, y in B], c0); lay.disc(*at(0, -3.2), (3.0 + g) * s, (3.0 + g) * s, c0)
    if s > .6: lay.poly([at(-3.2, -24), at(-.4, -24), at(-.6, -11), at(-1.6, -11)], HOT[5]); lay.disc(*at(-.8, -4), 1.2, 1.2, HOT[5])
    if 1 <= f < 5:                                                    # three short strokes on each side
        for a, l in ((-2.75, 8), (-2.3, 10), (-1.95, 7), (-.4, 8), (-.84, 10), (-1.19, 7)): R = 17 + 3.4 * f; k = 1 - (f - 1) / 4; sliver(st.debris, FX + math.cos(a) * R, FY - 13 + math.sin(a) * R, a, l * k + 2, 3 * k, ((1.6, HOT[1]), (-.2, HOT[3])))


def stun(st, f):
    """three stars chase each other round the head. The far half goes behind it"""
    w_ = f % 18 / 18; tilt = .16
    for back in (True, False):
        lay = st.back if back else st.front
        for i in range(3):
            a = 2 * math.pi * (w_ + i / 3); T = np.linspace(a - 1.25, a - .30, 10); P = [(FX + math.cos(t) * 14, FY + math.sin(t) * 5 + math.cos(t) * 14 * tilt * .5, math.sin(t) < 0) for t in T]
            for j in range(9):
                if P[j][2] == back: k = j / 9; stroke(lay, [P[j][:2], P[j + 1][:2]], [1.4 * k, 1.4 * (k + .1)], HOT[2])
            if (math.sin(a) < 0) == back: star5(lay, FX + math.cos(a) * 14, FY + math.sin(a) * 5 + math.cos(a) * 14 * tilt * .5, 5.8 if not back else 4.6, .35 * math.sin(2 * math.pi * w_ * 2 + i * 2), HOT)


def hearts(st, f):
    """the heart an enemy leaves: it hovers and beats twice a loop's half, a glint runs over it"""
    w_ = f % 16 / 16; z = 9 + 2.2 * math.sin(2 * math.pi * w_); b = max(0, math.sin(2 * math.pi * w_ * 2)) ** 4; g = (f % 16 - 9) / 5; st.shade(FX, FY, 6.5 - z * .15, 2.4, .34); heart(st.projectile, FX, FY - z, 7.4 + .9 * b, sq=1 + .05 * b, light=g if 0 < g < 1 else 0)
    for i, a, l, r in cyc(f % 16, 16, 3, 8, 5): k = a / l; x = FX + r.uniform(-8, 8); st.debris.px(x + 1.5 * math.sin(a), FY - 6 - 2.0 * a, BLOOD[4 if k < .5 else 3], 2 if k < .6 else 1)
    st.pool(FX, FY, 18, (255, 70, 90), .20 + .10 * b)


def mend(st, f):
    """life comes back: three small hearts climb beside her, a soft ring of light rises. Origin: her middle"""
    for i, (x, b, s) in enumerate(((-15, 0, 4.4), (15, 2, 5.0), (-10, 4, 3.4), (19, 5, 3.2))):
        t = f - b
        if 0 <= t < 8: k = t / 8; heart(st.debris, FX + x + 1.6 * math.sin(t * .8 + i), FY + 4 - 3.6 * t * (1 - .03 * t), s * min(1, .55 + t * .3) * (1 if k < .7 else 1 - (k - .7) * 2.2))
    r = np.random.default_rng(6)
    for i in range(12):
        b, l = r.uniform(0, 6), r.uniform(4, 7); t = f - b; a = i * 2.4
        if 0 <= t < l: st.debris.px(FX + math.cos(a) * r.uniform(12, 20), FY + 14 - 4.0 * t, BLOOD[5 if t < l * .4 else 4 if t < l * .7 else 3], 2 if t < l * .6 else 1)
    st.pool(FX, FY + 14, 34, (255, 90, 110), .30 * math.sin(math.pi * (f + 1) / 14))


def collect(st, f):
    """something picked up: a thin gold ring opens, bright chips rise and turn"""
    if f < 2: burst(st.impact, FX, FY, [(-1.57, 17, 2.6), (1.57, 11, 2.4), (0, 13, 2.4), (math.pi, 13, 2.4)], (1, .6)[f], core=(4.4, 2.6)[f])
    if 0 < f < 7: q = 1 - (1 - f / 7) ** 2; arcs(st.front, FX, FY, 7 + 14 * q, 7 + 14 * q, 2.6 * (1 - f / 7), ((1.0, HOT[2]), (-.6, HOT[4])), 4, 4, f * .12, .5)
    r = np.random.default_rng(18)
    for i in range(12):
        a = i * 2.4; v = r.uniform(1.6, 7.6); l = r.uniform(5, 10.5); t = f - .3
        if not 0 <= t < l: continue
        q = (1 - .72 ** t) / .28; x, y = FX + math.cos(a) * (3 + v * q), FY + math.sin(a) * (3 + v * q) - .9 * t; k = t / l; s = (3.4 if i % 3 == 0 else 2.4) * (1 - k * .7); wd = max(.6, s * abs(math.cos(t * .9 + i))); lay = st.debris; lay.poly([(x, y - s - 1.4), (x + wd + 1.1, y), (x, y + s + 1.4), (x - wd - 1.1, y)], HOT[1 if k > .5 else 2]); lay.poly([(x, y - s), (x + wd, y), (x, y + s), (x - wd, y)], HOT[3 if k > .55 else 5 if math.cos(t * .9 + i) > .3 else 4])
    st.pool(FX, FY + 6, 28, (255, 210, 110), .30 * max(0, 1 - f / 8))


# ------------------------------------------------------------------------------------------------ elements
def flare(st, f):
    """a ring of flames runs out over the floor and lifts off. The middle stays open: she may stand in it"""
    q = 1 - (1 - min(1, (f + 1) / 6)) ** 2; R = 15 + 17 * q; L = (6, 8.5, 9.5, 9.5, 9, 8, 7, 6, 5, 4, 3)[f]; root = clamp((f - 4) / 6.5) * .92; b, fr = ringfire(f * 1.25, FX, FY, R, L, hot=1.65 - .06 * f, out=.45, up=.85, twist=.4, seed=21, k=6, clump=.55, root=root, tear=.36); rho = np.hypot(_gx - FX, (_gy - FY) / K); hem = 3.5 * np.clip(wavp(98, _gx / 7, _gy / 6, 32, 32) + .6, 0, 2); fr = fr * np.clip((R + 1 - hem - rho) / 3 + (_gy < FY + 5), 0, 1)
    FB = FIRE[1:9]; burn(st.back, b, FB, speck=6); burn(st.dissipate, fr, FB, speck=6); r = np.random.default_rng(7); E = []
    for i in range(16):
        a = i * 2.4; t = f - r.uniform(0, 4); l = r.uniform(4, 8)
        if 0 <= t < l: x, y = ground(FX, FY, 17 + 3.4 * t, a); E.append((x, y - 5 - 3.0 * t, math.cos(a) * 2, -2.6, t / l, 2 if i % 3 == 0 else 1))
    embers(st.debris, E, (FIRE[8], FIRE[7], FIRE[5], FIRE[3])); st.pool(FX, FY, 28 + R, (255, 120, 36), .36 * clamp(1.15 - f / 10))


def frost(st, f):
    """cold bites into the floor: a rosette of crystals shoots up, stands a moment and crumbles"""
    g = clamp((f + .8) / 2.4); g = g * 1.08 if f == 2 else g; e = clamp((f - 7) / 5); r = np.random.default_rng(12); n = wavp(8, _gx / 5, _gy / 4, 32, 32); rho = np.hypot(_gx - FX, (_gy - FY) / K) + 3 * n; R = 25 * min(1, .5 + f * .25) * (1 - .5 * e); l = st.residue; l.alpha = .62 * (1 - .7 * e); l.put(rho < R, hx('#8cc4ec')); l.put(rho < R * .72, hx('#c9ebfb')); l.alpha = 1.
    C = []
    for i in range(9): a = i * 2 * math.pi / 9 + r.uniform(-.2, .2); q = r.uniform(9, 17); x, y = ground(FX, FY, q, a); C.append((x, y, r.uniform(13, 21), r.uniform(2.8, 4.2), math.cos(a) * .55, i))
    C += [(FX - 3, FY - 1, 29, 4.8, -.10, 20), (FX + 5, FY + 2, 23, 4.2, .16, 21)]
    for x, y, h, w, lean, s in sorted(C, key=lambda c: c[1]):
        k = g * (1 - e * (.8 + .4 * ((s * 7) % 5) / 5))
        if k > .15: st.shade(x, y, w, w * .4); crystal3(st.back if y < FY else st.front, x, y, h * min(1, k), w * (.6 + .4 * min(1, k)), lean, .7 * s, .5, s, cols=ICE[:5], outline=hx('#0d1d54'), glass=.25, edge=ICE[5])
    spray(st.debris, f, 17, 10, FX, FY - 8, -math.pi / 2, 1.8, (2.5, 5), (4, 8), (ICE[5], ICE[4], ICE[3], ICE[2]), r0=8)
    if e > 0: puffs(st.dissipate, [(FX + math.cos(i * 1.3) * (10 + 12 * e), FY - 3 + math.sin(i * 1.3) * (6 + 7 * e) - 5 * e, 6.5, clamp(1.1 - e)) for i in range(8)], C_('#86aede', '#b5d3f0', '#def0fc', '#ffffff'), cut=.24, alpha=.7)
    st.pool(FX, FY, 38, (80, 180, 255), .30 * clamp(1.2 - f / 9))


def splash(st, f):
    """water hits the floor: a torn crown stands up, falls in drops, rings run out"""
    q = 1 - (1 - min(1, (f + 1) / 9)) ** 2
    for j in range(3):
        t = f - j * 2
        if 0 <= t < 8: R = 9 + 20 * (1 - (1 - t / 8) ** 1.8); arcs(st.residue, FX, FY, R, R * K, 2.6 * (1 - t / 8) ** .7, ((1.4, AQ[2]), (0, AQ[4]), (-1.4, FOAM[-1])), 5, 40 + j, .5 * j, .30)
    if f < 6:                                                         # the crown: a thin sheet of water with an uneven, fingered lip
        h = (9, 18, 23, 22, 15, 7)[f]; R0 = 7 + 1.5 * f; th = np.linspace(0, 2 * np.pi, 420, endpoint=False, dtype=np.float32)[None]; q = np.linspace(0, 1, 60, dtype=np.float32)[:, None]; t = th * 32 / (2 * np.pi)
        lip = np.clip(.62 + .34 * wavp(21, t * .5, np.float32(.3 + .05 * f), 16, 32) + .16 * wavp(22, t, np.float32(.7), 32, 32), .16, 1.35); hole = clamp((f - 3) / 5) * 1.3; z = h * lip * q; rad = R0 + (3 + 1.3 * f) * lip * q ** 1.6; x = FX + np.cos(th) * rad; y = FY + np.sin(th) * rad * K - z
        v = .42 + .75 * q ** 2 + .30 * wavp(23, t * .5, q * 1.6 - f * .5, 16, 32) - .25 * np.cos(th - 3.6) * -1 - hole * (1 - q) * (.75 + .5 * wavp(24, t * .5, q * 2, 16, 32)); fr = np.broadcast_to(np.sin(th) >= 0, v.shape); C = [AQ[1], AQ[2], AQ[3], AQ[4], FOAM[-1]]
        for lay, m, k in ((st.back, ~fr, .82), (st.front, fr, 1.0)): steps(lay, splat(x, y, np.clip(v * k, .06 if hole <= 0 else 0, 2), m), (.05, .30, .52, .86, 1.12), C, soft=.6, speck=6, hole=2)
    r = np.random.default_rng(19)
    for i in range(16):
        a = i * 2.4; v, up = r.uniform(1.6, 3.8), r.uniform(5, 9); z = 6 + up * f - .85 * f * f; x, y = ground(FX, FY, 6 + v * f, a); s = 2 if i % 3 else 3
        if f and z > 0: lay = st.debris if y > FY else st.back; lay.px(x - 1, y - z - 1, AQ[1], s + 1); lay.px(x - 1, y - z - 1, AQ[4], s); lay.px(x - 1, y - z - 1, FOAM[-1], 1)
    st.pool(FX, FY, 34, (40, 150, 230), .26 * clamp(1.1 - f / 9))


def charge(st, e, tier, f):
    """an element joins the queue: its light rushes in to her from behind. More of it for the second and third. Everything lies behind her. Origin: her feet"""
    cols, col = TONE[e]; r = np.random.default_rng(ord(e) + tier); y0 = FY - 20; R0 = 18 + 6 * tier; lay = st.back; q = (f + 1) / 8
    for i in range(6 + 5 * tier):
        a = i * 2.4 + r.uniform(-.3, .3); b = r.uniform(0, 3.4); u = (f - b) / 4.2
        if not 0 <= u < 1: continue
        p = lambda u: (FX + math.cos(a + 1.2 * u) * (R0 * (1 - u ** 1.6) + 5), y0 + math.sin(a + 1.2 * u) * (R0 * (1 - u ** 1.6) + 5) * .9); Q = [p(max(0, u - .42 + .07 * j)) for j in range(7)]; w = np.linspace(0, 3.0 if i % 3 else 4.2, 7) * (.55 + .45 * math.sin(math.pi * u)); stroke(lay, Q, w + .8, cols[0]); stroke(lay, Q, w, cols[1]); stroke(lay, Q[2:], np.maximum(0, w[2:] - 1.6), cols[3 if u > .45 else 2])
    if f >= 3:                                                        # what has gathered springs open once
        t = (f - 3) / 5; R = 12 + (4 + 4 * tier) * (1 - (1 - t) ** 2); arcs(lay, FX, y0, R, R * 1.12, (1.4 + .7 * tier) * (1 - t), ((1.2, cols[0]), (0, cols[1]), (-1.4, cols[3])), 3 + tier, tier, .4 * f / 5, .30)
    st.pool(FX, FY, 22 + 8 * tier, col, (.16 + .07 * tier) * math.sin(math.pi * q))


# ------------------------------------------------------------------------------------------------ what enemies throw. The game moves them; the middle flies AIR px over its shadow
FOX = C_('#101a5c', '#1b49d8', '#25a0ff', '#6fe6ff', '#e6ffff')
def foxfire(st, d, f):
    """a fox spirit's flame: a round blue head, its tongue licking back"""
    ux, uy = d.dx, d.dy; nx, ny = -uy, ux; w_ = 2 * math.pi * f / 8; st.shade(FX, FY + AIR, 6, 2.4); at = lambda s, o: (FX + ux * s + nx * o, FY + uy * s + ny * o)
    T = np.linspace(0, 1, 11); tongues = ((0, 20, 0, 9.6), (1.9, 13, 3.6, 6.4), (3.8, 14, -3.4, 6.4))        # three, never in step, one body
    for g, k, c in ((2.8, 1, FOX[0]), (0, 1, FOX[1]), (0, .70, FOX[2]), (0, .42, FOX[3])):
        for lag, l, o0, w in tongues:
            l = l * (1 + .22 * math.sin(w_ * (2 if lag else 1) + lag)) * (.25 + .75 * k); P = [at(4.5 - (1 - k) * 1.5 - l * t, o0 * min(1, t * 3.2) * (1 - .35 * t) + 3.4 * t * math.sin(w_ + lag - 2.8 * t)) for t in T]; stroke(st.trail if g else st.projectile, P, [max(0, (w * k + g) * min(1, .62 + 3 * t) * (1 - t) ** .8) for t in T], c)
    stroke(st.projectile, [at(3.6, .9), at(1.0, 1.4 + .5 * math.sin(w_)), at(-2.6, .3 + math.sin(w_ + 1))], [1.6, 2.6, .6], FOX[4])
    r = np.random.default_rng(7)
    for i in range(4): q = (f / 8 + i / 4) % 1; x, y = at(-9 - 15 * q, r.uniform(-4, 4)); st.debris.px(x, y, FOX[3 if q < .5 else 2], 2 if q < .6 else 1)
    st.pool(FX, FY + AIR, 20, (50, 140, 255), .30)


def feather(st, d, f):
    """a harpy's quill, thrown point first; the vane flutters"""
    ux, uy = d.dx, d.dy; nx, ny = -uy, ux; st.shade(FX, FY + AIR, 8 if abs(ux) > .4 else 4, 2.2); at = lambda s, o: (FX + ux * s + nx * o, FY + uy * s + ny * o); lay = st.projectile; C = C_('#2a1420', '#7a3f2a', '#b9713c', '#eab877', '#fff2d2'); fl = .8 * math.sin(2 * math.pi * f / 6); s = 1 if nx * -.5 + ny * -.86 > 0 else -1
    V = lambda k, sg: [at(5, 0)] + [at(x, sg * (w * k + fl * (.5 if sg > 0 else -.5) * (x < -2))) for x, w in ((2, 2.4), (-2, 3.6), (-7, 3.9), (-11, 2.6))] + [at(-13.5, 0)]
    for sg in (1, -1): lay.poly([at(6.5, 0)] + [at(x, sg * w) for x, w in ((2, 3.8), (-2, 5.0), (-7, 5.3), (-12, 3.8))] + [at(-15.5, 0)], C[0])
    stroke(lay, [at(3, 0), at(12, 0)], [3.8, 2.6], C[0]); lay.poly(V(1, -s), C[1]); lay.poly(V(1, s), C[2]); lay.poly(V(.55, s), C[3])
    for x in (-4, -9): stroke(lay, [at(x + 2, 0), at(x - 1.5, -s * 3.4)], [1, 1.4], C[0]); stroke(lay, [at(x + 1, 0), at(x - 2, s * 3.4)], [1, 1.2], C[1])
    stroke(lay, [at(-12, 0), at(4, 0), at(11, 0)], [1, 1.2, 1.0], C[4])
    for i, o in ((0, 4), (1, -4)): q = ((f + 3 * i) % 6) / 6; stroke(st.trail, [at(-14 - 11 * q - 5, o), at(-14 - 11 * q, o)], [.6, 1.8 * (1 - q)], C[3])


def heart_bolt(st, f):
    """the imp's heart: it beats while it flies, hotter than the one that heals"""
    b = (1, 1.16, 1.06, .98, 1.10, 1.02, .97, .98)[f % 8]; st.shade(FX, FY + AIR, 6, 2.4); heart(st.projectile, FX, FY - 1, 7.4 * b, C_('#3c0a3e', '#a3167a', '#f0369a', '#ff7fc0', '#ffd6ec', '#ffffff')); r = np.random.default_rng(3)
    for i in range(5): q = (f / 8 + i / 5) % 1; a = i * 1.26 + .4; R = 8 + 7 * q; st.debris.px(FX + math.cos(a) * R, FY - 1 + math.sin(a) * R, hx('#ff7fc0' if q < .5 else '#a3167a'), 2 if q < .5 else 1)
    st.pool(FX, FY + AIR, 18, (255, 60, 170), .28)


def thorn(st, d, f):
    """a dryad's thorn: a barbed green spike with a torn root end"""
    ux, uy = d.dx, d.dy; nx, ny = -uy, ux; st.shade(FX, FY + AIR, 8 if abs(ux) > .4 else 4, 2.2); at = lambda s, o: (FX + ux * s + nx * o, FY + uy * s + ny * o); lay = st.projectile; C = C_('#12241c', '#23603a', '#4fa345', '#a9dc62', '#fbffd0'); s = 1 if nx * -.5 + ny * -.86 > 0 else -1
    for g, c in ((1.4, C[0]), (0, C[1])):
        for x, sg in ((-3, 1), (-6.5, -1)): lay.poly([at(x + 4 + g, 0), at(x - 3.5 - g, sg * (6.2 + g)), at(x - 1.5 - g, 0)], c)
        lay.poly([at(12 + g * 1.6, 0), at(1, 2.8 + g), at(-9 - g, 2.0 + g), at(-9 - g, -2.0 - g), at(1, -2.8 - g)], c)
    lay.poly([at(12, 0), at(1, 2.8 * s), at(-9, 1.9 * s), at(-9, 0)], C[2]); stroke(lay, [at(-7, s * 1.0), at(2, s * 1.2), at(9, 0)], [1, 1.8, 1], C[3]); stroke(lay, [at(7, 0), at(12.5, 0)], [1.6, .9], C[4])
    for i, o in ((0, 3), (1, -3), (2, 0)): q = ((f + 2 * i) % 6) / 6; x, y = at(-11 - 14 * q, o * (1 + q)); st.debris.px(x, y, C[3 if q < .4 else 2], 2 if q < .6 else 1)
    st.pool(FX, FY + AIR, 14, (120, 220, 90), .20)


# ------------------------------------------------------------------------------------------------ splinters: they stay in place, the game moves them
def shard(st, d, f):
    """a splinter of ice, thrown out by a burst. The middle flies AIR px over its shadow"""
    w_ = f % 6 / 6; ux, uy = d.dx, d.dy; nx, ny = -uy, ux; lay = st.projectile; L, B, w = 10.5, 5.5, 3.4; st.shade(FX, FY + AIR, 8 if abs(ux) > .4 else 4, 2.4); at = lambda s, o: (FX + ux * s + nx * o, FY + uy * s + ny * o); up = nx * -.5 + ny * -.86 > 0; s = 1 if up else -1
    for i, a, l, r in cyc(f % 6, 6, 5, 4, 3): q = a / l; o = r.uniform(-2.4, 2.4); P = [at(-B - 1 - 11 * q - 6 * (1 - q), o), at(-B - 1 - 11 * q, o)]; stroke(st.trail, P, [.6, 2.4 * (1 - q)], ICE[3 if q < .5 else 2])
    O = [at(L + 2, 0), at(1, w + 1.3), at(-B - 1.6, 0), at(1, -w - 1.3)]; lay.poly(O, hx('#0d1d54')); lay.poly([at(L, 0), at(1, w * s), at(-B, 0)], ICE[4]); lay.poly([at(L, 0), at(1, -w * s), at(-B, 0)], ICE[1]); lay.poly([at(L, 0), at(0, w * .35 * s), at(-B, 0), at(0, -w * .35 * s)], ICE[3]); k = (w_ * 1.5 - .25); lay.px(*at(lerp(-B, L, clamp(k)), w * .4 * s), ICE[5], 2 if .1 < k < .9 else 1); st.pool(FX, FY + AIR, 16, (80, 180, 255), .22)


def rock(st, f, hot):
    """a tumbling piece of a burst boulder; hot = it still burns"""
    w_ = f % 8 / 8; a = 2 * math.pi * w_; R = 6.6 if hot else 5.8; st.shade(FX, FY + AIR, R * 1.1, R * .45); M = rotm(0, 0, a) @ rotm(.6, .5, .2)
    if hot: G = licks8(f % 8, 8, [(FX - 3, FY + 1, -1.9, 12, 6, .4, 0, 1.35, 0, .10), (FX + 3, FY + 1, -1.25, 13, 6, -.4, 2, 1.35, 0, .10), (FX, FY + 1, -1.57, 17, 8, .1, 4, 1.6, 0, .10)], 9, .3, .2, .6, 8); burn(st.trail, G, FIRE[1:9], speck=5)
    stone(st.projectile, FX, FY, R, M, 5, C_('#22101c', '#43202a', '#6d3530', '#9c5236', '#d08a4c') if hot else ROCK[:5], crack=hx('#ffb52e') if hot else None)
    if hot: st.pool(FX, FY + AIR, 20, (255, 130, 40), .30)


def draw(anim, d, phase, f):
    st = Stage(); st.mark('target_feet' if phase in FLOOR else 'impact_center', FX, FY)
    if phase in ('hit', 'crit', 'reap', 'shard', 'foxfire', 'feather', 'thorn'): globals()[phase](st, d, f)
    elif phase.startswith('charge_'): charge(st, phase[7], int(phase[8]), f)
    elif phase.endswith('rock'): rock(st, f, phase != 'rock')
    elif phase == 'heart': hearts(st, f)
    else: globals()[phase](st, f)
    if st.glow is not None: st.glow *= .7                             # the arena lights its own floor for a part
    return st


def meta(anim, d, phase):
    m = {'events': [(0, 'impact')] if phase in ('hit', 'crit', 'clang', 'slam', 'parry', 'block') else [], 'next': None}
    if phase in FLOOR: m['origin'] = 'target_feet'
    if phase in LOOPS: m['depth'] = {k: 'y_sorted' for k in ('trail', 'projectile', 'debris')}
    return m


def timeline(anim, d):
    """for the previews: the parts with a direction one after the other, then a walk through the rest"""
    out, t = [], 100
    for p in PH:
        if p in LOOPS or p == 'stun': out.append({'part': p, 'at': t, 'until': t + 900}); t += 1000
        else: out.append({'part': p, 'at': t}); t += PH[p][0] * PH[p][1] + 150
    return {'len': t, 'moments': [130, 250, 700, 850, 1250, 1400, 1500, 1700], 'hero': None, 'sprites': [], 'clips': out}
