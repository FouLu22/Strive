"""From the 3D figure to pixels: every material has a short ramp of the mage's own colours, forms get dark lines where one covers another, the head is her own drawing."""
import math

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

from mage_palette import GAME
from options import ART
from outfits import O, STREAK
from solid import MAT, SS, Cam, raster, shrink, unit

HEX = lambda h: tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
C = {k: HEX(v) for k, v in GAME.items()}; C.update(har1=(28, 28, 52), har2=(37, 38, 68), har3=(46, 49, 84), har4=(54, 58, 100), har5=(60, 66, 111), har6=(66, 74, 122), har7=(80, 88, 138), gua0=(24, 17, 22), gua1=(40, 29, 34), gua2=(56, 40, 45), gua3=(72, 52, 56), gua4=(100, 72, 68), ora0=(150, 66, 32), ora1=(206, 104, 34), ora2=(240, 142, 44))
#           line, then dark to light, with the light at which each begins
RAMP = dict(skin=('bro3', 'ski1 ski2 ski4 ski8 ski5 blus ski6 ski7'), coat=('ink2', 'ink2 navy1 navy2 navy3 navy4 navyv navy6 navy7'), gold=('bro3', 'gol1 gol3 gol4 gol5 gol6 gol7 gol8 gol9'), red=('red2', 'red1 red3 red4 red5 red6 red7 red8 red9 reda'), leather=('inkr', 'inkr bro2 bro4 bro6 bro7 bro8'),
            plum=('ink1', 'ink2 navy1 inkv plum1 plum1 plum2'), vio=('vio0', 'vio0 vio1 vio2 vio3 vio4 vio5'), hair=('ink2', 'ink2 har1 har2 har3 har4 har5 har6 har7'), guard=('gua0', 'gua0 gua1 gua2 gua3 gua4'), orange=('bro5', 'org1 ora0 ora1 ora1 ora2 ora2'), boot=('inkr', 'inkr bro2 bro4 bro6 bro7 bro8'), sole=('ink1', 'inkr'),
            braid=('inkm', 'red4 org1 org1 org2'), rust=('inkm', 'gol3 gol6'), belt=('bro3', 'inkr bro3 bro5 gol1'), lace=('bro3', 'gol3 gol5 gol7'), none=('ink0', 'ink0'))
CUT = {2: (.5,), 3: (.34, .66), 4: (.2, .45, .74), 5: (.12, .34, .58, .82), 6: (.12, .28, .44, .60, .80), 8: (.08, .20, .32, .44, .56, .70, .86), 9: (.04, .14, .25, .36, .47, .58, .70, .84), 1: ()}
WEIGHT = np.ones(len(MAT)); WEIGHT[MAT['gold']] = 1.7; WEIGHT[MAT['orange']] = 1.8; WEIGHT[MAT['braid']] = 2.2; WEIGHT[MAT['rust']] = 2.2; WEIGHT[MAT['lace']] = 1.6; WEIGHT[MAT['belt']] = 1.7; WEIGHT[MAT['skin']] = 1.2
RAMP.update(trim=RAMP['gold'], sash=RAMP['gold'], under=RAMP['red'], wrap=RAMP['guard'], skirt=RAMP['coat'], petal=RAMP['skin'], rose=RAMP['red'], streak=RAMP['hair'], bow=RAMP['red'])
LUT = {MAT[k]: (np.array(C[a], np.uint8), np.array([C[c] for c in b.split()], np.uint8), (.12, .24, .36, .48, .60, .72, .86) if k == 'hair' else CUT[len(b.split())]) for k, (a, b) in RAMP.items()}
for k, (a, b) in O['ramp'].items(): LUT[MAT[k]] = (np.array(HEX(a), np.uint8), np.array([HEX(c) for c in b.split()], np.uint8), CUT[len(b.split())])
WEIGHT[MAT['petal']] = WEIGHT[MAT['rose']] = 1.7; WEIGHT[MAT['streak']] = 1.3
if O.get('hair'): C['har1'], C['har2'], C['navy1'] = (HEX(O['hair'][1].split()[j]) for j in (0, 1, 0)); LUT[MAT['hair']] = (*LUT[MAT['hair']][:2], (.12, .24, .36, .48, .60, .72, .86))
WEIGHT[MAT['trim']] = WEIGHT[MAT['sash']] = 1.6
LIGHT = np.array([-.42, -.62, .66]) / np.linalg.norm([-.42, -.62, .66])                  # screen: from the upper left, a little from the front (y points down)

