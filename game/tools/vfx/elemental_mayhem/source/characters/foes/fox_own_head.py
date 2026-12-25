"""The Fox Girl's own head: sleek hair with a straight fringe, long cheek locks with pale tips, amber eyes and a sly smile."""
from locks import Head
import fox_head as old
LINE = "3a0e1c"
HAIR = "561420 7c1f1e a5321c cc4c1c ea6c22 fa8f30 ffa23c ffc266"
KEY = dict(n="a45c42", d="d08462", s="eaaa7c", f="fabf94", F="ffd0a8", L="26101c", l="74323a", w="fff4e8", v="d8b8a8", P="8a2a10", i="e08a18", I="ffd348", b="9c4420", m="b4484a", M="8c2c3c", c="f49a80", r="d03a48", T="ffffff")
FACE = ["nsssssssssn", "sffffffffffd", "sfFFFFFFFFfd", "sFbbFFFFbbfd", "sFFFFFFFFFfd", "rLLLFFFFLLLr", "LwPPFFFFPPwL", "swPiFFFFPiwd", "sfiIFFFFiIfd", "scFFFFFFFFcn", ".sFFFFFFFFd.", ".nfFFmmFFsn.", "..ndffffsn.."]
FACE_EAST = ["nsssssssss.", "sfffffffffs", "sfFFFFFFFFf", "sFbbbFFFFFb", "sFFFFFFFFFf", "rLLLLFFFFLL", "nLwPPFFFFPP", "nfwPiFFFFPi", "nffiIFFFFIs", "nscFFFFFFFn", ".nsFFFFFFs.", "..nsfFFmfn.", "....ndffn.."]



def camellia(h, x, y):
    h.dots(x, y, [".rRr.", "rRGRr", "RGgGR", "rRGRr", ".rRr."], dict(r="8c1c34", R="d63a50", G="f6c850", g="fff0b0"))


def south():
    h = Head((48., 25.)); R = lambda p, w, t=0., **k: h.ribbon(p, w, HAIR, LINE, t, **k)
    # behind: two long locks a side that part and flick
    R([(45, 14), (37.6, 22), (36.4, 33), (33, 42), (24.6, 47)], [6, 8.4, 8, 5.4, .5], -.02, shine=.34, split=.5)
    R([(52, 14), (59.4, 22), (60.6, 33), (64, 41), (72, 45)], [6, 8.4, 8, 5, .5], .02, shine=.34, split=.5)
    old.ear(h, (34.4, 2), (37.6, 16), (46, 13))
    old.ear(h, (62, 2.4), (50.4, 13), (58.6, 16.4), dim=.05)
    old.crown(h, [(48, 11.2), (54.6, 12.8), (58.4, 18.5), (58, 25), (48, 28), (38, 25), (37.6, 18.5), (41.4, 12.8)], dim=.10)
    h.dots(42, 21, FACE, KEY)
    # before the ears: a long S that narrows to one pale point
    R([(42.6, 14), (37.2, 21), (38, 30), (35.4, 39), (37.6, 47), (34, 54)], [5, 7.4, 6.8, 5.4, 3.6, .4], .02, shine=.36, split=.5)
    R([(54, 14), (59.4, 21), (58, 29), (59.6, 37), (57.4, 45), (61, 52)], [5, 7, 6.4, 5, 3.4, .4], .04, shine=.38, split=.5)

    # the fringe: parted left of the middle, one long sweep over her brow
    R([(46, 12), (40.4, 14.6), (35.6, 19.6), (28.6, 20.6)], [5, 7.4, 5.6, .5], .03, shine=.42)
    R([(45.4, 11.8), (43.6, 16), (41.8, 20.6), (38.8, 24.6)], [4, 6, 4.6, .5], .04, shine=.44)
    R([(46, 11.6), (54, 13), (60, 18.6), (67, 20)], [5, 8, 6.4, .5], .03, shine=.40)
    R([(45.6, 11.8), (52, 15), (56, 20.4), (58.4, 26.6)], [5, 8.6, 6.4, .5], .05, shine=.42, split=.52)
    R([(45.6, 12), (47.4, 16.4), (50.4, 20.8), (54, 23.6)], [4, 6.6, 5, .5], .06, shine=.44)
    R([(45.8, 12), (45.8, 16.4), (46.4, 20), (48, 22.6)], [3, 4.4, 3.4, .5], .05, shine=.44)
    h.shade_brow((KEY["F"], KEY["f"], KEY["s"]), KEY["d"])
    camellia(h, 57, 14)
    return h.finish()


