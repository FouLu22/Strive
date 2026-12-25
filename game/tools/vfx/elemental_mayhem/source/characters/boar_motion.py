"""Motion study: the boar already in the game paws the ground before its charge, tosses its tusks and reels when it hits a wall, posed from its own standing drawings.

    python characters/boar_motion.py <folder>      writes a contact sheet
    python characters/boar_motion.py install       puts the frames on the boar's page in the game (run beasts.py first if that page was rebuilt)

A heavy animal shows what it is about to do with its weight. Its hooves stay where they are; chest and rump sink or rise over them and
the legs fold between. From the side the head turns at the neck and one foreleg scrapes back. From the front and behind only height,
nod and a lifted hoof can be seen, so those do the work."""
import json, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'lib'))
import numpy as np
from PIL import Image
from puppet import poly, turn, shift, rim, tidy

ROOT = Path(__file__).resolve().parents[5]/'assets/rebirth/beasts'; SLOT = 'res://assets/characters/enemies/boar/{}.png'.format; SIZE, PAD = 152, 12
HEAD = [(70, 29), (77, 23), (92, 22), (101, 38), (120, 40), (120, 78), (98, 82), (87, 76), (78, 64), (74, 48)]; NECK = (74, 50)
SHANK = [(70, 82), (88, 80), (93, 108), (72, 108)]; KNEE = (79, 83); FORELEG = [(75, 84), (79, 79), (88, 80), (93, 108), (72, 108), (73, 92)]