# The head of each view: her own picture in the game, without the tail of hair and without the body. (outline, where the head's middle is)
KEEP = {'south': ([(29, 13), (41, 13), (43, 10), (53, 10), (54, 13), (58, 16), (60, 24), (59, 34), (54, 36), (42, 36), (39, 33), (29, 30)], (48, 25.5)),
        'south-east': ([(36, 10), (43, 10), (44, 12), (56, 11), (62, 18), (62, 27), (57, 29), (56, 31), (53, 34), (46, 34), (40, 32), (37, 27), (36, 17)], (49.5, 24)),
        'east': ([(33, 9), (40, 9), (41, 11), (55, 9), (59, 18), (59, 26), (54, 28), (53, 33), (44, 33), (40, 31), (36, 28), (35, 23), (33, 17)], (46.5, 23.5)),
        'north-east': ([(44, 10), (49, 10), (49, 12), (58, 12), (64, 18), (64, 29), (59, 28), (58, 32), (55, 33), (49, 32), (45, 29), (44, 16)], (53, 24)),
        'north': ([(41, 5), (53, 5), (57, 9), (62, 13), (61, 25), (55, 25), (52, 24), (42, 25), (33, 25), (33, 20), (37, 12)], (48, 25.5)),
        'north-west': ([(42, 14), (51, 12), (51, 10), (57, 10), (59, 18), (59, 27), (54, 31), (49, 33), (44, 32), (42, 34), (38, 33), (38, 29), (34, 30), (34, 17)], (47, 24.5)),
        'west': ([(35, 17), (43, 12), (50, 13), (56, 13), (56, 11), (63, 11), (65, 18), (61, 27), (60, 31), (55, 32), (50, 33), (47, 36), (42, 36), (40, 31), (35, 28)], (50, 25.5)),
        'south-west': ([(28, 11), (42, 14), (47, 13), (48, 10), (56, 11), (58, 16), (58, 24), (56, 33), (51, 36), (41, 36), (38, 31), (28, 29)], (47, 25.5))}
YAW = {'south': 0, 'south-east': 45, 'east': 90, 'north-east': 135, 'north': 180, 'north-west': 225, 'west': 270, 'south-west': 315}
HEADS = {}
OVER, FRONT = 15, 14                                                                              # from behind, the drawn head lies over the long hair down to this row, if that is no further from her than this


CHEEK = {}                                                                                # seen half from behind she keeps the approved drawing: hair over most of the cheek, ear, earring, a sliver of skin


#        what stays still in each drawn head: her face and the crown with the hair tie. The further a hair is from it, the more it swings
STILL = {'south': [(41, 9), (54, 9), (55, 17), (55, 36), (42, 36), (42, 25), (47, 17), (42, 14)], 'south-east': [(36, 9), (44, 10), (55, 11), (56, 16), (57, 20), (57, 34), (45, 34), (44, 26), (50, 19), (42, 16), (36, 18)], 'south-west': [(46, 9), (57, 10), (57, 17), (53, 20), (53, 36), (41, 36), (40, 28), (45, 18), (43, 14)],
         'north': [(42, 5), (52, 5), (53, 25), (41, 25)], 'north-east': [(44, 9), (57, 12), (58, 17), (58, 33), (48, 33), (45, 22)], 'north-west': [(59, 9), (45, 12), (41, 17), (40, 33), (52, 33), (59, 22)]}
SWING = {}


#        where the face is (its dark lashes and violet eyes are no hair), and where the coloured streak lies
FACE = {'south': [(43, 27, 54, 35), (48, 24, 53, 26)], 'south-east': [(45, 25, 51, 34), (52, 21, 56, 34)], 'south-west': [(40, 28, 51, 35), (46, 24, 51, 28)], 'east': [(48, 25, 55, 34)], 'west': [(41, 24, 48, 34)], 'north': [], 'north-east': [], 'north-west': []}
LOCK = {'south': (28, 16, 50, 27), 'south-east': (37, 14, 55, 25), 'south-west': (30, 16, 47, 28), 'east': (42, 14, 54, 25), 'west': (35, 16, 45, 30), 'north-east': (57, 14, 64, 29), 'north-west': (33, 15, 41, 29), 'north': (0, 0, 0, 0)}


