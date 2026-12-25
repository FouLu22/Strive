"""The Fox Girl's head, drawn once for each view: a swept copper fringe, spiky locks, tall ears and calm blue eyes."""
import math

import numpy as np

from locks import Head

LINE = "45132a"
HAIR = "591824 7a2328 98302a b2422b c8552d da6b34 ea8845 f6aa60"
INNER = "7c3440 a45a5c cc8878 e8b8a0 f6dcc4"
DARK = "2c1220 421a26 5a242a 74302e"
KEY = dict(n="a45c42", d="cc7a56", s="e6a06c", f="f8b484", F="fdc494", L="2a1020", l="74323a", w="f4eef6", v="c4b8d4",
           P="17357c", i="2f86d6", I="58b8f0", b="b8684a", m="d8826a", c="f4a07e")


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
    # behind the face: layers that flick out past the neck, no two the same
    L([(46, 14), (38.4, 19), (35, 27), (33, 35), (26.6, 40)], [5, 8, 8, 5.4, .5], -.10)
    L([(50, 14), (57.4, 19), (60.4, 27), (62, 35), (68.6, 38.6)], [5, 8, 8, 5.4, .5], -.08)
    L([(45, 16), (40.4, 25), (40, 34), (36.4, 43)], [5, 7.4, 6, .5], -.14)
    L([(53, 16), (58, 25), (58, 34), (61, 42)], [5, 7.4, 6, .5], -.06)
    ear(h, (35.0, 2.2), (38.0, 16), (46, 13))
    ear(h, (61.4, 3.2), (50.4, 13), (58.2, 16.6), dim=.05)
    crown(h, [(48, 11.4), (54.4, 13), (58, 18.5), (58, 25), (48, 28), (38, 25), (38, 18.5), (41.6, 13)])
    h.dots(42, 21, FACE, KEY)
    # locks beside the face: uneven, swept outward, a thin one over each broad one
    L([(42, 15), (37.4, 21), (37.6, 28), (34.4, 34), (27.6, 35.4)], [4, 6.6, 6, 4, .5], -.02)
    L([(42, 17), (39.2, 23), (39.4, 28), (37.6, 33), (34, 37)], [3, 3.6, 3.2, 2.4, .5], .06)
    L([(55, 15), (59.4, 20.4), (59, 27.4), (61.4, 33.6), (67.6, 34.6)], [4, 6.4, 6.2, 4.2, .5], .08)
    # the fringe, parted right of the middle and swept to one side: broad locks, with thin ones between them
    L([(52, 12.6), (57, 15), (60.6, 19), (65.4, 18.4)], [4, 6, 4.2, .5], .04)
    L([(53, 13), (57.6, 17.4), (60, 22.4), (63.6, 24.6)], [3, 4, 3, .5], .00)
    L([(51, 12.5), (54.8, 16.4), (56.6, 20.8), (55.6, 25.4)], [4, 5.8, 4.2, .5], .07)
    L([(47, 12.6), (41.6, 13), (36.4, 15.8), (31, 15), (28.4, 11.8)], [4, 5.4, 4.2, 2.8, .5], .02)
    L([(48, 12.6), (41.2, 14.6), (35.8, 19), (30, 20.6), (25, 17.6)], [4, 6.8, 5.6, 3.4, .5], .02)
    L([(50, 12.5), (44, 15.6), (38.8, 21.6), (33.4, 25.2), (27.4, 24.6)], [4, 7, 6, 3.8, .5], -.01)
    L([(51, 12.4), (48.2, 16.4), (44.4, 21), (39.6, 25.8)], [4, 6.6, 5.4, .5], .05)
    L([(51.4, 12.8), (50.4, 16.8), (48.8, 20.2), (46.4, 23.4)], [2.4, 3, 2.4, .5], .09)
    h.shade_brow((KEY["F"], KEY["f"], KEY["s"]), KEY["d"])
    return h.finish()


FACE = [
    "nsssssssssn",
    "sffffffffffd",
    "sfFFFFFFFFfd",
    "sFbbFFFFbbfd",
    "sFFFFFFFFFfd",
    "sLLLFFFFLLLd",
    "LvPPFFFFPPvL",
    "svPiFFFFPivd",
    "sfiIFFFFiIfd",
    "scFFFFFFFFcn",
    ".sFFFFFFFFd.",
    ".nfFFmmFFsn.",
    "..ndffffsn..",
]
FACE_EAST = [
    "nsssssssss.",
    "sfffffffffs",
    "sfFFFFFFFFf",
    "sFbbbFFFFbb",
    "sFFFFFFFFFf",
    "sLLLLFFFLLs",
    "nsvPPFFFPvn",
    "nfvPiFFFPin",
    "nffiIFFFiIn",
    "nsfFFFFFFFs",
    ".nsFFFFFFFs",
    ".nsfFFmmFn.",
    "...ndfffsn.",
]


