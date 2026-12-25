"""The Bunny Girl's head, traced from her concept sheet (street kicker): a short white bob with spikes that flick out, two long
ears, the left one bent over, rose-red eyes under dark lashes and a small smile.

Places are pixels of the concept sheet; trace() turns them into pixels of the head drawing. The whole head lies 8 pixels
lower in its drawing than Kiana's, so that the ears fit above it."""
import numpy as np
from PIL import Image, ImageDraw

from locks import SUB, W, H, Head, curve

LINE = "2a2a50"
HAIR = "4c5088 6c72a8 8c92c2 a8aed6 c2c7e6 dadef2 eef0fa ffffff"
INNER = "8e4250 bc6468 de8c84 f2aea0"
KEY = dict(n="7e442e", d="b87650", s="cc8a5c", f="e4a474", F="f2b88a", L="1e1226", w="fff8f4", v="e2ccd2",
           P="7a1030", i="d02c50", I="f4506c", h="ffe0e6", b="6a4244", m="a8503c")
SCALE = .232
CHIN = 172                                                               # the row of the sheet where her chin ends
LOW = 8                                                                  # how much lower than Kiana's her head lies in its drawing
RING = 25.6                                                              # the row of the pale ring of light round her crown
FLIP = []                                                                # not empty while a view is drawn the other way round


def tracer(middle, x0):
    def trace(*points):
        out = [(middle + (x - x0) * SCALE, 33.4 + LOW - (CHIN - y) * SCALE) for x, y in points]
        return [(W - x, y) for x, y in out] if FLIP else out
    return trace


def fill(points, smooth=True):
    p = np.asarray(points, float)
    if smooth:
        from scipy.interpolate import CubicSpline
        q = np.vstack([p, p[:1]])
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
        p = CubicSpline(d, q, bc_type="periodic")(np.linspace(0, d[-1], 200))
    im = Image.new("L", (W * SUB, H * SUB))
    ImageDraw.Draw(im).polygon([tuple(q * SUB) for q in p], fill=1)
    return np.array(im, bool)


def form(h, points, ramp, lit=.80, shaded=.42, edge=1.3, dim=0., smooth=True, shade=0):
    """A flat shape in two tones: lit, and a shaded band along its lower right edge, away from the light."""
    mask = fill(points, smooth)
    k = int(round(edge * SUB))
    inside = np.zeros_like(mask)
    inside[:-k, :-k] = mask[k:, k:]                                      # the shape still reaches further down and right from here
    value = np.where(mask & ~inside, shaded, lit) - dim
    return h.layer(mask, value, ramp, LINE, shade=shade, rim=False)


def upright(h, P, outline, inner=None, dim=0.):
    form(h, P(*outline), HAIR, dim=dim)
    if inner:
        form(h, P(*inner), INNER, lit=.62, shaded=.30, edge=.9)


def bent(h, P, stem, inner, lobe, dim=0.):
    """The ear that folds over: its stem with the pink inside, and over it the lobe that hangs down."""
    form(h, P(*stem), HAIR, lit=.62, shaded=.40, dim=dim)
    if inner:
        form(h, P(*inner), INNER, lit=.40, shaded=.20, edge=.9)
    form(h, P(*lobe), HAIR, dim=dim, shade=1)


def lock(h, points, widths, tone=0., shine=0., split=0., dark=.30):
    """One broad lock in flat tones: white, a lilac edge away from the light, a darker tip, and one short band of the ring of light."""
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
    value = np.where(v < -full + 1.05, .16, np.where(v < -.42 * full, .46, .80))
    value = np.where((s > 1 - dark + .06 * np.sin(5 * v)) & (value > .5), .60, value)
    if shine:
        ring = p[:, 1] - RING - .016 * (p[:, 0] - h.middle[0]) ** 2 - .7 * np.sign(np.sin(2.1 * v + path[0, 0]))
        value = np.where((np.abs(ring) < 1.3) & (v > -.45 * full), .97, value)
    if split:
        value = np.where((np.abs(v + .2 * full) < .55) & (s > split), .40, value)
    out = np.zeros(mask.shape)
    out[ys, xs] = np.clip(value + tone, .02, .99)
    return h.layer(mask, out, HAIR, LINE, shade=1, rim=False, deep=1.8)


