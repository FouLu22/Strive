"""Motion study: a gallop and a lunge for the wolf already in the game, posed from its own standing drawing.

    python characters/wolf_motion.py <folder>      writes run/ and attack/ frames (160 px) and a contact sheet
    python characters/wolf_motion.py install       puts them on the wolf's page in the game (run beasts.py first if that page was rebuilt)

The trunk is not stiff: hips and chest are two points that move apart, bob and pitch on their own, and the back between them arches or
stretches. Legs reach for foot positions. Only the poses below matter to another four-legged animal: (foot, height) pairs are measured in
sheet pixels from where that foot stands at rest, + is ahead."""
import math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'lib'))
import json
import numpy as np
from PIL import Image
from puppet import poly, turn, shift, double, rim, tidy, DARK

ROOT = Path(__file__).resolve().parents[5]/'assets/rebirth/beasts'; SIZE = 160; O = np.array([16., 14.])
HIP, HOCK, HPAW = (np.array(p, float) for p in ((46, 57), (43, 80), (42, 105))); SHO, ELB, FPAW = (np.array(p, float) for p in ((77, 60), (76, 76), (83, 101)))
TAIL, THIGH, SHANK = [(6, 42), (41, 42), (41, 50), (36, 56), (35, 72), (10, 78)], [(37, 54), (46, 51), (57, 62), (59, 76), (48, 84), (35, 83), (34, 64)], [(32, 74), (46, 77), (52, 78), (44, 88), (46, 96), (55, 104), (55, 112), (32, 112)]
UPPER, FORE = [(67, 54), (78, 52), (87, 58), (89, 72), (82, 80), (69, 76)], [(66, 73), (86, 72), (81, 84), (93, 86), (93, 108), (72, 108), (66, 86)]
NECK = [(55, 40), (62, 24), (84, 16), (112, 26), (122, 60), (108, 88), (99, 78), (84, 68), (80, 58), (70, 50), (58, 48)]; FAR = [(44, 84), (58, 82), (58, 100), (44, 100)]


def load(view='east'):
    j = json.loads((ROOT/'wolf.json').read_text()); x, y, w, h = j['res://assets/characters/enemies/wolf/rotations/{view}.png'.format(view=view)]; a = np.zeros((SIZE, SIZE, 4), np.uint8)
    a[int(O[1]):int(O[1])+h, int(O[0]):int(O[0])+w] = np.asarray(Image.open(ROOT/'wolf.png').convert('RGBA').crop((x, y, x+w, y+h))); a[a[..., 3] == 0] = 0; return a


