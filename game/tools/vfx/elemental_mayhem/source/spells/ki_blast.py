"""ki_blast - Ki Blast. A showpiece, not one of the game's combinations.
Kiana gathers her own life force: an aura climbs behind her, pebbles lift off the floor, light runs into her hand and is pressed into one point. She lets go: a beam with a round, blinding head,
wound about by two ribbons and pierced through rings of pressed air, ploughs a glowing furrow to the target. There it feeds a dome of light until the dome bursts into a pillar, a ring, stones and dust.
Ki is white at heart, electric blue at the edge, indigo at the hem. Gold is its one accent, so it is never taken for ice, water or lightning.
Parts: charge, fire, beam (loop), beam_end, furrow (8 directions, at her feet) / dome, blast, crater ('any', at the target)."""
from dirs import *
from flame import ringfire
from fire8 import licks8, embers
from sim import Fluid, cloud, blob, stone, rotm
from mats import stroke, bolt
from FFE import burst as tongues, Debris, Rift, star, grow1, med

ID, NAME, TIER = 'ki_blast', 'Ki Blast', 0
NC, NF, N, NE_, NG, ND, NB, NX = 20, 4, 8, 6, 24, 16, 24, 14
PH = {'charge': (NC, 50, False), 'fire': (NF, 50, False), 'beam': (N, 50, True), 'beam_end': (NE_, 50, False), 'furrow': (NG, 50, False), 'dome': (ND, 50, False, 'any'), 'blast': (NB, 50, False, 'any'), 'crater': (NX, 60, False, 'any')}
ANIMS = {'reaction': {'dirs': tuple(DIRS), 'folder': 'reactions/ki_blast', 'origin': 'caster_feet', 'kind': 'charged_beam', 'phases': PH, 'body': 'cast_hold'}}
VIEW = {'reaction': ((330, 320), lambda dn: (round(165 - DIRS[dn][0] * 76), round(196 - DIRS[dn][1] * (70 if DIRS[dn][1] > 0 else 84))))}
REACH, RADIUS, AIM = 132, 72, 13                                      # px to the target; radius of the burst; height at which the beam strikes
C_ = lambda *c: [hx(x) for x in c]
KI = C_('#17135a', '#2430b8', '#2560f0', '#27a0ff', '#56d8ff', '#a6f4ff', '#e2feff', '#ffffff')
LK = (.10, .20, .34, .52, .74, 1.0, 1.28, 1.56)
GOLD = C_('#fff6c4', '#ffd84e', '#f59a2c', '#8f3f63')
BOLT = C_('#2430b8', '#56d8ff', '#e2feff', '#ffffff')
DUST = C_('#6f5fa0', '#968abf', '#c0b6dc', '#ebe4f6')
ROCK = C_('#1d1638', '#362b5c', '#574a86', '#8577ad', '#b9aed2', '#e6def0')
CUT = C_('#1d1650', '#33276a')                                       # opened floor: deep violet, never black, so the arena keeps its colour
INK, BLUE, PALE = hx('#0e0b2e'), (30, 120, 255), (120, 225, 255)


def glow(lay, h, soft=.6, speck=8): steps(lay, h, LK, KI, soft=soft, speck=speck)


def orb(lay, x, y, R, T, k=1.0):
    """pressed light: a white heart in a turning blue skin, an uneven rim, two flares that sweep round it"""
    X, Y = _gx - x, _gy - y; r = np.hypot(X, Y); th = np.arctan2(Y, X) / (2 * np.pi); n = wavp(91, th * 5 - T * .45, np.float32(T * .3), 5, 32); R_ = R * (1 + .07 * n)
    for e, c in ((2.4, KI[1]), (1.3, KI[3]), (0, KI[5]), (-1.3, KI[6]), (-2.4 - .10 * R, KI[7])): lay.put(r < np.maximum(R_ + e, .8), c)
    if R > 3.5:
        for a0, c0, c1 in ((T * .8, KI[2], KI[5]), (T * .8 + 3.4, GOLD[2], GOLD[0])):
            a = a0 + np.linspace(0, 2.1, 12); q = np.sin(np.linspace(0, math.pi, 12)); Q = [(x + math.cos(b) * (R + 4.2), y + math.sin(b) * (R + 4.2) * .72) for b in a]; stroke(lay, Q, q * 3.4 * k, c0); stroke(lay, Q, q * 1.4 * k, c1)


def pebble(lay, x, y, s, seed=0):
    if s < 4: lay.px(x - s / 2, y - s / 2, INK, s + 1); lay.px(x - s / 2, y - s / 2, ROCK[3], s); lay.px(x - s / 2, y - s / 2, ROCK[5], max(1, s - 1), 1); return
    stone(lay, x, y, s * .8, rotm(seed, seed * 1.7, seed * .6), seed, ROCK)


