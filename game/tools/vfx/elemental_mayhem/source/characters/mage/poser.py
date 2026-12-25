"""Pose the mage at full size in any of the eight views, using only the pixels of her own drawing of that view.

A pose is a dict (see REST). Lengths are sheet pixels, four to one game pixel. Legs are listed as (her left, her right),
arms as (screen left, screen right), because the game's hand sockets count that way.
"""
import math
from pathlib import Path
from rig import *
from scipy import ndimage as nd
import boots, skeleton as E
from views import V, View, CP, SP, SRC, close, comps, near
import views

NAMES = "east south-east south south-west west north-west north north-east".split()
#            z forward, height, foot pitch (+ toe up), toe follows
REST = dict(legs=((0, 0, 0, 1), (0, 0, 0, 1)), stance=1., drop=0., lean=0., tilt=0., w=0., wave=1.,
            arms=(None, None), open=(False, False), hide=(False, False), breath=0,      # hide: this arm passes behind her
            bow=0., press=1., stream=0., look=.35,      # degrees her upper body tips forward, how much of its height shows, how far hair and scarf trail
            limp=0.,                      # degrees her hair and scarf hang back down when she lies folded over
            sway=0.)                          # her weight over one foot, in pixels to the right of the screen (not in the two profiles)
INKC = (6, 5, 12, 255)


def hang(x, y, c, u, limp):
    """Turn what trails from c down again by `limp` degrees; u runs from 0 at the tie to 1 at the tip."""
    a = np.radians(limp*smooth(u/.45)); p, q = x-c[0], y-c[1]; return p*np.cos(a)+q*np.sin(a)-p, -p*np.sin(a)+q*np.cos(a)-q


def snap(v): return 4 * int(round(v / 4.))          # the head moves by whole game pixels, so her face never shimmers


def bone(img, a, b, a2, b2, tail=0.):
    """Carry a limb piece from bone a-b to a2-b2. It shortens along its length when it points at the viewer; the last `tail` pixels stay rigid."""
    a, b, a2, b2 = (np.array(v, float) for v in (a, b, a2, b2)); L, L2 = np.hypot(*(b-a)), max(np.hypot(*(b2-a2)), 1.)
    u, u2 = (b-a)/L, (b2-a2)/L2; body = L-tail; k = np.clip((L2-tail)/body, .12, 1.2)
    def f(x, y):
        t = (x-a[0])*u[0]+(y-a[1])*u[1]; q = -(x-a[0])*u[1]+(y-a[1])*u[0]
        t = np.where(t < 0, t, np.where(t < body, t*k, body*k+t-body)); return a2[0]+u2[0]*t-u2[1]*q, a2[1]+u2[1]*t+u2[0]*q
    return close(warp(img, f))


def tipping(hip, neck, bow, press, look=.35):
    """How a point of her upper body moves when everything above the hips tips forward as one piece. Her neck bends back a little to keep
    her eyes on the way ahead, and the skirt follows half way. `press` shortens the body between hip and neck when it leans toward the viewer. `look` is how much of the tip her head takes back; below zero it hangs."""
    def f(x, y):
        up = hip[1]-y; tall = hip[1]-neck[1]; y = np.where(up > 0, hip[1]-np.minimum(up, tall)*press-np.maximum(up-tall, 0), y); top = hip[1]-tall*press
        k = look*bow*smooth((top+45-y)/110.); a, b = np.radians(k), np.array([neck[0], top]); u, v = x-b[0], y-b[1]; x, y = b[0]+u*np.cos(a)+v*np.sin(a), b[1]-u*np.sin(a)+v*np.cos(a)
        a = -np.radians(bow*(1-.45*smooth((y-hip[1])/50.))); u, v = x-hip[0], y-hip[1]; return hip[0]+u*np.cos(a)+v*np.sin(a), hip[1]-u*np.sin(a)+v*np.cos(a)
    return f


