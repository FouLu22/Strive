"""The slime: a heavy drop of jelly on a skirt of drips. Faces the viewer in every picture, as the slime it replaces."""
import math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import numpy as np
from lib.sculpt import Ramp, Sculpt, render
RAMPS = {
    'jelly': Ramp(['1c5a48', '2c8a4e', '4fb84a', '86d94c', 'c2f060', 'f0ffa8'], [.36, .51, .67, .82, .94]),
    'dark': Ramp(['20123a', '3a2358'], [.8], small=True), 'pink': Ramp(['b81f46', 'ff4d5e', 'ffb39a'], [.4, .8], small=True),
}
BUBBLES = ((-5.5, 5.2, 1.0), (4.6, 4.4, .75), (6.6, 8.6, 1.05), (-2.6, 3.4, .55), (2.2, 13.6, .7), (-7.4, 9.2, .6))


def build(q):
    s = Sculpt(); w, h, sq = q['w'], q['h'], q['skirt']; z0 = q['z']
    n = 9; r = 7.2*w
    # the drop: a wide dome, stretched by h; the volume stays the same
    s.limb((0, 0, z0+6.4*h), (0, 0, z0+12.4*h), 10*w, 9.6*w*min(1, .55+.45/h), 'jelly', 'body', 5, line=1)
    s.limb((-1, -4*w, z0+5*h), (-1, 4*w, z0+5*h), 7.4*w, 7.4*w, 'jelly', 'body', 5, line=1)
    for i in range(n):                          # the skirt: drips of different length
        a = 2*math.pi*(i+.5)/n; m = .5+.5*math.sin(i*2.4+q['phase']); a += math.pi/2; d = r*(1+.12*sq)+1.1*sq*m; x, y = math.cos(a)*d*.8, math.sin(a)*d*1.05
        s.limb((x*.75, y*.75, z0+4.6), (x*1.08, y*1.08, max(1.4, z0+1.5)-(0 if z0 < .5 else (1.5+2*m)*min(1, z0/3))), 3.5, 2.+.6*m, 'jelly', 'body', 2.6, line=1)
    return s


def picture(q=None, scale=4):
    p = dict(w=1., h=1., skirt=.6, z=0., phase=0., eyes='sleepy', look=0., drops=()); p.update(q or {}); s = build(p)
    def paint(rgba, px):
        k = scale; on = px['who'] >= 0; yy, xx = np.mgrid[:rgba.shape[0], :rgba.shape[1]]+.5; w, h = p['w'], p['h']
        if not on.any(): return
        # light that went through the jelly gathers low on the side away from the lamp
        ys, xs = np.nonzero(on); left, right, top, low = xs.min(), xs.max(), ys.min(), ys.max(); cx, cy = (left+right)/2, (top+low)/2; rx, ry = (right-left)/2, (low-top)/2
        X, Y = (xx-cx)/rx, (yy-cy)/ry; pal = [np.array(t, np.uint8) for t in RAMPS['jelly'].tones]
        inner = on & (((X-.30)/.52)**2+((Y-.36)/.40)**2 < 1); rgba[inner & (px['lit'] < .60), :3] = pal[2]
        core = on & (((X-.36)/.34)**2+((Y-.42)/.24)**2 < 1); rgba[core & (px['lit'] < .62), :3] = pal[3]
        def spot(x, y, a, b, c, tilt=0.):
            dx, dy = xx-x, yy-y; u, v = dx*math.cos(tilt)+dy*math.sin(tilt), -dx*math.sin(tilt)+dy*math.cos(tilt); rgba[on & ((u/a)**2+(v/b)**2 < 1), :3] = c
        for bx, by, r in BUBBLES:
            x, y = cx+bx*k*w, low-by*k*h-1.6*k; spot(x, y, r*k, r*k, pal[1]); spot(x+.12*k, y+.15*k, (r-.28)*k, (r-.28)*k, pal[4]); spot(x-.3*r*k, y-.35*r*k, .32*r*k, .32*r*k, pal[5])
        gx, gy = cx-rx*.40, cy-ry*.56; spot(gx, gy, 3.3*k*w, 1.5*k*h, np.array((255, 255, 240), np.uint8), -.62); spot(gx-2.8*k*w, gy+3.4*k*h, .8*k, 1.1*k, np.array((255, 255, 240), np.uint8), .3)
        ink = np.array(RAMPS['dark'].tones[0], np.uint8); red = [np.array(t, np.uint8) for t in RAMPS['pink'].tones]; white = np.array((255, 255, 255), np.uint8); ex, ey = 4.3*k*w, cy+ry*.12+(1-h)*2*k; e = p['eyes']
        for side in (-1, 1):
            x = cx+side*ex+p['look']*k
            if e == 'closed': spot(x, ey, 2.*k, .95*k, ink); spot(x, ey-.75*k, 2.4*k, .95*k, pal[3])
            elif e == 'dead': spot(x, ey, 1.9*k, .42*k, ink)
            else:
                b = dict(sleepy=1.5, half=1.0, wide=2.5, angry=2.1)[e]; spot(x, ey, 2.05*k, b*k, ink)
                if e in ('wide', 'angry'): spot(x, ey+.55*k, 1.45*k, (b-.95)*k, red[0]); spot(x, ey+.95*k, 1.05*k, (b-1.45)*k, red[1])
                spot(x-.7*k, ey-b*.38*k, .62*k, .55*k*min(1, b/1.5), white)
                if e in ('sleepy', 'half', 'angry'): spot(x-side*(.4 if e == 'angry' else 0)*k, ey-(b+.15)*k, 2.7*k, .95*k, pal[3], side*(-.42 if e == 'angry' else .08))
        if e in ('sleepy', 'wide', 'half'): spot(cx+p['look']*k, ey+2.9*k, 1.1*k, .55*k, ink); spot(cx+p['look']*k, ey+2.55*k, 1.2*k, .45*k, pal[2])
        for x, y, r in p['drops']: m = ((xx-cx)/k-x)**2+((low-yy)/k-y)**2; rgba[m < r*r] = (*pal[3], 255); rgba[m < (r*.5)**2] = (*pal[5], 255)
    return render(s, RAMPS, 90, scale, (56, 48), (28, 36), paint=paint, floor=True)