def stones(st, lay, D, f, lo=-999, hi=9999, sink=0.):
    """the thrown pieces of floor, in the floor's own violet"""
    for i, q in enumerate(D.S):
        if f < q['f']: continue
        x, y, z, ph = q['T'][min(59, f - q['f'])]; R = q['size'] * (1 - sink)
        if lo <= y < hi and R > 1.3: k = 1 - min(.55, z / 110); st.shade(x + 1, y + 1, R * 1.1 * k, R * .5 * k); stone(lay, x, y - z - R * .55, R, rotm(q['seed'] * .7 + ph, .6 + ph * .7, ph * .4), q['seed'], ROCK)


def dust(st, L, cut=.20):
    """soft rolling dust. L = [(x, ground y, height, radius, strength)]; lumps melt together, noise tears them"""
    B, F = np.zeros((H, W), np.float32), np.zeros((H, W), np.float32); n = lumps()
    for x, y, z, R, k in L:
        if R > 1 and k > .05: G = B if y < FY else F; G += .85 * k * blob(x, y - z, R, R * .80, 1.0)
    for G, lay in ((B, st.back), (F, st.dissipate)):
        if G.any(): lay.alpha = .62; cloud(lay, np.clip(G * (1 + .55 * n), 0, 1), DUST, cut=cut, soft=1.8, speck=26); lay.alpha = 1.


@lru_cache(None)
def lumps(): return wavp(95, _gx / 8, _gy / 7, 32, 32) * .7 + .4 * wavp(96, _gx / 4, _gy / 4, 32, 32)


# ------------------------------------------------------------------------------------------------ gathering
def charge(st, d, f):
    k = smooth((f + 1) / 15, 0, 1); press = clamp((f - 15) / 3); x, y = d.hand; sg = 1 if x >= FX else -1; lay = st.cast_back if d.away else st.cast; st.mark('emission', x, y); X, Y = x + d.dx * 4 + sg * (3 if d.name in 'NS' else 1), y + d.dy * 2
    beat = .5 + .5 * math.sin(f * 1.9)                                # the aura: tall, torn, only behind her
    if f > 1:
        g = .35 + .75 * k + .10 * press; L = [(FX + dx, FY + dy, -math.pi / 2 + b, ln * g * (1 + .10 * math.sin(f * 1.3 + p)), w_ * (.6 + .5 * k), c, p, 1.5, 0, .10) for dx, dy, b, ln, w_, c, p in ((-14, -4, -.16, 52, 15, .34, 0), (13, -4, .16, 58, 15, -.34, 2), (-8, -8, -.05, 76, 17, .12, 4), (6, -8, .05, 88, 18, -.12, 1), (-19, -1, -.42, 32, 11, .75, 5), (19, -1, .42, 36, 11, -.75, 2.5), (0, -14, 0, 70, 18, .08, 3))]
        G = licks8(f, 8, L, 13, .30, .30, .55, 4); m = (blur(G, .8) > .24) | (blob(FX, FY - 20 * g, 20 * g + 3, 23 * g + 2) > 0); m = med(m, 5); D = cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 5) - .8 * wavp(97, _gx / 7, _gy / 9 + f * .5, 32, 4); a = st.back
        a.alpha = .30; a.put(m, KI[2]); a.alpha = .30; a.put(m & (D < 7.5), KI[3]); a.alpha = 1.; a.put(grow1(m) & ~m, KI[0]); a.put(m & (D < 4.4 + press), KI[2]); a.put(m & (D < 3.3 + press), KI[4]); a.put(m & (D < 1.9 + press), KI[6])
    st.pool(FX, FY, 30 + 34 * k, BLUE, .34 * k + .10 * beat * k); st.pool(X, FY + (Y - FY) * .2, 18 + 20 * k, PALE, .22 * k)
    r = np.random.default_rng(8)
    for i in range(16):                                               # pebbles leave the floor and hang, trembling
        a = i * 2.4 + r.uniform(-.3, .3); R = r.uniform(24, 58); b = r.uniform(1, 11); s = int(r.integers(2, 5)); sp = r.uniform(1.3, 2.6); t = f - b
        if t < 0: continue
        gx, gy = ground(FX, FY, R, a); z = sp * t * (1 if t < 6 else .55) + (0 if t < 6 else 2.7 * sp) - 1.0 * press * t + math.sin(f * 2.2 + i) * .7; q = st.back if gy < FY else st.front
        if abs(gx - FX) < 17 and gy > FY - 6: continue
        st.shade(gx, gy, s * .8, s * .4); pebble(q, gx, gy - max(0, z), s, i)
    for i in range(26):                                               # light runs into the hand, more and more of it
        b = 16.5 * ((i + .5) / 26) ** .72 - 1.5; a = i * 2.4 + r.uniform(-.4, .4); r0 = r.uniform(26, 52); q = (f - b) / 4.6
        if not 0 <= q < 1: continue
        def p(q, a=a, r0=r0): R = r0 * (1 - q ** 1.5) + 2; e = a + 1.9 * q; return X + math.cos(e) * R, Y + math.sin(e) * R * .82
        Q = [p(max(0, q - .34 * j / 7)) for j in range(8)][::-1]
        if any(abs(u - FX) < 9 and FY - 46 < v < FY - 2 for u, v in Q) and not d.away: continue      # never across her
        g = i % 4 == 0; stroke(lay, Q, np.linspace(0, 4.0, 8), GOLD[2] if g else KI[2]); stroke(lay, Q[3:], np.linspace(0, 2.2, 5), GOLD[0] if g else KI[5])
    R = lerp(1.2, 7.5, k) * (1 + .10 * beat) * (1 - .55 * press); orb(lay, X, Y, R, f, .5 + .5 * k + .8 * press)
    if f in (6, 7, 10, 11, 14, 15) and not d.away: e = f // 4 * 2.1 + .4; bolt(lay, 60 + f // 2, (X + math.cos(e) * R, Y + math.sin(e) * R), (X + sg * 17 + 5 * math.cos(e), Y + 15 * math.sin(e * 2)), 1.0, BOLT, 4, .20, 0)
    if f >= 15:                                                       # the press: a thin ring closes on the point
        R = (24, 17, 11, 6, 3)[f - 15]; q = [(X + math.cos(a) * R, Y + math.sin(a) * R * .8) for a in np.linspace(.3, 5.4, 26)]; w_ = np.sin(np.linspace(0, math.pi, 26)); stroke(lay, q, w_ * 3.2, KI[3]); stroke(lay, q, w_ * 1.3, KI[7])