def tipped(img, *tip):
    """The picture after tipping(), so nothing on her comes apart."""
    return img if not tip[2] and tip[3] == 1 else close(warp(img, tipping(*tip)))


def before_tip(t, *tip):
    """Where a hand must be drawn so that it meets t once she has tipped."""
    if not tip[2] and tip[3] == 1: return t
    f = tipping(*tip); q = t = np.array(t, float)
    for _ in range(25): q = q-.8*(np.array(f(*q))-t)
    return q


def after_tip(h, *tip): return tuple(h) if not tip[2] and tip[3] == 1 else tuple(float(v) for v in tipping(*tip)(*h))


def clean(img):
    """Tipping leaves saw teeth on her outline: smooth it, and ink what that fills in."""
    m = img[..., 3] > 0; r = nd.median_filter(m, 5); img[m & ~r] = 0; img[r & ~m] = INKC; return img


def mend(a):
    for _ in range(2): m = a[..., 3] > 0; g = ~m & np.roll(m, 1, 0) & np.roll(m, -1, 0); a[g] = np.roll(a, 1, 0)[g]
    return a


def disk(c, r, col):
    out = np.zeros((H, W, 4), np.uint8); d = np.hypot(X-c[0], Y-c[1]); out[d < r] = INKC; out[d < r-3] = col; return out


def palm(out, hand, elbow, side):
    """An open hand over the fist: four fingers of their own lengths, and the thumb towards her head."""
    v = (hand-elbow)/max(np.hypot(*(hand-elbow)), 1.); n = np.array([-v[1], v[0]]); n = n if -side*n[0]-1.2*n[1] > 0 else -n      # n points to the thumb
    def rod(a, b, ra, rb):
        t = np.clip(((X-a[0])*(b-a)[0]+(Y-a[1])*(b-a)[1])/((b-a)@(b-a)), 0, 1); return np.hypot(X-a[0]-t*(b-a)[0], Y-a[1]-t*(b-a)[1])-(ra+(rb-ra)*t)
    at = lambda along, across: hand+v*along+n*across
    fingers = np.stack([rod(at(5, k), at(tip, k*1.28), 2.5, 2.) for k, tip in ((6.3, 17), (2.1, 20.5), (-2.1, 19.5), (-6.1, 15.5))]); near_ = np.sort(fingers, 0)
    flesh = np.minimum(rod(at(-3, 0), at(3.5, 0), 7., 7.6), rod(at(-3, 5), at(7.5, 12.5), 3.4, 2.3)); shape = np.minimum(flesh, near_[0])
    along, across = (X-hand[0])*v[0]+(Y-hand[1])*v[1], (X-hand[0])*n[0]+(Y-hand[1])*n[1]; grip = along > -6
    out[(shape < 1.7) & grip] = INKC; skin = (shape < 0) & grip; out[skin] = (252, 186, 134, 255)
    out[skin & (across-.35*along < -7.2)] = (228, 148, 108, 255); out[skin & (along < -3.5)] = (228, 148, 108, 255)                # the far edge and the wrist in shade
    out[skin & (along > 6) & (flesh > .4) & (near_[1]-near_[0] < 1.5)] = (150, 82, 72, 255); out[skin & (abs(np.hypot(along+3, across-8)-7.5) < .6) & (across < 6.5) & (along < 5)] = (228, 148, 108, 255)


def near_enough(hip, a):
    """An ankle no further from the hip than her leg is long, so a boot never leaves the leg."""
    d = a-hip; r = np.hypot(*d); m = (E.L1+E.L2)*.999; return hip+d*min(1, m/max(r, 1e-6))