def _row(y, x, s): return {(x + i, y): c for i, c in enumerate(s) if c != '.'}


BROW = {'south': {**_row(25, 42, 'SBBBS...BBBS'), **_row(26, 41, 'vvvvv'), **_row(24, 42, 'wwww')},
        'south-east': {**_row(22, 45, 'SBBBBS'), **_row(23, 44, 'wvvvvv'), **_row(24, 44, 'vvv'), **_row(21, 46, 'www'), **_row(23, 53, 'SBB')},
        'south-west': {**_row(25, 38, 'SBBBS...BBBS'), **_row(26, 38, 'vvvv'), **_row(24, 38, 'wwww')}}


def dyed(view):
    """Her drawn head with other hair: every hair pixel keeps its light and takes the new colour; face, eyes, ear and hair tie stay as drawn."""
    if (view, 'dyed') in HEADS: return HEADS[view, 'dyed']
    a = head(view).copy(); r, g, b = (a[..., q].astype(int) for q in range(3)); Y, X = np.mgrid[:a.shape[0], :a.shape[1]]; on = a[..., 3] > 0; face = np.zeros_like(on)
    if view == 'south-east': face |= (X < 43) & (Y < 18) & (r > b + 30)                 # the hair tie
    for x0, y0, x1, y1 in FACE[view]: face |= (X >= x0) & (X <= x1) & (Y >= y0) & (Y <= y1)
    x0, y0, x1, y1 = LOCK[view]; top = np.maximum(np.maximum(r, g), b); st = on & ~face & (X >= x0) & (X <= x1) & (Y >= y0) & (Y <= y1) & (r > b + 14) & (((g < 145) & (g < .62 * r + 8)) | ((r - g > 62) & (g < 150))); rest = on & ~face & ~st & (X >= x0) & (X <= x1) & (Y >= y0) & (Y <= y1) & (top < 120); brow_skin = (X >= {'south': 46, 'south-east': 50, 'south-west': 42}.get(view, 99)) & (Y > 20) & (b > .40 * r) & (g > .52 * r) & (r > b + 14); st &= ~brow_skin; rest &= ~brow_skin; hr = on & ~face & ~st & ((b >= r - 5) | (top < 46) | rest)
    line, ramp = O['hair']; R = np.array([HEX(line)] + [HEX(c) for c in ramp.split()]); t = np.clip((top - 12) / 112., 0, 1); a[hr, :3] = R[np.clip((t[hr] * 8.4).astype(int), 0, 8)]
    line, ramp = O['streak']; R = np.array([HEX(line)] + [HEX(c) for c in ramp.split()]); t = np.clip((top - 40) / 190., 0, 1); a[st, :3] = R[np.clip((1 + t[st] * 4.9).astype(int), 0, 5)]
    if 'sidelocks' in O:                                                                  # no strands beside her face: the last red pixels of them become hair
        left = on & ~face & (Y >= 27) & (Y <= 34) & (r > 1.8 * g) & (r > b + 22) & (r < 170) & (g < 70); a[left, :3] = HEX(O['hair'][1].split()[1])
    # dark eyebrows, drawn over the light fringe, and a soft shadow of the fringe above the eye, so that no white strand can pass for an eyebrow
    for (x, y), c in BROW.get(view, {}).items():
        if O['streak'] is not STREAK and st[y, x]: continue                               # a coloured strand falls over the brow, as in the first drawing
        a[y, x, :3] = HEX(dict(B='38222e', S='7a5560', v='9088aa', w='b8b2cc')[c]); a[y, x, 3] = 255
    HEADS[view, 'dyed'] = a; return a


