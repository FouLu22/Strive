"""The Moonwell: a stone terrace in a turquoise pool under blossom trees. Everything here is drawn by code.

    python arenas/moonwell.py [output folder]        (from source/, about ten seconds)

960x540 art pixels, two per game unit. The walkable floor is FLOOR; the collision tiles in training_ground.tscn
end there, so scenery that stands on the floor may only overlap its edge.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as nd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "lib"))
from stage import NAMES, Stage, noise  # noqa: E402

FLOOR = (60, 88, 900, 456)      # feet reach y 462
CENTRE = (480, 270)
STAIRS = (384, 544)              # centred on the start and the gate, which stand a little left of the dial
FALLS = [(236, 286), (674, 724)]
TREES = [(74, 60), (886, 58)]
LANTERNS = [(326, 95), (634, 95), (30, 326), (930, 326)]      # never on the floor: nothing there may block a step
FLAMES = [(326, 60, 190), (634, 60, 190), (30, 290, 170), (930, 290, 170)]      # x, y on the floor, radius
MOONSTONES = [(480, 74, 190), (372, 474, 110), (556, 474, 110)]
PROPS = [(264, 410, 15, 78), (664, 410, 15, 78), (384, 442, 14, 48), (544, 442, 14, 48)]    # feet, half width, height
RAYS = [(-330, -180), (-50, 130), (270, 440), (620, 780)]     # x - 0.75 y; moonwell.gd draws the shafts of light there


def bed(s):
    """The bottom of the pool, seen through the water."""
    tone = .3 + .3 * s.noise(60, 2)
    s.put(np.ones_like(s.drawn), "bed", tone, height=0)
    for _ in range(90):
        x, y = s.rng.integers(0, s.w), s.rng.integers(0, s.h)
        if FLOOR[0] < x < FLOOR[2] and FLOOR[1] < y < FLOOR[3]:
            continue
        s.rock(x, y, s.rng.integers(5, 13), s.rng.integers(4, 9), "bed", .55)


def cliff(s):
    """North: a rock face with a shrine in the middle and two waterfalls."""
    top = 9 + 5 * np.sin(s.xx / 47) + 4 * np.sin(s.xx / 19 + 1)
    foot = 66 + 5 * np.sin(s.xx / 31 + 2) + 4 * np.sin(s.xx / 12)
    foot = np.where(np.abs(s.xx - 480) < 118, 90, foot)
    s.boulders((s.yy >= 0) & (s.yy < foot), 21, (1.5, 1.0), "rock", 1, .6, .5)
    s.shade(s.yy < 90, np.where(s.yy < 90, -.0035 * (s.yy - 30), 0))
    s.meadow(s.yy < top, .55)
    for a, b in FALLS:
        w = 3 * np.sin(s.yy / 9)
        m = (s.xx > a + w) & (s.xx < b + w * .5) & (s.yy >= top - 3) & (s.yy < foot + 4)
        s.water[m], s.fall[m], s.height[m], s.nx[m], s.ny[m] = 3, True, .8, 0, .6
        # Stones that stand in front of the sheet of water, so that it falls behind them and breaks.
        for x, y, r in [(a - 6, 74, 15), (b + 5, 76, 17), (a + 13, 78, 8), (b - 15, 80, 7), (a - 2, 34, 8), (b + 1, 44, 9)]:
            s.rock(x, y, r, r * .62, "rock", .45)


def shrine(s):
    """The moon gate in the middle of the cliff."""
    x0, x1 = 384, 576
    s.blockwork((x0, 26, x1, 90), 13, (24, 38), "slab", .5, .75, .9)
    arch = np.hypot((s.xx - 480) / 58, (s.yy - 66) / 58)
    s.put((arch < 1.0) & (s.yy < 88), "slab", .74 - .2 * (s.yy / 88), -.2, .3, .9)
    s.put((arch < .97) & (arch > .93) & (s.yy < 88), "slab", .2, 0, .3, .9)
    seg = np.abs(((np.degrees(np.arctan2(s.yy - 66, s.xx - 480)) + 360) % 18) - 9) > 8.2
    s.put((arch < 1.0) & (arch > .8) & seg & (s.yy < 88), "slab", .22, 0, .3, .9)
    s.put((arch < .80) & (s.yy < 88), "gold", np.clip(.72 - .4 * (s.xx - 430) / 100, .2, .9), -.3, .2, .9)
    s.put((arch < .76) & (s.yy < 88), "inlay", .1 + .3 * (s.yy / 88), 0, .4, .8)
    # The moon: a crescent that glows, inside a ring of stars.
    disc, bite = np.hypot(s.xx - 480, s.yy - 54) < 24, np.hypot(s.xx - 489, s.yy - 48) < 20
    s.put(disc, "inlay", .32, 0, .3, .8)
    s.put(disc & ~bite, "gem", np.clip(.95 - .012 * (s.xx - 456), 0, 1), 0, .2, .8, glow=1)
    for x, y, r in [(490, 46, 4), (498, 58, 2), (446, 40, 2), (514, 40, 2), (444, 66, 2), (516, 66, 2)]:
        star = np.abs(s.xx - x) + np.abs(s.yy - y) <= r
        s.put(star & ((np.abs(s.xx - x) < 1) | (np.abs(s.yy - y) < 1) | (r < 3)), "gem", .95, 0, 0, .8, glow=1)
    for side in (-1, 1):
        cx = 480 + side * 82
        pillar(s, cx, 92, 30, 74)
    s.put((s.yy >= 88) & (s.yy < 95) & (np.abs(s.xx - 480) < 100), "slab", .78, 0, -.4, .3)
    s.put((s.yy >= 95) & (s.yy < 99) & (np.abs(s.xx - 480) < 100), "slab", .3, 0, .8, .3)


def pillar(s, cx, foot, w, tall, banded=True):
    u = (s.xx - cx) / (w / 2)
    m = (np.abs(u) < 1) & (s.yy > foot - tall) & (s.yy <= foot)
    s.put(m, "slab", np.clip(.62 - .3 * u, .12, .8), u * .8, .3, .9)
    s.put(m & (np.abs(u) > .9), "slab", .05, u * .8, .3, .9)
    for y, t in [(foot - tall, 8), (foot - 9, 9)]:
        cap = (np.abs(s.xx - cx) < w / 2 + 4) & (s.yy > y - 2) & (s.yy <= y + t)
        s.put(cap, "slab", np.clip(.7 - .25 * u, .2, .9), u * .6, .2, .95)
        s.put(cap & (s.yy < y + 1), "slab", .93, 0, -.6, .95)
        s.put(cap & (s.yy > y + t - 2), "slab", .1, 0, .8, .95)
    if banded:
        y = foot - tall // 2
        s.put(m & (np.abs(s.yy - y) < 7), "gold", np.clip(.62 - .35 * u, .1, .9), u * .8, .2, .9)
        s.put(m & (np.abs(s.yy - y) < 5), "inlay", np.clip(.5 - .3 * u, .1, .8), u * .8, .2, .9)
        gem = np.abs(s.xx - cx) + np.abs(s.yy - y) * .8 < 4.5
        s.put(gem, "gem", np.clip(.7 - .1 * (s.xx - cx) - .06 * (s.yy - y), .2, 1), 0, 0, .9, glow=.67)


def terrace(s):
    x0, y0, x1, y1 = FLOOR
    s.slabs((x0, y0 + 8, x1, y1))
    s.cracks(FLOOR, 26)
    # The rim: a raised kerb all around, bright on top, so the edge of the floor is always clear.
    for box in [(x0 - 8, y0 + 2, x1 + 8, y0 + 12), (x0 - 8, y1 - 8, x1 + 8, y1 + 6)]:
        kerb(s, box, True)
    for box in [(x0 - 8, y0 + 2, x0 + 6, y1 + 6), (x1 - 6, y0 + 2, x1 + 8, y1 + 6)]:
        kerb(s, box, False)
    s.blockwork((x0 - 8, y1 + 6, x1 + 8, y1 + 36), 12, (22, 40), "slab", .4)
    wall = (s.yy >= y1 + 6) & (s.yy < y1 + 11) & (s.xx > x0 - 8) & (s.xx < x1 + 8)
    s.shade(wall, -.16)
    # A band of tiles along the front wall.
    for x in range(x0 + 12, x1 - 10, 38):
        if STAIRS[0] - 40 < x < STAIRS[1] + 22:
            continue
        d = np.abs(s.xx - x) + np.abs(s.yy - (y1 + 20)) * 1.3
        s.put(d < 9, "gold", np.where(s.xx + s.yy < x + y1 + 20, .7, .42), 0, .7, .5)
        s.put(d < 6.5, "inlay", np.where(s.xx + s.yy < x + y1 + 20, .7, .4), 0, .7, .5)


def kerb(s, box, flat):
    x0, y0, x1, y1 = box
    m = (s.xx >= x0) & (s.xx < x1) & (s.yy >= y0) & (s.yy < y1)
    s.put(m, "slab", .8, 0, -.1, .15)
    along, start, end = (s.xx, x0, x1) if flat else (s.yy, y0, y1)
    pos = start
    while pos < end:
        size = int(s.rng.integers(26, 44))
        part = m & (along >= pos) & (along < pos + size)
        s.shade(part, s.rng.uniform(-.09, .05))
        s.put(m & (along >= pos) & (along < pos + 1), "slab", .24, 0, 0, .15)
        s.put(m & (along >= pos + 1) & (along < pos + 2), "slab", .95, -.4, -.4, .15)
        pos += size
    s.put(m & ((s.yy == y0) | (s.xx == x0)), "slab", .97, -.4, -.5, .15)
    s.put(m & ((s.yy == y1 - 1) | (s.xx == x1 - 1)), "slab", .2, .4, .6, .15)


def medallion(s):
    """The moon dial: thin inlaid lines. Its channels glow and take the colour of the last spell."""
    cx, cy = CENTRE
    dx, dy = s.xx - cx, (s.yy - cy) / .82
    r, a = np.hypot(dx, dy), np.degrees(np.arctan2(dy, dx))
    keep = s.mat == NAMES.index("slab")
    lines = s.tone < .4
    ring = lambda lo, hi: keep & (r >= lo) & (r < hi)
    s.shade(ring(0, 148), .035)
    s.put(ring(134, 148) & ~lines, "inlay", .36 + .1 * (np.floor((a + 360) / 15) % 2), 0, 0)
    for lo in (131, 147):
        s.put(ring(lo, lo + 3), "gold", np.where(dx + dy < 0, .5, .36), 0, 0)
    tick = np.abs(((a + 360) % 15) - 7.5) > 7.5 - 60 / np.maximum(r, 1)
    s.put(ring(134, 147) & tick, "gold", .36)
    # Eight points, the long ones split into a light and a dark half.
    for k in range(8):
        ang = np.radians(k * 45)
        along, across = dx * np.cos(ang) + dy * np.sin(ang), -dx * np.sin(ang) + dy * np.cos(ang)
        long = 126 if k % 2 == 0 else 84
        wide = 15 if k % 2 == 0 else 11
        w = np.where(along < 34, wide * along / 34, wide * (long - along) / (long - 34))
        m = keep & (along > 0) & (along < long) & (np.abs(across) < w)
        light = (across * np.cos(ang - 2.3) > 0) if k % 2 == 0 else (across > 0)
        s.put(m & ~lines, "inlay", np.where(light, .55, .38))
        s.put(m & (np.abs(across) > w - 1.6), "gold", .36)
    for lo, hi, mat, t in [(0, 44, "gold", .36), (0, 41, "slab", .62), (30, 32, "gold", .4)]:
        s.put((r >= lo) & (r < hi), mat, t)
    moon = (np.hypot(dx, dy) < 26) & ~(np.hypot(dx - 9, dy + 5) < 21)
    s.put(np.hypot(dx, dy) < 28, "inlay", .3)
    s.put(moon, "gem", .62, glow=.67)
    # Glowing channel between the rings, broken where the stone has worn.
    worn = s.noise(30, 2)
    s.put(((r >= 139.5) & (r < 141.8)) & (worn > .3) & ~tick, "gem", .6, glow=.67)
    for k in range(8):
        ang = np.radians(k * 45 + 22.5)
        px, py = cx + np.cos(ang) * 108, cy + np.sin(ang) * 108 * .82
        d = np.abs(s.xx - px) + np.abs(s.yy - py) * 1.2
        s.put(d < 7, "gold", .5)
        s.put(d < 4.6, "gem", .55, glow=.67)


def stairs(s):
    x0, x1 = STAIRS
    y = FLOOR[3] + 4
    for i in range(7):
        h = 13
        m = (s.xx >= x0) & (s.xx < x1) & (s.yy >= y) & (s.yy < y + h)
        s.put(m & (s.yy < y + 8), "slab", .82 - .05 * i, 0, -.2, .1)
        s.put(m & (s.yy < y + 1), "slab", .97, 0, -.5, .1)
        s.put(m & (s.yy >= y + 8), "slab", .3 - .02 * i, 0, .8, .1)
        for x in range(x0 + 20 + 17 * (i % 2), x1, 38):
            s.put(m & (s.xx == x), "slab", .22)
        y += h
    for cx in (x0 - 12, x1 + 12):
        pillar(s, cx, 526, 30, 42)
        orb(s, cx, 474)
    gate(s, x0 + 2, x1 - 2, 486)


def gate(s, x0, x1, foot):
    """A low closed gate across the stairs: nobody leaves this way, and it has to look like it."""
    mid = (x0 + x1) / 2
    x = s.xx - mid
    span = (s.xx >= x0) & (s.xx < x1)
    rails = span & ((np.abs(s.yy - foot + 20) < 2.5) | (np.abs(s.yy - foot + 5) < 2.5))
    bars = span & (np.abs((np.abs(x) % 20) - 10) < 2) & (s.yy > foot - 25) & (s.yy <= foot)
    disc = np.hypot(x, s.yy - foot + 13)
    s.put(nd.binary_dilation(rails | bars, iterations=1) | (disc < 16), "ink", .3, 0, 0, .5)
    s.put(bars, "gold", np.where((x % 20) < 10, .5, .25), 0, .3, .5)
    s.put(rails, "gold", np.where((s.yy - foot + 22) % 15 < 1.5, .6, .3), 0, .1, .5)
    s.put(disc < 14.5, "gold", np.where(x + s.yy - foot + 13 < 0, .78, .42), 0, .2, .5)
    s.put(disc < 11.5, "inlay", .2, 0, .3, .5)
    s.put((disc < 9) & ~(np.hypot(x - 4, s.yy - foot + 16) < 7.5), "gem", .8, 0, 0, .5, glow=.67)


def orb(s, cx, cy):
    """A moonstone on a gold cup: the light by the stairs."""
    s.put((np.abs(s.xx - cx) < 10 - (s.yy - cy - 8) * .5) & (s.yy > cy + 6) & (s.yy < cy + 13), "gold", np.clip(.7 - .06 * (s.xx - cx), .1, .95), 0, .3, .9)
    d = np.hypot(s.xx - cx, s.yy - cy)
    s.put(d < 11.5, "ink", .5, 0, 0, .9)
    s.put(d < 10.5, "gem", np.clip(.68 - .035 * (s.xx - cx) - .045 * (s.yy - cy), .2, 1), 0, 0, .9, glow=1)


def lantern(s, cx, foot):
    """A stone lantern with a warm flame."""
    base = lambda w, y0, y1: (np.abs(s.xx - cx) < w) & (s.yy > foot - y1) & (s.yy <= foot - y0)
    shape = base(17, 0, 7) | base(13, 7, 11) | base(7, 11, 34) | base(15, 34, 39) | base(13, 39, 60) | base(19, 60, 65)
    roof = (s.yy > foot - 78) & (s.yy <= foot - 63) & (np.abs(s.xx - cx) < (s.yy - foot + 80) * 1.35)
    s.put(nd.binary_dilation(shape | roof), "ink", .3, 0, 0, .8)
    u = (s.xx - cx) / 17
    s.put(shape, "slab", np.clip(.58 - .28 * u, .1, .9), u * .7, .4, .8)
    for w, y in [(17, 7), (15, 39), (13, 11)]:
        s.put(base(w, y - 2, y), "slab", .92, -.2, -.6, .8)
    s.put(roof, "slab", np.clip(.6 - .5 * u, .15, .95), u * .8, -.2, .8)
    s.put(roof & (((s.xx - cx) * 1.0) % 7 < 1), "slab", .25, u, 0, .8)
    s.put(base(19, 62, 65), "gold", np.clip(.66 - .3 * u, .1, .9), u * .5, .3, .8)
    s.put((np.abs(s.xx - cx) + np.abs(s.yy - foot + 79) < 5), "gold", np.clip(.7 - .1 * (s.xx - cx), .1, .95), 0, 0, .8)
    pane = base(10, 41, 58)
    s.put(pane, "gold", .1, 0, .3, .8)
    d = np.hypot((s.xx - cx) / 8.5, (s.yy - foot + 48) / 10)
    s.put(pane & (d < 1.1), "gold", np.clip(1.06 - d * .55, .3, 1), 0, 0, .8, glow=1)
    s.put(pane & (np.abs(np.abs(s.xx - cx) - 4) < 1), "ink", .3, 0, 0, .8)
    s.put(base(10, 49, 50), "ink", .3, 0, 0, .8)


def banks(s):
    """Rocks and islets in the pool, east, west and south."""
    for x, y, rx, ry in [(14, 236, 24, 22), (34, 254, 13, 11), (6, 412, 22, 20), (30, 330, 25, 10), (946, 224, 23, 24), (924, 246, 12, 11), (956, 408, 24, 21), (930, 330, 25, 10),
                         (150, 528, 20, 14), (262, 536, 27, 16), (706, 534, 24, 15), (820, 526, 19, 13), (330, 512, 11, 8), (636, 514, 12, 9)]:
        s.rock(x, y, rx, ry, "rock", .52)
        s.meadow(s.drawn & (np.hypot((s.xx - x) / rx, (s.yy - (y - 1.55 * ry)) / (ry * .42)) < .85), .6)


def lilies(s):
    for x, y, r in [(26, 196, 8), (40, 208, 6), (12, 362, 9), (36, 374, 6), (936, 190, 8), (920, 362, 8), (944, 374, 6), (196, 510, 8),
                    (212, 520, 6), (302, 500, 7), (664, 498, 7), (756, 514, 9), (778, 504, 6), (110, 506, 7), (872, 504, 7)]:
        dx, dy = s.xx - x, (s.yy - y) / .6
        d = np.hypot(dx, dy)
        notch = np.abs(np.degrees(np.arctan2(dy, dx)) + 50) < 17
        s.put((np.hypot(dx, dy - 2.4) < r) & ~notch, "leaf", .12, height=.02)
        s.put((d < r) & ~notch, "leaf", np.where(d > r - 1.7, .78, .56 - .02 * dx), 0, 0, .02)
        if r > 7:
            for ox, oy, t in [(-2, -2, .75), (2, -2, .6), (0, -4, .9), (-1, -1, .5), (1, -1, .5), (0, -2, .98), (-3, -3, .8), (3, -3, .7), (0, -3, .95)]:
                s.mat[y + oy, x + ox], s.tone[y + oy, x + ox] = NAMES.index("bloom"), t


def growth(s):
    """Grass creeping over the paving from the edges. The middle of the floor stays clear."""
    x0, y0, x1, y1 = FLOOR
    n = s.noise(44, 3)
    side = np.minimum(s.xx - x0, x1 - s.xx)
    level = np.minimum(np.minimum(side, (s.yy - y0) * 1.3), (y1 - s.yy) * 1.3)
    corner = np.minimum(side + (s.yy - y0) * 1.1, side + (y1 - s.yy) * 1.1)
    reach = 40 * n ** 1.6 + 58 * np.clip(n - .35, 0, 1) * (corner < 190)
    inside = (s.xx > x0 + 5) & (s.xx < x1 - 5) & (s.yy > y0 + 11) & (s.yy < y1 - 7)
    slab = s.mat == NAMES.index("slab")
    path = np.abs(s.xx - 480) < 116
    mask = inside & slab & (level < reach) & ~path & (s.height < .3)
    mask = nd.binary_opening(mask, iterations=2)
    s.shade(nd.binary_dilation(mask, iterations=2) & ~mask & slab & (s.height < .3), -.16)
    s.meadow(mask, .58)
    # Moss that follows the joints further in.
    joint = inside & slab & (s.tone < .4) & (s.height < .1) & (level < 80) & (s.noise(26, 2) > .6)
    s.put(nd.binary_dilation(joint, iterations=2) & slab & inside & (s.height < .1) & (s.noise(5, 1) > .35), "grass", .46, sway=0)
    ys, xs = np.nonzero(nd.binary_erosion(mask, iterations=3))
    for i in s.rng.permutation(len(ys))[:120]:
        s.flower(int(xs[i]), int(ys[i]), "bloom" if i % 3 else "gold")
    return mask


def ferns(s, spots):
    for x, y, r in spots:
        s.foliage([(x - r * .5, y - r * .45, r * .62, r * .5), (x + r * .55, y - r * .4, r * .6, r * .48), (x, y - r * .75, r * .72, r * .6)],
                  "leaf", "tuft" if r < 14 else "leaf", .085, .4, .5, .52)


def vines(s):
    for x in list(range(312, 380, 13)) + list(range(586, 660, 12)) + [20, 190, 212, 300, 742, 768, 800]:
        y, end = 10, int(s.rng.integers(26, 62))
        while y < end:
            x2 = int(x + 2 * np.sin(y / 5 + x))
            shape = np.array([[1, 1, 0], [1, 1, 1], [0, 1, 1]], bool)[:, ::int(s.rng.choice([-1, 1]))]
            s._stamp(shape, x2, y, "leaf", s.rng.uniform(.4, .8), 0, 0, .9, .3, 0)
            y += 3


def tree(s, x, y, flip):
    """The trunk stands on its own islet by the corner of the terrace and leans in under its crown."""
    root = (x - 48 * flip, y + 88)
    s.rock(root[0], root[1] + 14, 30, 13, "rock", .5)
    s.meadow(np.hypot((s.xx - root[0]) / 28, (s.yy - root[1] + 2) / 8) < 1, .6)
    limbs = [((root[0], root[1]), (x - 40 * flip, y + 40), (x - 2 * flip, y - 6), 13, 6),
             ((x - 36 * flip, y + 42), (x - 44 * flip, y + 10), (x - 56 * flip, y - 10), 8, 4)]
    limbs += [((root[0], root[1] - 8), (root[0] + k * 9, root[1] - 2), (root[0] + k * 21, root[1] + 5 + abs(k)), 6, 1.6) for k in (-1, .2, 1)]
    for a, b, c, r0, r1 in limbs:
        for t in np.linspace(0, 1, 60):
            px, py = [(1 - t) ** 2 * a[i] + 2 * t * (1 - t) * b[i] + t * t * c[i] for i in (0, 1)]
            r = r0 + (r1 - r0) * t ** .7
            d = np.hypot(s.xx - px, s.yy - py)
            u, v = (s.xx - px) / r, (s.yy - py) / r
            s.put((d < r + 1.2) & (s.mat != NAMES.index("wood")), "ink", .3, 0, 0, 1)
            grain = .13 * (np.sin(s.xx * .95 - (s.yy + flip * s.xx) * .22) > .35)
            s.put(d < r, "wood", np.clip(.6 - .3 * u - .1 * v - grain, .1, .95), u * .8, .1, 1)


def crown(s, x, y, flip):
    """Blossom that hangs over the edge of the floor, in front of everyone."""
    f = flip
    back = [(x - 40 * f, y - 32, 52, 36), (x + 22 * f, y - 42, 46, 30), (x + 64 * f, y - 40, 34, 24)]
    front = [(x - 52 * f, y - 4, 40, 27), (x - 8 * f, y - 14, 42, 28), (x + 36 * f, y - 20, 36, 24), (x + 80 * f, y - 28, 26, 18),
             (x - 64 * f, y + 18, 32, 24), (x - 40 * f, y + 10, 22, 16)]
    s.foliage(back, "bloom", "bloom", .075, 1, .5, .42, .05)
    s.foliage(front, "bloom", "bloom", .085, 1, .8, .56, .1)
    for i in range(26):       # hanging sprays
        px = x + f * s.rng.uniform(-80, 92)
        py = y - 6 + s.rng.uniform(-12, 14) - .2 * abs(px - x)
        for k in range(int(s.rng.integers(3, 8))):
            shape = np.array([[1, 1], [1, 1]], bool) if k < 4 else np.array([[1], [1]], bool)
            s._stamp(shape, int(px + np.sin(k)), int(py + k * 4), "bloom", .8 - .06 * k, 0, 0, 1, 1, 0)


def sunlight(s):
    """Where late sun reaches the terrace: broad pools between the shadows of the crowns."""
    skew = s.xx - s.yy * .75        # the light comes from the upper left, as on every sprite
    gaps = np.zeros_like(s.sun)
    leaf = noise(s.sun.shape, (13, 17), s.rng, 2)
    for a, b in RAYS:
        d = np.minimum(skew - a, b - skew) + (leaf - .5) * 74
        gaps = np.maximum(gaps, np.clip(d / 26, 0, 1))
    s.sun = np.round(gaps * 3) / 3
    s.sun[s.height > .25] = np.maximum(s.sun, .67)[s.height > .25]


def prop_shadows(s):
    """The posts and stones never move, so their shadows are drawn. moonwell.gd places the props themselves."""
    for x, y, half, tall in PROPS:
        dx, dy = s.xx - x, (s.yy - y) * 1.35
        along, across = dx * .89 + dy * .45, np.abs(dy * .89 - dx * .45)
        m = (along > -2) & (along < tall * .75) & (across < half * (1 - .35 * np.clip(along / (tall * .75), 0, 1)))
        m |= np.hypot(dx / (half * 1.25), (s.yy - y) / (half * .62)) < 1
        s.sun[m & (s.height < .3)] = 0


def lamplight(s, folder):
    """The light of lamps that never move, in eight steps that follow the relief. The game only makes it flicker."""
    out = []
    size = np.sqrt((s.nx * 1.2) ** 2 + (s.ny * 1.2) ** 2 + .55 ** 2)
    grain = (s.rng.random(s.sun.shape) - .5) * .06
    for lamps, high in ((FLAMES, 40), (MOONSTONES, 34)):
        sum_ = np.zeros_like(s.sun)
        for x, y, reach in lamps:
            dx, dy, dz = x - s.xx, (y - s.yy) * 1.35, high - s.height * 24
            t = np.clip(1 - np.hypot(dx, dy) / reach + grain, 0, 1)
            facing = (dx * s.nx * 1.2 + dy * s.ny * 1.2 + dz * .55) / (size * np.sqrt(dx ** 2 + dy ** 2 + dz ** 2))
            sum_ += np.floor(t * t * (3 - 2 * t) * 8 + .6) / 8 * (.62 + .88 * np.clip(facing, 0, 1))
        out.append(np.clip(np.round(sum_ / 1.5 * 10), 0, 10) * 25)
    Image.fromarray(np.dstack(out + [np.zeros_like(s.sun)]).astype(np.uint8)).save(Path(folder) / "lamplight.png")


def training_post():
    """The practice dummy: a straw figure on a post, with a moon target. Its feet are 5 px above the lower edge."""
    s = Stage(68, 88, 5)
    s.drawn[:] = False
    x, y = s.xx - 34, s.yy
    ball = lambda cx, cy, rx, ry: np.hypot((s.xx - cx) / rx, (y - cy) / ry) < 1
    box = lambda w, a, b: (np.abs(x) < w) & (y >= a) & (y < b)
    arms = (np.abs(x) < 31) & (np.abs(y - 36 - .05 * np.abs(x)) < 3)
    whole = [box(3.5, 50, 82), arms, ball(34, 45, 15, 17), ball(34, 20, 10.5, 11)]
    s.put(nd.binary_dilation(np.any(whole, 0)), "ink", .4)
    s.put(whole[0], "wood", np.clip(.55 - .12 * x, .1, .95))
    s.put(whole[1], "wood", np.clip(.8 - .16 * (y - 34), .1, .95))
    straw = s.noise((7, 2), 1)
    for part, cx, cy, r in [(whole[2], 34, 45, 16), (whole[3], 34, 20, 11)]:
        s.put(part, "wood", np.clip(.74 - .3 * (s.xx - cx) / r - .28 * (y - cy) / r + .22 * (straw - .5), .2, 1))
    for cy in (31, 57):
        s.put(whole[2] & (np.abs(y - cy) < 2), "bloom", np.clip(.42 - .02 * x, .1, .8))
    for r, name, t in [(11, "ink", .5), (10, "slab", .85), (8, "inlay", .4), (4.6, "slab", .92), (2.4, "gem", .7)]:
        s.put(np.hypot(x, y - 45) < r, name, t)
    s.put((np.hypot(x, y - 45) < 8) & (np.hypot(x, y - 45) > 4.6) & (x + y < 41), "inlay", .66)
    for side in (-1, 1):         # straw hands, blue rags and two stitched eyes
        for k in range(-2, 3):
            s.put((np.abs(x - side * (29 + np.abs(k) * -.6)) < 3) & (np.abs(y - 38 - k * 1.4) < .8), "gold", .62 + .06 * k)
        s.put((np.abs(x - side * 21) < 4) & (y > 32) & (y < 45 - np.abs(x - side * 21) + 2 * (s.xx % 2)), "inlay", np.where(x < side * 21, .5, .3))
        s.put((np.abs(x - side * 4) < 1.2) & (np.abs(y - 21) < 2), "ink", 0)
    hood = ball(34, 17, 12.5, 11) & (y < 17 + .05 * x * x)
    s.put(nd.binary_dilation(hood) & (y < 24), "ink", .3)
    s.put(hood, "inlay", np.clip(.5 - .035 * x - .03 * (y - 14), .15, .85))
    s.put(hood & (np.abs(y - 15 - .05 * x * x) < 1.2), "gold", .66)
    for k in range(14):
        s.blade(int(34 + s.rng.integers(-13, 14)), 84, int(s.rng.integers(4, 9)), s.rng.uniform(.4, .8))
    return s


def sign(foes=False):
    """A small standing stone: a glowing moon for the controls, three claw marks for the enemies."""
    s = Stage(40, 58, 9)
    s.drawn[:] = False
    x, y = s.xx - 20, s.yy
    slab = (np.abs(x) < 15) & (y > 8) & (y < 50) & (np.hypot(x / 15, (y - 22) / 15) < 1.02 + 9 * (y > 22))
    foot = (np.abs(x) < 18) & (y >= 47) & (y < 54)
    s.put(nd.binary_dilation(slab | foot), "ink", .4)
    s.put(slab, "slab", np.clip(.62 - .014 * x - .004 * (y - 20), .1, .9))
    s.put(slab & ~nd.shift(slab, (2, 2), order=0), "slab", .95)
    s.put(slab & ~nd.shift(slab, (-2, -2), order=0), "slab", .3)
    s.put(foot, "slab", np.where(y < 49, .92, .48 - .008 * x))
    s.put((np.abs(x) < 10) & (np.abs(y - 41) < 1), "gold", .55)
    for row, w in [(33, 8), (36.5, 6)]:
        s.put((np.abs(x) < w) & (np.abs(y - row) < .8) & (s.xx % 5 > 0), "slab", .3)
    s.put(np.hypot(x, y - 21) < 8.4, "gold", np.where(x + y < 21, .75, .45))
    s.put(np.hypot(x, y - 21) < 7, "inlay", .25)
    if foes:
        claws = np.any([np.abs(x + (y - 21) * .45 - k) < 1 for k in (-4.4, 0, 4.4)], 0)
        s.put(claws & (np.hypot(x, y - 21) < 6.4), "bloom", .6)
    else:
        s.put((np.hypot(x, y - 21) < 6) & ~(np.hypot(x - 2.5, y - 19) < 5), "gem", .75)
    for k in range(10):
        s.blade(int(20 + s.rng.choice([-1, 1]) * s.rng.integers(6, 18)), 55, int(s.rng.integers(3, 8)), s.rng.uniform(.4, .8))
    return s


def main(folder):
    s = Stage(seed=11)
    bed(s)
    s.drawn[:] = False
    cliff(s)
    vines(s)
    terrace(s)
    medallion(s)
    grass = growth(s)
    stairs(s)
    shrine(s)
    banks(s)
    tree(s, *TREES[0], 1)
    tree(s, *TREES[1], -1)
    ferns(s, [(66, 262, 16), (894, 270, 17), (66, 366, 12), (893, 384, 13), (372, 96, 12), (590, 96, 12), (180, 98, 13), (780, 98, 13), (64, 190, 12), (896, 176, 13)])
    lilies(s)
    sunlight(s)
    prop_shadows(s)
    solid = s.drawn.copy()
    for x, y in LANTERNS:
        before = s.height.copy()
        lantern(s, x, y)
        s.shadow((s.height > .75) & (before < .7) & (s.yy > y - 12), 1.6, .55, 26)
    solid |= s.drawn
    s.pool(~solid & ~s.fall)
    s.tidy()
    s.save(folder)
    lamplight(s, folder)

    f = Stage(seed=23)
    f.drawn[:] = False
    for (x, y), flip in zip(TREES, (1, -1)):
        crown(f, x, y - 24, flip)       # high enough to never hide who fights in the corner
    f.foliage([(20, 512, 34, 26), (62, 526, 30, 20), (-4, 474, 22, 24), (98, 538, 22, 14)], "leaf", "leaf", .075, .8, .7, .5)
    f.foliage([(944, 510, 34, 27), (900, 526, 30, 20), (966, 470, 22, 24), (862, 538, 22, 14)], "leaf", "leaf", .075, .8, .7, .5)
    f.foliage([(40, 490, 15, 10), (8, 458, 10, 8), (916, 492, 14, 10), (952, 452, 11, 8)], "bloom", "bloom", .09, .8, .8, .6)
    f.save(folder, alpha=True)
    sway = np.where(f.drawn, np.clip(np.round(f.sway * 3), 0, 3) * 85, 0).astype(np.uint8)
    Image.fromarray(sway).save(Path(folder) / "front_sway.png")
    for name, prop in [("post", training_post()), ("sign", sign()), ("sign_foes", sign(True))]:
        prop.save(folder, alpha=True, name=name)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else str(HERE.parents[4] / "assets/rebirth/moonwell")
    main(out)
