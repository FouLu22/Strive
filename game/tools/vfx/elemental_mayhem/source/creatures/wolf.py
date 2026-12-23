"""The wolf. Lengths are game units: 47 long, about 34 high at the ruff, as the wolf it replaces."""
import math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import numpy as np
from lib.sculpt import Ramp, Sculpt, curve, render
RAMPS = {
    'coat': Ramp(['34314f', '4d4c6d', '6f7190', '9698b1', 'bfc2d2', 'e3e6ec'], [.27, .43, .60, .75, .90], .16, 6, gap=1.6),
    'far': Ramp(['2b2843', '3e3c5b', '55556f', '74768e', '9496aa'], [.32, .5, .68, .86], .14, 7),
    'pale': Ramp(['5d5c7c', '8b8ca8', 'b9bccd', 'dfe2ea', 'f7f8fa'], [.3, .46, .64, .84], .14, 7, gap=1.4),
    'mane': Ramp(['1a2556', '27428a', '3767b8', '4d8fdb', '7fc0f2', 'c4ecff'], [.34, .50, .66, .82, .94], .26, 5, gap=.9),
    'nose': Ramp(['14101f', '2c2740', '6a6684'], [.55, .85], small=True),
    'ear': Ramp(['6b3a52', 'a8606b', 'd58d88'], [.4, .65], small=True),
    'eye': Ramp(['e08a1c', 'ffc93c', 'fff1a0'], [.45, .72], small=True),
    'pupil': Ramp(['180f29', '180f29'], [.5], small=True),
    'tongue': Ramp(['8e2440', 'd8465a', 'ff8a86'], [.4, .7], small=True),
    'fang': Ramp(['c9c3cf', 'ffffff'], [.4], small=True),
    'claw': Ramp(['241c33', '4c445e'], [.6], small=True),
}

STAND = dict(front=[(8.5, 0), (5.5, 0)], hind=[(-8.5, 0), (-12.5, 0)], lift=0., pitch=0., head=(0., 0.), nod=0., jaw=.75, tail=(0., 0.), sway=0., lean=0.)
#   front, hind: where the left and right paw stand (x, height). lift, pitch: of the body. head: moved (x, z). tail: (raise, swing)


def knee(a, c, l1, l2, way):
    """the joint between two bones in the x-z plane, bent to one side"""
    a, c = np.array(a, float), np.array(c, float); d = c-a; n = float(np.hypot(d[0], d[2])); r = min(n, l1+l2-.05); u = np.array([d[0], 0, d[2]])/n
    k = (l1*l1-l2*l2+r*r)/(2*r); h = math.sqrt(max(0., l1*l1-k*k)); m = a+u*k+way*h*np.array([-u[2], 0, u[0]]); m[1] = (a[1]+c[1])/2
    return tuple(m)