# ------------------------------------------------------------------------------------------------ the beam
def line(d):
    """hand -> place of the hit, on the screen"""
    x, y = d.hand; X, Y = FX + d.dx * REACH, FY + d.dy * REACH - AIM; l = math.hypot(X - x, Y - y); return x, y, (X - x) / l, (Y - y) / l, l


def furrow(st, d, u1, heat, fade=0.):
    """what the beam has cut into the floor: a ragged groove, white hot, then blue, then only dark"""
    u, v = d.field(); n = wavp(41, u / 9, np.float32(.5), 32, 32); m = wavp(42, u / 5, v / 5, 32, 32); w = 4.4 * np.clip((u - 26) / 26, 0, 1) ** .6 * np.clip((u1 - u) / 10, 0, 1) ** .5 * (1 + .34 * n) * (1 - fade); q = np.abs(v + 1.6 * n) / np.maximum(w, .01); on = (w > .5) & (u < u1); g = st.residue
    g.put(med(on & (q < 1.9 + .5 * m)), CUT[1]); g.put(on & (q < 1.15), CUT[0])
    for l, a, c in ((.30, 1.05, 1), (.45, .90, 2), (.62, .70, 4), (.86, .42, 7)):
        if heat > l: g.put(on & (q < a * min(1, .5 + heat * .6)), KI[c])


