"""Export the mage at full detail: python characters/mage/full.py [--jobs 4] [clip ...]. Writes pages, palettes and layout.json to assets/rebirth/hero_full.

The poses are the ones render.py reduces to the 128 px sheets, kept at their drawn size (512 px cells, four pixels to one).
Each clip becomes one page of palette numbers (0 is clear), with every frame trimmed and packed, so a page takes a
twentieth of the memory of a plain sheet. Pages are bare zstd data (pip install zstandard): the game unpacks one in about
a tenth of the time an imported picture takes, so it can load them during play. hero_full.gdshader puts the picture back together. Run render.py first when a
pose changes: both must show the same frame. Clips where she holds a weapon keep the small sheets; floating weapons ('floating') leave her hands free."""
import argparse, json, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
from PIL import Image
from scipy import ndimage as nd
from scipy.spatial import cKDTree
import zstandard
import clips, phase, render, small

OUT = clips.GAME/"assets/rebirth/hero_full"; WIDTH = 4096     # the largest page every browser can take
CLIPS = [k for k, (kind, _) in clips.CLIPS.items() if kind in ('body', 'gesture', 'floating')]; EYES = np.array([.9, 1.2, .8])


def frame(clip, i, f):
    """One frame in its 512 px cell, without loose specks or pinholes."""
    c = small.blocks(render.draw(clip, i, f, True)[0], s=1)[:, :, 0].copy(); v = c[..., 3] > 0
    l, n = nd.label(v, np.ones((3, 3))); z = np.bincount(l.ravel()); c[v & (z[l] < 60)] = 0
    v = c[..., 3] > 0; l, n = nd.label(~v); z = np.bincount(l.ravel()); c[~v & (z[l] <= 24)] = render.LINE; return phase.frame(c, i, f) if clip == 'dash' else c


def palette():
    """127 colours from her own drawings, with places kept for her eyes and the gold."""
    px = np.vstack([c[c[..., 3] > 0][:, :3] for c in (frame(k, i, f) for k, f in (('idle', 0), ('idle', 8), ('cast_forward', 2)) for i in range(8))])
    q = lambda p, k: np.array(Image.fromarray(p[None]).quantize(k, method=Image.Quantize.MEDIANCUT, kmeans=3).getpalette()[:3*k]).reshape(-1, 3)
    r, g, b = px.astype(int).T; eye = px[(b > g+48) & (b > 120) & (r > g+20) | (r > 205) & (b > 195)]; gold = px[(r > 165) & (g > 95) & (b < 110) & (r-b > 85)]
    return np.unique(np.vstack([q(px, 101), q(eye, 14), q(gold, 12)]), axis=0).astype(np.uint8)


def with_light(pal):
    """The palette of her dash: six of her colours that have a near twin make room for the light."""
    pal = [tuple(int(v) for v in p) for p in pal]
    for _ in phase.LIGHT:
        a = np.array(pal, float)*EYES; d = ((a[:, None]-a[None])**2).sum(2); np.fill_diagonal(d, np.inf); pal.pop(int(np.unravel_index(d.argmin(), d.shape)[1]))
    return np.array(pal+[tuple(c) for c in phase.LIGHT], np.uint8)


def row(job):
    clip, i, pal = job; tree = cKDTree((with_light(pal) if clip == 'dash' else pal)*EYES); out = []
    for f in range(clips.CLIPS[clip][1]):
        c = frame(clip, i, f); v = c[..., 3] > 0; ys, xs = np.nonzero(v); x, y = int(xs.min()), int(ys.min()); m = np.zeros(v.shape, np.uint8)
        assert x > 0 and y > 0 and xs.max() < 511 and ys.max() < 511, (clip, i, f); m[v] = tree.query(c[v][:, :3]*EYES)[1]+1; out.append((x, y, m[y:ys.max()+1, x:xs.max()+1]))
    return clip, i, out


def pack(rows):
    """Shelves, tallest frames first, each on the first shelf with room for it. Gives the page and, for each row and frame, [page x, page y, width, height, cell x, cell y]."""
    spots = [[None]*len(rows[0]) for _ in rows]; shelves = []; low = 0; put = []
    for i, f in sorted(((i, f) for i in range(len(rows)) for f in range(len(rows[0]))), key=lambda k: -rows[k[0]][k[1]][2].shape[0]):
        cx, cy, m = rows[i][f]; h, w = m.shape
        shelf = next((q for q in shelves if q[0]+w <= WIDTH), None)
        if shelf is None: shelf = [0, low]; shelves.append(shelf); low += h
        x, y = shelf; put.append((x, y, m)); spots[i][f] = [x, y, w, h, cx, cy]; shelf[0] += w
    page = np.zeros((low, max(px+m.shape[1] for px, _, m in put)), np.uint8); assert page.shape[0] <= WIDTH, page.shape
    for px, py, m in put: page[py:py+m.shape[0], px:px+m.shape[1]] = m
    return page, spots


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--jobs', type=int, default=4); ap.add_argument('--out', default=str(OUT)); ap.add_argument('--palette', action='store_true'); ap.add_argument('clips', nargs='*'); A = ap.parse_args(); out = Path(A.out); out.mkdir(parents=True, exist_ok=True)
    colours = out/'palette.png'
    if A.palette or not colours.exists(): Image.fromarray(palette()[None]).save(colours)
    pal = np.asarray(Image.open(colours).convert('RGB'))[0]; Image.fromarray(with_light(pal)[None]).save(out/'palette_dash.png'); path = out/'layout.json'; L = json.loads(path.read_text()) if A.clips and path.exists() else {}; got = {}
    with Pool(A.jobs) as pool:
        for clip, i, frames in pool.imap_unordered(row, [(c, i, pal) for c in (A.clips or CLIPS) for i in range(8)]):
            r = got.setdefault(clip, {}); r[i] = frames
            if len(r) == 8: page, L[clip] = pack([r[k] for k in range(8)]); (out/(clip+'.zst')).write_bytes(zstandard.compress(page.tobytes(), 19)); print(clip, page.shape, flush=True); got[clip] = {}
    path.write_text(json.dumps(dict(sorted(L.items())), separators=(',', ':'))+'\n')


if __name__ == '__main__': main()