# rump and chest (+ sinks), head (degrees, + dips the tusks), foreleg (degrees, + swings it forward), hoof lifted, how long it stays (twentieths of a second)
PAW = [(-1, 3, 8, 0, 0, 1), (-2, 6, 18, 0, 0, 1.2), (-1, 4, 14, 34, 5, 1.2), (-2, 7, 20, 12, 1, .8), (-2, 8, 22, -30, 2, 1.2), (-1, 4, 14, 34, 5, 1.2), (-2, 7, 20, 12, 1, .8), (-2, 8, 22, -30, 2, 1.4), (4, 9, 24, 0, 0, 3)]
TOSS = [(-1, 4, 14, 0, 0, 1.4), (-2, 8, 26, 0, 0, 1.6), (-1, 9, 30, 0, 0, 5), (3, -3, -14, 0, 0, 1.1), (3, -5, -24, 0, 0, 2.4), (1, -1, -8, 0, 0, 2), (0, 1, 3, 0, 0, 2)]
REEL = [round(math.cos(k*math.pi/3)*(1-k/19), 2) for k in range(15)]      # dazed: the head rolls round, less and less
DAZE = [(-3, 3, -18, 0, 0, 1.4), (1, 9, 14, 0, 0, 2)]+[(3-k//6, round(7+2*r-k/6), 17+9*r-k/3, 0, 0, 1.5) for k, r in enumerate(REEL)]+[(1, 3, 8, 0, 0, 1.4), (0, 1, 3, 0, 0, 1.4)]
SWAY = dict(enumerate(REEL, 2))
HIT = [(5, -7, -34, 0, 0, 1), (4, -3, -20, 0, 0, 1), (1, 6, 12, 0, 0, 1), (0, 3, 6, 0, 0, 1)]      # struck: the head is thrown up and the rump gives way, then the weight comes down again
CLIPS = dict(paw=PAW, toss=TOSS, daze=DAZE, hit=HIT)


def load(slots, page, view): x, y, w, h = slots[SLOT('rotations/'+view)]; a = np.zeros((SIZE, SIZE, 4), np.uint8); a[PAD:PAD+h, PAD:PAD+w] = np.asarray(page.crop((x, y, x+w, y+h))); a[a[..., 3] == 0] = 0; return a


def sink(a, rump, chest, x0, x1, knee, hoof):
    """Every column moves down by its share between rump and chest; from the knee to the hoof it is pressed together, so the feet stay."""
    y, x = np.mgrid[:SIZE, :SIZE]; k = np.clip((x-PAD-x0)/(x1-x0), -.2, 1.2); d = np.round(rump+(chest-rump)*k); y = y-PAD; top = knee+d
    src = np.where(y < top, y-d, np.where(y < hoof, knee+(y-top)*(hoof-knee)/np.maximum(hoof-top, 1), y)); src = np.clip(np.floor(src+.5)+PAD, 0, SIZE-1).astype(int); return a[src, x]


def side(a, rump, chest, head, leg, lift):
    at = lambda P: [(x+PAD, y+PAD) for x, y in P]; solid = a[..., 3] > 0; h = np.where((poly(a.shape, at(HEAD)) & solid)[..., None], a, 0).astype(np.uint8); s = np.where((poly(a.shape, at(SHANK)) & solid)[..., None], a, 0).astype(np.uint8)
    body = a.copy(); keep = poly(a.shape, at([(66, 20), (84, 30), (90, 60), (90, 80), (66, 80)])); body[(h[..., 3] > 0) & ~keep] = 0      # the neck goes on under the head
    y, x = np.nonzero((h[..., 3] > 0) & keep & (poly(a.shape, at([(70, 26), (88, 30), (88, 62), (70, 62)])))); body[y, x] = a[y, 2*(70+PAD)-x]      # and shows neck there, not a second ear
    if leg or lift: body[(s[..., 3] > 0) | poly(a.shape, at([(60, 81), (72, 81), (72, 96), (60, 96)]))] = 0; s[~poly(a.shape, at(FORELEG))] = 0; ground = np.nonzero(s[..., 3])[0].max()
    o = sink(body, rump, chest, 20, 78, 78, 98); t = (NECK[0]-20)/58; dy = int(round(rump+(chest-rump)*t))
    if leg or lift: s = shift(turn(s, -leg, (KNEE[0]+PAD, KNEE[1]+PAD)), int(round(leg*.12)), max(chest-2, 0)-lift); s = shift(s, 0, min(0, int(ground-np.nonzero(s[..., 3])[0].max()))); m = s[..., 3] > 0; o[m] = s[m]
    g = shift(turn(h, head, (NECK[0]+PAD, NECK[1]+PAD)), 0, dy); m = g[..., 3] > 0; o[m] = g[m]
    return tidy(rim(o), 12)


def end(a, view, rump, chest, head, leg, lift, sway):
    front = view == 'south'; near, far = (chest, rump) if front else (rump, chest); near = max(near, far-3) if front else near+2*(chest > 5); o = a.copy(); hoof = 100
    if lift:                                                                             # one hoof comes up, the other holds the weight
        x0, x1 = ((66, 90) if front else (64, 90)); y0 = 88; q = np.zeros_like(a); box = np.s_[PAD+y0:PAD+112, PAD+x0:PAD+x1]; q[box] = o[box]; o[box] = 0; q = shift(q, 0, -lift-1); m = q[..., 3] > 0; o[m] = q[m]
    o = sink(o, near, near, 0, 127, 84, hoof)
    if not front:                                                                        # ears and shoulders are farther off and move for themselves
        y = np.arange(SIZE); to = y+(chest*.8-near)*np.clip((78+PAD-y)/34, 0, 1); o = o[np.round(np.interp(y, to, y)).astype(int)]
    if sway: o = np.stack([np.roll(r, int(round(sway*(4 if front else 5)*np.clip((88+PAD-y)/60, 0, 1))), 0) for y, r in enumerate(o)])
    if front and head > 0:                                                               # the snout and tusks come down over the chest
        F = poly(a.shape, [(x+PAD, y+PAD) for x, y in ((30, 36), (40, 40), (50, 42), (76, 42), (86, 40), (94, 36), (94, 62), (88, 84), (38, 84), (32, 62))]) & (a[..., 3] > 0); q = shift(np.where(F[..., None], a, 0).astype(np.uint8), int(round(sway*5)), near+int(round(head*.14))); m = q[..., 3] > 0; o[m] = q[m]
    return tidy(rim(o), 12)


def drawn():
    slots = json.loads((ROOT/'boar.json').read_text()); page = Image.open(ROOT/'boar.png').convert('RGBA'); A = {v: load(slots, page, v) for v in ('east', 'west', 'south', 'north')}
    for clip, K in CLIPS.items():
        for f, (rump, chest, head, leg, lift, stay) in enumerate(K):
            e = side(A['east'], rump, chest, head, leg, lift); yield clip, 'east', f, e, stay; yield clip, 'west', f, e[:, ::-1], stay
            for v in ('south', 'north'): yield clip, v, f, end(A[v], v, rump, chest, head, leg, lift, SWAY.get(f, 0) if clip == 'daze' else 0), stay


def install():
    slots = json.loads((ROOT/'boar.json').read_text()); page = np.asarray(Image.open(ROOT/'boar.png').convert('RGBA')); D = list(drawn()); key = lambda c, v, f: SLOT(f'added/{c}_{v}/frame_{f:03d}')
    if key(*D[0][:3]) in slots: page = page[:slots[key(*D[0][:3])][1]]; slots = {k: v for k, v in slots.items() if '/added/' not in k}
    y, across = page.shape[0], page.shape[1]//SIZE; page = np.pad(page, ((0, -(-len(D)//across)*SIZE), (0, 0), (0, 0)))
    for i, (c, v, f, a, stay) in enumerate(D): x, r = i % across*SIZE, y+i//across*SIZE; page[r:r+SIZE, x:x+SIZE] = a; slots[key(c, v, f)] = [x, r, SIZE, SIZE, stay]
    Image.fromarray(page).save(ROOT/'boar.png'); (ROOT/'boar.json').write_text(json.dumps(slots, indent=2)+'\n')


def main(out):
    D = [d for d in drawn() if d[1] != 'west']; rows = list(dict.fromkeys(d[:2] for d in D)); sheet = Image.new('RGB', (SIZE*19*3//2, SIZE*len(rows)*3//2), (200, 180, 130)); Path(out).mkdir(parents=True, exist_ok=True)
    for c, v, f, a, _ in D: im = Image.fromarray(a.copy()).resize((SIZE*3//2, SIZE*3//2), 0); sheet.paste(im, (f*im.width, rows.index((c, v))*im.height), im)
    sheet.save(Path(out)/'sheet.png')


if __name__ == '__main__': install() if sys.argv[1] == 'install' else main(sys.argv[1])
