"""Motion study: the slime already in the game as jelly, bent from its own standing drawing.

    python characters/slime_motion.py <folder>     writes a contact sheet
    python characters/slime_motion.py install      puts the frames on the slime's page in the game (run beasts.py first if that page was rebuilt)

A hopper has no limbs, so its shape says everything: flat and wide before it jumps, long and thin while it goes up, round at the
top, flat again when it lands, then smaller and smaller wobbles. What it loses in height it gains in width. Its underside stays on
the ground (slime.gd moves it up and down), and its eyes never stretch."""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[5]/'assets/rebirth/beasts'; SLOT = 'res://assets/characters/enemies/slime/{}.png'.format
CELL, GROUND = 48, 33; EDGE = (32, 17, 39, 255)      # the slime is drawn on a grid of 32, shown twice as large
EYES = dict(calm=((' ### ', '##w##', '#####', ' ####'), (' ### ', '##w##', '#####', '#### ')), angry=(('##   ', '#w## ', '#####', '#rrr#', ' ### '), ('   ##', ' ##w#', '#####', '#rrr#', ' ### ')), shut=(('#   #', ' ### '), ('#   #', ' ### ')))
INK = {'#': EDGE, 'w': (253, 253, 246, 255), 'r': (235, 60, 60, 255)}

# height against its own, how much wider the top and the foot are than that height asks for, lean, eyes, how long it stays
JELLY = dict(
    idle=[(1.0, 0, 0, 0, 'calm', 1), (1.04, 0, -.02, 0, 'calm', 1), (1.07, .01, -.03, 0, 'calm', 1.4), (1.03, 0, 0, 0, 'calm', 1), (.97, 0, .01, 0, 'calm', 1), (.93, .01, .02, 0, 'calm', 1.4)],
    hop=[(.74, .04, .03, 0, 'calm', 1.2), (1.26, -.06, -.04, 0, 'calm', 1.4), (1.14, 0, -.06, 0, 'calm', 1.2), (1.02, .03, -.03, 0, 'calm', 1.6), (1.12, 0, -.05, 0, 'calm', 1.4),
         (.68, .05, .04, 0, 'shut', 1.4), (.86, .02, .02, 0, 'calm', 1.4), (1.1, 0, -.03, 0, 'calm', 1.8), (.96, 0, .01, 0, 'calm', 2), (1.0, 0, 0, 0, 'calm', 2)],
    windup=[(.88, .01, .02, 0, 'calm', 1), (.74, .04, .03, 0, 'angry', 1.3), (.63, .06, .03, 0, 'angry', 1.6), (.57, .07, .03, 0, 'angry', 1.4), (.62, .06, .03, 0, 'angry', 1), (.56, .07, .03, 0, 'angry', 1), (.61, .06, .03, 0, 'angry', 1), (.55, .07, .03, 0, 'angry', 3)],
    pounce=[(1.38, -.06, .02, 5, 'angry', 1), (1.22, -.02, -.08, 4, 'angry', 1.6), (1.04, .06, -.06, 2, 'angry', 1.8), (1.14, .02, -.06, -2, 'angry', 1.6)],
    stuck=[(.5, .06, .08, 0, 'shut', 1.6), (.57, .06, .06, 0, 'shut', 1.4), (.92, 0, .02, 0, 'shut', 1.3), (1.16, -.02, -.04, 0, 'shut', 1.5), (1.0, 0, 0, 0, 'shut', 1.2), (.86, .02, .02, 0, 'shut', 1.6), (.98, 0, 0, 0, 'shut', 1.3), (1.05, 0, -.02, 0, 'calm', 1.6), (1.0, 0, 0, 0, 'calm', 2)],
    # struck: the blow drives in low and the top is flung over; held while it is caught (reel.gd), then it wobbles back
    hit=[(.80, .04, .06, 11, 'shut', 1), (.92, .02, .03, 7, 'shut', 1), (1.12, -.02, -.03, -4, 'shut', 1), (.95, .02, .02, 2, 'shut', 1)])
FRONT = [(.60, .10, .02, 0, 'shut', 1), (.74, .06, .02, 0, 'shut', 1), (1.16, -.03, -.03, 0, 'shut', 1), (.94, .02, .02, 0, 'shut', 1)]      # struck straight from the front or behind it can only go flat


def cut(page, slots, name): x, y, w, h = slots[SLOT(name)]; return np.asarray(page.crop((x, y, x+w, y+h)))[::2, ::2]