def swung(view, dx, dy, new=False):
    """The drawn hair moves: every pixel is taken from where it was before the swing. Face, eyes and hair tie keep their place, so her face stays exactly the same."""
    im = dyed(view) if new else head(view); a, b = int(round(dx * 2)), int(round(dy * 2))
    if (view, a, b, new) not in SWING:
        H, W = im.shape[:2]
        if view not in STILL: return im
        m = Image.new('L', (W, H)); ImageDraw.Draw(m).polygon(STILL[view], fill=1); d = ndimage.distance_transform_edt(np.array(m) == 0); w = np.clip((d - .5) / 7, 0, 1); Y, X = np.mgrid[:H, :W]; y = np.clip(np.round(Y - b / 2 * w), 0, H - 1).astype(int); x = np.clip(np.round(X - a / 2 * w), 0, W - 1).astype(int); SWING[view, a, b, new] = im[y, x]
    return SWING[view, a, b, new]


def head(view):
    if view not in HEADS:
        im = Image.open(ART / f'head-{view}.png'); m = Image.new('L', im.size); ImageDraw.Draw(m).polygon([(x, y) for x, y in KEEP[view][0]], fill=255); a = np.array(im); a[np.array(m) == 0] = 0
        if view in CHEEK:
            x0, y0, rows = CHEEK[view]; tone = {'7': 'ski7', '5': 'ski5', '4': 'ski4', 'n': 'navy1', 'g': 'gol6'}
            for j, row in enumerate(rows):
                for i, c in enumerate(row):
                    if c in tone: a[y0 + j, x0 + i] = (*C[tone[c]], 255)
        HEADS[view] = a
    return HEADS[view]


