"""The scarab, seen from straight above because the game turns the picture as it walks. Forward is the head."""
import math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import numpy as np
from lib.sculpt import Ramp, Sculpt, curve, render
LIGHT = np.array([-.34, .40, .85]); LIGHT /= np.linalg.norm(LIGHT)      # mostly from above, so that it stays true when the picture is turned
RAMPS = {
    'shell': Ramp(['5a2435', '8a3b32', 'b95f33', 'df8a3c', 'f8b855', 'ffe49a'], [.44, .62, .77, .89, .97]),
    'plate': Ramp(['6d3030', 'a15231', 'd18038', 'f4b04d', 'ffdf8c', 'fff6cf'], [.42, .62, .79, .91, .975]),
    'leg': Ramp(['2a1c40', '43305e', '664c84', '9a7fb4'], [.45, .66, .86]),
    'joint': Ramp(['7a4a3c', 'c98b4e', 'ffdc92'], [.5, .78], small=True),
    'belly': Ramp(['7a5450', 'a87f6a', 'd0ab86', 'efd4a8', 'fff0cf'], [.38, .58, .78, .93]),
    'gem': Ramp(['0d5560', '14927f', '35d6a4', 'a9ffd9'], [.5, .74, .92], small=True),
    'eye': Ramp(['1d1233', '5b3f86'], [.85], small=True),
}
ROOT = [(6.5, 6.), (0, 7.4), (-6, 6.6)]; ANGLE = [38, 92, 142]


def build(pose=None):
    """pose: legs = six (swing in degrees, reach 0 to 1), left side first; back = lies on its back; open = how far the shell parts"""
    q = dict(legs=[(0, 1)]*6, back=False, open=0., rock=0.); q.update(pose or {}); s = Sculpt(); f = q['back']; u_ = 4.6 if f else 0; r = math.radians(q['rock'])
    def F(p):
        x, y, z = p
        if f: z = 11-z
        return (x, y*math.cos(r)-(z-5)*math.sin(r), 5+y*math.sin(r)+(z-5)*math.cos(r))
    L = lambda a, b, ra, rb, m, g=None, k=1.5, line=None: s.limb(F(a), F(b), ra, rb, m, g, k, line)
    for y in (1, -1):
        o = q['open']
        # a wing case: broad past the shoulder, narrowing to the tail. On its back the shell lies lower, so the belly shows inside its rim
        L((4.5, y*(4.7+o), 4.6+u_), (-4, y*(5.1+o*1.6), 4.6+u_), 6.1, 6.9, 'shell', f'case{y}', 4, 1+y); L((-4, y*(5.1+o*1.6), 4.6+u_), (-12.5, y*(3.+o*2), 3.8+u_), 6.8, 4., 'shell', f'case{y}', 4, 1+y)
        L((8.4, y*6, 5.4+u_), (6., y*9.2, 4.6+u_), 2.5, 1.6, 'plate', f'shoulder{y}', 1, 5+y)
    # collar, head plate, horned brow
    L((10.2, -4.6, 5.6+u_), (10.2, 4.6, 5.6+u_), 4.3, 4.3, 'plate', 'collar', 2, 10); L((11.6, -3, 5.6+u_), (11.6, 3, 5.6+u_), 4.1, 4.1, 'plate', 'collar', 2, 10)
    L((16.4, -1.9, 4.4+u_*.6), (16.4, 1.9, 4.4+u_*.6), 3.3, 3.3, 'plate', 'head', 1, 11)
    for y in (1, -1):
        L((18, y*2.6, 5), (20.6, y*3.6, 4.6), 1.5, .5, 'plate', f'horn{y}', .5, 13+y); s.ball(F((16.8, y*4.7, 5)), 1.25, 'eye', line=16+y)
        c = curve([(18.6, y*1.6, 4), (21, y*2.2, 4), (22.4, y*4.6, 4), (22, y*6.4, 4)], 5); s.chain([F(p) for p in c], [.6, .55, .5, .5, .65, .8], 'leg', f'feel{y}', .3, line=19+y)
    s.limb(F((6.9, 0, 11)), F((6.95, 0, 11)), 3.3, 3.3, 'leg', 'setting', line=22); s.ball(F((6.9, 0, 12.6)), 2.75, 'gem', line=23)
    if f:                                       # underneath: a breastplate, then overlapping belly plates
        for y in (1, -1): L((8.6, y*2.8, 3.4), (3., y*2.9, 2.6), 3.7, 4., 'belly', f'breast{y}', 2, 30+y)
        for i, (x, w) in enumerate(((-1.6, 5.4), (-4.9, 5.2), (-8., 4.4), (-10.8, 3.2))): L((x, -w, 3.6+i*.3), (x, w, 3.6+i*.3), 2.9, 2.9, 'belly', f'ring{i}', 1, 33+i)
        L((14.6, -2, 4), (14.6, 2, 4), 2.4, 2.4, 'belly', 'chin', 1, 38)
    for i, (sw, reach) in enumerate(q['legs']):
        y = 1 if i < 3 else -1; x0, y0 = ROOT[i % 3]; a = math.radians(ANGLE[i % 3]+sw); u = (math.cos(a), math.sin(a)*y); b = a+math.radians((-34, 12, 26)[i % 3]); v = (math.cos(b), math.sin(b)*y)
        z = 3.4; p0 = (x0, y0*y*.9, z); p1 = (x0+u[0]*(4.2+3*reach), y0*y+u[1]*(1.6+3.*reach), z+1.4); p2 = (p1[0]+v[0]*5.4*reach, p1[1]+v[1]*4.6*reach, z-.6); e = b+math.radians((-24, 18, 22)[i % 3]); p3 = (p2[0]+math.cos(e)*3.6, p2[1]+math.sin(e)*y*3.2, .6)
        if f: p1 = (*p1[:2], -1); p2 = (*p2[:2], -3.4); p3 = (*p3[:2], -3)
        L(p0, p1, 1.9, 1.6, 'leg', f'l{i}a', .5, 40+i*4); L(p1, p2, 1.5, 1.15, 'leg', f'l{i}b', .5, 41+i*4); L(p2, p3, .95, .4, 'leg', f'l{i}c', .5, 42+i*4); s.ball(F((p1[0], p1[1], p1[2]+(-.9 if f else .9))), 1.15, 'joint', line=43+i*4)
        w = (p1[0]*.45+p2[0]*.55, p1[1]*.45+p2[1]*.55, (p1[2]+p2[2])/2); L(w, (w[0]-v[1]*y*1.9+v[0], w[1]+v[0]*y*1.9+v[1], w[2]), .55, .15, 'leg', f'l{i}s', .3, 41+i*4)
    return s