def frame(h):
    """A dark line where her hair ends against her face, as on the concept: it keeps the face clear at game size."""
    full = h.pixels[..., 3] > 0
    skin = full & (h.owner == 0)
    near = np.zeros_like(skin)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        near |= np.roll(skin, (dy, dx), (0, 1))
    hair = near & full & (h.owner > 0)
    h.pixels[hair, :3] = (0x4c, 0x4c, 0x84)
    h.light[hair] = .1


FACE = [
    "nsssssssssssn",
    "sfffffffffffd",
    "sFFFFFFFbbbFd",
    "sFFFFFFFFFFFd",
    "sLLLLFFFLLLLd",
    "LwhPwFFFwhPwL",
    "swIPwFFFwIPwd",
    "sviivFFFviivd",
    "sFFFFFFFFFFFd",
    ".sFFmFFFmFFd.",
    ".sfFFmmmFFsd.",
    "..sfFFFFfsd..",
    "...nnnnnnn...",
]
FACE_EAST = [
    "nsssssssss.",
    "sffffffffff",
    "sfFbbbFFbbF",
    "sFFFFFFFFFF",
    "sFLLLLFLLLF",
    "nLwhPwFwhPL",
    "nswIPwFwIPn",
    "nfviivFviin",
    "nffFFFFFFFn",
    "nsfFFmFFFFn",
    ".nsFFFmmFs.",
    "..nsfFFFn..",
    "...nnnnnn..",
]


def dots(h, x, y, rows):
    if FLIP:
        rows, x = [r[::-1] for r in rows], W - x - len(rows[0])
    h.dots(int(round(x)), y, rows, KEY)


def south():
    h = Head((48., 25. + LOW))
    P = tracer(48., 210)
    R = lambda p, w, tone=0., **k: lock(h, P(*p), w, tone, **k)
    # behind the face, in shadow: the short ends at her neck
    R([(180, 120), (162, 145), (160, 160), (170, 176)], [8, 8, 5, .5], -.26)
    R([(192, 130), (180, 155), (182, 168), (190, 180)], [6, 6, 4, .5], -.32)
    R([(240, 120), (258, 145), (260, 160), (250, 176)], [8, 8, 5, .5], -.22)
    R([(228, 130), (240, 155), (238, 168), (230, 180)], [6, 6, 4, .5], -.30)
    upright(h, P, [(182, 98), (164, 70), (161, 42), (168, 20), (180, 9), (191, 19), (197, 46), (196, 75), (193, 98)],
            [(181, 92), (173, 66), (174, 40), (180, 26), (187, 43), (188, 70), (187, 92)])
    bent(h, P, [(212, 96), (216, 68), (224, 46), (236, 34), (250, 40), (245, 60), (240, 80), (236, 96)],
         [(222, 92), (225, 68), (231, 54), (240, 50), (237, 70), (232, 92)],
         [(230, 34), (244, 27), (261, 36), (274, 54), (281, 76), (276, 92), (264, 90), (250, 70), (240, 54), (231, 44)])
    form(h, P((210, 82), (240, 88), (259, 104), (262, 128), (210, 140), (158, 128), (161, 104), (180, 88)), HAIR, lit=.70, shaded=.56)
    dots(h, 42, 17 + LOW, ["............."] * 2 + ["..sfFFFFFffs."] * 2)
    dots(h, 42, 21 + LOW, FACE)
    # the spikes at both sides, from the lowest up
    R([(176, 140), (165, 155), (160, 163), (155, 169)], [7, 7, 4.4, .5], -.22, dark=.5)
    R([(242, 140), (253, 155), (258, 163), (264, 168)], [7, 7, 4.4, .5], -.22, dark=.5)
    R([(176, 128), (160, 143), (149, 151), (133, 154)], [8, 7, 3.6, .5], -.10, dark=.45)
    R([(242, 128), (258, 143), (268, 151), (281, 156)], [8, 7, 3.6, .5], -.12, dark=.45)
    R([(176, 110), (160, 121), (149, 128), (132, 129)], [8, 7.6, 3.8, .5], -.02, dark=.4)
    R([(242, 110), (258, 121), (269, 127), (284, 128)], [8, 7.6, 3.8, .5], -.03, dark=.4)
    R([(180, 100), (164, 103), (153, 105), (140, 103)], [7, 6.4, 3.2, .5], 0., shine=.4)
    R([(238, 100), (254, 103), (265, 105), (277, 104)], [7, 6.4, 3.2, .5], 0., shine=.4)
    # beside the face
    R([(192, 100), (177, 125), (174, 150), (182, 173)], [6, 7.4, 5.6, .5], .02, shine=.4, split=.55)
    R([(232, 100), (247, 125), (249, 150), (242, 173)], [5, 6.6, 5.4, .5], -.10, shine=.4, split=.55)
    # the fringe, parted right of the middle; its long sweep covers her right brow
    R([(217, 95), (197, 103), (174, 122), (153, 141)], [5, 9, 8, .5], .03, shine=.42, split=.35)
    R([(215, 97), (201, 111), (188, 126), (175, 141)], [4.4, 7.4, 5.4, .5], .05, shine=.4, split=.55)
    R([(215, 99), (210, 111), (206, 121), (201, 131)], [3, 4.4, 3.4, .5], .03, shine=.42)
    R([(218, 95), (236, 103), (250, 118), (257, 136)], [4.4, 6.4, 5, .5], -.10, shine=.42, split=.4)
    frame(h)
    return h.finish()