def build(pose=None):
    q = {**STAND, **(pose or {})}; s = Sculpt(); t = math.radians(q['pitch']); lift = q['lift']
    def B(x, y, z):                              # a point of the body: raised and pitched round the middle
        z -= 17.6; return (x*math.cos(t)-z*math.sin(t), y+q['sway']*x*.05, 19+lift+x*math.sin(t)+z*math.cos(t))
    hx, hz = q['head']; nd_ = math.radians(q['nod'])
    def H(x, y, z):                              # a point of the head, from the back of the skull
        x *= 1.22; y *= 1.2; z *= 1.22; o = B(12.2, 0, 23.6); return (o[0]+hx+x*math.cos(nd_)-z*math.sin(nd_), y+q['sway']*.8, o[2]+hz+x*math.sin(nd_)+z*math.cos(nd_))
    # trunk
    s.limb(B(6, 0, 19.5), B(0, 0, 19.6), 6.6, 5.4, 'coat', 'trunk', 4, line=1); s.limb(B(0, 0, 19.6), B(-9.5, 0, 20), 5.2, 5.5, 'coat', 'trunk', 4, line=1)
    s.limb(B(7.5, 0, 16.5), B(-3, 0, 16.4), 4.6, 3.4, 'pale', 'trunk', 3, line=1)
    # legs: left is the far side when it looks east
    for k, y in ((0, 1), (1, -1)):
        px, pz = q['front'][k]; m = 'coat'; far = 2+k*2
        sh = B(6.5, y*4.2, 18.5); paw = (px, y*4.4, pz+1.7); wr = (px-1.6, y*4.4, pz+5.2+min(1.2, pz*.15)); el = knee(sh, wr, 8.2, 7.6, -1)
        s.limb(B(6, y*3.4, 20.5), sh, 4.3, 3.7, m, f'f{k}', 2.5, line=10+k); s.limb(sh, el, 3.4, 2.1, m, f'f{k}', 2, line=10+k); s.limb(el, wr, 2., 1.5, m, f'f{k}', 1.5, line=10+k)
        foot(s, paw, wr, y, f'f{k}', 10+k)
        s.lock([el, (el[0]-1.8, y*4.4, el[2]-.6), (el[0]-3.4, y*4.4, el[2]-2.6)], 1.2, m, group=f'f{k}', blend=.8, line=10+k)
        px, pz = q['hind'][k]; hp = B(-9.5, y*3.4, 19.5); paw = (px, y*4.6, pz+1.7); hock = (px-3.6, y*4.6, pz+7.); kn = knee(hp, hock, 8.4, 7.8, 1)
        s.limb(B(-8.5, y*2.6, 20.5), hp, 4.8, 4.6, m, f'h{k}', 2.5, line=14+k); s.limb(hp, kn, 4.6, 2.5, m, f'h{k}', 2, line=14+k); s.limb(kn, hock, 2.3, 1.35, m, f'h{k}', 1.5, line=14+k); s.limb(hock, (px-1.4, y*4.6, pz+2.4), 1.55, 1.6, m, f'h{k}', 1, line=14+k)
        foot(s, paw, None, y, f'h{k}', 14+k)
        s.lock([(kn[0]-2, y*4.4, kn[2]+2), (kn[0]-4.5, y*4.8, kn[2]), (kn[0]-6, y*4.6, kn[2]-3)], 1.6, m, group=f'h{k}', blend=.8, line=14+k)
    # tail: overlapping locks round a core
    r, w = q['tail']; T = lambda x, y, z: B(-13+x, y+w*(-x/14), 21+z+r*(-x/14)); core = curve([T(0, 0, 0), T(-5, 0, 2.6), T(-10.5, 0, 2.6), T(-15, 0, -.6)], 9)
    s.chain(core, [2., 2.7, 3.3, 3.8, 4., 3.9, 3.4, 2.7, 1.7, .6], 'coat', 'tail', 2, line=20)
    for i, (at, dy, dz) in enumerate(((2, 2.2, 1), (2, -2.2, 1), (4, 1.4, 2.6), (4, -1.6, 2.4), (4, 2.5, -1.8), (4, -2.5, -1.8), (6, 0, 2.2), (6, 1.8, -.8), (6, -1.8, -.8))):
        a, b, c = core[at], core[at+2], core[min(9, at+3)]
        s.lock([(a[0], a[1]+dy, a[2]+dz), (b[0], b[1]+dy*1.1, b[2]+dz*1.05), (c[0]-2.4, c[1]+dy*.9, c[2]+dz*.7-1)], 1.9, 'pale' if at == 6 else 'coat', line=20, blend=.6)
    # neck and head
    s.limb(B(6, 0, 21), H(0, 0, 0), 6., 4.9, 'coat', 'head', 3, line=40)
    s.limb(H(0, 0, 0), H(3.6, 0, -.6), 4.7, 4., 'coat', 'head', 2.5, line=40); s.limb(H(3.4, 0, -1.4), H(10.2, 0, -3.2), 3., 1.75, 'coat', 'head', 1.8, line=40)
    for y in (1, -1):
        s.limb(H(1.2, y*2.7, -2.2), H(4.6, y*2., -2.8), 2.3, 1.4, 'pale', 'head', 1.4, line=40)
        s.limb(H(4.8, y*1.2, -3.4), H(9.8, y*.8, -4.1), 1.4, 1.05, 'pale', 'head', .8, line=40)
        s.limb(H(3.2, y*1.9, 1.5), H(5.6, y*1.6, .3), 1.05, .8, 'coat', 'head', .7, line=40)                 # brow
        s.limb(H(4.5, y*2.75, -.1), H(5.7, y*2.2, -.75), .85, .7, 'eye', line=60+y); s.ball(H(5.6, y*2.9, -.45), .42, 'pupil', line=60+y)
        s.limb(H(-.8, y*2.9, 2.4), H(-1.6, y*4.3, 8.2), 2., .3, 'coat', f'ear{y}', 1, line=42+y); s.limb(H(.5, y*3.4, 3.2), H(-.7, y*4.3, 6.8), 1.25, .2, 'ear', f'in{y}', 1, line=42+y)
        s.lock([H(0, y*3.2, -1), H(-2, y*4.4, -3.4), H(-5, y*4.6, -5.8)], 2., 'pale', line=45+y); s.lock([H(1.5, y*2.8, -2.6), H(0, y*3.7, -5), H(-2.4, y*3.6, -7.6)], 1.7, 'pale', line=48+y)
        s.limb(H(9., y*1.05, -4.4), H(8.8, y*1.1, -6.1), .5, .12, 'fang'); s.limb(H(7.6, y*1.3, -4.4), H(7.5, y*1.35, -5.2), .38, .1, 'fang'); s.limb(H(6.3, y*1.4, -4.3), H(6.2, y*1.4, -5.1), .38, .1, 'fang')
    s.ball(H(10.9, 0, -2.7), 1.15, 'nose')
    j = q['jaw']; J = lambda x, y, z: H(x, y, z-j*(x-2)*.42)
    s.limb(J(2.6, 0, -4.6), J(8.8, 0, -4.7), 1.7, .95, 'coat', 'jaw', 1, line=41)
    if j > .2: s.limb(J(3.6, 0, -3.8), J(8.6, 0, -3.9), .95, .75, 'tongue')
    # the ruff: rows of long locks from the withers forward, each row over the one behind it. They share one line, so only deep steps
    # between them are drawn dark and the rest is told by light.
    rows = ((2.6, 5.6, 7.5, 2.2, 7, 92), (5.2, 6.4, 8.5, 2.3, 8, 108), (8., 6.7, 8.5, 2.3, 9, 122), (10.8, 6.1, 8., 2.2, 9, 118))
    for i, (x, rad, long, thick, n, span) in enumerate(rows):
        for j_ in range(n):
            a = math.radians(-span+2*span*j_/(n-1)); sy, cz = math.sin(a), math.cos(a); top = max(0, cz); lo = max(0, -cz); w = 1+.16*math.sin(i*2.1+j_*2.7)
            P = lambda d, o, dz=0: B(x-d, sy*(rad*.92+o), 21.8+cz*(rad*1.05+o)+1.4*top+dz)
            s.lock([P(-1.5, -1.5), P(long*.35*w, .7), P(long*.75*w, 1.5+1.6*top, -1.2*(1-top)), P(long*1.15*w, 2.+3.2*top, -3*(1-top)-2*lo)], thick, 'mane', line=100, blend=.6)
    for j_, (y, l) in enumerate(((0, 1.1), (1.5, 1), (-1.5, 1), (2.7, .8), (-2.7, .8))):       # the crest between the ears
        s.lock([H(2.2-abs(y)*.5, y*.55, 3.6-abs(y)*.3), H(-1.6, y*.9, 6.2*l), H(-6, y*1.2, 6.6*l), H(-10*l, y*1.4, 4.4*l)], 1.75, 'mane', line=100, blend=.6)
    s.limb(B(9.5, 0, 22.4), B(3.5, 0, 22), 6., 4.8, 'mane', 'under', 3, line=100)
    s.lock([B(11, 0, 17), B(11.5, 0, 13.4), B(9.2, 0, 10.4)], 2.6, 'pale', line=230)
    for y in (1, -1): s.lock([B(11, y*2.6, 18), B(11, y*3, 14.6), B(8.4, y*2.8, 11.6)], 2.4, 'pale', line=231+y)
    return s