def engrave(open_):
    """pressed grooves along the wing cases and the ridge of light beside each"""
    def paint(rgba, px):
        m = px['mat'] == next((k for k, v in px['names'].items() if v == 'shell'), -9); x, y = px['pos'][..., 0], abs(px['pos'][..., 1])-open_*1.4; f = np.clip((x+16)/14, 0, 1)**.55; w = 1/px['scale']
        tone = [np.array(t, np.uint8) for t in RAMPS['shell'].tones]; lit = px['lit']
        for d in (3.7, 7.3):
            e = y-d*f; run = m & (x > -14.2) & (x < 7); rgba[run & (abs(e) < 1.1*w), :3] = tone[1]; k = run & (e > 1.1*w) & (e < 2.1*w) & (lit > .6); rgba[k, :3] = tone[4]
        for x0 in (-1., -5., -9.): k = m & (abs(y-5.5*f) < .55) & (abs(x-x0) < .55); rgba[k, :3] = tone[2]
    return paint


def picture(pose=None, scale=4):
    p = pose or {}; return render(build(p), RAMPS, 90, scale, (60, 60), (30, 28), pitch=math.radians(90), floor=False, light=LIGHT, paint=None if p.get('back') else engrave(p.get('open', 0)))


def frame(clip, way, i, scale=4):
    """walk: two sets of three legs take turns, six pictures to a stride. flipped: on its back, legs snatching at the air"""
    if clip == 'flipped': return picture(dict(back=True, legs=[((-1)**(k+i)*13, .8+.25*((k+i) % 2)) for k in range(6)]), scale)
    a = i/6*2*math.pi; legs = [(17*math.sin(a+math.pi*((k % 3+k//3) % 2)), 1+.14*math.cos(a+math.pi*((k % 3+k//3) % 2))) for k in range(6)]
    return picture(dict(legs=legs, rock=0, open=.25*max(0, math.sin(2*a))), scale)


if __name__ == '__main__':
    from creatures.boar import sheet
    sheet(sys.argv[1], lambda i: picture(dict(back=i % 2 == 1, legs=[((-1)**k*14*(i > 1), 1) for k in range(6)])), 4, 240, 240)
