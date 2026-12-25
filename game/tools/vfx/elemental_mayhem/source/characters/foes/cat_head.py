"""The Cat Girl's head, traced from the approved concept sheet (alley fighter): a short golden bob that flicks out, tall dark
ears with pale tufts, amber eyes and a small sly smile.

`at` takes places of the concept sheet, enlarged four times, to pixels of the head drawing."""
import numpy as np
from PIL import Image, ImageDraw

import fox_head
from locks import SUB, W, H, Head, curve

LINE = "3a1a20"
HAIR = "6e3620 9c5a26 c88430 e6a436 f4b840 fcc650 ffd66c fff0b0"
EAR = "2c161e 3e2226 54302e 6c4038 86543e b0713e d08c40 e8a848"
INNER = "8c4440 b0605a d08a78 f0cc9c fce6b8 fff4d8"
KEY = dict(n="9c5434", d="c87c50", s="dc9464", f="eeac7c", F="f8bc8c", L="26121c", l="6c3a34", w="fff6ea", v="f0dccb",
           P="8a3e10", i="d8800e", I="f8ac22", b="a86c40", B="7a4628", m="b8644e", T="fff2cc", M="984638", c="ec9878")
SCALE = .058
FLIP = []                                                                # not empty while a view is drawn the other way round


def tracer(middle, x0):
    return lambda *points: [(middle + (x - x0) * SCALE, 33.4 - (545 - y) * SCALE) for x, y in points]


def ear(h, tip, left, right, open_=1., dim=0.):
    """Dark down from the tip, golden at the root; inside dusky pink with a pale tuft that rises from the hair."""
    tip, left, right = (np.array(p, float) for p in (tip, left, right))
    mid = (left + right) / 2
    down = np.linalg.norm(mid - tip)
    axis = (mid - tip) / down
    across = np.array([-axis[1], axis[0]])

    def light(x, y):
        s = ((x - tip[0]) * axis[0] + (y - tip[1]) * axis[1]) / down
        v = (x - mid[0]) * across[0] + (y - mid[1]) * across[1]
        return np.where(s + .05 * np.sin(2.4 * v) > .66, .80, .46) - dim - .035 * np.abs(x - mid[0] + 3)

    bow = lambda p, q, k: (p + q) / 2 + k * np.array([(q - p)[1], -(q - p)[0]]) / np.linalg.norm(q - p)
    h.shape([tip, bow(tip, right, .7), right, mid + axis * 3, left, bow(tip, left, -.7)], EAR, LINE, light)
    if open_:
        on = lambda s, t: tip + (left + (right - left) * t - tip) * s
        c = .5
        tuft = lambda x, y: np.where(((x - tip[0]) * axis[0] + (y - tip[1]) * axis[1]) / down > .60, .86, .34) - dim
        h.shape([on(.30, c), on(.70, c + .30 * open_), on(1.05, c + .26 * open_), on(1.05, c - .26 * open_), on(.70, c - .30 * open_)], INNER, LINE, tuft)


def frame(h):
    """A dark line where her hair ends against her face, as on the concept: it keeps the face clear at game size."""
    full = h.pixels[..., 3] > 0
    skin = full & (h.owner == 0)
    near = np.zeros_like(skin)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        near |= np.roll(skin, (dy, dx), (0, 1))
    hair = near & full & (h.owner > 0)
    h.pixels[hair, :3] = (110, 54, 32)
    h.light[hair] = .1