def south_east():
    h = Head((49., 24. + LOW))
    P = tracer(47.2, 585)
    R = lambda p, w, tone=0., **k: lock(h, P(*p), w, tone, **k)
    R([(575, 138), (560, 158), (552, 168), (545, 175)], [9, 9, 6, .5], -.26)
    R([(588, 145), (580, 162), (574, 172), (572, 180)], [8, 8, 5, .5], -.30)
    bent(h, P, [(590, 86), (596, 66), (606, 52), (618, 44), (626, 48), (616, 62), (608, 74), (604, 88)],
         [(598, 84), (604, 66), (612, 56), (619, 54), (611, 68), (606, 84)],
         [(614, 42), (628, 39), (642, 50), (654, 68), (658, 84), (650, 88), (640, 72), (628, 58), (616, 50)], dim=.04)
    form(h, P((585, 84), (615, 92), (630, 110), (628, 135), (590, 150), (550, 140), (540, 115), (555, 94)), HAIR, lit=.70, shaded=.56)
    dots(h, 46, 21 + LOW, FACE_EAST)
    upright(h, P, [(556, 100), (550, 70), (555, 42), (570, 22), (583, 15), (589, 24), (588, 50), (583, 75), (580, 98)],
            [(566, 92), (563, 65), (570, 42), (580, 29), (582, 50), (578, 75), (574, 93)])
    # the back of the bob flicks away behind her
    R([(562, 138), (547, 155), (537, 163), (524, 164)], [8, 8, 5, .5], -.20, dark=.5)
    R([(558, 122), (537, 138), (524, 146), (507, 149)], [8, 8.6, 5.4, .5], -.10, dark=.45)
    R([(558, 108), (537, 118), (522, 123), (503, 122)], [8, 9.4, 6, .5], -.02, shine=.38, split=.6)
    R([(562, 98), (542, 104), (530, 110), (516, 110)], [7, 8, 5, .5], 0., shine=.4)
    # beside the face
    R([(594, 98), (580, 125), (573, 148), (577, 171)], [6, 9, 8, .5], .0, shine=.38, split=.5)
    R([(599, 100), (587, 122), (580, 145), (586, 167)], [6, 8, 6.4, .5], .04, shine=.4, split=.55)
    R([(616, 96), (626, 106), (630, 122), (628, 139)], [4, 5, 4, .5], .02, shine=.4)
    # the fringe
    R([(612, 94), (600, 104), (590, 118), (582, 132)], [5, 8, 6.4, .5], .04, shine=.42, split=.35)
    R([(613, 95), (606, 108), (600, 120), (596, 131)], [4.4, 6.4, 4.8, .5], .06, shine=.4, split=.55)
    R([(614, 95), (619, 106), (621, 116), (620, 126)], [3, 4.4, 3.4, .5], .04, shine=.42)
    frame(h)
    return h.finish()