def foot(s, paw, wr, y, g, line):
    x, yy, z = paw
    if wr: s.limb(wr, (x-.9, yy, z+.5), 1.75, 1.7, 'coat', g, 1, line=line)
    s.limb((x-.4, yy, z), (x+1.1, yy, z-.2), 1.75, 1.45, 'pale', g, .8, line=line)
    for d in (-1., 0, 1.): s.limb((x+1.2, yy+d, z-.45), (x+2., yy+d*1.1, z-.75), .85, .7, 'pale', f'{g}t{d}', .2, line=300+line*4+int(d)); s.limb((x+2.5, yy+d*1.1, z-1.), (x+3.1, yy+d*1.1, z-1.45), .28, .1, 'claw')


def picture(heading, pose=None, scale=4, **k): return render(build(pose), RAMPS, heading, scale, (88, 80), (44, 65), **k)


RUN = [dict(front=[(14, 3), (11, 5)], hind=[(-13, 0), (-17, 1)], lift=.8, pitch=4, head=(.6, .3), tail=(-1.5, 1), jaw=.5),
       dict(front=[(14.5, .4), (12, 2.4)], hind=[(-16, 3), (-18, 5)], lift=1.2, pitch=0, head=(1, -.3), tail=(0, 1.5), jaw=.6),
       dict(front=[(9, 0), (12, 0)], hind=[(-12, 6), (-15, 6.5)], lift=-.6, pitch=-5, head=(.6, .6), tail=(3, .5), jaw=.7),
       dict(front=[(2.5, 0), (6, 0)], hind=[(-4, 4.5), (-7.5, 5)], lift=-1.2, pitch=-6, head=(0, 1), tail=(4, -1), jaw=.6),
       dict(front=[(-1, 4), (2, 2.5)], hind=[(0, 1.4), (-3.5, 0)], lift=.3, pitch=-1, head=(-.4, .3), tail=(2, -1.5), jaw=.5),
       dict(front=[(6, 6.5), (3, 6)], hind=[(-6, 0), (-10, 0)], lift=1, pitch=6, head=(0, -.2), tail=(-1, 0), jaw=.4)]
