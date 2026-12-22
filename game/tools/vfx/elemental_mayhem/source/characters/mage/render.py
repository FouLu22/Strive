"""Draw the arena mage: python characters/mage/render.py [--jobs 4] [clip ...]. Writes sheets and hand sockets to assets/rebirth/hero.

Every frame is posed at full size, reduced four to one, and matched to one fixed palette."""
import argparse, json, sys
from io import BytesIO
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
from PIL import Image
from scipy import ndimage as nd
import clips, poser, small

OUT = clips.GAME/"assets/rebirth/hero"; PALETTE = Path(__file__).parent/"palette.png"; RIGS = {}; LINE = (22, 16, 32, 255)


def rig(i, shut=False):
    if (i, shut) not in RIGS: n = poser.NAMES[i]; RIGS[i, shut] = (poser.Side if i in (0, 4) else poser.Front)(n, shut)
    return RIGS[i, shut]


def draw(clip, i, f, full=False):
    """One frame: the full-size picture, then the item hand and the off hand in cell pixels. A blink is drawn at full
    size when `full`; the small sheets shut her eyes after the reduction (eyes_shut), where a lid is one pixel."""
    kind, n = clips.CLIPS[clip]; view, main = i, clips.right(i)
    if kind == 'body': pose = clips.body(i, f, n, clip)
    elif kind == 'held': pose, view, main = clips.weapon(i, f, n, clip)
    elif kind == 'gesture': pose, view, main = clips.gesture(i, f, n, clip)
    elif kind == 'floating': pose, view, main = clips.floating(i, f, n, clip.split('_', 2)[2])
    else: _, e, c = clip.split('_', 2); pose, main = clips.armed(i, f, n, e, c)
    blink = pose.pop('blink', False); R = rig(view, full and blink); a = pose.get('arms')
    if a and isinstance(a[1-main], tuple) and a[1-main][0] == 'shaft':
        _, ang, dist = a[1-main]; h = R.hand(pose, main); o = (h[0]-4*dist*np.cos(ang), h[1]-4*dist*np.sin(ang)*(1-.19*abs(np.sin(ang)))); a = list(a); a[1-main] = o; pose['arms'] = tuple(a)
    img, hands = R.pose(**pose); s = [[int(round((h[0]-192)/4+64)), int(round((h[1]-388)/4+108))] for h in hands]; return img, s[main], s[1-main], blink


def eyes_shut(c):
    R, G, B = (c[..., i].astype(int) for i in range(3)); y, x = np.mgrid[0:128, 0:128]; top = np.nonzero(c[..., 3].any(1))[0][0]; e = (c[..., 3] > 0) & (y > top+11) & (y < top+35) & (((B > G+42) & (B > 95) & (R > G+15)) | ((B > G+25) & (R > G+9) & (B > 100) & (y < top+28)) | ((R > 195) & (B > 185)))
    l, k = nd.label(nd.binary_dilation(e, np.ones((3, 3)))); skin = np.array([250, 180, 128, 255], np.uint8)
    for j in range(1, k+1):
        yy, xx = np.nonzero((l == j) & e)
        if len(yy) < 2: continue
        c[yy.min():yy.max()+1, xx.min():xx.max()+1] = skin; c[yy.max(), xx.min():xx.max()+1] = (30, 18, 38, 255)
    return c


def tidy(c):
    """Drop loose specks, close pinholes, and keep a dark line under anything resting on the ground."""
    v = c[..., 3] > 0; l, n = nd.label(v, np.ones((3, 3)))
    if n > 1: z = np.bincount(l.ravel()); z[0] = 0; c[v & (z[l] < 14)] = 0
    v = c[..., 3] > 0; l, n = nd.label(~v); z = np.bincount(l.ravel()); h = ~v & (z[l] <= 9); c[h] = LINE
    v = c[..., 3] > 0; under = v & ~np.roll(v, -1, 0); under[:100] = False; c[under & (c[..., :3].sum(2) > 150)] = LINE; return c