def north():
    h = Head((48., 24. + LOW))
    P = tracer(48., 950)
    R = lambda p, w, tone=0., **k: lock(h, P(*p), w, tone, **k)
    form(h, P((915, 138), (985, 138), (982, 168), (950, 178), (918, 168)), HAIR, lit=.24, shaded=.24, smooth=False)      # the dark under the locks
    upright(h, P, [(962, 92), (980, 68), (995, 45), (995, 28), (988, 18), (975, 22), (960, 45), (948, 75), (945, 90)], dim=.04)
    bent(h, P, [(938, 88), (938, 60), (930, 42), (915, 36), (908, 45), (920, 60), (922, 88)], None,
         [(925, 36), (910, 35), (898, 48), (890, 65), (892, 80), (902, 84), (910, 70), (916, 55)])
    m = lambda *q: P(*[(950 + x, y) for x, y in q])
    zig = lambda *low: m((-45, 112), (-34, 94), (-17, 86), (0, 83), (17, 86), (34, 94), (45, 112), *low)
    form(h, zig((48, 140), (-48, 140)), HAIR, lit=.80, shaded=.66)
    for s, tone in ((-1, .0), (1, -.04)):
        R([(950 + s * x, y) for x, y in ((26, 125), (44, 140), (54, 148), (63, 152))], [7, 8, 5, .5], tone - .12, dark=.45)
        R([(950 + s * x, y) for x, y in ((28, 108), (46, 122), (56, 130), (66, 132))], [7, 8, 5.4, .5], tone - .02, dark=.4)
        R([(950 + s * x, y) for x, y in ((28, 98), (42, 104), (52, 110), (61, 111))], [6, 7, 4.4, .5], tone, shine=.38)
    # three layers of broad points, each darker than the one above it
    form(h, zig((50, 150), (44, 168), (32, 158), (22, 174), (10, 162), (0, 178), (-10, 162), (-22, 174), (-32, 158), (-44, 168), (-50, 150)),
         HAIR, lit=.36, shaded=.22, smooth=False)
    form(h, zig((52, 136), (40, 156), (28, 142), (14, 162), (0, 146), (-14, 162), (-28, 142), (-40, 156), (-52, 136)),
         HAIR, lit=.56, shaded=.36, smooth=False, shade=2)
    top = fill(zig((46, 124), (30, 146), (16, 128), (0, 154), (-16, 128), (-30, 146), (-46, 124)), smooth=False)
    ring = np.abs(h.Y - RING - .016 * (h.X - 48) ** 2 - .8 * np.sign(np.sin(1.3 * h.X))) < 1.3
    part = np.minimum(np.abs(h.X - 44.6 + .10 * (h.Y - 28)), np.abs(h.X - 51.4 - .10 * (h.Y - 28))) < (h.Y > 27) * .6
    value = np.where(ring & (h.X < 58), .97, np.where(part, .50, .80 - .14 * (h.X > 56.5)))
    h.layer(top, value, HAIR, LINE, shade=2, rim=False)
    return h.finish()


def turned(view):
    """The same view to the other side, drawn anew, so that the light still comes from the upper left."""
    FLIP.append(1)
    try:
        return view()
    finally:
        FLIP.pop()


VIEWS = {"south": south, "south-east": south_east, "north": north, "south-west": lambda: turned(south_east)}
KEEP = {"south": (48, 25 + LOW), "south-east": (49.5, 25 + LOW), "south-west": (46.5, 25 + LOW), "north": (48, 25 + LOW)}

if __name__ == "__main__":
    import sys
    views = [Image.fromarray(v()) for v in VIEWS.values()]
    sheet = Image.new("RGBA", (W * len(views), 60), (92, 80, 120, 255))
    for k, v in enumerate(views):
        sheet.alpha_composite(v.crop((0, 0, W, 60)), (k * W, 0))
    sheet.resize((sheet.width * int(sys.argv[2]), sheet.height * int(sys.argv[2])), 0).save(sys.argv[1])
