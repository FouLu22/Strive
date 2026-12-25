"""The Fox Girl's head, drawn once for each view: a swept copper fringe, spiky locks, tall ears and calm blue eyes."""
import math

import numpy as np

from locks import Head

LINE = "35101f"
HAIR = "4c1428 641c2a 7c262a 94322a ab4029 bf5029 d1642e e07c38 ee9a4c"
INNER = "7c3440 a45a5c cc8878 e8b8a0 f6dcc4"
DARK = "2c1220 421a26 5a242a 74302e"
KEY = dict(n="a45c42", d="cc7a56", s="e6a06c", f="f8b484", F="fdc494", L="2a1020", l="74323a", w="f4eef6", v="c8c4e0",
           P="1c3f8e", i="2f86d6", I="78d0f6", b="a8573c", m="d8826a", c="f4a07e")


def ear(h, tip, left, right, open_=.5, dim=0.):
    """A tall ear: fur outside, dark at the very tip, dusky pink inside. open_: how far the inside turns to us, 0 from behind."""
    tip, left, right = (np.array(p, float) for p in (tip, left, right))
    mid = (left + right) / 2
    down = np.linalg.norm(mid - tip)
    axis = (mid - tip) / down
    side = np.sign(tip[0] - mid[0]) or 1

    def light(x, y):
        s = ((x - tip[0]) * axis[0] + (y - tip[1]) * axis[1]) / down
        v = (x - tip[0] - axis[0] * s * down) / 5
        return .60 - dim - .16 * v - .45 * np.clip(s - .55, 0, 1) - .55 * (s < .24)

    puff = lambda p, q, k: (p + q) / 2 + k * (q - p)[::-1] * (1, -1) / np.linalg.norm(q - p)
    h.shape([tip, *([puff(tip, right, .6)]), right, mid + axis * 3, left, puff(tip, left, -.6)], HAIR, LINE, light)
    if open_:
        at = lambda s, t: tip + (left + (right - left) * t - tip) * s
        c = .5 - .10 * side
        h.shape([at(.30, c), at(.62, c + .62 * open_), at(1.1, c + .34), at(1.1, c - .34), at(.62, c - .62 * open_)], INNER, LINE,
                lambda x, y: np.clip(.92 - .9 * ((x - tip[0]) * axis[0] + (y - tip[1]) * axis[1]) / down + .3 - .10 * (x - mid[0]) * -1, .05, .95) - dim)


def crown(h, points, dim=0.):
    h.shape(points, HAIR, LINE, lambda x, y: .44 - dim + .5 * h.ball(), rim=False)


def south():
    h = Head((48., 25.))
    L = lambda p, w, tone=0., **k: h.lock(p, w, HAIR, LINE, tone, **k)
    # behind the face: short layers that flick out past the neck, no two the same
    L([(47, 14), (40, 20), (37.6, 27), (35, 33), (29.6, 35.6)], [5, 8, 7, 4.4, .5], -.06)
    L([(49, 14), (56, 20), (58, 27), (60, 32), (65.6, 33)], [5, 8, 7, 4.4, .5], -.02)
    L([(45, 16), (41, 25), (41.4, 32), (38.6, 38)], [5, 7, 5, .5], -.12)
    L([(52, 16), (56, 25), (55, 32), (58.4, 37.4)], [5, 7, 5, .5], -.08)
    ear(h, (35.0, 2.2), (38.0, 16), (46, 13))
    ear(h, (61.4, 3.2), (50.4, 13), (58.2, 16.6), dim=.05)
    crown(h, [(48, 11.4), (54.4, 13), (58, 18.5), (58, 25), (48, 28), (38, 25), (38, 18.5), (41.6, 13)])
    h.dots(42, 21, FACE, KEY)
    # locks beside the face: uneven, swept outward
    L([(42, 15), (38.2, 21), (39, 27), (36.4, 32), (30.6, 33)], [4, 6.4, 5.4, 3.6, .5], .00)
    L([(54.8, 15), (57.8, 20.4), (56.8, 27), (59, 31.6), (64.4, 31.6)], [4, 5.6, 4.6, 3, .5], .04)
    # the fringe, parted right of the middle and swept to one side
    L([(52, 12.6), (57, 15.6), (60, 20), (64.6, 20.4)], [4, 6, 4, .5], .04)
    L([(51, 12.5), (54.6, 16.4), (55.8, 20.6), (54.4, 25.2)], [4, 5.8, 4.4, .5], .04)
    L([(48, 12.6), (41.6, 14), (36.6, 18), (31.6, 19.6), (27, 17)], [4, 6.4, 5.2, 3.2, .5], .02)
    L([(50, 12.5), (44.4, 15.4), (39.4, 21), (34.4, 24.4), (28.8, 23.6)], [4, 7, 6, 3.8, .5], -.01)
    L([(51, 12.4), (48.2, 16.4), (45, 21), (40.6, 25.8)], [4, 6.4, 5.4, .5], .06)
    return h.finish()


FACE = [
    "nssssssssn",
    "sfffffffffd",
    "sfFFFFFFFfd",
    "sFbbFFFbbfd",
    "sFFFFFFFFfd",
    "sLLLFFFLLLd",
    "LvPPFFFPPvL",
    "svPiFFFPivd",
    "sfiIFFFiIfd",
    "scFFFFFFFcn",
    ".sFFFFFFFd.",
    ".nfFFmmFsn.",
    "..ndfffsn..",
]
FACE_EAST = [
    "nssssssss.",
    "sffffffffs",
    "sfFFFFFFFf",
    "sFFFFFFFFf",
    "sFFbbFFFbb",
    "sLLLLlFFLL",
    "nswPPlFFPw",
    "nfvPifFFiv",
    "nffIIFFFIf",
    "nsfFFFFFFf",
    ".nsFFFFFFs",
    ".nsfFFmmfn",
    "...ndffsn.",
]