def picture(S, hc, view, pitch=8., yaw=None, off=None, slant=None, lit=None, W=150, H=120, cx=75., ground=108., face=True, raw=False, spot=None):
    cam = Cam(YAW[view] if yaw is None else yaw, pitch, W, H, cx, ground, slant); P, T, A = S.done(); q = cam(P[:, :3]) + (0 if off is None else np.array([off[0], off[1], 0])); q[:, :2] *= SS; N = np.stack([P[:, 3:6] @ cam.x, -(P[:, 3:6] @ cam.ny), P[:, 3:6] @ unit(cam.z)], -1)
    z, part, mat, val = raster(q, N, P[:, 6], T.astype(np.int64), A.astype(np.int64), W * SS, H * SS, LIGHT); z, part, mat, val, cov = shrink(z, part, mat, val, WEIGHT, SS, H, W)
    on = cov >= .42; part = np.where(on, part, 0); z = np.where(on, z, -1e9)
    lab, n = ndimage.label(part > 0, np.ones((3, 3))); size = np.bincount(lab.ravel()); on = (part > 0) & (size[lab] > 12); part = np.where(on, part, 0); z = np.where(on, z, -1e9)      # no loose pixels
    # what lies nearer throws a short shadow on what lies behind it, away from the light
    dark = np.zeros((H, W))
    for n_, (dy, dx, g) in enumerate(((1, 0, 1.), (1, 1, 1.), (2, 1, .85), (3, 2, .6), (4, 2, .35), (0, 1, .7))):
        zz, pp = np.roll(z, (dy, dx), (0, 1)), np.roll(part, (dy, dx), (0, 1)); hit = on & (pp > 0) & (pp != part) & (zz - z > .8 + .5 * max(dy, dx)) & (zz - z < 16); dark = np.maximum(dark, np.where(hit, g, 0))
    val = val - .24 * dark
    # light is evened out inside each part, so the shades form areas instead of noise
    k = np.zeros_like(val); w = np.zeros_like(val)
    for dy, dx, g in ((0, 0, 3), (0, 1, 1), (0, -1, 1), (1, 0, 1), (-1, 0, 1)):
        a, b, c = (np.roll(t, (dy, dx), (0, 1)) for t in (part, val, mat)); same = (a == part) & (c == mat) & on; k += np.where(same, b * g, 0); w += np.where(same, g, 0)
    val = k / np.maximum(w, 1); val = np.where((mat == MAT['hair']) & (val < .34), .17 + .5 * val, val); out = np.zeros((H, W, 4), np.uint8)
    for name, k in O.get('flat', {}).items(): val = np.where(mat == MAT[name], .52 + (val - .52) * k, val)      # cloth in flat planes: less of the round light
    idx = np.zeros((H, W), int)
    for m, (line, ramp, cut) in LUT.items():
        g = on & (mat == m)
        if g.any(): idx[g] = np.digitize(val[g], cut); out[g, :3] = ramp[idx[g]]
    out[on, 3] = 255
    # lines: the form that lies behind goes dark along the one in front of it; the cloth keeps its bright trims
    names = {v * 2 + b: n for n, v in S.parts.items() for b in (0, 1)}; soft = {p for p, n in names.items() if n in ('lace', 'suneye')}; hair = np.isin(part, [p for p, n in names.items() if n.startswith(('lock', 'curl', 'skull'))]); loose = np.isin(part, [p for p, n in names.items() if n.startswith('tail')])
    group = np.zeros(max(names) + 2 if names else 2, int)
    for q, n in names.items():
        if n.startswith('lock'): group[q] = 1 + int(n[4:]) % 3 if int(n[4:]) < 60 else 9 + int(n[4:])
    clump = group[part]; ink = np.zeros((H, W), bool); strand = np.zeros((H, W), bool); own = np.zeros((H, W), bool); softm = np.isin(part, list(soft)); trim = np.isin(mat, [MAT['trim'], MAT['gold'], MAT['rust'], MAT['orange']])
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        a, d, h2, s2 = (np.roll(t, (dy, dx), (0, 1)) for t in (part, z, hair, softm)); gap = d - z
        strand |= on & hair & h2 & (a != part) & (gap > np.where(group[a] == clump, 3.4, 1.2)) & (gap <= 5.); ink |= on & (a > 0) & (a != part) & (gap > np.where(hair & h2, 5., .9)) & ~s2 & ~(trim & (gap < 4)); own |= on & (a == part) & (gap > 4.5) & ~trim
    lab, _ = ndimage.label(own, np.ones((3, 3))); ink |= own & (np.bincount(lab.ravel())[lab] > 3)      # a fold is a line, a single dark dot is dirt
    if O.get('soft'):                                                                     # in fur, too, a line needs some length
        fur = ink & np.isin(mat, [MAT[k] for k in O['soft']]); lab, _ = ndimage.label(fur, np.ones((3, 3))); ink &= ~(fur & (np.bincount(lab.ravel())[lab] <= 3))
    for m, (line, ramp, cut) in LUT.items():
        g = ink & (mat == m); out[g, :3] = ramp[0] if O.get('hair') and m in (MAT['hair'], MAT['streak'], *(MAT[k] for k in O.get('soft', ()))) else line      # light hair gets soft inner lines, no black specks
    g = strand & ~ink; out[g, :3] = np.where(idx[g][:, None] > 3, np.array(C['har2']), np.array(C['har1']))          # strands part in a dark blue, only deep gaps go black
    if raw: return out
    if face:
        shown = {'east': 'south-east', 'west': 'south-west'}.get(view, view) if yaw is None else view; sw = getattr(S, 'sway', np.zeros(3)); im = swung(shown, float(np.clip(sw @ cam.x, -3, 3)), float(np.clip(-sw @ cam.y, -2, 2))); im2 = swung(shown, float(np.clip(sw @ cam.x, -3, 3)), float(np.clip(-sw @ cam.y, -2, 2)), True) if O.get('hair') else im; ax, ay = KEEP[shown][1]; c = cam(hc) + (0 if off is None else np.array([off[0], off[1], 0])); ox, oy = spot or (int(round(c[0] - ax)), int(round(c[1] - ay))); ys, xs = np.nonzero(im[..., 3]); Y, X = ys + oy, xs + ox; ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < W); ys, xs, Y, X = ys[ok], xs[ok], Y[ok], X[ok]
        near = c[2] + (12 if view != 'north' else np.where(ys <= OVER, FRONT, 2.)); cap = np.isin(part, [p for p, n in names.items() if n.startswith(('skull', 'curl'))]); free = (z[Y, X] < near) | ((im[ys, xs, 0] > 150) & (im[ys, xs, 2] < 90) & (ys < 20) & (view in ('north-east', 'north-west')) & hair[Y, X]) | (cap[Y, X] & (view in ('north', 'north-east', 'north-west'))) | ((hair | loose)[Y, X] & (not view.startswith('north'))); out[Y[free], X[free]] = im2[ys[free], xs[free]]; z[Y[free], X[free]] = near if np.isscalar(near) or np.ndim(near) == 0 else near[free]; mat[Y[free], X[free]] = MAT['hair']; on[Y[free], X[free]] = True
        # where the drawn head lies on the long hair, a short piece of its outline is only a dark speck: it takes the tone of the hair around it
        full = im2[..., 3] > 0; rim = full & ~ndimage.binary_erosion(full); far = np.zeros((H, W), bool); keep = free & hair[Y, X] & rim[ys, xs] & (im2[ys, xs, :3].max(1) < (112 if O.get('hair') else 48)); far[Y[keep], X[keep]] = True; lab, m_ = ndimage.label(far, np.ones((3, 3)))
        for q in range(1, m_ + 1):
            g = lab == q; ring = ndimage.binary_dilation(g, np.ones((3, 3))) & ~g
            if g.sum() <= 9 and (hair & on)[ring].all(): tone = out[ring][:, :3]; out[g, :3] = tone[np.argsort(tone.sum(1))[len(tone) // 2]]
    # outline round everything: the darkest tone of what it encloses
    full = out[..., 3] > 0; lab, m_ = ndimage.label(~full); size = np.bincount(lab.ravel()); hole = ~full & (size[lab] <= 14) & ndimage.binary_dilation(full & hair, iterations=2); out[hole, :3] = C['navy1']; out[hole, 3] = 255; full = full | hole; edge = ndimage.binary_dilation(full, ndimage.generate_binary_structure(2, 1)) & ~full; best = np.full((H, W), -1e9); o = out.copy()
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        d, m2, f2, c2 = (np.roll(t, (dy, dx), (0, 1)) for t in (z, mat, full, out)); g = edge & f2 & (d > best); best[g] = d[g]
        for m, (line, _, _) in LUT.items(): h = g & (m2 == m); o[h, :3] = line; o[h, 3] = 255
    return o


def faced(e):
    """Which drawing of her head fits an angle (0 she looks at us, 90 to the right). Sideways she shows the face everybody knows, a little turned to us."""
    e %= 360; return 'south-east' if 22 <= e < 116 else 'north-east' if 116 <= e < 158 else 'north' if 158 <= e < 202 else 'north-west' if 202 <= e < 245 else 'south-west' if 245 <= e < 338 else 'south'


def solid_view(S, yaw, z=4, W=150, H=120, cx=75., ground=108., pitch=8.):
    """The bare 3D figure in one clay colour, to see what lies under the pixels."""
    cam = Cam(yaw, pitch, W, H, cx, ground); P, T, A = S.done(); q = cam(P[:, :3]); q[:, :2] *= z; N = np.stack([P[:, 3:6] @ cam.x, -(P[:, 3:6] @ cam.y), P[:, 3:6] @ cam.z], -1)
    d, part, mat, val = raster(q, N, P[:, 6] * 0, T.astype(np.int64), A.astype(np.int64), W * z, H * z, LIGHT); on = part > 0; v = np.clip(.28 + .72 * val, 0, 1)[..., None]
    out = np.zeros((H * z, W * z, 4), np.uint8); out[..., :3] = np.where(on[..., None], (np.array([[[70, 74, 104]]]) * (1 - v) + np.array([[[226, 222, 214]]]) * v), 0); out[on, 3] = 255; return out


def spots(centres, view):
    """Where the head goes in each picture of a loop: whole pixels, and it only moves when it really has to, so the face never trembles."""
    cam = Cam(YAW[view], 8., 150, 120, 75., 108.); shown = {'east': 'south-east', 'west': 'south-west'}.get(view, view); ax, ay = KEEP[shown][1]; want = [(cam(h)[0] - ax, cam(h)[1] - ay) for h in centres]; at = [round(v) for v in want[0]]; out = []
    for w in want * 2:
        at = [a if abs(v - a) < .8 else round(v) for a, v in zip(at, w)]; out.append(tuple(at))
    return out[len(want):]


def steady(F):
    """A loop of pictures without sparks: a few pixels that change for one single picture and change back keep their colour."""
    G = [f.copy() for f in F]; n = len(F)
    for j in range(n):
        a, b, c = F[j - 1], F[j], F[(j + 1) % n]; g = (a == c).all(-1) & (a != b).any(-1); lab, m = ndimage.label(g); size = np.bincount(lab.ravel()); g &= size[lab] <= 2; G[j][g] = a[g]
    return G