class Arm:
    """Sleeve and upper arm, then bracer and fist, joined at the elbow."""
    def __init__(s, img, sleeve, shoulder, elbow, hand, side, fx, fz):
        s.S, s.E, s.H = (np.array(v, float) for v in (shoulder, elbow, hand)); s.side = side; s.l1, s.l2 = np.hypot(*(s.E-s.S)), np.hypot(*(s.H-s.E))
        s.out = np.array([side*abs(fz)*.75-fx*.9, .75])
        up = img.copy(); up[Y > s.E[1]+3] = 0; s.upper = over(up, sleeve); fore = img.copy(); fore[Y <= s.E[1]-1] = 0; s.fore = fore

    def reach(s, S, target):
        d = np.array(target, float)-S; r = np.hypot(*d); m = s.l1+s.l2
        return S+d*min(1, m/max(r, 1e-6))

    def draw(s, shift, target, elbow=None, opened=False):
        S = s.S+shift
        if opened and elbow is None:                          # an open hand is never folded right back onto its own shoulder
            d = np.array(target, float)-S; r = np.hypot(*d); target = S+d*max(1, 50/max(r, 8.)) if r > 1 else S+np.array([s.side*30., 40.])
        T = s.reach(S, target); d = T-S; r = max(np.hypot(*d), 6.)
        if elbow is None:
            u = d/r if np.hypot(*d) > 1 else np.array([0, 1.]); a = np.clip((s.l1**2-s.l2**2+r*r)/(2*r), -s.l1*.6, s.l1); h = math.sqrt(max(s.l1**2-a*a, 0))
            n = np.array([-u[1], u[0]]); side = float(n@s.out); n = n if side > 0 else -n; elbow = S+u*a+n*h*.8*smooth(abs(side)/.4)      # straightens as it passes through, so the elbow never jumps sides
        up = bone(s.upper, s.S, s.E, S, elbow); lo = bone(s.fore, s.E, s.H, elbow, T, 15.)
        if opened: v = (T-elbow)/max(np.hypot(*(T-elbow)), 1.); lo[(X-T[0])*v[0]+(Y-T[1])*v[1] > -6] = 0          # the fist makes way for the open hand
        out = over(up, disk(elbow, 12.5, (58, 47, 55, 255))); over(out, lo)
        if opened: palm(out, T, elbow, s.side)
        return out, T


#          shoulder, elbow, fist for (screen left, screen right)
JOINTS = {'south': (((160, 164), (143, 223), (130, 260)), ((223, 164), (240, 223), (253, 260))),
          'south-east': (((163, 160), (144, 222), (133, 257)), ((217, 162), (232, 222), (246, 257))),
          'south-west': (((167, 170), (152, 226), (136, 261)), ((221, 168), (236, 226), (248, 262))),
          'north-east': (((166, 168), (151, 222), (142, 256)), ((215, 161), (232, 221), (242, 257))),
          'north-west': (((174, 167), (158, 226), (147, 262)), ((220, 172), (232, 224), (240, 259))),
          'north': (((160, 166), (143, 223), (136, 257)), ((225, 164), (241, 222), (249, 256)))}