def beam(st, d, T, L, k=1.0, tail=0., head=True, muzzle=1.0, seed=0):
    """L = how far it has come, tail = where it has let go of the hand, k = thickness"""
    x, y, ex, ey, Lt = line(d); w_ = (T % N) / N; X, Y = _gx - x, _gy - y; s = X * ex + Y * ey; c = -X * ey + Y * ex; lay = st.back if d.away else st.front; nx, ny = -ey, ex
    per = lambda s: 1 + .30 * d.dy * np.clip(s / Lt, 0, 1); wid = lambda s: 9.0 * k * per(s) * (.30 + .70 * smooth(s, 0, 40))
    lump = wavp(51 + seed, s / 15 - 8 * w_, np.float32(.4) + 0 * s, 8, 32); W_ = wid(s) * (1 + .13 * lump) * np.clip((s - tail) / 14, 0, 1) ** .6
    R = 14.5 * k * per(np.float32(L)) * (1 + .05 * math.sin(2 * math.pi * w_))
    fr = wavp(52 + seed, s / 13 - 8 * w_, c / 4.5, 8, 32); u = np.abs(c) / np.maximum(W_, .2); fl = wavp(56 + seed, s / 21 - 8 * w_, c / 2.6, 8, 32); h = np.where((s > tail - 1) & (s < L), 1.70 - 1.40 * u ** 2.0 + .30 * fr * np.clip(u, 0, 1) - .62 * np.clip(fl, 0, 2) * np.clip(1.25 - u, 0, 1), 0)
    h = np.maximum(h, (1.9 - 1.6 * (np.hypot((s - 5) * .62, c) / (8.5 * muzzle + .1)) ** 2.4) * (muzzle > 0) * (s > -6))
    if head: r = np.hypot((s - L) * np.where(s > L, 1.05, .42 if L > 60 else .74), c) / R; h = np.maximum(h, 1.90 - 1.70 * r ** 2.2 + .16 * fr * np.clip(r, 0, 1))
    P = lambda s, c=0.: (x + ex * s + nx * c, y + ey * s + ny * c); S = np.arange(max(tail, 2), max(tail + 2, L - 2), 3.0); ph = 2 * math.pi * (S / 46 - 2 * w_)
    amp = (wid(S) + 4.6 * k) * np.clip((S - tail) / 30, 0, 1) * np.clip((L + 4 - S) / 26, 0, 1); two = [(np.sin(ph), np.cos(ph), KI[2], KI[5]), (np.sin(ph + 2.6), np.cos(ph + 2.6), GOLD[2], GOLD[0])]
    def ribbon(front):
        for sn, cs, dark, light in two:
            run = []
            for j in range(len(S) + 1):
                if j < len(S) and (cs[j] > -.12) == front: run.append(j); continue
                if len(run) > 3: Q = [P(S[i], sn[i] * amp[i]) for i in run]; b = np.sin(np.linspace(.05, math.pi - .05, len(run))) * np.minimum(1, amp[run] / 6); stroke(lay, Q, b * 4.2 * k, dark); stroke(lay, Q, b * (2.0 if front else .8) * k, light)
                run = []
    def rings(front):
        for i in range(-1, 5):
            s0 = (i + w_) * 48 + 12 if i < 4 else 15 + 2 * math.sin(2 * math.pi * w_)      # the last one stays: the air pressed away at the hand
            if i == 4 and muzzle > .5 and L > 70: a = np.linspace(0, math.pi, 15) + (0 if front else math.pi); Q = [P(s0 - math.sin(b) * 6 * muzzle, math.cos(b) * 13 * muzzle) for b in a]; [stroke(lay, Q, np.full(15, e), c) for e, c in (((3.6, KI[1]), (2.2, KI[4]), (1.0, KI[7])) if front else ((3.2, KI[1]), (1.4, KI[3])))]; continue
            if i == 4 or not max(tail, 12) + 8 < s0 < L - 14: continue
            e = clamp((s0 - 16) / 24) * clamp((L - 10 - s0) / 20); rr = (float(wid(s0)) + 9 * k) * (.55 + .45 * e); a = np.linspace(0, math.pi, 15) + (0 if front else math.pi); Q = [P(s0 - math.sin(b) * rr * .34, math.cos(b) * rr) for b in a]; b = (.35 + .65 * np.abs(np.sin(a))) * e; stroke(lay, Q, b * 3.4, KI[1 if not front else 3]); stroke(lay, Q, b * (1.6 if front else .4), KI[6 if front else 3])
    if L > max(60, tail + 10): ribbon(False); rings(False)
    glow(lay, np.clip(h, 0, 2) * np.clip((s + 3) / 6, 0, 1) if muzzle > 0 else np.clip(h, 0, 2), .55, 8)      # never back over her arm
    if L > max(60, tail + 10): rings(True); ribbon(True)
    for i, a, l, r in cyc(T % N, N, 12, (4, 7), 77 + seed):           # sparks torn off backwards and to the side
        s0 = r.uniform(24, 118); v = r.choice([-1, 1]); q = a / l
        if not tail + 6 < s0 < L - 8: continue
        o = float(wid(s0)) + 3 + r.uniform(8, 16) * q; p1, p0 = P(s0 + 16 * q, v * o), P(s0 + 16 * q - 5 * (1 - q), v * (o - 2.4)); lay.line([p0, p1], GOLD[min(3, int(q * 4))] if i % 2 else KI[5 if q < .5 else 3], 2 if q < .5 else 1)
    for s0 in range(10, int(L) + 1, 18):
        if s0 > tail: st.pool(x + ex * s0, FY + d.dy * s0, 40 * k, BLUE, .17 * k)
    st.pool(x + ex * L, FY + d.dy * L, 46 * k, PALE, .26 * k); st.mark('beam_front', *P(L)); st.mark('emission', x, y)