def south_east():
    h = Head((49.5, 23.5))
    L = lambda p, w, tone=0., **k: h.lock(p, w, HAIR, LINE, tone, **k)
    L([(48, 12), (40.6, 14.4), (35.6, 20), (32, 27), (25, 31.4)], [5, 8, 7.6, 5, .5], -.03)
    L([(47, 13), (40, 20), (36, 28), (33, 36), (26.6, 41.6)], [5, 8, 8, 5.6, .5], -.07)
    L([(47, 14), (42.4, 23), (40.4, 31), (38, 40), (33.4, 47)], [6, 7.8, 7, 5, .5], -.10)
    L([(53, 13), (57.4, 18), (57.8, 24), (61.4, 27.8)], [4, 5, 3.6, .5], .0)
    ear(h, (57.6, 2.2), (50.6, 13), (56.8, 14.6), dim=.05, open_=.36)
    crown(h, [(49, 10.6), (55, 12.4), (58.2, 18), (57, 24), (48, 28), (40, 26), (38.6, 18.5), (42.4, 12.6)])
    h.dots(46, 20, FACE_EAST, KEY)
    ear(h, (38.0, 1.4), (39.6, 15.8), (48, 13))
    L([(47, 13), (41.6, 18), (41.4, 25), (38.8, 32), (32.6, 36.4)], [4, 7.4, 6.6, 4.6, .5], .01)
    L([(47.6, 15), (44.8, 20), (45.4, 25.4), (43.8, 30), (40, 34)], [3, 3.6, 3.2, 2.4, .5], .06)
    L([(54, 12.4), (57.6, 15.4), (60, 19), (64.2, 18.6)], [4, 5.4, 3.8, .5], .04)
    L([(54, 13), (57.4, 17), (58.8, 21), (61.6, 23.2)], [3, 3.8, 2.8, .5], .00)
    L([(48, 11.6), (42.6, 12), (37, 14.6), (30, 12.4)], [4, 5.4, 4, .5], .02)
    L([(49, 11.6), (42.6, 13.8), (37, 18.4), (29.4, 18.6)], [4, 6.4, 4.8, .5], .02)
    L([(53, 11.8), (47.4, 15), (42, 20.4), (34.8, 23.6)], [4, 7, 5.8, .5], .0)
    L([(54.4, 12), (51.6, 16), (48.6, 20), (44, 24.2)], [4, 6.2, 5, .5], .05)
    L([(54.8, 12.4), (54, 16.2), (52.6, 19.4), (50.4, 22.4)], [2.4, 3, 2.4, .5], .09)
    h.shade_brow((KEY["F"], KEY["f"], KEY["s"]), KEY["d"])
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
    L([(46, 12), (39.4, 15), (35.6, 20), (30.6, 23), (26, 20.6)], [4, 6, 5, 3.2, .5], .00)
    L([(51, 12), (57, 15), (60.4, 20), (65, 23), (69, 21)], [4, 6, 5, 3.2, .5], .00)
    L([(47, 12), (40, 17), (37, 24), (32.6, 31), (26, 32.4)], [4, 7, 6.6, 4.4, .5], .00)
    L([(50, 12), (56.4, 17), (59.4, 24), (63.4, 30), (69, 31)], [4, 7, 6.6, 4.4, .5], .00)
    L([(48, 11.6), (42.8, 17), (40.4, 25), (39.6, 33), (35, 40)], [4, 7.4, 7.6, 5.6, .5], .02)
    L([(49.4, 11.6), (54.4, 17), (56.4, 25), (57, 33), (61, 39)], [4, 7.4, 7.6, 5.6, .5], .00)
    L([(48.6, 11.4), (46.4, 17), (45, 26), (45.4, 34), (42.6, 42)], [4, 6.6, 7, 5, .5], .05)
    L([(48.8, 11.4), (50.8, 17), (51.6, 26), (50.8, 34), (53, 41)], [4, 6, 6.4, 4.8, .5], .03)
    L([(48.6, 11.4), (48.8, 18), (48, 26), (48.6, 32), (47.4, 37)], [2.6, 3.4, 3.4, 2.6, .5], .09)
    return h.finish(down=30)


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
