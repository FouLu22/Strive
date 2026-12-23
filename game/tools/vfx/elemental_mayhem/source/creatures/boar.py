"""The boar. Lengths are game units: 50 long, about 36 high at the hump, as the boar it replaces."""
import math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from creatures.wolf import knee
from lib.sculpt import Ramp, Sculpt, curve, render
RAMPS = {
    'hide': Ramp(['4a2430', '6d3838', '93523f', 'b97049', 'd8945c', 'f0bd80'], [.27, .43, .59, .75, .90], .24, 7, gap=1.6),
    'shag': Ramp(['3d1d2e', '5c2c34', '80433a', 'a86244', 'cd8a57'], [.32, .50, .68, .86], .24, 5, gap=.9),
    'mane': Ramp(['2c1628', '46222f', '683535', '8f503d', 'c07c50'], [.34, .52, .70, .87], .26, 5, gap=.9),
    'snout': Ramp(['7c3448', 'ab5259', 'd27d72', 'f0a893'], [.36, .56, .78], small=True),
    'hole': Ramp(['2a1024', '4a1c34'], [.8], small=True),
    'ivory': Ramp(['9b7f7c', 'd3bba0', 'f3e5c8', 'fffdf0'], [.33, .5, .72], gap=1.),
    'eye': Ramp(['c0182c', 'ff4a3a', 'ffc46a'], [.45, .8], small=True),
    'ear': Ramp(['6d3141', 'a8585a'], [.55], small=True),
    'hoof': Ramp(['262235', '474360', '8482a0'], [.42, .68], small=True),
}
STAND = dict(front=[(9., 0), (6., 0)], hind=[(-10., 0), (-13., 0)], lift=0., pitch=0., head=(0., 0.), nod=0., tail=0., sway=0.)


def build(pose=None):
    q = {**STAND, **(pose or {})}; s = Sculpt(); t = math.radians(q['pitch']); lift = q['lift']
    def B(x, y, z): z -= 17; return (x*math.cos(t)-z*math.sin(t), y+q['sway']*x*.05, 17+lift+x*math.sin(t)+z*math.cos(t))
    hx, hz = q['head']; n_ = math.radians(q['nod']-4)
    def H(x, y, z): o = B(12.6, 0, 20); return (o[0]+hx+x*math.cos(n_)-z*math.sin(n_), y+q['sway']*.8, o[2]+hz+x*math.sin(n_)+z*math.cos(n_))
    # trunk: a heavy hump over the shoulders, a deep chest, narrower hips
    s.limb(B(6, 0, 20), B(0, 0, 19), 8.6, 7.6, 'hide', 'trunk', 5, line=1); s.limb(B(0, 0, 18.5), B(-10, 0, 18.5), 7.6, 6.9, 'hide', 'trunk', 5, line=1)
    s.limb(B(7, 0, 15.5), B(-4, 0, 14.5), 6.8, 5.6, 'shag', 'trunk', 3, line=1)
    for k, y in ((0, 1), (1, -1)):
        px, pz = q['front'][k]; g = f'f{k}'; sh = B(7, y*5.6, 17); wr = (px-.8, y*5.2, pz+3.8); el = knee(sh, wr, 7.4, 6.8, -1)
        s.limb(B(6.5, y*4.6, 20), sh, 6., 5.2, 'hide', g, 2.5, line=10+k); s.limb(sh, el, 4.9, 3., 'hide', g, 2, line=10+k); s.limb(el, wr, 2.7, 1.8, 'hide', g, 1.5, line=10+k); hoof(s, px, y*5.2, pz, wr, g, 10+k)
        for a, b in ((0, 0), (-2.4, 1.6)): s.lock([(el[0]+1+a, y*6.2, el[2]+4+b), (el[0]-1+a, y*6.8, el[2]+.6+b), (el[0]-3+a, y*6.4, el[2]-3+b)], 1.8, 'shag', line=30+k, blend=.6)
        px, pz = q['hind'][k]; g = f'h{k}'; hp = B(-10, y*4.4, 17.5); hock = (px-2.4, y*4.8, pz+6); kn = knee(hp, hock, 7.6, 6.4, 1)
        s.limb(B(-8.5, y*3.4, 19), hp, 6., 5.8, 'hide', g, 2.5, line=14+k); s.limb(hp, kn, 5.6, 3.3, 'hide', g, 2, line=14+k); s.limb(kn, hock, 2.9, 1.7, 'hide', g, 1.5, line=14+k); hoof(s, px, y*4.8, pz, hock, g, 14+k)
        s.lock([(kn[0]-1, y*5.6, kn[2]+3), (kn[0]-3.6, y*6, kn[2]), (kn[0]-5, y*5.6, kn[2]-3.4)], 1.7, 'shag', line=34+k, blend=.6)
    w = q['tail']; c = curve([B(-16, 0, 21), B(-19, w*.4, 20.5), B(-20.5, w, 16.5), B(-20.2, w*1.4, 13)], 6); s.chain(c, [1.5, 1.2, 1., .9, .85, .8, .7], 'hide', 'tail', .5, line=20)
    for d in (-1, 0, 1): s.lock([c[-1], (c[-1][0]-.6-.6*d, c[-1][1]+d*.5, c[-1][2]-2), (c[-1][0]-.6-d*1.6, c[-1][1]+d, c[-1][2]-4.6)], 1.15, 'mane', line=21, blend=.4)
    # belly and throat hang in locks
    for i, x in enumerate((-6, -2.5, 1)):
        for y in (1, -1): s.lock([B(x+2, y*5, 13), B(x, y*5.4, 10.6), B(x-2.6, y*4.8, 8.4)], 1.9, 'shag', line=36, blend=.6)
    # head: one long wedge
    s.limb(B(7, 0, 20), H(0, 0, 0), 8., 6.6, 'hide', 'head', 3, line=40); s.limb(H(0, 0, 0), H(4.5, 0, -1.2), 6.3, 4.9, 'hide', 'head', 3, line=40); s.limb(H(4, 0, -1.6), H(12, 0, -3.6), 4.3, 2.9, 'hide', 'head', 2, line=40)
    s.limb(H(12, 0, -3.6), H(13.4, 0, -3.8), 2.9, 2.95, 'snout', 'disc', .5, line=41)
    s.limb(H(2, 0, -5.4), H(9.6, 0, -6.6), 3., 1.7, 'shag', 'jaw', 1, line=42)
    for y in (1, -1):
        s.ball(H(16, y*1.15, -3.6), .78, 'hole', line=41)
        s.limb(H(2.6, y*3.9, 3.7), H(7.6, y*2.8, 1.5), 1.3, .85, 'shag', f'brow{y}', .5, line=43+y)
        s.limb(H(4.4, y*4.3, .9), H(6.6, y*3.8, -.1), 1.35, 1.05, 'eye', line=46+y)
        s.limb(H(-.4, y*4.6, 4.6), H(-2., y*8.6, 9.6), 2.5, .4, 'hide', f'ear{y}', 1, line=49+y); s.limb(H(.6, y*5.1, 5), H(-.9, y*8.4, 8.8), 1.5, .25, 'ear', f'in{y}', 1, line=49+y)
        # tusks: out of the lip, forward and round, up beside the snout; both the same
        tk = curve([H(7.6, y*2.6, -5.6), H(10.6, y*4.9, -6.7), H(13.8, y*5.9, -4.), H(14.6, y*5.6, 1.4)], 9); s.chain(tk, [1.75, 1.85, 1.8, 1.7, 1.55, 1.35, 1.1, .85, .55, .15], 'ivory', f'tusk{y}', .5, line=52+y)
        up = curve([H(10.4, y*2.6, -4.2), H(11.6, y*3.9, -3.6), H(11.8, y*4.2, -.6)], 5); s.chain(up, [1.05, 1.05, .95, .75, .5, .15], 'ivory', f'up{y}', .4, line=55+y)
        for i, (x, z, l) in enumerate(((-1, -3, 5), (1.6, -4, 5), (-3, .6, 5.5))): s.lock([H(x, y*5., z), H(x-1.8, y*6.2, z-l*.45), H(x-4.4, y*5.8, z-l)], 2.1, 'shag', line=60+y, blend=.6)
    # the mane: a standing crest from the brow to the middle of the back
    n = 13
    for i in range(n):
        f = i/(n-1); x = 14.5-20*f; hump = math.sin(math.pi*min(1, f*1.15))**.7; z = 23.5+4.6*hump-2.4*max(0, f-.7)*3; l = 4.4+4.2*hump
        base = (lambda a, y, c: H(a-13, y, c-18.5+.5)) if i < 3 else B
        e = .45+.75*math.sin(math.pi*min(1, .12+f)); hump *= .6+.4*min(1, f*4)
        for y in ((0,) if i % 2 else (1.3*e, -1.3*e)):
            s.lock([base(x+1.5, y, z-2.5), base(x-1.2, y*1.9, z+l*.5), base(x-4.8-1.6*f, y*2.9, z+l*(1.1 if i % 2 else .85))], 1.35+.75*e, 'mane', line=100, blend=.6)
    return s