#   the lunge: a deep crouch with the head low (held while it winds up), the spring, the flight with the jaws open, the bite, the brake
LUNGE = [dict(front=[(11.5, 0), (8.5, 0)], hind=[(-5, 0), (-9, 0)], lift=-5.6, pitch=-9, head=(-1.5, -1.2), nod=10, jaw=1., tail=(5, 0)),
         dict(front=[(14, 5), (11, 7)], hind=[(-14, 0), (-17, 0)], lift=.6, pitch=11, head=(1, -.5), nod=-5, jaw=1.1, tail=(-4, 0)),
         dict(front=[(17, 8), (14.5, 9)], hind=[(-17, 5), (-19, 6.5)], lift=3.8, pitch=5, head=(1.8, 0), nod=0, jaw=1.7, tail=(-2, 0)),
         dict(front=[(16.5, 4), (14, 5.5)], hind=[(-15, 7), (-17.5, 8)], lift=3, pitch=-4, head=(1.8, .4), nod=4, jaw=1.8, tail=(2, 0)),
         dict(front=[(13, 0), (10, 0)], hind=[(-11, 5.5), (-14, 6)], lift=-1.8, pitch=-9, head=(1, .4), nod=4, jaw=.25, tail=(6, 1)),
         dict(front=[(13.5, 0), (10.5, 0)], hind=[(-6, 0), (-9.5, 0)], lift=-3.6, pitch=-2, head=(-.5, .3), nod=3, jaw=.6, tail=(4, -1))]


def frame(clip, way, i, scale=4): return picture(way, dict(run=RUN, attack=LUNGE)[clip][i] if clip in ('run', 'attack') else None, scale)


if __name__ == '__main__':
    import time
    from PIL import Image
    t = time.time(); im = Image.new('RGBA', (88*4*4, 80*4*2), (236, 190, 120, 255))
    for i in range(8): a = Image.fromarray(picture(i*45)); im.alpha_composite(a, (i % 4*352, i//4*320))
    im.save(sys.argv[1]); print(time.time()-t)