def south_east():
    h = Head((49.5, 23.5)); R = lambda p, w, t=0., **k: h.ribbon(p, w, HAIR, LINE, t, **k)
    R([(45, 12.6), (38, 20), (36, 30), (33, 41), (26, 49)], [6, 10, 10, 7.4, .5], -.05, shine=.32, split=.42)
    R([(48, 14), (43, 23), (41.4, 33), (39.6, 44), (34.6, 54)], [6, 8.6, 8.4, 6, .5], -.10, shine=.34, split=.45)
    old.ear(h, (58.2, 2.2), (50.6, 13), (57, 14.8), dim=.05, open_=.36)
    old.crown(h, [(49, 10.6), (55, 12.4), (58.2, 18), (57, 24), (48, 28), (40, 26), (38.4, 18.5), (42.2, 12.6)], dim=.10)
    h.dots(46, 20, FACE_EAST, KEY)
    old.ear(h, (37.2, 1.8), (39.4, 15.8), (48, 13))
    R([(47, 12.8), (42, 19.4), (42.8, 28), (40, 37), (42, 45), (38.4, 52)], [5, 8, 7.4, 5.8, 3.8, .4], .02, shine=.36, split=.48)
    R([(55.6, 13), (58.6, 18), (58, 25), (59.6, 32), (58.4, 38)], [3, 4.4, 3.6, 2.6, .4], .02, shine=.38)
    R([(49, 11), (42.4, 12.8), (38, 17.6), (33, 19.6)], [5, 8, 6, .5], .03, shine=.42)
    R([(49.4, 11.2), (45.6, 15.4), (43.6, 20), (40.6, 24.4)], [4, 7, 5.4, .5], .04, shine=.44, split=.55)
    R([(49.6, 11.2), (55.4, 13.4), (59, 18), (62.8, 20)], [4, 6.6, 5, .5], .04, shine=.42)
    R([(49.4, 11.4), (52, 15.4), (54.6, 19.4), (57, 23)], [4, 6.4, 5, .5], .06, shine=.44)
    R([(49.4, 11.4), (49.6, 15.4), (50.4, 19), (51.8, 21.8)], [3, 4.8, 3.8, .5], .05, shine=.44)
    h.shade_brow((KEY["F"], KEY["f"], KEY["s"]), KEY["d"])
    camellia(h, 40, 16)
    return h.finish()


def north():
    h = Head((48., 24.)); R = lambda p, w, t=0., **k: h.ribbon(p, w, HAIR, LINE, t, **k)
    old.ear(h, (35.2, 1.8), (38.4, 15), (46.4, 12.8), open_=0, dim=.02)
    old.ear(h, (61.2, 2.2), (50, 12.8), (58, 15.4), open_=0, dim=.06)
    old.crown(h, [(48, 9.8), (55, 11.6), (59, 17), (59.4, 26), (54, 32), (42, 32), (36.6, 26), (37, 17), (41, 11.6)], dim=.06)
    R([(44, 12), (37.4, 17), (34, 23), (27, 25)], [5, 7, 5, .5], .0, shine=.4)
    R([(52, 12), (58.8, 17), (62, 23), (69, 24)], [5, 7, 5, .5], .02, shine=.4)
    for a, b, c, d, w, t in ((46, 39, 37.4, 37, 7.4, .0), (50, 57, 58.8, 59, 7.4, -.04), (47, 43, 41.8, 41.4, 7, .04), (49.4, 53.4, 54.6, 55, 7, .0), (48.2, 48.2, 48.2, 48.2, 7.6, .05)):
        R([(a, 10.8), (b, 16), (c, 26), (d, 33), (d + (d - 48) * .12, 39)], [4, w, w + .6, w - 1, .5], t, shine=.30, split=.5)
    return h.finish(down=34)


VIEWS = {"south": south, "south-east": south_east, "north": north, "south-west": lambda: old.mirrored(south_east)}
KEEP = {"south": (48, 25.5), "south-east": (50.5, 24), "south-west": (45.5, 24), "north": (48, 25.5)}