class Front(View):
    """Every view except the two profiles."""
    def __init__(s, name, shut=False):
        super().__init__(name, shut); s.name = name; S = s.S; A = S[..., 3] > 0; R, G, B = (S[..., i].astype(int) for i in range(3)); hid = s.v.get('hid', 0); fx, fz = s.f; s.limbs = []; s.sleeves = []
        red = comps((R > G+50) & (R > B+45) & (G < 80), 60); red = nd.binary_dilation(red, iterations=2) & (red | (S[..., :3].max(2) < 60))
        orange = (R > 190) & (G < 150) & (B < 75) & (G > 60) & (G < R*.52)
        for a, (sh, el, ha) in zip(s.arms, JOINTS[name]):
            sd, y0 = a['sd'], a['y0']; inn, out = (a['x1'], a['x0']) if sd < 0 else (a['x0'], a['x1'])
            P = [(out+sd*13, y0+3), (inn-sd*4, y0+3), (inn-sd*5, y0-20), (sh[0]-sd*8, sh[1]-1), (sh[0]+sd*4, sh[1]-9), (out+sd*13, sh[1]-4)]
            m = poly(P) & A & ~red & ~orange & (s.body[..., 3] > 0) & (Y < y0+3); m = comps(m, 40); sl = cut(s.body, m); s.sleeves.append(m); a['mask'] = m; a['joint'] = (sh, el, ha); a['sleeve'] = sl
        torn = hid or {'south-east': 1, 'south-west': -1}.get(name, 0)
        for k, a in enumerate(s.arms):                      # the shoulder that her scarf or chest covers borrows the other sleeve
            sh, el, ha = a['joint']; sl = a['sleeve']
            if a['sd'] == torn:
                o = s.arms[1-k]; f = np.zeros_like(sl); f[:, ::-1] = o['sleeve']; dx = int(round(sh[0]-(W-1-o['joint'][0][0]))); dy = int(sh[1]-o['joint'][0][1]); sl = np.roll(np.roll(f, dx, 1), dy, 0)
            sl = sl.copy(); sl[~nd.binary_opening(sl[..., 3] > 0, np.ones((5, 5)))] = 0; sl = outline(sl); raw = a['img'].copy(); s.limbs.append(Arm(raw, sl, sh, el, ha, a['sd'], fx, fz))
        s.rest = []
        for a in s.arms: s.rest.append(cut(S, (a['img'][..., 3] > 0) & (Y >= a['y0']-14)))
        s.bare = []                                          # the torso without one sleeve, its open side inked
        s.torso = lambda gone: s._torso(gone)
        s._cache = {}

    def _torso(s, gone):
        if gone not in s._cache:
            b = s.body.copy()
            for k in gone:
                m = s.sleeves[k]; b[m] = 0; sd = s.arms[k]['sd']; on = b[..., 3] > 0; e = nd.binary_dilation(m, iterations=2) & on; e &= ~(np.roll(on, sd, 1) & np.roll(on, -sd, 1)) | nd.binary_dilation(m) & on
                b[e] = INKC
            s._cache[gone] = b
        return s._cache[gone]

    def pose(s, **kw):
        q = {**REST, **kw}; v = s.v; fx, fz = s.f; cx, yb = v['cx'], v['yb']; lx = fz; lat3 = -fx; diag = abs(fx) > .1; w = q['w']; out = np.zeros((H, W, 4), np.uint8)
        d = q['drop']; D = snap(d); flow = q['stream']; LX = snap(fx*q['lean']+q['sway']); LY = snap(fz*q['lean']*.4); br = 4*q['breath']; T = q['tilt']; hipT, shT = -.125*T*lx, .075*T*lx; tip, reach = (.66, .80) if diag else (.72, 1.); st = q['stance']
        lk = lambda y: smooth((236-y)/84.)
        bend = (cx+LX*.2, 238+D), (cx+LX, 150+D), q['bow']*(np.sign(fx)*.8 if diag else 1), q['press'], q['look']; tip_ = lambda img: tipped(img, *bend)
        parts = []; zl = {}
        for L in s.legs:
            left = L['sd']*np.sign(fz) > 0; own = 1 if left else -1; z, h, fa, tb = q['legs'][0 if left else 1]; zl[own*(1 if fz > 0 else -1)] = z/38.; z0 = z
            fa = fa*(tip if fa > 0 or fz < 0 else .44); f = legshape(z*reach, h, fa, d); o = own*lx; lat = 10.; wide = np.array([16., 14., max(lat-3, 2), lat-5]) if not diag else np.array([17., 15., lat+2, lat+1])
            sh = (cx+o*wide-L['my'])*(1-st); near_ = own*lat3; dy = SP*near_*lat*.8*(1-st)
            ln = lambda y, sh=sh, ys=L['ys']: np.interp(y, np.r_[236, ys], np.r_[sh[0]*.42, sh])
            gx, gy, g0 = (float(k) for k in f(np.array(9.*fz), (361.5-386-SP*(9-29.))/CP+386)); dep = 9+(gx-g0)*fz; ax = L['my'][3]+sh[3]+(gx-g0)*fx; ay = CP*(gy-386)+386+SP*(dep-29)+dy
            r = int(round(ay)); heel = fz < 0 and fa < -13; img = L['limb'].draw(f, ln, dy, r if heel else None)
            if -13 <= fa <= 8: bt = np.roll(np.roll(L['boot'], int(round(ay-361.5)), 0), int(round(sh[3]+(gx-g0)*fx)), 1)
            else: bt = boots.place(ax, ay, fx, fz, fa, tb, L['sd'])
            if heel: img = over(img, bt)
            elif fa > 8 and fz > 0: img[r+1:] = 0; img = over(img, bt)
            else: img = over(bt, img)
            parts.append((z0*fz+8*near_, img))
        gone = tuple(k for k in (0, 1) if q['arms'][k] is not None); drawn = []; hands = []
        for k, (A, t) in enumerate(zip(s.limbs, q['arms'])):
            sft = np.array([LX, D+LY-br+shT*A.side*36]); near_ = (A.side*np.sign(fz))*lat3
            if t is None: hands.append(tuple(A.H+sft)); drawn.append((True, np.roll(np.roll(s.rest[k], int(sft[0]), 1), int(round(sft[1])), 0))); continue
            if isinstance(t, dict): t = [A.E+sft+t['elbow'], A.H+sft+t['hand']]
            else: t = before_tip(t, *bend) if np.ndim(t) == 1 else t
            t = np.array(t, float); el = t[0] if t.ndim == 2 else None; t = t[1] if t.ndim == 2 else t
            img, h_ = A.draw(sft, t, el, q['open'][k]); hands.append(after_tip(h_, *bend))
            front = not q['hide'][k] if fz > 0 else (near_ > .3 if diag else h_[1] > A.S[1]+sft[1]+66); drawn.append((front, img))
        zr, zz = zl[1], zl[-1]; fw, bk = max(zr, zz), -min(zr, zz)
        def cloth(lg=0.):
            def g(x, y):
                t = np.clip((y-yb-6)/88., 0, 1.1); e = t**1.3; u = np.clip((x-cx)/40., -1, 1); ff = np.where(u > 0, zr, zz)*np.abs(u); us = u*np.sign(fx) if diag else 0*u
                push = fx*(np.clip(us, 0, 1)*6.*fw-np.clip(-us, 0, 1)*6.*bk) if diag else 0.
                sq = D*(1-(.72-.36*smooth((D-68)/24.)*(fz > 0 and not diag))*np.clip((y-yb)/96., 0, 1)) if D > 14 else D       # on her knees before the viewer the coat hangs over her thighs
                return x+LX*lk(y)+e*(fz*u*2.*ff-2.*np.sin(w+.9-lg-.5*t)*q['wave']+push+u*max(D-14, 0)*(.12 if fx or fz > 0 else .04)), y+sq+LY*lk(y)+hipT*np.clip(x-cx, -66, 66)+e*1.6*ff*fz
            return g
        def up(x, y):
            dx = np.zeros_like(x); dy = np.zeros_like(x)
            for _, x0, wd, sg, y0, y1, k in v['tails']:
                u = np.clip(sg*(x-x0)/wd, 0, 1)*smooth((y-y0+4)/8.)*(1-smooth((y-y1)/8.)); lag = 2.4*u+.6*(y-60)/140.; A_ = u**1.4*k*q['wave']; dx += A_*2.6*np.sin(w-lag+1.9)-A_*np.sign(LX)*min(abs(LX), 12)*.5; dy += A_*6.6*np.sin(w-lag+1.6)-u**1.3*k*flow*(9 if fz > 0 else 7); dx += sg*u**1.3*flow*6-fx*u*flow*14
            if q['limp']:
                for _, x0, wd, sg, y0, y1, k in v['tails']:
                    if k > .6: hx, hy = hang(x, y, (x0-sg*8, 78), np.clip(sg*(x-x0)/wd, 0, 1), -sg*q['limp']); dx += hx; dy += hy
            kh = smooth((y-176)/38.); ks = smooth((y-138)/26.)*(1-kh); u = np.clip(x-cx, -36, 36); far = np.clip((np.abs(x-cx)-46)/20., 0, 1); rise = br*(1-smooth((y-176)/24.))
            return x+dx+np.round(LX*lk(y)), y+D+np.round(LY*lk(y))-np.round(rise)+dy+(shT*ks+hipT*kh*(1-far))*u
        for fr, img in drawn:
            if not fr: over(out, tip_(img))
        over(out, tip_(warp(s.back, cloth(.12))))
        for k, img in sorted(parts, key=lambda t: t[0]): dk = 1-.16*np.clip(-k/34., 0, 1); over(out, tint(img, (dk, dk, 1-.10*np.clip(-k/34., 0, 1))))
        if v['sash']: over(out, tip_(warp(s.sash, lambda x, y: (lambda c: (c[0]-np.clip((y-yb-6)/62., 0, 1.1)**1.5*(3.2*np.sin(w+.6)*q['wave']-3*fx*fw), c[1]))(cloth()(x, y)))))
        over(out, tip_(close(warp(s.coat, cloth())))); trunk = s.torso(gone)
        if s.name == 'north-west' and 0 in gone and hands[0][1] < s.limbs[0].S[1]+D+34:      # a raised arm covers the middle of her long lock: its loose end goes too
            trunk = trunk.copy(); trunk[(X < 168) & (Y > 148) & (Y < 206) & (X < 160+(Y < 156)*8) & ~s.sleeves[0]] = 0
        top = tip_(mend(warp(trunk, up)))
        for k, (fr, img) in enumerate(drawn):
            if fr and q['arms'][k] is None: over(out, tip_(img))
        over(out, top)
        if s.pony is not None: over(out, tip_(warp(s.pony, lambda x, y: (lambda t: (x+LX-fx*30*flow*t+4.2*q['wave']*t**1.5*np.sin(w-2*t+2.2), y+D+LY-br+1.8*t*np.sin(2*w-1.5*t)+26*flow*t*t))(np.clip((y-62)/140., 0, 1)))))
        for k, (fr, img) in enumerate(drawn):
            if fr and q['arms'][k] is not None: over(out, tip_(img))
        for _ in range(3): m = out[..., 3] > 0; g = ~m & (Y > yb-14+min(D, 0)) & (Y < yb+18+D) & (np.abs(X-cx-LX*.2) < 24) & np.roll(m, 1, 0) & (np.roll(m, -1, 0) | np.roll(m, -2, 0) | np.roll(m, -3, 0)); out[g] = INKC
        out[~comps(out[..., 3] > 0, 60)] = 0; return clean(out) if q['bow'] else out, hands