class Wolf:
    def __init__(s):
        a = load(); at = lambda P: [(x+O[0], y+O[1]) for x, y in P]; s.part = {}; left = a.copy(); solid = a[..., 3] > 0
        for n, P in (('far', FAR), ('neck', NECK), ('fore', FORE), ('upper', UPPER), ('shank', SHANK), ('thigh', THIGH), ('tail', TAIL)):
            m = poly(a.shape, at(P)) & solid & (left[..., 3] > 0); s.part[n] = np.where(m[..., None], a, 0).astype(np.uint8); left[m] = 0
        # what the legs and the neck uncover on the trunk takes the colour beside it
        trunk = poly(a.shape, at([(38, 46), (44, 42), (60, 42), (84, 46), (90, 60), (86, 72), (76, 76), (60, 74), (50, 72), (40, 66)])); light = (left[..., 3] > 0) & (left[..., :3].max(-1) > 70)
        from scipy import ndimage as nd
        ix = nd.distance_transform_edt(~light, return_distances=False, return_indices=True); hole = trunk & (left[..., 3] == 0); left[hole] = left[ix[0][hole], ix[1][hole]]; left[~trunk & ~nd.binary_dilation(trunk, iterations=2)] = 0; s.part['trunk'] = left; s.big = double(double(double(left)))

    def bone(s, n, j0, j1, p0, p1):
        """Part n, whose own bone runs from j0 to j1, laid from p0 towards p1."""
        a, b = np.array(j1)-j0, np.array(p1)-p0; g = math.degrees(math.atan2(b[1], b[0])-math.atan2(a[1], a[0])); c = turn(s.part[n], g, tuple(np.array(j0)+O)); d = np.round(np.array(p0)-j0).astype(int); return shift(c, *d)

    def leg(s, names, joints, root, foot, bend, dark):
        a, b, c = joints; l1, l2 = np.hypot(*(b-a)), np.hypot(*(c-b)); d = foot-root; r = min(np.hypot(*d), (l1+l2)*.995); foot = root+d/max(np.hypot(*d), 1e-6)*r
        k = (l1*l1-l2*l2+r*r)/(2*r); h = math.sqrt(max(l1*l1-k*k, 0)); u = (foot-root)/r; mid = root+u*k+np.array([-u[1], u[0]])*h*bend
        out = [s.bone(names[1], b, c, mid, foot), s.bone(names[0], a, b, root, mid)]
        return [np.where(q[..., 3:] > 0, np.concatenate([(q[..., :3]*(.62, .6, .7)).astype(np.uint8), q[..., 3:]], -1), 0).astype(np.uint8) if dark else q for q in out]

    def pose(s, hips, chest, arch, hind, fore, neck, tail, body=(0, 0), bends=((1, 1), (1, 1)), **_):
        """hips, chest: (dx, dy) of each; arch: how far the back rises between them; hind, fore: ((near foot, height), (far foot, height));
        neck, tail: degrees, minus lifts them; bends: which way each joint folds."""
        B = np.array(body, float); H, C = HIP+hips+B, SHO+chest+B; y, x = np.mgrid[:SIZE, :SIZE].astype(float); x, y = x-O[0], y-O[1]
        # trunk: invert x by its stretch, y by the line from hips to chest and the arch
        t = (x-H[0])/(C[0]-H[0]); tc = np.clip(t, -.35, 1.35); q = np.clip(t, 0, 1); sx = HIP[0]+t*(SHO[0]-HIP[0]); drop = (1-tc)*(H[1]-HIP[1])+tc*(C[1]-SHO[1])-arch*4*q*(1-q); sy = y-drop
        ix, iy = np.floor((sx+O[0]+.5)*8).astype(int), np.floor((sy+O[1]+.5)*8).astype(int); ok = (ix >= 0) & (iy >= 0) & (ix < SIZE*8) & (iy < SIZE*8); trunk = np.zeros((SIZE, SIZE, 4), np.uint8); trunk[ok] = s.big[iy[ok], ix[ok]]
        L = lambda names, J, root, ft, bend, dark: s.leg(names, J, root, np.array([J[2][0]+ft[0], J[2][1]-ft[1]]), bend, dark); pitch = math.degrees(math.atan2(C[1]-H[1], C[0]-H[0])-math.atan2(SHO[1]-HIP[1], SHO[0]-HIP[0]))
        layers = L(('shank', 'thigh')[::-1], (HIP, HOCK, HPAW), H+(4, -1), hind[1], bends[0][1], True)+L(('upper', 'fore'), (SHO, ELB, FPAW), C+(4, -1), fore[1], bends[1][1], True)
        layers += [shift(turn(s.part['tail'], tail+pitch*.6, tuple(np.array((40, 48))+O)), *np.round(H-HIP).astype(int)), trunk]
        layers += L(('thigh', 'shank'), (HIP, HOCK, HPAW), H, hind[0], bends[0][0], False)
        layers += [shift(turn(s.part['neck'], neck+pitch*.4, tuple(np.array((76, 52))+O)), *np.round(C-SHO).astype(int))]+L(('upper', 'fore'), (SHO, ELB, FPAW), C, fore[0], bends[1][0], False)
        o = np.zeros((SIZE, SIZE, 4), np.uint8)
        for q in layers: m = q[..., 3] > 0; o[m] = q[m]
        return tidy(rim(o), 12)


