"""Motion study: the bat and the scarab already in the game, moving from their joints. Cut from their own drawings, like wolf_motion.py.

    python characters/critter_motion.py <folder>      writes contact sheets
    python characters/critter_motion.py install       makes their pages in the game (assets/rebirth/beasts)

A bat is carried by its wings: they rise slowly half folded, beat down fast at full spread, and the body rises a moment after each beat.
A beetle crawls: the legs work in two alternating sets, so some always hold it, and the shell rolls over the set that stands."""
import json, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'lib'))
import numpy as np
from PIL import Image
from puppet import poly, turn, shift, double, tidy

GAME = Path(__file__).resolve().parents[5]; ART = GAME/'assets/characters/enemies'; OUT = GAME/'assets/rebirth/beasts'; SLOT = 'res://assets/characters/enemies/{}/{}.png'.format


def load(path, size):
    """A frame of the game at double density in the middle of a larger canvas."""
    a = double(np.asarray(Image.open(ART/path).convert('RGBA'))); a = a.copy(); a[a[..., 3] == 0] = 0; h, w = a.shape[:2]; o = np.zeros((size, size, 4), np.uint8); o[(size-h)//2:(size+h)//2, (size-w)//2:(size+w)//2] = a; return o


def part(a, pts, at): return np.where((poly(a.shape, [(x*2+at, y*2+at) for x, y in pts]) & (a[..., 3] > 0))[..., None], a, 0).astype(np.uint8)


def over(a, b): m = b[..., 3] > 0; a[m] = b[m]; return a


def wide(a, k, x0):
    """Drawn k times as wide, measured from x0: a wing turned away from the viewer."""
    x = np.arange(a.shape[1]); src = np.round((x-x0)/k+x0).astype(int); ok = (src >= 0) & (src < a.shape[1]); o = np.zeros_like(a); o[:, ok] = a[:, src[ok]]; return o


# ---- bat ----------------------------------------------------------------------------------------------------------
B = 104; BO = (B-64)//2; SHOULDER = (10.5, 9); WING = [(0, 3), (11.5, 3), (11.5, 9), (10.2, 11), (10.2, 17), (9, 21), (0, 21)]
# wing tips up (degrees), how wide the wing is spread, body lower, how long
FLAP = [(44, .9, 4, .8), (34, 1.15, 5, .5), (6, 1.3, 2, .4), (-18, 1.28, -2, .4), (-34, 1.1, -5, .6), (-20, .78, -5, .6), (4, .62, -2, .6), (30, .68, 2, .7)]
HOVER = [(20, 1, 0, 0, 1.2), (44, 1.12, -4, 0, 1.4), (52, 1.2, -6, 1, 1.6), (48, 1.2, -6, 1, 1.2), (54, 1.2, -6, 1, 1.2), (48, 1.2, -6, 1, 1.2), (56, 1.22, -7, 1, 3.6)]
DIVE = [(10, .9, 0, 1), (48, .62, 2, 1.2), (60, .5, 3, 5), (40, .9, 1, 1.2), (4, 1.2, 0, 1.4), (-24, 1.15, -2, 2)]       # wings swept up and shut like a falcon's, thrown open at the end to stop


def bat(up, spread, dy, mouth=False, lean=0):
    a = load('bat/animations/attack/south/frame_002.png' if mouth else 'bat/frame_005.png', B); rest = load('bat/frame_005.png', B); o = np.zeros_like(a); body = a.copy()
    for wing in (WING, [(32-x, y) for x, y in WING]): body[poly(a.shape, [(x*2+BO, y*2+BO) for x, y in wing])] = 0
    for side in (0, 1):
        w = rest[:, ::-1] if side else rest; w = part(w, WING, BO); j = (SHOULDER[0]*2+BO, SHOULDER[1]*2+BO); w = shift(turn(wide(w, spread, j[0]), up, j), 2*(up > 25), 2*(up > 25));      # raised wings come from behind the shoulders, not off the ears
        o = over(o, w[:, ::-1] if side else w)
    o = over(o, body); o = shift(o, 0, dy)
    if lean: o = turn(o, lean, (B/2, B/2))
    return tidy(o, 8)


# ---- scarab -------------------------------------------------------------------------------------------------------
S = 128; SO = (S-96)//2
LEGS = [([(9, 2), (18, 2), (18, 5), (15, 9), (15, 13), (13, 15), (9, 15)], (13, 13)), ([(4, 12), (8, 12), (9.5, 17), (13, 21), (13, 26), (10, 26), (4, 19)], (12, 23)), ([(5, 26.5), (13, 26.5), (13, 31), (5, 31)], (12.5, 28)), ([(9, 31.5), (14.6, 31.5), (15, 37), (17, 40), (19, 45.5), (13, 45.5), (9, 36)], (15, 35))]


def scarab(swing, dx=0, dy=0, wings=0, art='walk', reach=1.):
    """swing(side, leg) turns that leg; dx, dy move shell and hips over the feet; wings opens the shell."""
    a = load(f'scarab/animations/{art}/south/frame_000.png', S); o = np.zeros_like(a); y, x = np.mgrid[:S, :S]; smudge = (a[..., 3] > 0) & (np.ptp(a[..., :3].astype(int), axis=-1) < 45) & (a[..., 0] > 125) & (a[..., 0] < 215) & (abs(y-SO-70) < 16); a[smudge & (art == 'walk')] = (112, 62, 38, 255); body = a.copy()      # grey crumbs of an old shadow
    for side in (0, 1):
        m = a[:, ::-1] if side else a
        for n, (P, j) in enumerate(LEGS):
            leg = part(m, P, SO); cut = leg[..., 3] > 0; body[cut[:, ::-1] if side else cut] = 0; leg = shift(turn(leg, swing(side, n), (j[0]*2+SO, j[1]*2+SO)), 1, int(round(dy*.35))); o = over(o, leg[:, ::-1] if side else leg)
    if wings:                                             # the shell halves lift from their hinge by the jewel
        hinge = 31; y, x = np.mgrid[:S, :S]; shell = (y < hinge*2+SO) & (body[..., 3] > 0) & (np.abs(x-S/2) < 26); left = shell & (x < S/2+2); right = shell & ~left; under = body.copy(); dark = shell & (body[..., :3].astype(int).sum(-1) > 150); under[dark] = (62, 34, 62, 255); base = under
        for half, w in ((left, -wings), (right, wings)): base = over(base, turn(np.where(half[..., None], body, 0).astype(np.uint8), w, (S/2, hinge*2+SO)))
        body = base
    return tidy(over(o, shift(body, dx, dy)), 8)


def drawn():
    """clip slot, frame, picture, how long. The first ones take the place of drawings the game already has."""
    for f, (up, spread, dy, stay) in enumerate(FLAP): yield 'bat', f'frame_{f:03d}', bat(up, spread, dy), stay
    for f, (up, spread, dy, stay) in enumerate(DIVE): yield 'bat', f'animations/attack/south/frame_{f:03d}', bat(up, spread, dy, f < 4), stay
    for f in range(6): yield 'bat', f'animations/death/south/frame_{f:03d}', load(f'bat/animations/death/south/frame_{f:03d}.png', B), 1
    for f, (up, spread, dy, mouth, stay) in enumerate(HOVER): yield 'bat', f'added/hover_south/frame_{f:03d}', bat(up, spread, dy, mouth), stay
    for f, (up, spread, dy, stay) in enumerate(DIVE): yield 'bat', f'added/dive_east/frame_{f:03d}', bat(up, spread, dy, f < 4, (12, 38, 46, 30, 8, -8)[f]), stay      # head first; enemy.gd mirrors it when it flies left
    for f, (up, spread, dy, lean) in enumerate([(62, .72, 3, -34), (50, .9, 4, -24), (-10, 1.2, 0, 12), (20, 1.1, 2, 4)]): yield 'bat', f'added/hit_south/frame_{f:03d}', bat(up, spread, dy, True, lean), 1      # struck: it tumbles backward, wings thrown up
    for f in range(6): p = math.tau*f/6; yield 'scarab', f'animations/walk/south/frame_{f:03d}', scarab(lambda s, n: 17*math.sin(p+math.pi*((s+n) % 2))*(1 if n else .7), dx=int(round(1.4*math.cos(p))), dy=int(round(math.sin(2*p)))), 1
    for f in range(2): yield 'scarab', f'animations/flipped/south/frame_{f:03d}', scarab(lambda s, n: 26*math.sin(math.pi*f+n*1.9+s*2.4), art='flipped'), 1
    for f, (back, wings, stay) in enumerate([(2, 0, 1), (5, 4, 1.4), (7, 10, 1), (6, 6, .7), (8, 12, .7), (6, 7, .7), (8, 13, .7), (6, 7, .7), (8, 13, .7), (10, 2, 2.6)]): yield 'scarab', f'added/rattle_south/frame_{f:03d}', scarab(lambda s, n: (-1.6, -2.2, 0, 2.4)[n]*back, dy=-back, dx=(0, 0, 1, -1, 1, -1, 1, -1, 1, 0)[f], wings=wings), stay
    for f in range(8): p = math.tau*f/8; yield 'scarab', f'added/kick_south/frame_{f:03d}', scarab(lambda s, n: 30*math.sin(p*(1 if n % 2 else 2)+n*1.9+s*2.4), dx=int(round(2*math.sin(p))), art='flipped'), 1


def main(out):
    D = list(drawn())
    if out == 'install':
        for who in ('bat', 'scarab'):
            mine = [d[1:] for d in D if d[0] == who]; size = mine[0][1].shape[0]; page = np.zeros((-(-len(mine)//8)*size, 8*size, 4), np.uint8); slots = {}
            for i, (name, a, stay) in enumerate(mine): x, y = i % 8*size, i//8*size; page[y:y+size, x:x+size] = a; slots[SLOT(who, name)] = [x, y, size, size, stay]
            Image.fromarray(page).save(OUT/f'{who}.png'); (OUT/f'{who}.json').write_text(json.dumps(slots, indent=2)+'\n')
        return
    Path(out).mkdir(parents=True, exist_ok=True); clips = list(dict.fromkeys((d[0], d[1].rpartition('/')[0]) for d in D)); sheet = Image.new('RGB', (1540, 154*len(clips)), (200, 180, 130))
    for who, name, a, _ in D: clip, _, f = name.rpartition('/'); im = Image.fromarray(a); s = 150/a.shape[0]; im = im.resize((150, 150), 0); sheet.paste(im, (int(f[-3:])*154, clips.index((who, clip))*154), im)
    sheet.save(Path(out)/'sheet.png')


if __name__ == '__main__': main(sys.argv[1])