BREATH = [0, .35, .8, 1, .85, .45, .1, -.1]
#   the hop: gathers itself, squashes, shoots up long and thin, hangs, falls, splats and springs back
HOP = [dict(w=1.05, h=.92, skirt=.8, eyes='angry'), dict(w=1.13, h=.80, skirt=1.1, eyes='angry'), dict(w=.91, h=1.16, skirt=-.1, z=2.5, eyes='wide'),
       dict(w=.95, h=1.07, skirt=-.2, z=3.5, eyes='wide'), dict(w=.94, h=1.10, skirt=.1, z=1.5, eyes='wide'), dict(w=1.16, h=.77, skirt=1.3, eyes='angry')]
MELT = [dict(w=1.04, h=.94, eyes='wide'), dict(w=1.12, h=.80, skirt=1, eyes='half', drops=[(-12, 19, 1.), (11, 21, .8)]), dict(w=1.2, h=.64, skirt=1.3, eyes='dead', drops=[(-15, 17, 1.2), (14, 19, 1.), (3, 25, .8)]),
        dict(w=1.27, h=.50, skirt=1.6, eyes='dead', drops=[(-18, 10, 1.1), (17, 12, .9), (5, 21, .7)]), dict(w=1.32, h=.38, skirt=1.8, eyes='dead', drops=[(-19, 4, .8), (19, 5, .8)]), dict(w=1.36, h=.30, skirt=1.9, eyes='dead')]


def frame(clip, way, i, scale=4):
    if clip == 'still': return picture(dict(eyes='wide'), scale)
    if clip == 'idle': b = BREATH[i]; return picture(dict(w=1+.05*b, h=1-.07*b, skirt=.6+.25*b, phase=.35*math.sin(i*math.pi/4), eyes=['sleepy', 'half', 'closed', 'closed', 'closed', 'closed', 'closed', 'half'][i]), scale)
    return picture(dict(hop=HOP, death=MELT)[clip][i], scale)


if __name__ == '__main__':
    from creatures.boar import sheet
    P = [{}, dict(w=1.13, h=.8, skirt=1., eyes='angry'), dict(w=.9, h=1.14, skirt=0, z=4, eyes='wide'), dict(eyes='closed')]; sheet(sys.argv[1], lambda i: picture(P[i]), 4, 224, 192)