class Ends:
    """The wolf from the front or from behind. Its length can't be seen, so the same poses show as height, crouch and the paws' rise and fall."""
    LEGS = dict(south=(((39, 80), (57, 80), (57, 116), (39, 116)), ((69, 80), (86, 80), (86, 116), (69, 116))), north=(((37, 84), (57, 84), (57, 114), (37, 114)), ((69, 84), (89, 84), (89, 114), (69, 114))))
    HEAD = dict(south=((46, 49), (53, 50), (58, 61), (69, 61), (74, 49), (82, 49), (83, 70), (74, 84), (71, 95), (57, 95), (54, 84), (45, 70)), north=((44, 5), (80, 5), (84, 40), (74, 45), (52, 45), (42, 40)))

    def __init__(s, view):
        a = load(view); at = lambda P: [(x+O[0], y+O[1]) for x, y in P]; s.view = view; left = a.copy(); s.head = np.where((poly(a.shape, at(s.HEAD[view])) & (a[..., 3] > 0))[..., None], a, 0).astype(np.uint8); s.legs = []
        for P in s.LEGS[view]: m = poly(a.shape, at(P)) & (left[..., 3] > 0) & (s.head[..., 3] == 0); s.legs.append(np.where(m[..., None], a, 0).astype(np.uint8)); left[m] = 0
        if view == 'south':                                            # behind the face there is mane, for when the head dips
            from scipy import ndimage as nd
            m = s.head[..., 3] > 0; m = nd.binary_dilation(m, iterations=2) & (a[..., 3] > 0) & (np.mgrid[:SIZE, :SIZE][0] > O[1]+50) & ~poly(a.shape, at(((56, 45), (71, 45), (71, 58), (56, 58)))); mane = (a[..., 2] > a[..., 0]+45) & (a[..., 2] > 110) & ~m & (np.mgrid[:SIZE, :SIZE][0] < O[1]+48)
            ix = nd.distance_transform_edt(~mane, return_distances=False, return_indices=True); chin = m & (np.mgrid[:SIZE, :SIZE][0] > O[1]+68); left[m] = (np.concatenate([a[ix[0][m], ix[1][m]][:, :3]*.72, np.full((m.sum(), 1), 255.)], 1)).astype(np.uint8)
            left[chin] = (52, 48, 74, 255)
        s.body = left

    def stretch(s, img, y0, y1, n0, n1, dx=0):
        """img with the rows y0 to y1 laid from n0 to n1; what is above and below keeps its size."""
        y, x = np.mgrid[:SIZE, :SIZE]; y = y-O[1]; k = max((n1-n0)/(y1-y0), .3); v = np.where(y < n0, y-n0+y0, np.where(y < n0+k*(y1-y0), y0+(y-n0)/k, y-n0-k*(y1-y0)+y1)); iy = np.floor(v+O[1]+.5).astype(int); ix = x-dx
        ok = (iy >= 0) & (iy < SIZE) & (ix >= 0) & (ix < SIZE); o = np.zeros_like(img); o[ok] = img[iy[ok], ix[ok]]; return o

    def pose(s, hips, chest, hind, fore, neck, body=(0, 0), rear=None, aside=0, **_):
        """rear: height of the rump seen from behind, when the side view's would not read; aside: the head turned off the line of the body."""
        south = s.view == 'south'; near, far = (chest[1], hips[1]) if south else (hips[1] if rear is None else rear, chest[1]); far = int(np.clip(far, near-6, near+3))      # the body moves as one: its back is drawn, so it can't be pulled long like rubber
        feet = fore if south else hind; ahead = 1 if south else -1; top = 80 if south else 84; o = np.zeros((SIZE, SIZE, 4), np.uint8); L = []
        # The animal rises and sinks as a whole. Only the difference between its two paws is left to the legs, one ahead while the other pushes.
        high = [h-ahead*z*.12 for z, h in feet]; mean = sum(high)/2; up = int(round(mean*.75-body[1]*.4)); part = 5 if (feet[0][0]+feet[1][0])*ahead > 0 else -5
        for q, side in zip(s.legs, (-1, 1)): L.append(s.stretch(q, top, 100, top+near, 100+int(round(near*.35+side*part)), side*int(round(max(near, 0)*.3))))
        trunk = s.stretch(s.body, 48, 84, 48+far, 84+near); nod = int(round(np.clip(near*.9+neck*.35, far-2, far+4))) if south else int(round(far-neck*.2)); head = shift(s.head, aside*south, nod)
        for q in ([trunk]+L+[head] if south else [head, trunk]+L): m = q[..., 3] > 0; o[m] = q[m]
        rows = np.nonzero(o[..., 3])[0]; up = min(max(up, rows.max()-128), rows.min()-10)      # no paw below the ground, no ear out of its cell
        return tidy(rim(shift(o, 0, -up)), 12)


