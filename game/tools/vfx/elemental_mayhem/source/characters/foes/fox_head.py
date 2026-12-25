"""The Fox Girl's head, drawn once for each view: a swept copper fringe, spiky locks, tall ears and calm blue eyes."""
import math

import numpy as np

from locks import Head

LINE = "45132a"
HAIR = "591824 7a2328 98302a b2422b c8552d da6b34 ea8845 f6aa60"
INNER = "7c3440 a45a5c cc8878 e8b8a0 f6dcc4"
DARK = "2c1220 421a26 5a242a 74302e"
KEY = dict(n="a45c42", d="cc7a56", s="e6a06c", f="f8b484", F="fdc494", L="2a1020", l="74323a", w="f4eef6", v="c4b8d4",
           P="17357c", i="2f86d6", I="58b8f0", b="a85840", m="d8826a", c="f4a07e")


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


def south(face=None):
    h = Head((48., 25.))
    R = lambda p, w, tone=0., **k: h.ribbon(p, w, HAIR, LINE, tone, **k)
    # behind the face, in shadow: one long lock on each side and nothing else
    R([(45, 15), (38, 22), (37, 31), (35.6, 39), (30, 45)], [6, 9, 9, 6.4, .5], -.18, shine=0)
    R([(52, 15), (59, 22), (60, 31), (61.4, 38), (66.4, 43)], [6, 9, 9, 6.4, .5], -.10, shine=0)
    ear(h, (35.0, 2.2), (38.0, 16), (46, 13))
    ear(h, (61.4, 3.2), (50.4, 13), (58.2, 16.6), dim=.05)
    crown(h, [(48, 11.4), (54.4, 13), (58, 18.5), (58, 25), (48, 28), (38, 25), (38, 18.5), (41.6, 13)], dim=.10)
    h.dots(42, 21, face or FACE, KEY)
    # beside the face: a broad curtain that bows out and flicks, longer on her right
    R([(43, 14), (37.4, 20.6), (37.4, 28.4), (35, 35), (27.6, 37.6)], [5, 8.4, 8, 5.4, .5], .00, shine=.40, split=.5)
    R([(55, 14), (60, 20.4), (59.6, 28), (61.4, 34.6), (66.4, 38.6)], [4, 7.4, 7, 4.8, .5], .08, shine=.42, split=.55)
    # the fringe, parted right of the middle: two broad sweeps to the left, one to the right, one short lock on the brow
    R([(52.6, 12), (57.6, 14.6), (61.4, 19.4), (66.6, 18.6)], [5, 7, 5, .5], .04, shine=.45)
    R([(50, 11.6), (43, 12), (37, 15.4), (31, 15.4), (26.4, 11)], [5, 7, 6, 3.6, .5], .02, shine=.36)
    R([(51.6, 12), (44.6, 14.6), (38.4, 20.4), (32.4, 23.2), (25.6, 21)], [5, 8.6, 7.8, 4.6, .5], .04, shine=.42, split=.52)
    R([(52, 12), (50, 16.4), (46, 21), (40.6, 24.6)], [4, 6.6, 5, .5], .07, shine=.44)
    R([(52, 12.2), (54.6, 16), (56, 20.4), (54.8, 24.6)], [3, 4.4, 3.4, .5], .05, shine=.44)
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
    "sfIIFFFFIIfd",
    "scFFFFFFFFcn",
    ".sFFFFFFFFd.",
    ".nfFFmmFFsn.",
    "..ndffffsn..",
]
FACE_EAST = [
    "nsssssssss.",
    "sfffffffffs",
    "sfFFFFFFFFf",
    "sFbbbFFFFFb",
    "sFFFFFFFFFf",
    "sLLLLFFFFLL",
    "nsvPPFFFFPv",
    "nfvPiFFFFPv",
    "nffiIFFFFis",
    "nsfFFFFFFFn",
    ".nsFFFFFFs.",
    "..nsfFFmmn.",
    "....ndffn..",
]

# the same faces with their eyes shut, for a blow and for when she is beaten
SHUT = FACE[:5] + ["sFFFFFFFFFFd", "sLFFFFFFFFLd", "sFLLFFFFLLFd", "sfFFFFFFFFfd"] + FACE[9:]
SHUT_EAST = FACE_EAST[:5] + ["sFFFFFFFFFF", "nsLFFFFFFFF", "nfFLLFFFFLL", "nffFFFFFFFs"] + FACE_EAST[9:]