def south_east():
    h = Head((49.5, 23.5))
    L = lambda p, w, tone=0., **k: h.lock(p, w, HAIR, LINE, tone, **k)
    L([(48, 12), (41, 15), (36, 21), (31, 26), (24.6, 26.4)], [5, 8, 7, 4.4, .5], -.04)
    L([(47, 13), (40.6, 20), (37, 27), (32, 32), (26, 32.6)], [5, 8, 7, 4.4, .5], -.08)
    L([(47, 14), (43, 23), (41, 30), (36, 36)], [6, 7.4, 5.4, .5], -.12)
    L([(53, 13), (57.4, 18), (57.8, 24), (61.4, 27.4)], [4, 5, 3.6, .5], .0)
    ear(h, (57.6, 2.2), (50.6, 13), (56.8, 14.6), dim=.05, open_=.36)
    crown(h, [(49, 10.6), (55, 12.4), (58.2, 18), (57, 24), (48, 28), (40, 26), (38.6, 18.5), (42.4, 12.6)])
    h.dots(46, 20, FACE_EAST, KEY)
    ear(h, (38.0, 1.4), (39.6, 15.8), (48, 13))
    L([(47, 13), (42, 18), (42.6, 25), (39.6, 30), (33.4, 31)], [4, 7.4, 6.2, 4, .5], .00)
    L([(54, 12.4), (57.6, 15.8), (59.6, 20), (63.4, 20.6)], [4, 5.4, 3.6, .5], .04)
    L([(49, 11.6), (43, 13), (38, 17), (31.6, 16.6)], [4, 6.2, 4.4, .5], .02)
    L([(53, 11.8), (47.6, 14.8), (42.6, 19.6), (36, 22.4)], [4, 7, 5.6, .5], .0)
    L([(54.4, 12), (51.6, 16), (48.6, 20), (44, 24.2)], [4, 6.2, 5, .5], .06)
    return h.finish()


def south_west():
    """The same head to the other side, drawn anew so that the light still comes from the upper left."""
    return mirrored(south_east)


def mirrored(view):
    lock, shape, dots, start = Head.lock, Head.shape, Head.dots, Head.__init__
    m = lambda P: [(96. - x, y) for x, y in np.asarray(P, float)]
    try:
        Head.__init__ = lambda h, middle, **k: start(h, (96. - middle[0], middle[1]), **k)
        Head.lock = lambda h, p, *a, **k: lock(h, m(p), *a, **k)
        Head.shape = lambda h, p, ramp, line, light=None, **k: shape(h, m(p), ramp, line, light and (lambda x, y: light(96. - x, y)), **k)
        Head.dots = lambda h, x, y, rows, key: dots(h, 96 - x - max(map(len, rows)), y, [r.ljust(max(map(len, rows)), ".")[::-1] for r in rows], key)
        return view()
    finally:
        Head.lock, Head.shape, Head.dots, Head.__init__ = lock, shape, dots, start


def north():
    h = Head((48., 24.))
    L = lambda p, w, tone=0., **k: h.lock(p, w, HAIR, LINE, tone, **k)
    L([(45, 13), (38, 18), (35.6, 26), (31, 32)], [5, 8, 6, .5], -.14)
    L([(51, 13), (58, 18), (60.4, 26), (65, 31)], [5, 8, 6, .5], -.16)
    ear(h, (36.0, 1.6), (39.0, 15), (46.4, 12.8), open_=0, dim=.02)
    ear(h, (60.4, 2.4), (50.0, 12.8), (57.2, 15.4), open_=0, dim=.06)
    crown(h, [(48, 10), (54, 11.8), (58.6, 17), (59, 24), (54, 30), (42, 30), (37, 24), (37.4, 17), (42, 11.8)])
    L([(47, 12), (40.6, 16.6), (37.6, 23), (33, 29), (27, 29.4)], [4, 7, 6, 4, .5], .00)
    L([(50, 12), (56, 16.6), (58.8, 23), (62.6, 28), (68, 28.4)], [4, 7, 6, 4, .5], .00)
    L([(48, 11.6), (42.8, 17), (41, 25), (41.4, 33), (39, 40)], [4, 7.4, 7.6, 5.4, .5], .03)
    L([(49.4, 11.6), (54.4, 17), (55.6, 25), (55, 33), (57.4, 39)], [4, 7.4, 7.6, 5.4, .5], .00)
    L([(48.6, 11.4), (48.4, 17), (48, 26), (48.6, 34), (47, 42)], [4, 7, 7.6, 5.6, .5], .06)
    return h.finish(down=28)


VIEWS = {"south": south, "south-east": south_east, "north": north, "south-west": south_west}
KEEP = {"south": (48, 25.5), "south-east": (50.5, 24), "south-west": (45.5, 24), "north": (48, 25.5)}

if __name__ == "__main__":
    import sys

    from PIL import Image
    out = Image.new("RGBA", (64 * len(VIEWS), 50), (92, 80, 120, 255))
    for i, f in enumerate(VIEWS.values()):
        out.alpha_composite(Image.fromarray(f()).crop((16, 0, 80, 50)), (64 * i, 0))
    k = Image.new("RGBA", (64, 50), (92, 80, 120, 255))
    k.alpha_composite(Image.open("../fighter/art/head-south-east.png").convert("RGBA").crop((16, 0, 80, 50)))
    both = Image.new("RGBA", (out.width + 64, 50))
    both.paste(out, (0, 0)), both.paste(k, (out.width, 0))
    both.convert("RGB").resize((both.width * 6, 300), 0).save(sys.argv[1])