#            hips      chest     arch  hind feet (near, far)     fore feet (near, far)     neck tail
RUN = [dict(hips=(-5, -4), chest=(6, -6), arch=-2, hind=((-34, 13), (-26, 18)), fore=((30, 20), (22, 26)), neck=8, tail=26),       # stretched, off the ground
       dict(hips=(-3, -7), chest=(5, 1), arch=0, hind=((-20, 24), (-8, 26)), fore=((22, 0), (30, 9)), neck=5, tail=20, body=(0, 7)),             # the front lands first
       dict(hips=(3, -8), chest=(1, 4), arch=3, hind=((6, 22), (16, 20)), fore=((-6, 0), (6, 0)), neck=-1, tail=6, body=(0, 4), bends=((1, 1), (1, 1))),   # the rump swings over
       dict(hips=(8, -6), chest=(-3, -3), arch=6, hind=((26, 10), (32, 14)), fore=((-24, 10), (-14, 14)), neck=-9, tail=-6),        # gathered, off the ground, hind feet past the front ones
       dict(hips=(5, 3), chest=(-1, -7), arch=3, hind=((18, 0), (26, 0)), fore=((-6, 24), (4, 26)), neck=-6, tail=4),               # the hind feet land
       dict(hips=(0, 1), chest=(4, -9), arch=0, hind=((-12, 0), (-4, 0)), fore=((20, 28), (12, 30)), neck=2, tail=18)]              # and drive
ATTACK = [dict(hips=(-6, 3), chest=(-6, 14), arch=2, hind=((4, 0), (12, 0)), fore=((8, 0), (18, 0)), neck=4, tail=-26, rear=11),             # coiled: chest on the ground, rump up, held for the whole warning
          dict(hips=(2, 0), chest=(8, -8), arch=-1, hind=((-18, 0), (-10, 0)), fore=((22, 22), (14, 28)), neck=-10, tail=14, rear=-3),       # thrown
          dict(hips=(4, -8), chest=(16, -12), arch=-3, hind=((-32, 8), (-24, 14)), fore=((46, 22), (38, 28)), neck=-4, tail=28),    # longest line, paws and teeth first
          dict(hips=(6, -9), chest=(17, -5), arch=-1, hind=((-24, 16), (-14, 20)), fore=((46, 10), (38, 14)), neck=12, tail=24),    # the bite comes down
          dict(hips=(8, -10), chest=(13, 8), arch=4, hind=((4, 20), (14, 18)), fore=((34, 0), (42, 0)), neck=10, tail=2, body=(0, 5)),           # front feet brake, rump rides up
          dict(hips=(3, 5), chest=(7, 10), arch=4, hind=((22, 0), (30, 0)), fore=((26, 0), (34, 0)), neck=2, tail=-14, rear=8, aside=3)]             # skidding, everything low
# While it catches its breath after a lunge the weight goes on settling. These follow the last drawing and stay up (frames, against a twentieth of a second) as arena_beasts.gd says.
SETTLE = [dict(hips=(3, 8), chest=(7, 13), arch=4, hind=((22, 0), (30, 0)), fore=((26, 0), (34, 0)), neck=5, tail=-10, rear=11, aside=3),              # the weight arrives
          dict(hips=(3, 4), chest=(6, 7), arch=3, hind=((20, 0), (16, 8)), fore=((10, 9), (30, 0)), neck=5, tail=-4, rear=5, aside=3),               # one paw at a time comes back under it
          dict(hips=(1, 2), chest=(4, 5), arch=2, hind=((8, 0), (18, 0)), fore=((8, 0), (20, 0)), neck=7, tail=-2, rear=2, aside=2)]                 # stands low, head down, on all four

# Struck: chest and head are thrown up and back over the braced hind legs, then the weight drops onto the forelegs again. Held while it is caught (reel.gd).
HIT = [dict(hips=(-7, 9), chest=(-9, -8), arch=4, hind=((8, 0), (18, 0)), fore=((18, 26), (26, 16)), neck=-34, tail=-30, rear=9, aside=5),
       dict(hips=(-6, 7), chest=(-7, -4), arch=4, hind=((8, 0), (18, 0)), fore=((14, 18), (22, 8)), neck=-24, tail=-24, rear=7, aside=5),
       dict(hips=(-3, 4), chest=(-3, 8), arch=3, hind=((6, 0), (14, 0)), fore=((8, 0), (18, 0)), neck=16, tail=-16, rear=4, aside=-3),
       dict(hips=(-1, 2), chest=(-1, 4), arch=2, hind=((2, 0), (8, 0)), fore=((4, 0), (10, 0)), neck=8, tail=-8, rear=2, aside=-1)]


def struck():
    side, ends = Wolf(), {v: Ends(v) for v in ('south', 'north')}
    for f, k in enumerate(HIT):
        a = side.pose(**k); yield 'east', f, a; yield 'west', f, a[:, ::-1]
        for v in ends: yield v, f, ends[v].pose(**k)