def matched(c, pal):
    v = c[..., 3] > 0; p = c[v][:, :3].astype(float); w = np.array([.9, 1.2, .8]); o = np.empty((len(p), 3), np.uint8)
    for k in range(0, len(p), 4096): o[k:k+4096] = pal[(((p[k:k+4096, None]-pal[None])*w)**2).sum(2).argmin(1)]
    r = np.zeros_like(c); r[v, :3] = o; r[v, 3] = 255; return r


def row(job):
    clip, i, pal = job; n = clips.CLIPS[clip][1]; strip = np.zeros((128, 128*n, 4), np.uint8); H, O = [], []
    for f in range(n):
        img, h, o, blink = draw(clip, i, f); c = small.shrink(img); c = tidy(eyes_shut(c) if blink else c)
        ys, xs = np.nonzero(c[..., 3]); assert xs.min() > 0 and ys.min() > 0 and xs.max() < 127 and ys.max() < 127, (clip, i, f, xs.min(), xs.max(), ys.min(), ys.max())
        strip[:, 128*f:128*f+128] = matched(c, pal) if pal is not None else c; H.append(h); O.append(o)
    return clip, i, strip, H, O


def store(a, path):
    """Indexed colour: the same pixels in a much smaller file."""
    code = a[..., 0].astype(int) << 16 | a[..., 1].astype(int) << 8 | a[..., 2]; code[a[..., 3] == 0] = -1; u, ix = np.unique(code, return_inverse=True); u, ix = (u, ix) if u[0] == -1 else (np.r_[-1, u], ix+1)
    im = Image.fromarray(ix.reshape(code.shape).astype(np.uint8), 'P'); im.putpalette(sum(([0, 0, 0] if v < 0 else [int(v >> 16), int(v >> 8 & 255), int(v & 255)] for v in u), [])); im.save(path, transparency=0, optimize=True)


def palette():
    """96 colours from her own drawings, with places kept for her eyes."""
    px = np.vstack([row((c, i, None))[2].reshape(-1, 4) for c in ('stop', 'cast_forward') for i in range(8)]); px = px[px[:, 3] > 0][:, :3]; r, g, b = px.astype(int).T
    q = lambda p, k: np.array(Image.fromarray(p[None]).quantize(k, method=Image.Quantize.MEDIANCUT, kmeans=3).getpalette()[:3*k]).reshape(-1, 3)
    eye = px[(b > g+48) & (b > 120) & (r > g+20) | (r > 205) & (b > 195)]; return np.unique(np.vstack([q(px, 84), q(eye, 10), [[30, 18, 38], [250, 180, 128]]]), axis=0).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--jobs', type=int, default=4); ap.add_argument('--out', default=str(OUT)); ap.add_argument('--palette', action='store_true'); ap.add_argument('clips', nargs='*'); A = ap.parse_args(); out = Path(A.out); out.mkdir(parents=True, exist_ok=True)
    if A.palette or not PALETTE.exists(): Image.fromarray(palette()[None]).save(PALETTE)
    pal = np.asarray(Image.open(PALETTE).convert('RGB'))[0].astype(float); names = A.clips or list(clips.CLIPS); path = out/'sockets.json'; S = json.loads(path.read_text()) if A.clips and path.exists() else {}; got = {}
    with Pool(A.jobs) as pool:
        for clip, i, strip, h, o in pool.imap_unordered(row, [(c, i, pal) for i in range(8) for c in names], chunksize=4):
            r = got.setdefault(clip, {}); r[i] = (strip, h, o)
            if len(r) < 8: continue
            store(np.vstack([r[k][0] for k in range(8)]), out/(clip+'.png')); kind = clips.CLIPS[clip][0]
            if kind in ('held', 'armed', 'floating'): S[clip] = [r[k][1] for k in range(8)]
            if kind in ('armed', 'floating'): S[clip+'_off'] = [r[k][2] for k in range(8)]
    path.write_text(json.dumps(dict(sorted(S.items())), separators=(',', ':'))+'\n')


if __name__ == '__main__': main()