def hoof(s, x, y, z, wr, g, line):
    s.limb(wr, (x-.2, y, z+2.6), 1.8, 1.9, 'hide', g, 1, line=line)
    for d in (-.85, .85): s.limb((x, y+d, z+1.7), (x+.9, y+d, z+1.), 1.25, 1.1, 'hoof', f'{g}{d}', .2, line=300+line*4+int(d*2))


def picture(heading, pose=None, scale=4, **k): return render(build(pose), RAMPS, heading, scale, (88, 80), (44, 63), **k)


def sheet(path, make, n=8, w=352, h=320):
    from PIL import Image
    im = Image.new('RGBA', (w*4, h*((n+3)//4)), (236, 190, 120, 255))
    for i in range(n): im.alpha_composite(Image.fromarray(make(i)), (i % 4*w, i//4*h))
    im.save(path)


#   gallop: gather, push, stretch, land. The head stays low with the tusks ahead, so that a boar about to charge shows it at once.
RUN = [dict(front=[(12, 3.5), (9, 5)], hind=[(-12, 0), (-15, 0)], lift=.4, pitch=5, nod=-13, tail=1.5),
       dict(front=[(14, .6), (12, 3)], hind=[(-15, 2), (-17, 4)], lift=.8, pitch=0, nod=-15, tail=2.),
       dict(front=[(9, 0), (11.5, 0)], hind=[(-13, 5), (-15, 5.5)], lift=-.8, pitch=-5, nod=-12, tail=1.),
       dict(front=[(3.5, 0), (7, 0)], hind=[(-7, 4.5), (-10, 4)], lift=-1.4, pitch=-6, nod=-9, tail=-.5),
       dict(front=[(1, 3), (3.5, 1)], hind=[(-4, 1.2), (-6.5, 0)], lift=0, pitch=-1, nod=-10, tail=-1.5),
       dict(front=[(5.5, 5.5), (3.5, 5)], hind=[(-7.5, 0), (-10.5, 0)], lift=.6, pitch=5, nod=-13, tail=0)]


def frame(clip, way, i, scale=4): return picture(way, RUN[i] if clip == 'run' else None, scale)


if __name__ == '__main__': sheet(sys.argv[1], lambda i: picture(i*45))