def drawn():
    """Every frame as (clip, direction, number, picture)."""
    side, ends = Wolf(), {v: Ends(v) for v in ('south', 'north')}
    for n, K in (('run', RUN), ('attack', ATTACK+SETTLE)):
        for f, k in enumerate(K):
            a = side.pose(**k); yield n, 'east', f, a; yield n, 'west', f, a[:, ::-1]; yield n, 'south', f, ends['south'].pose(**k)
            yield n, 'north', f, ends['north'].pose(**k)


def install():
    page = np.asarray(Image.open(ROOT/'wolf.png').convert('RGBA')).copy(); j = json.loads((ROOT/'wolf.json').read_text()); mark = 'res://assets/characters/enemies/wolf/added/hit_{}/frame_{:03d}.png'.format
    if mark('east', 0) in j: page = page[:j[mark('east', 0)][1]].copy(); j = {k: v for k, v in j.items() if '/added/' not in k}
    slot = 'res://assets/characters/enemies/wolf/animations/{}/{}/frame_{:03d}.png'.format; new = [slot('attack', 'north', f) for f in range(6)]; extra = [(d, f) for d in ('east', 'west', 'south', 'north') for f in range(6, 6+len(SETTLE))]
    if new[0] not in j:                                                # the game never had a lunge seen from behind: a row of its own at the foot of the page
        w, h = j[slot('attack', 'south', 0)][2:]; y = page.shape[0]; page = np.pad(page, ((0, h), (0, max(0, 6*w-page.shape[1])), (0, 0))); j.update({k: [f*w, y, w, h] for f, k in enumerate(new)}); (ROOT/'wolf.json').write_text(json.dumps(j, indent=2)+'\n')
    if slot('attack', *extra[0]) not in j:
        y, x = page.shape[0], 0; page = np.pad(page, ((0, 320), (0, 0), (0, 0)))
        for d, f in extra:
            w, h = j[slot('attack', d, 0)][2:]
            if x+w > page.shape[1]: x, y = 0, y+160
            j[slot('attack', d, f)] = [x, y, w, h]; x += w
        (ROOT/'wolf.json').write_text(json.dumps(j, indent=2)+'\n')
    tones = np.unique(page[page[..., 3] > 0][:, :3], axis=0).astype(int)
    for n, d, f, a in drawn():
        a = a.copy(); m = a[..., 3] > 0; c = a[m][:, :3].astype(int); a[m, :3] = tones[((c[:, None]-tones[None])**2).sum(2).argmin(1)]; x, y, w, h = j[slot(n, d, f)]
        cx, cy = (SIZE-w)//2, (SIZE-h)//2; m = a[..., 3] > 0; q = np.pad(a, ((max(-cy, 0),)*2, (max(-cx, 0),)*2, (0, 0)))[max(cy, 0):max(cy, 0)+h, max(cx, 0):max(cx, 0)+w]; assert (q[..., 3] > 0).sum() == m.sum(), (n, d, f); page[y:y+h, x:x+w] = q      # clips have cells of different sizes, all centred
    H = list(struck()); y, across = page.shape[0], page.shape[1]//SIZE; page = np.pad(page, ((0, -(-len(H)//across)*SIZE), (0, 0), (0, 0)))
    for i, (d, f, a) in enumerate(H):
        a = a.copy(); m = a[..., 3] > 0; c = a[m][:, :3].astype(int); a[m, :3] = tones[((c[:, None]-tones[None])**2).sum(2).argmin(1)]; x, r = i % across*SIZE, y+i//across*SIZE; page[r:r+SIZE, x:x+SIZE] = a; j[mark(d, f)] = [x, r, SIZE, SIZE, 1]
    (ROOT/'wolf.json').write_text(json.dumps(j, indent=2)+'\n'); Image.fromarray(page).save(ROOT/'wolf.png')


def main(out):
    out = Path(out); sheet = Image.new('RGB', (SIZE*9, SIZE*6), (200, 180, 130)); row = [('run', 'east'), ('attack', 'east'), ('run', 'south'), ('attack', 'south'), ('run', 'north'), ('attack', 'north')]
    for n, d, f, a in drawn():
        im = Image.fromarray(a.copy()); p = out/n/d; p.mkdir(parents=True, exist_ok=True); im.save(p/f'frame_{f:03d}.png')
        if (n, d) in row: sheet.paste(im, (f*SIZE, row.index((n, d))*SIZE), im)
    sheet.resize((SIZE*27//2, SIZE*9), 0).save(out/'sheet.png')


if __name__ == '__main__': install() if sys.argv[1] == 'install' else main(sys.argv[1])