def south_east(face=None):
    h = Head((49.5, 23.5))
    R = lambda p, w, tone=0., **k: h.ribbon(p, w, HAIR, LINE, tone, **k)
    # behind: one long dark lock down her back, one that flicks out
    R([(46, 13), (39, 20), (36.6, 29), (33, 38), (26, 42.6)], [6, 9.4, 9, 6, .5], -.14, shine=0)
    R([(47, 14), (43, 23), (41.6, 32), (39.6, 41), (35, 48)], [6, 8.4, 8, 5.4, .5], -.20, shine=0)
    R([(53, 13), (57.6, 18), (58, 24), (62, 28)], [4, 5.4, 4, .5], -.10, shine=0)
    ear(h, (57.6, 2.2), (50.6, 13), (56.8, 14.6), dim=.05, open_=.36)
    crown(h, [(49, 10.6), (55, 12.4), (58.2, 18), (57, 24), (48, 28), (40, 26), (38.6, 18.5), (42.4, 12.6)], dim=.10)
    h.dots(46, 20, face or FACE_EAST, KEY)
    ear(h, (38.0, 1.4), (39.6, 15.8), (48, 13))
    R([(45, 12.6), (39, 17.6), (36.6, 24.6), (31.6, 29.6), (24.6, 29.4)], [5, 8, 7, 4.4, .5], -.03, shine=.40, split=.55)
    R([(47.4, 13), (42.4, 19), (42.4, 26.4), (40, 33.4), (33.4, 37.6)], [5, 8.4, 7.8, 5.2, .5], .02, shine=.42, split=.5)
    R([(54, 12), (58.2, 15), (60.6, 19.6), (65, 19)], [4, 6, 4.4, .5], .04, shine=.45)
    R([(50, 11), (43, 11.4), (37, 14.6), (29.4, 12)], [5, 6.8, 5, .5], .02, shine=.38)
    R([(53, 11.4), (46, 13.6), (40, 19), (34, 21.8), (28, 19.6)], [5, 8.2, 7.2, 4.4, .5], .04, shine=.42, split=.52)
    R([(54.6, 11.6), (52.4, 16), (48.6, 20.4), (43.4, 23.8)], [4, 6.6, 5, .5], .06, shine=.44)
    R([(55, 12), (55.6, 15.8), (55, 19.2), (53, 22.4)], [2.6, 3.8, 3, .5], .05, shine=.44)
    h.shade_brow((KEY["F"], KEY["f"], KEY["s"]), KEY["d"])
    return h.finish()


def south_west():
    """The same head to the other side, drawn anew so that the light still comes from the upper left."""
    return mirrored(south_east)


def mirrored(view):
    lock, ribbon, shape, dots, start = Head.lock, Head.ribbon, Head.shape, Head.dots, Head.__init__
    m = lambda P: [(96. - x, y) for x, y in np.asarray(P, float)]
    try:
        Head.__init__ = lambda h, middle, **k: start(h, (96. - middle[0], middle[1]), **k)
        Head.lock = lambda h, p, *a, **k: lock(h, m(p), *a, **k)
        Head.ribbon = lambda h, p, *a, **k: ribbon(h, m(p), *a, **k)
        Head.shape = lambda h, p, ramp, line, light=None, **k: shape(h, m(p), ramp, line, light and (lambda x, y: light(96. - x, y)), **k)
        Head.dots = lambda h, x, y, rows, key: dots(h, 96 - x - max(map(len, rows)), y, [r.ljust(max(map(len, rows)), ".")[::-1] for r in rows], key)
        return view()
    finally:
        Head.lock, Head.ribbon, Head.shape, Head.dots, Head.__init__ = lock, ribbon, shape, dots, start


def north():
    h = Head((48., 24.))
    R = lambda p, w, tone=0., **k: h.ribbon(p, w, HAIR, LINE, tone, **k)
    R([(45, 13), (37.6, 18), (35.4, 26), (30, 32)], [6, 9, 7, .5], -.20, shine=0)
    R([(51, 13), (58.6, 18), (60.6, 26), (66, 31)], [6, 9, 7, .5], -.14, shine=0)
    ear(h, (36.0, 1.6), (39.0, 15), (46.4, 12.8), open_=0, dim=.02)
    ear(h, (60.4, 2.4), (50.0, 12.8), (57.2, 15.4), open_=0, dim=.06)
    crown(h, [(48, 10), (54, 11.8), (58.6, 17), (59, 24), (54, 30), (42, 30), (37, 24), (37.4, 17), (42, 11.8)], dim=.10)
    R([(46.4, 11.4), (39.4, 14.6), (35.4, 20), (30.6, 23), (25.4, 20)], [5, 7.4, 6.4, 4, .5], .00, shine=.36)
    R([(50.4, 11.4), (57.2, 14.6), (60.6, 20), (65.4, 23), (70, 20.4)], [5, 7.4, 6.4, 4, .5], -.02, shine=.36)
    R([(47.4, 11.2), (41.4, 16.4), (39.4, 25), (38, 33), (32, 38.6)], [5, 8.6, 9, 6.4, .5], .02, shine=.34, split=.5)
    R([(49.6, 11.2), (55.4, 16.4), (57, 25), (58, 33), (63.4, 38)], [5, 8.6, 9, 6.4, .5], .00, shine=.34, split=.5)
    R([(48.6, 11), (47.4, 17), (46.6, 26), (48, 35), (45.4, 43)], [5, 8, 9, 6.6, .5], .05, shine=.36, split=.46)
    R([(49, 11), (51.6, 17), (52.8, 26), (52, 34), (55, 41)], [3, 5, 5.4, 4, .5], .03, shine=.38)
    return h.finish(down=30)


VIEWS = {"south": south, "south-east": south_east, "north": north, "south-west": south_west}
EYES_SHUT = {"south": lambda: south(SHUT), "south-east": lambda: south_east(SHUT_EAST), "north": north,
             "south-west": lambda: mirrored(lambda: south_east(SHUT_EAST))}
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