def spray(st, d, T, u1, k=1.0, stop=None, rel=None):
    """dust the furrow throws to both sides"""
    L = []
    for i, a, l, r in cyc(T, N, 30, (6, 10), 31, rel, stop):
        q = a / l; u = r.uniform(42, 124); v = r.choice([-1, 1]) * (5 + 22 * (1 - (1 - q) ** 2)); z = 3 + r.uniform(4, 11) * q ** .7; x, y = d.P(u, v)
        if u < u1 - 6: L.append((x, y, z, (4.5 + 7.5 * q) * k * r.uniform(.8, 1.25), clamp(1.25 - 1.25 * q) * clamp(a / 1.5)))
    dust(st, L)


def fire(st, d, f): L = line(d)[4] * (.30, .66, .92, 1.0)[f]; furrow(st, d, d.inv(FX + d.dx * L, FY + d.dy * L)[0], 1.0); beam(st, d, f - NF, L, (1.35, 1.25, 1.12, 1.04)[f], 0, True, (.45, 1.0, 1.1, 1.05)[f]); spray(st, d, f - NF, L, 1, rel=-NF + 1)


def beam_end(st, d, f):
    L = line(d)[4]; k = (.92, .74, .54, .34, .18, 0)[f]; T_ = (.10, .30, .52, .74, .92, 1.0)[f] * L
    if k: beam(st, d, f, L, k, T_, f < 2, 0 if f else .6)
    furrow(st, d, REACH, 1 - .06 * f); spray(st, d, f, REACH, 1, stop=0)


def cut(st, d, f): k = f / (NG - 1); furrow(st, d, REACH, .64 - .80 * k, clamp((k - .55) / .45) ** 1.3)


# ------------------------------------------------------------------------------------------------ the target
@lru_cache(None)
def rift(): return Rift(star(9, FX, FY, [(-2.90, 74), (-2.15, 48), (-1.30, 42), (-.70, 56), (-.12, 80), (.70, 58), (1.45, 44), (2.40, 66)], 4.4))


def cracks(st, reach, open_, heat):
    R = rift(); o = np.clip((reach - R.S) / 18, 0, 1) * open_; on = R.D < o
    if not on.any(): return
    g = st.residue; g.put(grow1(on), CUT[1]); g.put(on, CUT[0]); r = R.D / np.maximum(o, .01); hot = heat - R.S / 260
    for l, a, c in ((.18, .95, 1), (.34, .84, 2), (.52, .62, 4), (.78, .36, 7)): g.put(on & (hot > l) & (r < a), KI[c])


def bowl(st, r, a=1.0, heat=0.):
    """the hole in the floor: a broken edge, lit on the far side, dark inside"""
    if r < 4: return
    X, Y = _gx - FX, (_gy - FY) / K; rho = np.hypot(X, Y); th = np.arctan2(Y, X) / (2 * np.pi); e = (rho + r * (.07 * wavp(61, th * 9, np.float32(.4), 9, 32) + .05 * wavp(62, th * 21, np.float32(.7), 21, 32))) / r; g = st.residue
    g.put(med(e < 1.16), CUT[1]); g.put(med(e < 1.04), DUST[0]); g.put(med((e < 1.02) & (_gy > FY)), DUST[1]); g.put(med(e < .90), CUT[0])
    for l, q, c in ((.15, .80, 0), (.35, .66, 1), (.55, .50, 2), (.75, .34, 4), (.95, .2, 7)):
        if heat > l: g.put(med(e + .06 * wavp(63, X / 7, Y / 7, 32, 32) < q), KI[c])


def dome(lay, R, T, white=0.):
    """a ball of light sunk into the floor: its skin turns, its edge and its heart burn white"""
    cy = FY - R * .42; X, Y = (_gx - FX) / R, (_gy - cy) / R; r = np.hypot(X, Y); foot = _gy <= FY + K * R * .91 * np.sqrt(np.clip(1 - (X / .91) ** 2, 0, 1)); inn = (r < 1) & ((_gy < FY) | foot)
    lon = np.arcsin(np.clip(X / np.sqrt(np.clip(1 - Y * Y, .02, 1)), -1, 1)) / (2 * np.pi); n = wavp(71, lon * 10 - T * .30, Y * 2.2 + T * .16 + lon * 3, 32, 32) + .45 * wavp(72, lon * 22 - T * .5, Y * 5, 32, 32)
    h = .78 + .30 * n + 1.0 * np.clip(r, 0, 1) ** 7 + 1.25 * np.exp(-((X + .10) ** 2 + (Y - .12) ** 2) / .10) - .22 * np.clip(X * .6 + Y * .5, 0, 1) + white * 1.4
    m = med(inn); lay.put(grow1(grow1(m)), KI[1]); lay.put(grow1(m), KI[4]); q = np.where(m, np.clip(h, .36, 2), 0); f_ = blur(q.astype(np.float32), .5); z = np.zeros((H, W), np.uint8)
    for l in LK: z += (f_ > l).astype(np.uint8)
    z = np.where(m, np.maximum(z, 3), 0).astype(np.uint8); z = cv2.medianBlur(z, 3)
    for i, c in enumerate(KI): lay.put(m & (z == i + 1), c)
    return cy


