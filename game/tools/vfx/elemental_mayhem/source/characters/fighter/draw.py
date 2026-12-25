"""Draws the martial artist for the arena: python characters/fighter/draw.py [clip ...] [--sheet folder] [--out folder] [--jobs 4]

Each clip becomes one picture in game/assets/rebirth/fighter/, and joints.json says where her hands and foot are: a row for every direction (east first, then clockwise), a column for
every drawn picture. Her feet stand 44 pixels under the middle of a square cell, so cells may differ in
size from clip to clip. --sheet writes contact sheets for review instead, with the floor marked."""
import argparse, json, math, sys
from multiprocessing import Pool
from pathlib import Path
sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parent / 'engine')]
import clips
import numpy as np
from PIL import Image, ImageDraw
from body import Cloth, build
from ink import KEEP, faced, picture, settled, steady
from solid import Cam, rot
import phase

GAME = Path(__file__).resolve().parents[6]
YAWS = [90, 45, 0, 315, 270, 225, 180, 135]                                               # east, then clockwise
BIG, SLANT, DROP = 224, .40, 44                                                           # the canvas; how steeply the floor is seen; feet under the middle
JOINTS = {'palm1': 'left', 'palm-1': 'right', 'foot-1': 'foot'}                                  # what strikes, casts and glows
phase.CELL = BIG; phase.Y, phase.X = np.mgrid[0:BIG, 0:BIG]; phase.HIP = (BIG // 2, BIG // 2 + 10)


class Loop(Cloth):
    """Hair and clothes of a clip that repeats: their slow waves fit into it a whole number of times, so the end meets the start."""
    def __init__(s, length): super().__init__(); s.length = length

    def flow(s, name, goal, beat=.15, **k):
        if s.length: beat = max(1, round(beat * s.length / math.tau)) * math.tau / s.length
        return super().flow(name, goal, beat=beat, **k)


def outward(p, e, into):
    """Seen from the front or from behind a straight blow has no width: there she strikes a little to the outside and the elbow stands out."""
    c, sn = math.cos(math.radians(e)), abs(math.sin(math.radians(e))); w = max(0., (abs(c) - .55) / .45); w = w * w * (3 - 2 * w); p['away'] = max(-1.2, min(1.2, into / 27.)); p['reach'], p['pole'] = dict(p['reach']), dict(p['pole'])
    for s in (1, -1):
        x, y, z = p['reach'][s]
        if c > .3 and y > 3 and z > 0: k = min(1., (y - 3) / 6); side = min(1., sn / .6); x += s * (5.5 + 7 * side) * k * min(1., (c - .3) / .3); z -= 6 * side * k      # a raised arm never crosses her face
        k = w * min(1., max(0., (z - 6) / 12)); p['reach'][s] = (x + k * s * (9. if c > 0 else 10.), y + k * (-1.5 if c > 0 else 1.5), z - k * (1. if c > 0 else 3.)); a, b, d = p['pole'][s]; p['pole'][s] = (a + s * .9 * w, b, d)


def film(job):
    """Every picture of one clip from one side: first the bones and the cloth, then the hands for the whole clip at once, then the pictures."""
    name, row = job; c = clips.CLIPS[name]; yaw = YAWS[row]; n, step, loop, way = c['n'], c.get('step', 1), c.get('loop', False), c.get('way', 0.)
    into = clips.aside(name, yaw); eye = yaw + into; cam = Cam(eye, 8., cx=0, ground=0, slant=SLANT); length = round(n * step) if loop else 0
    want = {round(f * step): f for f in range(n)}; last = length * (3 if length < 40 else 2) if loop else max(want); first = last - length if loop else 0; warm = 0 if loop else 30
    swing, look, shut = c.get('swing', .5), c.get('look', lambda i, yaw: 0.), c.get('closed', lambda i: False); steps = range(-warm, last + (0 if loop else 1))

    def posed(i):
        """Her pose in picture i, as this side needs it."""
        k = i % length if loop else max(i, 0); p, base, turn = c['f'](k, yaw); p = dict(p); ahead = [c['f'](q % length if loop else max(q, 0), yaw)[2] for q in range(k - 6, k + 7)] if name in clips.TURNS else [turn]
        p.update(yaw=eye + turn, look=look(k, yaw), swing=swing, front=float(np.mean([min(1., max(0., (math.cos(math.radians(eye + a)) - .72) / .10)) for a in ahead])))
        if name not in ('walk', 'run', 'sprint', 'start', 'run_start'): 'reach' in p and outward(p, eye + turn, into)
        return p, base, turn, k

    poses = [posed(i) for i in steps]; ways = [None] * len(poses)
    if swing > 0:                                                                         # no hand shows a drawing for a single picture
        H = []
        for p, base, turn, k in poses: q = Cam(eye + turn, 8., slant=SLANT); H.append([(d @ q.x, d @ q.y, g) for _, d, g in build({**p, 'only': True}).drawn])
        ways = list(zip(*(settled([h[k] for h in H]) for k in (0, 1))))
    cloth = Loop(length); joints = {k: [] for k in JOINTS}; at = head = None; go = 0.; out = [None] * n
    for i, (p, base, turn, k), hands in zip(steps, poses, ways):
        speed = way if i >= 0 or loop else c.get('came', 0.); speed *= max(0., 1 - max(0, i - c['slow']) / 5) if 'slow' in c else 1; go += speed
        cloth.place(base + np.array([0, 0, go]), turn); cloth.gust = np.zeros(3)
        for t, power in c.get('gusts', ()):                                               # a blow that lands answers as a gust: hair and cloth fly back while her body stands still
            if 0 <= i - t < 8: cloth.gust = cloth.gust + rot('y', turn) @ np.array([0, .25, -1.]) * power * (1 - (i - t) / 8)
        S, hc = build(p, cloth); S.ways = hands; S.closed = shut(k); b = cam(base); w = cam(base + rot('y', turn) @ hc)
        e = eye + turn + look(k, yaw); v = faced(e)
        if head and v != head and (faced(e + 5) == head or faced(e - 5) == head): v = head
        w = w[:2] + (BIG // 2, BIG // 2 + DROP) - np.array(KEEP[v][1])
        if at is None or v != head: at = [round(q) for q in w]
        at = [a if abs(q - a) < .8 else round(q) for a, q in zip(at, w)]; head = v; f = want.get(i - first)
        if f is None or i < first: continue
        for j in JOINTS: q = cam(base + rot('y', turn) @ S.joints[j]); joints[j].append([round(float(q[0]), 1), round(float(q[1]), 1), int(q[2] > cam(base + rot('y', turn) @ S.joints['hip'])[2])])
        light = name == 'dash' and phase.STEPS.get(f, ' ')[0] == 'ribbon'
        out[f] = np.zeros((BIG, BIG, 4), np.uint8) if light else picture(S, hc, v, yaw=eye + turn, W=BIG, H=BIG, cx=BIG / 2, ground=BIG // 2 + DROP, slant=SLANT, off=(b[0], b[1]), spot=tuple(at))
        if name == 'dash': out[f] = phase.frame(out[f], row, f)
    return job, np.stack(steady(out) if loop and n > 2 else out), joints


def limited(F):
    """Her drawn heads have hundreds of near-equal colours. Every pixel takes the closest of the colours in palette.json, which belong to her."""
    own = np.array([[int(c[i:i + 2], 16) for i in (0, 2, 4)] for c in json.loads((Path(__file__).parent / 'palette.json').read_text())]); on = F[..., 3] > 0; k, back = np.unique(F[on][:, :3], axis=0, return_inverse=True)
    F = F.copy(); F[on, :3] = own[((oklab(k)[:, None] - oklab(own)[None]) ** 2).sum(-1).argmin(1)][back.ravel()]; return F


def oklab(p):
    c = p / 255.; c = np.where(c > .04045, ((c + .055) / 1.055) ** 2.4, c / 12.92); c = np.cbrt(c @ np.array([[.4122, .2119, .0883], [.5363, .6807, .2817], [.0515, .1074, .6300]]))
    return c @ np.array([[.2105, 1.978, .0259], [.7936, -2.4286, .7828], [-.0041, .4506, -.8087]])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('clips', nargs='*'); ap.add_argument('--sheet'); ap.add_argument('--out', default=str(GAME / 'assets/rebirth/fighter')); ap.add_argument('--jobs', type=int, default=4); A = ap.parse_args()
    names = A.clips or list(clips.CLIPS); jobs = [(k, r) for k in names for r in range(8)]; jobs.sort(key=lambda j: -clips.CLIPS[j[0]]['n'] * clips.CLIPS[j[0]].get('step', 1)); done = {k: {} for k in names}; places = {k: [None] * 8 for k in names}; film(('cast_hold', 0))      # compiles once, before the helpers start
    out = Path(A.sheet or A.out); out.mkdir(parents=True, exist_ok=True)
    with Pool(A.jobs) as pool:
        for (name, row), F, joints in pool.imap_unordered(film, jobs):
            done[name][row] = F; places[name][row] = joints
            if len(done[name]) < 8: continue
            F = np.stack([done[name][r] for r in range(8)]); done[name] = {}; ys, xs = np.nonzero(F[..., 3].any((0, 1))); far = max(BIG // 2 - xs.min(), xs.max() + 1 - BIG // 2, BIG // 2 - ys.min(), ys.max() + 1 - BIG // 2)
            assert far < BIG // 2, f'{name} leaves the canvas'
            half = max(64, math.ceil((far + 1) / 8) * 8); F = limited(F[:, :, BIG // 2 - half:BIG // 2 + half, BIG // 2 - half:BIG // 2 + half]); n, s = F.shape[1], 2 * half
            page = Image.fromarray(F.transpose(0, 2, 1, 3, 4).reshape(8 * s, n * s, 4))
            if A.sheet:
                floor = Image.new('RGBA', page.size, (168, 152, 120, 255)); pen = ImageDraw.Draw(floor)
                for r in range(8): y = r * s + half + DROP; pen.line((0, y, page.width, y), fill=(140, 116, 90, 255)); pen.text((2, r * s + 2), f'{name} {YAWS[r]}', fill=(40, 30, 60, 255))
                floor.alpha_composite(page); page = floor.convert('RGB')
            page.save(out / f'{name}.png'); print(name, n, s, flush=True)
    if not A.sheet:
        path = out / 'joints.json'; J = json.loads(path.read_text()) if path.exists() else {}
        for k in names: J[k] = {JOINTS[j]: [places[k][r][j] for r in range(8)] for j in JOINTS}      # from her feet, in pixels of the sheet; the third number says nearer to the viewer than her body
        path.write_text(json.dumps(J, separators=(',', ':')))


if __name__ == '__main__': main()