def legshape(z, h, fa, drop):
    """Side-view leg for a foot at z, h with pitch fa, as a map (forward, height) -> (forward, height, rest forward)."""
    hip = E.HIP+[0, drop]; a = near_enough(hip, np.array(rot(*E.ANK, E.HEEL if fa > 0 else E.BALL, fa))+[z, -h]); th, sh, kn = ik(hip, a, E.L1, E.L2)
    def f(z_, y):
        hx = np.interp(y, [E.HIP[1], E.KNEE[1], E.ANK[1]], [E.HIP[0], E.KNEE[0], E.ANK[0]]); x = hx+z_; ax, ay = rot(x, y, E.HIP, th-E.TH0, hip); bx, by = rot(x, y, E.KNEE, sh-E.SH0, kn); w = smooth((y-(E.KNEE[1]-20))/34.)
        return ax*(1-w)+bx*w-E.HIP[0], ay*(1-w)+by*w, x-E.HIP[0]
    return f


class Side:
    """East, and west worked on facing right and turned back."""
    def __init__(s, name, shut=False):
        s.name = name; s.west = name == 'west'; S = load(SRC+name+'.png'); S = asleep(S, name) if shut else S; g = {'SHEET': S[:, ::-1].copy() if s.west else S, 'WEST': s.west, 'FOOT': 0, '__name__': 'side'}
        exec(compile((Path(__file__).parent/'side.py').read_text(), 'side.py', 'exec'), g); s.g = g; dx = -2 if s.west else 0; dy = 6 if s.west else 0; J = ((181+dx, 163+dy), (183+dx, 213+dy), (187+dx, 257+dy))
        z = np.zeros((H, W, 4), np.uint8); s.near, s.far = (Arm(g[k], z, *J, 1, .7, 0) for k in ('arm', 'arm_far'))

    def leg(s, img, z, h, fa, toe, drop, off=(0, 0)):
        hip = E.HIP+[off[0], drop]; a = near_enough(hip, np.array(rot(*E.ANK, E.HEEL if fa > 0 else E.BALL, fa))+[z+off[0], -h+off[1]]); th, sh, kn = ik(hip, a, E.L1, E.L2); B = E.BALL
        def f(x, y):
            ax, ay = rot(x, y, E.HIP, th-E.TH0, hip); bx, by = rot(x, y, E.KNEE, sh-E.SH0, kn); cx, cy = rot(x, y, E.ANK, fa, a)
            if fa < 0: q = smooth((x-(B[0]-7))/9.); b0 = rot(*B, E.ANK, fa, a); tx, ty = rot(x, y, B, fa*toe, b0); cx = cx*(1-q)+tx*q; cy = cy*(1-q)+ty*q
            w = smooth((y-(E.KNEE[1]-20))/34.); v = smooth((y-(E.ANK[1]-5))/8.); x1 = ax*(1-w)+bx*w; y1 = ay*(1-w)+by*w; return x1*(1-v)+cx*v, y1*(1-v)+cy*v
        return warp(img, f, lambda x, y: -np.floor(y/8)), th          # a folded knee: the thigh lies over the calf

    def pose(s, **kw):
        q = {**REST, **kw}; g = s.g; w = q['w']; d = q['drop']; D = snap(d); flow = q['stream']; LX = snap(q['lean']); br = 4*q['breath']; out = np.zeros((H, W, 4), np.uint8); wv = q['wave']; lk = lambda y: smooth((236-y)/84.)
        bend = (188+LX*.2, 238+D), (184+LX, 150+D), q['bow'], q['press'], q['look']; tip_ = lambda img: tipped(img, *bend)
        # her right leg is nearer in the east view, her left in the west view
        ln, lf = (q['legs'][0], q['legs'][1]) if s.west else (q['legs'][1], q['legs'][0]); still = ln == lf
        near_, tn = s.leg(g['leg'], *ln, d); far, tf = s.leg(g['leg_far'], *lf, d, (0, 0) if still else (-3, -3)); fwd, aft = max(tn, tf)/22., -min(tn, tf)/22.
        def cloth(x, y, lag=0.):
            t = np.clip((y-226)/90., 0, 1.1); e = t**1.4; front = smooth((x-178)/40.); rear = 1-smooth((x-150)/45.); sq = D*(1-.72*np.clip((y-226)/96., 0, 1)) if D > 14 else D
            return x+LX*lk(y)+e*(front*7*fwd-rear*8*max(aft, 0)+2.2*np.sin(w-1.-1.4*t-lag)*wv), y+sq+e*(rear*1.4*np.sin(w-1.8-t)*wv-front*1.2*fwd)
        def tail(x, y):
            u = np.clip((152-x)/116., 0, 1); lag = 2.6*u+.9*(y-60)/140.; A = u**1.35*wv
            hx, hy = hang(x, y, (158, 76), u, q['limp']) if q['limp'] else (0, 0)
            return hx+x+np.round(LX*lk(y))+A*4*np.sin(w-lag+.6)-A*np.clip(LX, -12, 12)*.6-u*flow*10, hy+y+D-np.round(br*(1-smooth((y-176)/24.)))+A*7.5*np.sin(w-lag)-u**1.2*flow*24
        flip = lambda p: (W-1-p[0], p[1]); K = (1, 0) if s.west else (0, 1); hands = [None, None]; arms = []
        for A, k in ((s.near, K[0]), (s.far, K[1])):
            sft = np.array([LX+(0 if A is s.near else 5), D-br-(0 if A is s.near else 2)], float); t = q['arms'][k]
            if t is None: hands[k] = A.H+sft; arms.append(np.roll(np.roll(A_full(g, A is s.near), int(sft[0]), 1), int(sft[1]), 0)); continue
            rel = isinstance(t, dict)
            if rel: t = [A.E+sft+np.array(t['elbow'])*((-1, 1) if s.west else (1, 1)), A.H+sft+np.array(t['hand'])*((-1, 1) if s.west else (1, 1))]
            t = np.array(t, float); el = None
            if t.ndim == 2: el, t = t[0], t[1]
            if s.west and not rel: t = np.array(flip(t)); el = None if el is None else np.array(flip(el))
            if not rel and el is None: t = np.array(before_tip(t, *bend))
            img, h = A.draw(sft, t, el, q['open'][k]); hands[k] = after_tip(h, *bend); arms.append(img)
        over(out, tip_(arms[1])); over(out, tip_(warp(g['inner'], cloth))); over(out, tip_(warp(g['lin'], cloth))); over(out, far); over(out, near_); over(out, tip_(close(warp(g['coat'], cloth)))); over(out, tip_(warp(g['sash'], lambda x, y: cloth(x, y, .5))))
        over(out, tip_(mend(warp(g['body'], tail)))); over(out, tip_(warp(g['strand'], lambda x, y: (x+LX+3.2*wv*np.clip((y-134)/50., 0, 1)**1.4*np.sin(w-1.6), y+D-br)))); over(out, tip_(arms[0])); over(out, tip_(np.roll(np.roll(g['col'], LX, 1), D-br, 0)))
        out[~comps(out[..., 3] > 0, 60)] = 0; out = clean(out) if q['bow'] else out
        if s.west: out = out[:, ::-1].copy(); hands = [flip(h) for h in hands]
        return out, [tuple(h) for h in hands]


def _hand(self, pose, k):
    """Where hand k will be, for the hand that has to meet it on the same shaft."""
    q = {**REST, **pose}; A = self.limbs[k] if isinstance(self, Front) else (self.near if (k == 1) == self.west else self.far); t = np.array(q['arms'][k], float); t = t[1] if t.ndim == 2 else t
    if isinstance(self, Front):
        fx, fz = self.f; sft = np.array([snap(fx*q['lean']), snap(q['drop'])+snap(fz*q['lean']*.4)-4*q['breath']+.075*q['tilt']*fz*A.side*36]); return A.reach(A.S+sft, t)
    sft = np.array([snap(q['lean'])+(0 if A is self.near else 5), snap(q['drop'])-4*q['breath']-(0 if A is self.near else 2)], float); t = np.array([W-1-t[0], t[1]]) if self.west else t; h = A.reach(A.S+sft, t)
    return np.array([W-1-h[0], h[1]]) if self.west else h


Front.hand = Side.hand = _hand


def A_full(g, near_): return g['arm'] if near_ else g['arm_far']


def rigs(): return [Side(n) if n in ('east', 'west') else Front(n) for n in NAMES]