def swell(st, f):
    """the beam feeds it"""
    u = (f + 1) / ND; R = 9 + 25 * u ** .8 + 1.6 * math.sin(f * 2.4) + (4 if f == 0 else 0); shake_ = u ** 2; bowl(st, R * .90); cracks(st, 80 * u ** .8, .5 + .5 * u, 1.0); st.pool(FX, FY, 50 + 46 * u, BLUE, .36 + .20 * u); st.pool(FX, FY, 30 + 30 * u, PALE, .34)
    b, fr = ringfire(f * 1.3, FX, FY, R * .96, 9 + 10 * u, hot=1.35, out=.75, up=.60, twist=.5, seed=24, k=5, clump=.6, tear=.4); glow(st.back, np.maximum(b, 0), .5, 8); cy = dome(st.impact, R, f, .5 if f == 0 else .25 * max(0, u - .8) * 5)
    r = np.random.default_rng(300 + f // 2)
    for i in range(1 + (f > 5) + (f > 10)): a = r.uniform(-3.0, -.15); l = R * r.uniform(.45, .85); bolt(st.debris, 400 + f // 2 * 5 + i, (FX + math.cos(a) * R * .95, cy + math.sin(a) * R * .95), (FX + math.cos(a + .45) * (R + l), cy + math.sin(a + .45) * (R + l)), 2.0, BOLT, 5, .24, 1)
    q = np.random.default_rng(12)
    for i in range(18):                                               # pieces of the floor are lifted and shaken loose
        a, b, s = q.uniform(0, 6.28), q.uniform(0, 11), int(q.integers(2, 6)); d_ = q.uniform(34, 62); t = f - b
        if t < 0: continue
        gx, gy = ground(FX, FY, d_, a); z = 3.0 * t * (1 - .02 * t) + math.sin(f * 2.5 + i); st.shade(gx, gy, s, s * .5); pebble(st.back if gy < FY else st.debris, gx, gy - z, s, i)


ARMS = ((-3.06, 170, 12, .16), (-2.72, 235, 15, -.10), (-2.34, 150, 14, .22), (-1.98, 225, 16, .10), (-1.18, 230, 16, -.12), (-.80, 160, 15, .18), (-.42, 240, 14, -.2), (-.05, 165, 12, .16), (.55, 100, 10, -.1), (1.25, 75, 9, .2), (2.05, 90, 9, -.15), (2.62, 115, 10, .1))


@lru_cache(None)
def _blast():
    F = Fluid(5, rise=.30, cool=.86, burn=.016, curl=.55, drag=.95, turb=1.1, fade=.95, press=.8, weight=-.16); X, Y = FX, FY - 12; out = []; dd = np.hypot(_gx - X, (_gy - Y + 5) / .85) + 1; ux, uy = (_gx - X) / dd, (_gy - Y + 5) / dd
    D = Debris(g=2.0, bounce=.30); r = np.random.default_rng(3)
    for i, (a, v, vz, s) in enumerate(((-2.85, 6.2, 11, 6.5), (-.35, 6.6, 12, 5.6), (.62, 5.8, 9, 6.2), (2.55, 6.0, 10, 4.8), (-1.95, 5.0, 15, 4.4), (-1.0, 5.6, 14, 5.0), (1.75, 4.6, 8, 4.2), (3.05, 7.4, 8, 3.8), (.10, 7.8, 8.5, 3.6), (-2.4, 7.6, 12, 3.4))): D.add(1, X + math.cos(a) * 20, FY + math.sin(a) * 12, a, v, vz, s, seed=i + 1, z=8, heat=0)
    for f in range(NB):
        if f < 4: m = tongues(X, Y, ARMS, (.70, .95, 1.08, 1.13)[f], .36); F.emit(m, heat=(2.0, 1.95, 1.75, 1.35)[f], mix=0, rough=0); v = (14, 10, 6, 3)[f]; F.steer(np.clip(m * 3, 0, 1), ux * v, uy * v - 4, .8)
        if 4 <= f < 11: F.emit(np.clip((F.heat > .28) * blob(X, Y - 30, 44, 42) * 1.2, 0, 1), smoke=.8, mix=0, rough=.5)
        F.cool = .88 if f < 5 else .80 if f < 9 else .68
        F.step(); out.append((F.heat.copy(), F.smoke.copy()))
    return out, D


def climb(lay, f, front):
    """rings of pressed air that run up the pillar"""
    for j in range(3):
        t = f - 1 - j * 1.3
        if not 0 <= t < 5 or f > 7: continue
        zz = 20 + 22 * t + 10 * j; rr = (17 + 3.4 * t) * (1 - .12 * j); b = np.linspace(0, math.pi, 21) + (0 if front else math.pi); q = (1 - t / 5.4) * (.45 + .55 * np.abs(np.sin(b)))
        for e, c in ((4.6, KI[1]), (3.0, KI[4]), (1.4, KI[7])) if front else ((3.6, KI[1]), (1.8, KI[3])): stroke(lay, [(FX + math.cos(a) * rr, FY - zz + math.sin(a) * rr * .30) for a in b], q * e, c)


def pillar(lay, f):
    """light that goes straight up; it stays below 125 px, or it covers her face when she fires south"""
    if f > 7: return
    w = (13, 17, 15, 12.5, 10, 7.5, 5, 3)[f]; top = (70, 104, 117, 121, 123, 123, 120, 114)[f]; z = FY - 6 - _gy; X = _gx - FX; n = wavp(81, z / 17 - f * 1.3, np.float32(.3), 32, 32); g = wavp(82, z / 15 - f * 1.5, X / 5, 32, 32); taper = np.clip((top - z) / (top * .55), 0, 1) ** .7 * (1 + .9 * np.exp(-np.clip(z, 0, 999) / 12)); W_ = np.maximum(.1, w * taper * (1 + .26 * n)); u = np.abs(X + 1.5 * n) / W_
    foot = clamp((f - 4) / 5) * 90; glow(lay, np.where((z > foot) & (z < top), np.clip(2.0 - 1.75 * u ** 2 + .40 * g * np.clip(u, .3, 1), 0, 2), 0), .6, 10)


def sparks(st, t, n=46):
    r = np.random.default_rng(16); E, G = [], []
    for i in range(n):
        a = -3.1 + 3.06 * (i + r.uniform(.1, .9)) / n; v, b, l = r.uniform(8, 18), r.uniform(.6, 2.4), r.uniform(8, 17); s = t - b
        if 0 <= s < l: q = (1 - .87 ** s) / .13; (G if i % 2 else E).append((FX + math.cos(a) * (30 + v * q), FY - 14 + math.sin(a) * (24 + v * q * .85) + .20 * s * s, math.cos(a) * v * .87 ** s, math.sin(a) * v * .87 ** s + .4 * s, s / l, 2 if i % 3 else 1))
    embers(st.debris, E, (KI[6], KI[4], KI[3], KI[2])); embers(st.debris, G, GOLD)


def blast(st, f):
    out, D = _blast(); h, sm = out[f]; w = (1.3, 1.25, 1.1, .95, .80, .66, .54, .44, .35, .28, .22, .17, .13, .10, .07, .05, .03, .02, 0, 0, 0, 0, 0, 0)[f]; bowl(st, 32, 1, 1.15 - f * .055); cracks(st, 90, 1, 1.1 - f * .038); st.pool(FX, FY, 62 + 62 * min(1, w), BLUE, .52 * w); st.pool(FX, FY, 36 + 42 * w, PALE, .46 * w)
    r = np.random.default_rng(44); L = []
    for i in range(46):                                               # a low skirt of dust rolls outward
        a = 6.2832 * (i + r.uniform(-.5, .5)) / 46; q = clamp((f - r.uniform(0, 2)) / r.uniform(11, 17)); R = 30 + r.uniform(34, 56) * (1 - (1 - q) ** 2.6); x, y = ground(FX, FY, R, a); L.append((x, y, 3 + 9 * q, r.uniform(8, 13) * (.6 + .7 * q), clamp(1.3 - 1.3 * q)))
    if f: dust(st, L)
    stones(st, st.back, D, f, hi=FY - 4)
    if 0 < f < 12:
        R = 20 + (RADIUS - 14) * eout(clamp((f + .6) / 6), 2.0); L = (18, 22, 22, 20, 17, 14, 12, 10, 8, 6, 4, 3)[f]; b, fr = ringfire(f * 1.2, FX, FY, R, L, hot=1.7 - .06 * f, out=.55, up=.80, twist=.4, seed=21, k=6, clump=.6, root=clamp((f - 4) / 6.5) * .92, tear=.36); rho = np.hypot(_gx - FX, (_gy - FY) / K); hem = 9 * np.clip(wavp(98, _gx / 9, _gy / 8, 32, 32) + .75, 0, 2.2); fr = fr * np.clip((R + 1 - hem - rho) / 3 + (_gy < FY + 6), 0, 1)      # tear the hem, or the front half reads as the rim of a bowl
        glow(st.back, b, .6, 8); glow(st.dissipate, fr, .6, 8)
    climb(st.projectile, f, False)
    if f: pillar(st.projectile, f)
    climb(st.projectile, f, True)
    st.impact.alpha = .70
    if f >= 4: cloud(st.impact, np.clip(sm * 1.35, 0, 1) * (h < .24), DUST, cut=.20 + .035 * max(0, f - 8), soft=2.0, speck=40)
    st.impact.alpha = 1.
    if f == 0: dome(st.impact, 40, ND, 1.0)
    glow(st.impact, np.clip(h - .09 * max(0, f - 6), 0, 2), .9, 14 + f)
    stones(st, st.debris, D, f, lo=FY - 4); sparks(st, f)


def crater(st, f):
    k = (f + 1) / NX; D = _blast()[1]; g = clamp((k - .55) / .45); bowl(st, 32 * (1 - g ** 1.5)); cracks(st, 90 * (1 - .8 * g), 1 - .85 * clamp((k - .3) / .7), .26 - .5 * k); stones(st, st.debris, D, 99, sink=clamp((k - .30) / .5)); sparks(st, NB + f * 1.2); r = np.random.default_rng(3)
    for i in range(12):                                               # the last of it rises as small lights
        b, l = r.uniform(-3, 6), r.uniform(5, 9); a, R = r.uniform(0, 6.28), r.uniform(4, 34); t = f - b
        if 0 <= t < l: x, y = ground(FX, FY, R, a); q = t / l; st.dissipate.px(x + 2 * math.sin(t * .7 + i), y - 4 - 3.2 * t, (KI[6], KI[4], KI[3], KI[2])[min(3, int(4 * q))] if i % 3 else GOLD[min(3, int(4 * q))], 2 if q < .6 else 1)


def draw(anim, d, phase, f):
    st = Stage(); st.mark('caster_feet' if phase not in ('dome', 'blast', 'crater') else 'impact_center', FX, FY)
    if phase == 'charge': charge(st, d, f)
    elif phase == 'fire': fire(st, d, f)
    elif phase == 'beam': f = f % N; furrow(st, d, REACH, 1.0); beam(st, d, f, line(d)[4]); spray(st, d, f, REACH)
    elif phase == 'beam_end': beam_end(st, d, f)
    elif phase == 'furrow': cut(st, d, f)
    else: {'dome': swell, 'blast': blast, 'crater': crater}[phase](st, f)
    if st.glow is not None: st.glow *= .62                             # the arena lights its own floor for a spell: more than this bleaches it
    return st


def meta(anim, d, phase):
    foot = {'shape': 'ellipse', 'center': 'impact_center', 'radius_x_px': RADIUS, 'radius_y_px': round(RADIUS * K)}
    m = {'charge': {'events': [(0, 'anticipation'), (15, 'press')], 'next': 'fire'}, 'fire': {'events': [(0, 'release', {'shake': 'small'}), (3, 'full_reach', {'starts_part': 'dome'})], 'next': 'beam', 'reach_px': REACH}, 'beam': {'events': [], 'next': 'beam_end'}, 'beam_end': {'events': [(0, 'let_go')], 'next': 'furrow'}, 'furrow': {'events': [], 'next': None},
         'dome': {'events': [(0, 'first_contact')], 'next': 'blast'}, 'blast': {'events': [(0, 'impact', {'shake': 'large'}), (1, 'damage_pulse', {'radius_px': RADIUS})], 'next': 'crater', 'ground_footprint': foot}, 'crater': {'events': [(NX - 1, 'ground_clear')], 'next': None}}[phase]
    if phase in ('dome', 'blast', 'crater'): m.update(origin='impact_center', depth={k: 'y_sorted' for k in ('back', 'projectile', 'front', 'impact', 'debris', 'dissipate')})
    return m


def timeline(anim, d):
    X = (d.dx * REACH, d.dy * REACH); a = NC * 50; b = a + NF * 50; c = b + 2 * N * 50; e = c + NB * 50
    return {'len': e + NX * 60 + 300, 'moments': [300, 700, 950, a + 60, b + 100, c - 50, c + 60, c + 160, c + 450], 'hero': [(0, 'cast_hold'), (c + 200, 'idle')], 'sprites': [],
            'clips': [{'part': 'furrow', 'at': c + NE_ * 50}, {'part': 'charge', 'at': 0}, {'part': 'fire', 'at': a}, {'part': 'beam', 'at': b, 'until': c}, {'part': 'beam_end', 'at': c}, {'part': 'dome', 'at': b, 'until': c, 'pos': X}, {'part': 'blast', 'at': c, 'pos': X}, {'part': 'crater', 'at': e, 'pos': X}]}