def body(page, slots):
    """The jelly alone: no outline, and its own colours where the eyes were."""
    a = cut(page, slots, 'frame_000').copy(); p = np.pad(a[..., 3] > 0, 1); inside = p[1:-1, 1:-1] & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]; a[~inside] = 0
    for y, x in np.argwhere(inside & (np.mgrid[:32, :32][0] > 14) & ((a[..., :3].astype(int).sum(-1) < 210) | (np.ptp(a[..., :3].astype(int), axis=-1) < 40))):      # what the eyes covered: the nearest jelly in the row above them or below
        for d in (1, 2, 3, 4, 5):
            q = [a[v, x] for v in (y+d, y-d) if 0 <= v < 32 and inside[v, x] and a[v, x, :3].astype(int).sum() >= 210 and np.ptp(a[v, x, :3].astype(int)) >= 40]
            if q: a[y, x] = q[0]; break
    return a


def bend(jelly, tall, top, foot, lean, eyes):
    """One frame on the small grid. Rows are looked up from the ground; the width of each says how far the jelly has spread there."""
    o = np.zeros((CELL, CELL, 4), np.uint8); rows = np.nonzero(jelly[..., 3])[0]; low, high = rows.max(), rows.min(); n = low-high+1; m = max(int(round(n*tall)), 6); wide = tall**-.72; at = lambda v: wide*(1+foot*2*(1-v)**1.5+top*2*v)
    for r in range(m):
        v = r/(m-1); src = low-int(round(v*(n-1))); w = at(v); shift = lean*v**1.5
        for x in range(CELL):
            u = int(np.floor((x+.5-CELL/2-shift)/w+16))
            if 0 <= u < 32 and jelly[src, u, 3]: o[GROUND-1-r, x] = jelly[src, u]
    p = np.pad(o[..., 3] > 0, 1); ring = (p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]) & ~p[1:-1, 1:-1]; o[ring] = EDGE
    v = .36; y0 = GROUND-1-int(round(v*(m-1)))
    for side, art in zip((-1, 1), EYES[eyes]):
        x0 = int(round(CELL/2+lean*(v**1.5+.12)+side*4.7*(1+(at(v)-1)*.6)-2.5))
        for j, line in enumerate(art):
            for k, c in enumerate(line):
                y, x = y0-len(art)//2+j, x0+k
                if c != ' ' and o[y, x, 3]: o[y, x] = INK[c]
    return o


def drawn():
    """Every frame as (clip, number, picture, how long)."""
    slots = json.loads((ROOT/'slime.json').read_text()); jelly = body(Image.open(ROOT/'slime.png').convert('RGBA'), slots)
    for clip, frames in JELLY.items():
        for lean, ways in ((1, 'east'), (-1, 'west'), (0, 'south')) if clip in ('pounce', 'hit') else ((0, ''),):
            for f, (tall, top, foot, l, eyes, stay) in enumerate(FRONT if clip == 'hit' and not lean else frames): yield clip+('_'+ways if ways else ''), f, bend(jelly, tall, top, foot, l*lean, eyes).repeat(2, 0).repeat(2, 1), stay


def install():
    slots = json.loads((ROOT/'slime.json').read_text()); page = np.asarray(Image.open(ROOT/'slime.png').convert('RGBA')); size = CELL*2; D = list(drawn()); key = lambda c, f: SLOT(f'jelly/{c}/frame_{f:03d}')
    if key(*D[0][:2]) in slots: page = page[:slots[key(*D[0][:2])][1]]; slots = {k: v for k, v in slots.items() if '/jelly/' not in k}
    y, across = page.shape[0], page.shape[1]//size; page = np.pad(page, ((0, -(-len(D)//across)*size), (0, 0), (0, 0)))
    for i, (c, f, a, stay) in enumerate(D): x, r = i % across*size, y+i//across*size; page[r:r+size, x:x+size] = a; slots[key(c, f)] = [x, r, size, size, stay]
    Image.fromarray(page).save(ROOT/'slime.png'); (ROOT/'slime.json').write_text(json.dumps(slots, indent=2)+'\n')


def main(out):
    D = list(drawn()); clips = list(dict.fromkeys(d[0] for d in D)); sheet = Image.new('RGB', (CELL*4*10, CELL*4*len(clips)), (200, 180, 130)); Path(out).mkdir(parents=True, exist_ok=True)
    for c, f, a, _ in D: im = Image.fromarray(a).resize((CELL*4, CELL*4), 0); sheet.paste(im, (f*CELL*4, clips.index(c)*CELL*4), im)
    sheet.save(Path(out)/'sheet.png')


if __name__ == '__main__': install() if sys.argv[1] == 'install' else main(sys.argv[1])