def lock(h, points, widths, tone=0., shine=0., split=0., dark=.30):
    """One broad lock in the flat colours of the concept: gold, a shaded edge away from the light, a darker tip, and one short
    band of light at `shine` of its length."""
    if FLIP:
        points = [(96. - x, y) for x, y in points]
    path, u = curve(points, 90)
    w = np.interp(u, np.linspace(0, 1, len(widths)), widths) / 2
    t = np.gradient(path, axis=0)
    t /= np.hypot(*t.T)[:, None] + 1e-9
    side = np.stack([-t[:, 1], t[:, 0]], 1)
    im = Image.new("L", (W * SUB, H * SUB))
    edge = np.concatenate([path + side * w[:, None], (path - side * w[:, None])[::-1]])
    ImageDraw.Draw(im).polygon([tuple(p * SUB) for p in edge], fill=1)
    mask = np.array(im, bool)
    ys, xs = np.nonzero(mask)
    p = np.stack([h.X[ys, xs], h.Y[ys, xs]], 1)
    k = ((p[:, None] - path[None]) ** 2).sum(-1).argmin(1)
    v = ((p - path[k]) * side[k]).sum(1)
    if side[len(side) // 3] @ np.array([-.56, -.83]) < 0:                  # v grows towards the light
        v = -v
    s, full = u[k], w[k]
    value = np.where(v < -full + .95, .34, np.where(v < -.35 * full, .56, .68))
    value = np.where(s > 1 - dark + .06 * np.sin(5 * v), value - .15, value)
    if shine:
        ring = p[:, 1] - 14.6 - .016 * (p[:, 0] - h.middle[0]) ** 2 - .7 * np.sign(np.sin(2.1 * v + path[0, 0]))
        value = np.where((np.abs(ring) < 1.5) & (v > -.45 * full), .97, value)           # one pale ring round the whole head, stepped from lock to lock
    if split:
        value = np.where((np.abs(v) < .5) & (s > split), .40, value)
    out = np.zeros(mask.shape)
    out[ys, xs] = np.clip(value + tone, .02, .99)
    return h.layer(mask, out, HAIR, LINE, shade=1, rim=False, deep=1.6)


def crown(h, points, dim=0.):
    h.shape(points, HAIR, LINE, lambda x, y: np.where(y < 9 + 0 * x, .60, .66) - dim, rim=False)


FACE = [
    "nsssssssssssn",
    "sfffffffffBBd",
    "sFFFFFFFFBBFd",
    "sFFFFFFFBFFFd",
    "sFLLFFFFFLLFd",
    "LLIPLFFFLPILL",
    "swIPwFFFwPIwd",
    "swiiwFFFwiiwd",
    "sFFFFFFFFFFFd",
    ".sFFmFFFmFFd.",
    ".sfFFmmmFFsd.",
    "..sfFFFFfsd..",
    "...nnnnnnn...",
]
FACE_EAST = [
    "nsssssssss.",
    "sffffffffff",
    "sfFBBFFFFFB",
    "sFFFFBFFBBF",
    "sFFLLFFFLLF",
    "nLLIPLFLPIL",
    "nswIPwFwPIn",
    "nfwiiwFwiin",
    "nffFFFFFFFn",
    "nsfFFmFFFFn",
    ".nsFFFmmFs.",
    "..nsfFFFn..",
    "...nnnnnn..",
]


def south(face=None):
    h = Head((48., 25.))
    P = tracer(48., 332)
    R = lambda p, w, tone=0., **k: lock(h, P(*p), w, tone, **k)
    # behind the face, in shadow: the short ends at her neck
    R([(230, 330), (192, 420), (176, 480), (196, 548)], [8, 8, 5, .5], -.24, shine=0)
    R([(260, 380), (225, 470), (225, 520), (250, 560)], [6, 6, 4, .5], -.30, shine=0)
    R([(430, 330), (470, 420), (486, 480), (466, 548)], [8, 8, 5, .5], -.20, shine=0)
    R([(400, 380), (435, 470), (435, 520), (412, 560)], [6, 6, 4, .5], -.28, shine=0)
    ear(h, *P((146, 34), (134, 262), (268, 160)))
    ear(h, *P((500, 34), (384, 160), (514, 262)), dim=.05)
    crown(h, P((325, 126), (430, 160), (505, 255), (510, 350), (330, 400), (150, 350), (150, 255), (225, 160)), dim=.02)
    h.dots(42, 17, ["............."] * 2 + ["..sfFFFFFffs."] * 2, KEY)
    h.dots(42, 21, face or FACE, KEY)
    # the sides flick out in three steps
    R([(205, 350), (150, 435), (118, 468), (52, 446)], [8, 8.4, 5.6, .5], -.13, shine=0, dark=.5)
    R([(455, 350), (510, 435), (542, 466), (606, 440)], [8, 8.4, 5.6, .5], -.13, shine=0, dark=.5)
    R([(210, 290), (140, 380), (80, 396), (-14, 336)], [8, 9.4, 5.6, .5], -.03, shine=0, dark=.42)
    R([(450, 290), (518, 376), (575, 388), (656, 326)], [8, 9.4, 5.6, .5], -.03, shine=0, dark=.42)
    R([(215, 230), (145, 290), (95, 304), (22, 268)], [7, 7.4, 4, .5], .00, shine=.40)
    R([(445, 230), (510, 290), (548, 302), (612, 264)], [7, 7.4, 4, .5], .00, shine=.40)
    # beside the face
    R([(250, 190), (170, 300), (155, 410), (196, 552)], [6, 7.4, 5.6, .5], .03, shine=.40, split=.55)
    R([(420, 190), (492, 300), (514, 410), (470, 556)], [5, 6.6, 5.4, .5], .02, shine=.38, split=.55)
    # the fringe, parted right of the middle; the long sweep nearly touches her eye
    R([(372, 200), (300, 215), (215, 285), (140, 372)], [5, 8.4, 7, .5], .05, shine=.42, split=.6)
    R([(368, 198), (318, 252), (265, 318), (190, 384)], [4.4, 7.4, 5.4, .5], .07, shine=.40, split=.55)
    R([(368, 205), (346, 255), (314, 310), (262, 366)], [3, 4.6, 3.6, .5], .04, shine=.42)
    R([(392, 194), (458, 226), (506, 290), (542, 372)], [4.4, 6, 4.4, .5], .03, shine=.42)
    frame(h)
    return h.finish()


def south_east(face=None):
    h = Head((49., 24.))
    P = tracer(50., 960)
    R = lambda p, w, tone=0., **k: lock(h, P(*p), w, tone, **k)
    R([(860, 340), (800, 430), (770, 490), (806, 558)], [9, 10, 7, .5], -.24, shine=0)
    R([(900, 380), (870, 470), (868, 520), (900, 570)], [8, 8, 5, .5], -.28, shine=0)
    ear(h, *P((1086, 40), (1000, 165), (1098, 210)), open_=0., dim=.06)
    crown(h, P((945, 118), (1040, 150), (1095, 240), (1080, 340), (940, 400), (800, 350), (790, 250), (850, 152)), dim=.02)
    h.dots(46, 21, face or FACE_EAST, KEY)
    # the back of the bob flicks away behind her
    R([(880, 180), (800, 240), (742, 288), (660, 262)], [7, 8, 5, .5], -.01, shine=.40)
    R([(870, 250), (790, 330), (725, 384), (640, 344)], [8, 9.4, 6, .5], .00, shine=.36, split=.6)
    R([(870, 310), (800, 420), (752, 474), (672, 452)], [8, 8.6, 5, .5], -.09, shine=0)
    ear(h, *P((896, 16), (846, 238), (972, 178)))
    # beside the face
    R([(960, 190), (888, 300), (850, 400), (850, 520)], [6, 9, 8, .5], .01, shine=.38, split=.5)
    R([(970, 190), (890, 300), (868, 420), (896, 556)], [6, 8, 6.4, .5], .05, shine=.40, split=.55)
    R([(1040, 200), (1085, 270), (1096, 350), (1078, 430)], [4, 5, 4, .5], .03, shine=.40)
    # the fringe
    R([(1010, 185), (950, 215), (885, 295), (850, 380)], [5, 8, 6.4, .5], .05, shine=.42)
    R([(1012, 188), (975, 250), (932, 320), (880, 385)], [4.4, 7, 5.2, .5], .07, shine=.40, split=.55)
    R([(1012, 192), (1004, 250), (985, 310), (955, 365)], [3, 4.8, 3.8, .5], .04, shine=.42)
    R([(1014, 188), (1052, 225), (1078, 285), (1110, 340)], [4, 6, 4.8, .5], .06, shine=.42)
    frame(h)
    return h.finish()


def north():
    h = Head((48., 24.))
    P = tracer(48., 1597)
    R = lambda p, w, tone=0., **k: lock(h, P(*p), w, tone, **k)
    h.shape(P((1470, 330), (1724, 330), (1700, 500), (1597, 548), (1494, 500)), HAIR, LINE, lambda x, y: .22 + 0 * x)      # the dark under the locks
    ear(h, *P((1418, 34), (1402, 262), (1530, 160)), open_=0)
    ear(h, *P((1772, 34), (1662, 160), (1790, 262)), open_=0, dim=.05)
    zig = lambda top, *low: P(*[(1597 + x, y) for x, y in ((-165, 235), (-105, 162), (-55, 134), (0, 124), (55, 134), (105, 162), (165, 235), (178, top), *low, (-178, top))])
    ring = lambda x, y: np.abs(y - 14.6 - .016 * (x - 48) ** 2 - .8 * np.sign(np.sin(1.3 * x))) < 1.4
    crown(h, zig(400, (120, 470), (-120, 470)))
    for s, tone in ((-1, .0), (1, -.04)):
        m = lambda *q, s=s: [(1597 + s * x, y) for x, y in q]
        R(m((100, 330), (160, 435), (222, 474), (290, 440)), [7, 8, 5, .5], tone - .10, shine=0)
        R(m((110, 290), (185, 380), (248, 392), (322, 326)), [7, 8, 5.4, .5], tone, shine=0)
        R(m((110, 230), (180, 300), (232, 318), (300, 276)), [6, 7, 4.4, .5], tone, shine=.38)
    # three layers of broad points, each darker than the one above it
    h.shape(zig(430, (176, 500), (150, 480), (98, 560), (52, 510), (4, 580), (-48, 510), (-98, 560), (-150, 480), (-178, 500)), HAIR, LINE, lambda x, y: .32 + 0 * x, smooth=False)
    h.shape(zig(380, (190, 450), (152, 500), (104, 420), (50, 540), (2, 440), (-48, 540), (-102, 420), (-152, 500), (-190, 440)), HAIR, LINE,
            lambda x, y: .47 - .04 * (x > 50), smooth=False, shade=2)
    h.shape(zig(330, (170, 380), (112, 450), (60, 350), (0, 490), (-58, 350), (-112, 450), (-170, 380)), HAIR, LINE,
            lambda x, y: np.where(ring(x, y) & (x < 60), .97, np.where(np.minimum(np.abs(x - 44.4 + .10 * (y - 20)), np.abs(x - 51.6 - .10 * (y - 20))) < (y > 17.5) * .62, .42, .68 - .13 * (x > 57.5))), smooth=False, shade=2)
    return h.finish()


# her eyes shut, for a blow and for when she is beaten
SHUT = FACE[:4] + ["sFFFFFFFFFFFd", "sFFFFFFFFFFFd", "sLFFFFFFFFFLd", "sfLLLFFFLLLfd", "sFFFFFFFFFFFd"] + FACE[9:]
SHUT_EAST = FACE_EAST[:4] + ["sFFFFFFFFFF", "sFFFFFFFFFF", "nsLFFFFFFFF", "nffLLLFFLLL", "nffFFFFFFFn"] + FACE_EAST[9:]
# a blow lands: both eyes squeezed, the mouth open
HURT = FACE[:4] + ["sFFFFFFFFFFFd", "sLLFFFFFFFLLd", "sFFLLFFFLLFFd", "sLLFFFFFFFLLd", "sFFFFFFFFFFFd", ".sFFFmmmFFFd.", ".sfFFMMMFFsd."] + FACE[11:]
HURT_EAST = FACE_EAST[:4] + ["sFFFFFFFFFF", "nLLFFFFFFLL", "nfFLLFFLLFn", "nLLFFFFFFLL", "nffFFFFFFFn", "nsfFFFmmFFn", ".nsFFFMMFs."] + FACE_EAST[11:]


def turned(view):
    """The same view to the other side, drawn anew, so that the light still comes from the upper left."""
    FLIP.append(1)
    try:
        return fox_head.mirrored(view)
    finally:
        FLIP.pop()


VIEWS = {"south": south, "south-east": south_east, "north": north, "south-west": lambda: turned(south_east)}
EYES_SHUT = {"south": lambda: south(SHUT), "south-east": lambda: south_east(SHUT_EAST), "north": north,
             "south-west": lambda: turned(lambda: south_east(SHUT_EAST))}
IN_PAIN = {"south": lambda: south(HURT), "south-east": lambda: south_east(HURT_EAST), "north": north,
           "south-west": lambda: turned(lambda: south_east(HURT_EAST))}
KEEP = {"south": (48, 25), "south-east": (50.5, 25), "south-west": (45.5, 25), "north": (48, 25)}
