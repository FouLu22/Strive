"""The props of the Moonwell, carved with lib/carve.py. `python arenas/props.py [folder]` draws only these."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "lib"))
from carve import NAMES, Carving  # noqa: E402

STONE, WOOD = NAMES.index("stone"), NAMES.index("wood")


def straw_ends(c, x, y, ang, count, long, z, spread=.7):
    """Loose straw that sticks out of a sleeve or a seam."""
    for i in range(count):
        a = ang + c.rng.uniform(-spread, spread)
        size = long * c.rng.uniform(.6, 1.1)
        off = c.rng.uniform(-2.2, 2.2)
        p = (x - np.sin(ang) * off, y + np.cos(ang) * off)
        c.rod(p, (p[0] + np.cos(a) * size, p[1] + np.sin(a) * size), .75, .35, "straw", z + i * .15, 0, c.rng.uniform(-.12, .16))


def target_dummy():
    """A straw guard on a post: woven hat, sewn face, patched coat and a painted target. Feet 5 px above the edge."""
    c = Carving(76, 96, 5)
    x, y = c.x, c.y
    # Post and crossbar, tied with rope. The bar hangs a little, so the figure is not stiff.
    c.log((38, 40), (38.6, 89), 3.9, 4.4, 0, 3)
    left, right = (6.5, 38.5), (69.5, 43.5)
    c.log((38, 40.5), left, 3.3, 2.9, 1, 1, cut=1.5)
    c.log((38, 40.5), right, 3.3, 2.9, 1, 1, cut=1.5)

    # Coat: a bell of cloth with folds that fan out from the collar and a torn hem.
    fold = np.sin((x - 38) * (1.15 - .008 * y) + 1.1 * c.wave((26, 7)) + .4) + .5 * np.sin((x - 38) * .47 + 2)
    body = c.shape([(29, 30), (47, 30), (53, 36), (54.5, 52), (57, 66), (55.5, 70), (53, 66), (51, 73), (48, 67.5), (45, 75), (42, 68),
                    (39, 71), (35.5, 68), (32, 76), (29.5, 69), (26, 73), (24, 67), (20.5, 70), (20, 64), (22.5, 50), (23, 36)], .55)
    belly = 11 * np.sqrt(np.clip(1 - ((x - 38) / 19) ** 2, 0, 1))
    grow = np.clip((y - 40) / 26, 0, 1)
    c.put(body, belly + 3 + fold * (.35 + 1.15 * grow), "coat", .05 * c.wave(3) - .04 + .03 * np.sin(x * 4) * np.sin(y * 4))
    hem = body & ~np.roll(body, -int(1.6 * 6), 0)
    c.put(hem & (y > 60), belly + 3.3 + fold * 1.5, "coat", -.13, same=True)
    # Sleeves with rolled cuffs, straw in both.
    for (ex, ey), side, sag in ((left, -1, 6.5), (right, 1, 8.0)):
        a, b = (38 + side * 9, 36.5 + (.6 if side > 0 else 0)), (ex - side * 11.5, ey + .6)
        t, s, size = c.along(a, b)
        down = s * (-side)                               # positive hangs below the arm
        low = 5.6 + (sag - 5.6) * np.clip(t, 0, 1) + 1.0 * np.sin(t * 9 + side) * (t > .4)
        ragged = 1 + .06 * c.wave(1.6)
        on = (t > -.12) & (t < ragged) & (down > -4.9) & (down < low)
        crease = np.sin(t * size * .95 + 1.3 * c.wave(5) + down * .35)
        up = np.sqrt(np.clip(1 - ((down - (low - 4.9) / 2) / ((low + 4.9) / 2)) ** 2, 0, 1))
        c.put(on, 7 * up + 6 + .55 * crease, "coat", .04 * c.wave(3))
        c.put(on & (t > .84), 7 * up + 7 + .2 * crease, "coat", .13 - .22 * (t < .87))
        straw_ends(c, b[0] + side, b[1] + 1, np.arctan2(ey - 36, side * (abs(ex - 38))), 11, 6.5, 6.5, .5)
    # Patches, sewn on with big stitches.
    for px, py, w, h, mat, turn in ((28.5, 60, 4.0, 3.6, "plum", .2), (50.5, 41.5, 2.6, 2.6, "straw", -.3), (20.5, 38.5, 2.8, 2.6, "plum", .1), (48.8, 63, 3.0, 3.3, "burlap", -.15)):
        u, v = (x - px) * np.cos(turn) + (y - py) * np.sin(turn), -(x - px) * np.sin(turn) + (y - py) * np.cos(turn)
        on = (np.abs(u) < w) & (np.abs(v) < h) & (c.mat >= 0)
        z = np.where(on, c.z, 0) + .5
        check = .07 * np.sign(np.sin(u * 2.1) * np.sin(v * 2.1))
        c.put(on, z, mat, check)
        edge = on & ((np.abs(u) > w - .8) | (np.abs(v) > h - .8)) & (np.sin((u + v) * 3.2) > .2)
        c.put(edge, z + .3, "cream", .1, same=True)
    # Open collar with straw under it, and a scarf-like roll of cloth.
    neck = c.shape([(32, 29), (44, 29), (38.6, 42)])
    c.put(neck, 15.2, "straw", .15 * np.sin(x * 3.4 + c.wave(4) * 2) - .16)
    for side in (-1, 1):
        lapel = c.shape([(38 + side * 5, 27.5), (38 + side * 11.5, 31.5), (38 + side * 8, 38.5), (38 + side * 1.2, 45), (38 + side * .4, 41)])
        c.put(lapel, 17 - np.abs(x - 38) * .22, "coat", .1 + .04 * np.sin(y * 2))

    # Head: a sack stuffed with straw, tied at the neck. Two button eyes and a crooked stitched smile.
    weave = .05 * np.sign(np.sin(x * 5.2) * np.sin(y * 5.2))
    c.ball(38, 24.5, 9.8, 9.6, 8, "burlap", 17, .35 * c.wave(4), .06 + weave + .05 * c.wave(3))
    seam = np.abs(x - 41.6 - .05 * (y - 24) ** 2 * .4) < .42
    c.put(seam & (np.hypot((x - 38) / 9, (y - 24.5) / 9) < 1), np.where(c.z > -900, c.z, 0) + .1, "burlap", -.26, same=True)
    # Button eyes with a glint and a stitched smile, set pixel by pixel: at this size every one counts.
    for ex in (33, 40):
        c.touches += [(ex + i, 24 + j, "iron", 1) for i in range(3) for j in range(3) if (i, j) not in ((0, 2), (2, 2), (0, 0), (2, 0))]
        c.touches += [(ex, 24, "iron", 2), (ex + 2, 24, "iron", 1), (ex + 1, 24, "cream", 7)]
    c.touches += [(px, py, "iron", 1) for px, py in ((33, 28), (34, 29), (35, 29), (36, 30), (37, 30), (38, 30), (39, 29), (40, 29), (41, 28))]
    c.touches += [(px, py, "burlap", 1) for px, py in ((35, 28), (35, 30), (38, 29), (38, 31), (41, 29))]
    c.rope([(31, 33.4), (35, 34.6), (39, 34.9), (43, 34.3), (45.4, 33.2)], 1.35, 17.5)

    # Hat: a wide woven brim that dips to one side, a dented crown and a band.
    tilt = .10
    hx, hy = x - 37.6, y - 17.4 - (x - 37.6) * tilt
    ang, d = np.arctan2(hy / 6.0, hx / 20.4), np.hypot(hx / 20.4, hy / 6.0)
    rim = 1 + .035 * np.sin(ang * 5 + 1) + .025 * np.sin(ang * 17) + .02 * np.sin(ang * 31)
    ring = np.sin(d * 26)
    plait = np.sin(ang * 34 + np.floor(d * 26 / 6.283) * 1.57)
    dip = 2.2 * np.sin(ang) - 4.5 * d ** 2 + 1.2 * np.sin(ang * 3 + .8) * d
    c.put(d < rim, 25 + dip + .28 * ring + .22 * plait, "straw", .075 * ring + .075 * plait + .05 * c.wave(5) - .08 * (d > rim - .09))
    # Crown.
    crown = c.shape([(28.4, 15.4), (29.6, 6.6), (32.5, 3.8), (37, 4.6), (41.5, 3.4), (45.4, 6.4), (47.2, 16.8), (43, 19.6), (34, 19.2)], .25)
    round_ = 8 * np.sqrt(np.clip(1 - ((x - 37.8) / 10) ** 2, 0, 1))
    rows, cols = np.sin((y - .1 * x) * 3.0), np.sin(np.arcsin(np.clip((x - 37.8) / 10, -1, 1)) * 16 + np.floor((y - .1 * x) * 3 / 6.283) * 3.14)
    dent = -2.4 * np.exp(-((x - 37.4) / 3.4) ** 2 - ((y - 5) / 3) ** 2)
    c.put(crown, 30 + round_ + dent + .22 * rows + .18 * cols, "straw", .07 * rows + .06 * cols + .04)
    band = crown & (np.abs(y - 14.9 - .1 * (x - 37.6) - .02 * (x - 37.6) ** 2 * -1) < 1.9)
    c.put(band, 30.6 + round_, "plum", .05 * np.sin(x * 2.2))
    c.put(band & (np.abs(x - 44) < .9), 31.4 + round_, "gold", .15)
    straw_ends(c, 56, 19.6, .35, 3, 3.5, 24.5, .6)
    straw_ends(c, 20, 15.6, 2.9, 3, 3.2, 24.5, .6)
    # A feather in the band.
    t, s, size = c.along((45.6, 14), (54.5, 2.6))
    vane = (t > 0) & (t < 1) & (np.abs(s) < 2.2 * np.sin(np.clip(t, 0, 1) ** .7 * 3.0) + .25)
    c.put(vane, 40 - np.abs(s) * .4, "glass", -.18 + .16 * np.sin(t * 34 + np.abs(s) * 2.6) * .5 + .12 * (s < 0) - .1 * t)

    # Target: painted boards inside a rope rim, dented where it has been hit.
    tx, ty = 37.6, 53.5
    d = np.hypot(x - tx, y - ty) + .22 * c.wave(4)
    a = np.arctan2(y - ty, x - tx)
    board = .1 * (np.abs(((x - tx + 40) % 5.2) - 2.6) > 2.35)
    scuff = np.where(c.wave(2.4, 3) > .62, .08, 0) - np.where(c.wave((1.4, 5), 2) > .7, .12, 0)
    for r, mat, dye in ((11.6, "cream", .02), (8.7, "red", -.2), (5.8, "cream", .04), (3.1, "red", -.22)):
        c.put(d < r, 21.5 + (12 - r) * .02 - board * 3, mat, dye + scuff - board, same=mat != "cream" or r < 10)
    rim_ = np.abs(d - 11.9)
    c.put(rim_ < 1.5, 21.6 + np.sqrt(np.clip(2.2 - rim_ ** 2, 0, None)) + .3 * np.sin(a * 24 + d * 1.6), "burlap", .1 * np.sin(a * 24 + d * 1.6) - .02)
    c.put(np.hypot(x - tx, y - ty) < 1.2, 24, "gold", .15)
    for k in (.7, 2.3, 3.9, 5.5):                      # iron nails on the rim
        c.ball(tx + np.cos(k) * 11.9, ty + np.sin(k) * 11.9, 1.1, 1.1, 1, "iron", 23.4, 0, .16)
    # An arrow that nobody took out.
    c.rod((42.4, 49.6), (50.5, 43.2), .62, .62, "wood", 25, 0, .12)
    for k, off in enumerate((-1.1, 1.1)):
        t, s, size = c.along((48.6, 44.7), (53.4, 40.9))
        c.put((t > 0) & (t < 1) & (s * np.sign(off) > 0) & (np.abs(s) < 1.9 - .5 * np.abs(t - .5)), 26, "plum", .22 - .16 * k + .08 * np.sin(t * 14))

    # What grows and lies around the foot.
    c.stones([(27.5, 89.4, 4.4), (51.6, 89.6, 4.0), (45.4, 91.4, 2.4), (22, 91.2, 2.2)], 16)
    c.grass(38, 91, 18, 38, (4, 13), 8, 4)
    return c


def carved_ring(c, cx, cy, r, wide, z, mat, dye=0.0):
    d = np.abs(np.hypot(c.x - cx, c.y - cy) - r)
    return c.put(d < wide, z + np.sqrt(np.clip(wide ** 2 - d * d, 0, None)), mat, dye)


def crescent(c, cx, cy, r, z, mat="glass", glow=0.0, dye=0.1):
    d, bite = np.hypot(c.x - cx, c.y - cy), np.hypot(c.x - cx - r * .42, c.y - cy + r * .25)
    on = (d < r) & (bite > r * .82)
    return c.put(on, z + .5 * np.sqrt(np.clip(np.minimum(r - d, bite - r * .82), 0, None)), mat, dye, glow)


def moonstone_sign(foes=False):
    """A standing stone with a carved frame, a gold emblem and lines of old writing. A moon for the controls, three claw
    marks for the enemies."""
    c = Carving(46, 64, 9 + foes)
    x, y = c.x, c.y
    bump, dye, moss = c.weathered(.6, .28, 56)
    # Two steps at the foot, then the slab with a rounded, chipped top.
    for top, foot, half, z in ((51, 58, 18.2, 6), (47.5, 53, 16.4, 4)):
        front = (np.abs(x - 23) < half + .3 * c.wave(3)) & (y >= top) & (y < foot)
        lip = y < top + 2.2
        c.put(front, z + 6 + np.where(lip, (y - top) * .9, 2) + bump, "stone", dye + np.where(lip, .16, -.10))
    edge = 14.2 + .5 * c.wave(4)
    head = np.hypot((x - 23) / edge, (y - 19) / 14.5)
    chip = (np.hypot(x - 35.5, y - 9.5) > 4.2) & (np.hypot(x - 9, y - 40) > 2.0)
    slab = np.where(y < 19, head < 1, np.abs(x - 23) < edge) & (y < 50) & chip
    inset = np.where(y < 19, head, np.abs(x - 23) / edge)
    bevel = np.clip((1 - inset) * 14, 0, 2.6)
    c.put(slab, 5 + bevel + bump, "stone", dye + .03)
    groove = slab & (np.abs(inset - .76) < .045) & (y < 46)
    c.paint(groove, None, -.2, -.6)
    # The emblem: a gold ring around dark enamel.
    c.put(np.hypot(x - 23, y - 19) < 9.2, 8.0, "iron", -.12)
    carved_ring(c, 23, 19, 8.6, 1.25, 8.6, "gold", .02)
    for k in range(8):
        a = k * np.pi / 4 + .39
        c.ball(23 + np.cos(a) * 8.6, 19 + np.sin(a) * 8.6, .95, .95, .9, "gold", 9.6, 0, .12)
    if foes:
        for k in (-4, 0, 4):
            t, s_, _ = c.along((23 + k + 2.4, 13.4), (23 + k - 2.4, 24.6))
            c.put((t > 0) & (t < 1) & (np.abs(s_) < 1.35 * np.sin(np.pi * np.clip(t, 0, 1)) + .15), 9 + 1 - np.abs(s_), "red", .12)
    else:
        crescent(c, 22.6, 19.4, 6.2, 9, "glass", .72)
        c.touches += [(26, 16, "glass", 7), (27, 21, "glass", 6)]
    # Writing, cut into the stone: short strokes of different length, worn away in places.
    for row, half in ((32.5, 8.6), (36.5, 9.6), (40.5, 7.0)):
        pos = 23 - half
        while pos < 23 + half:
            long = c.rng.uniform(1.0, 2.7)
            stroke = (x > pos) & (x < pos + long) & (np.abs(y - row - c.rng.uniform(-.25, .25)) < c.rng.choice([.62, 1.15]))
            c.paint(stroke & slab, None, -.30, -.5)
            c.paint(stroke & slab & (y > row + .62), None, .34)
            pos += long + c.rng.uniform(.8, 1.4)
    grown = moss & (c.mat == STONE) & ((y > 41) | ((y < 15) & (x < 17)))
    c.put(grown, np.where(c.z > -900, c.z, 0) + .7 + .5 * c.wave(1.2), "moss", .02 + .1 * c.wave(1.5))
    c.stones([(8, 58.5, 3.0), (38.4, 58.8, 3.4), (33.6, 60, 2.0)], 18)
    c.grass(23, 60, 19, 26, (3, 9), 14, 3)
    return c


def lantern():
    """A stone garden lantern: stepped foot, ribbed shaft, a fire box with a wooden lattice, a curved tiled roof."""
    c = Carving(56, 96, 21)
    x, y, cx = c.x, c.y, 28
    bump, dye, moss = c.weathered(.5, .22, 90)
    c.turned(cx, [(84, 16.5), (86, 18.5), (92, 18.5)], "stone", 0, bump, dye, 6)
    c.turned(cx, [(79, 11), (81, 14), (85.5, 14.5)], "stone", 6, bump, dye + .03, 6)
    ribs = np.sin(np.arcsin(np.clip((x - cx) / 8, -1, 1)) * 9)
    c.turned(cx, [(55, 7.2), (60, 6.2), (72, 6.6), (80, 9.0)], "stone", 9, bump + .5 * ribs, dye + .03 * ribs)
    c.turned(cx, [(65, 7.6), (66.2, 8.4), (68.8, 8.4), (70, 7.6)], "gold", 9.5, 0, .06 * np.sin(x * 2.4))
    c.turned(cx, [(49, 16), (51.5, 16.5), (53, 14), (56, 8.5)], "stone", 6, bump, dye + .03, 6)
    # Fire box: glow behind the lattice, brightest around the flame.
    fire = np.hypot((x - cx) / 11, (y - 42.5) / 12)
    c.put((np.abs(x - cx) < 11.2) & (y > 31) & (y < 50), 20, "flame", .0, np.clip(1.02 - .52 * fire, .5, .99))
    heart = np.hypot((x - cx) / (2.6 * np.clip((y - 35) / 7, .1, 1)), (y - 43.5) / 5) < 1
    c.put(heart, 20.2, "flame", 0, .99, same=True)
    for bar in (-11.4, -4.1, 4.1, 11.4):
        wide = 1.7 if abs(bar) > 10 else .75
        c.put((np.abs(x - cx - bar) < wide) & (y > 30) & (y < 50.5), 23 - np.abs(x - cx - bar) * .5, "wood", -.02 + .06 * np.sin(y * 1.7))
    for beam, wide in ((31.8, 1.4), (40.6, .7), (49.4, 1.3)):
        c.put((np.abs(x - cx) < 12.8) & (np.abs(y - beam) < wide), 23.6 - np.abs(y - beam) * .5, "wood", .02 + .06 * np.sin(x * 1.3))
    # Roof: a concave cone of tiles whose corners turn up.
    u = (x - cx) / 25.5
    eave = 30.6 - 5.2 * np.abs(u) ** 3.2
    ridge = 13 + 14.5 * np.abs(u) ** .62
    roof = (y > ridge) & (y < eave) & (np.abs(u) < 1)
    fan = (x - cx) / np.maximum(y - 8, 3)
    tile, row = np.sin(fan * 15.5), np.sin((y + 3 * np.abs(u) ** 2) * 1.75)
    c.put(roof, 24 + (y - 13) * .42 + .6 * tile + .1 * row, "coat", .0 + .09 * tile + .035 * row - .12 * (u > .3) * u)
    lip = roof & (y > eave - 2.0)
    c.put(lip, 33 + .5 * np.sin(x * 1.9), "gold", -.06 + .08 * np.sin(x * 1.9))
    for side in (-1, 1):
        c.ball(cx + side * 25, 25.4, 1.7, 1.7, 1.6, "gold", 32, 0, .06)
        c.rod((cx + side * 24, 26.5), (cx + side * 24, 31.4), .55, .55, "gold", 31, 0, -.2)
        c.turned(cx + side * 24, [(31, .6), (32.5, 1.7), (35.4, 2.2)], "gold", 31, 0, .04)
    c.turned(cx, [(10.6, 3.4), (11.6, 5.0), (14.5, 5.4)], "gold", 30)
    c.ball(cx, 7.3, 3.5, 3.9, 3.4, "glass", 31, 0, .04)
    c.turned(cx, [(1.2, .3), (4.4, 1.2)], "gold", 32)
    grown = moss & (c.mat == STONE)
    c.put(grown, np.where(c.z > -900, c.z, 0) + .6 + .4 * c.wave(1.2), "moss", .02 + .1 * c.wave(1.5))
    return c


def pillar(tall=60, half=13.0, seed=31):
    """A carved column: moulded foot and head, flutes, and an enamel band with a gold crescent."""
    c = Carving(44, tall + 6, seed)
    x, y, cx, foot = c.x, c.y, 22, tall + 4
    bump, dye, moss = c.weathered(.5, .25, foot)
    flute = np.cos(np.arcsin(np.clip((x - cx) / half, -1, 1)) * 10)
    c.turned(cx, [(foot - 6, half + 3.4), (foot - 4.6, half + 5), (foot, half + 5)], "stone", 3, bump, dye)
    c.turned(cx, [(foot - 10, half + .5), (foot - 7.6, half + 3), (foot - 5.4, half + 3)], "stone", 3.5, bump, dye + .03)
    c.turned(cx, [(9, half - .8), (foot - 9, half)], "stone", 2, bump + .55 * flute, dye + .035 * flute)
    c.turned(cx, [(8, half + 2.2), (10, half + 2.2), (12.6, half - .4)], "stone", 3.5, bump, dye + .02)
    c.turned(cx, [(3, half + 4), (4.2, half + 5.2), (8, half + 5.2), (9, half + 3)], "stone", 4, bump, dye + .05)
    c.turned(cx, [(12.5, half + .3), (14, half + .3)], "gold", 3, 0, .05 * np.sin(x * 3))
    mid = (13 + foot - 9) / 2
    band = 6.2 if tall < 70 else 9.0
    c.turned(cx, [(mid - band - 1.5, half + .9), (mid + band + 1.5, half + .9)], "gold", 3.2, 0, .04 * np.sin(x * 2.1))
    c.turned(cx, [(mid - band, half + 1), (mid + band, half + 1)], "coat", 3.5, 0, -.04 + .05 * (np.sin(x * 1.7) * np.sin(y * 1.7) > .55))
    d = np.hypot(x - cx, y - mid)
    c.put(d < band - .4, 19 + half * .2, "iron", -.14)
    carved_ring(c, cx, mid, band - .6, .8, 19.5 + half * .2, "gold", .04)
    crescent(c, cx - .3, mid + .2, band - 2.2, 20 + half * .2, "glass", .7)
    for side in (-1, 1):
        dia = np.abs(x - cx - side * half * .78) / 1.7 + np.abs(y - mid) / 2.6
        c.put(dia < 1, 17 + (1 - dia), "gold", .05)
    grown = moss & (c.mat == STONE) & (y > foot - 13)
    c.put(grown, np.where(c.z > -900, c.z, 0) + .6 + .4 * c.wave(1.2), "moss", .02 + .1 * c.wave(1.5))
    return c


def moon_orb():
    """A moonstone in a gold claw. Bands of light run through it like in a real one."""
    c = Carving(34, 36, 41)
    x, y, cx = c.x, c.y, 17
    c.turned(cx, [(27, 5), (28.5, 7), (30.5, 5), (32, 8.6), (34.5, 9.6)], "gold", 0, 0, .05 * np.sin(x * 2.2))
    d = np.hypot(x - cx, y - 16)
    swirl = np.sin((x - cx) * .55 + (y - 16) * .8 + 2.0 * c.wave(7))
    core = .66 - .026 * ((x - cx) * .7 + (y - 16)) + .13 * swirl
    c.put(d < 11.4, 4 + np.sqrt(np.clip(11.4 ** 2 - d * d, 0, None)), "glass", 0, np.clip(core, .42, .93))
    c.put(np.hypot((x - 12.8) / 2.8, (y - 11.2) / 1.9) < 1, 16, "glass", 0, .99, same=True)
    c.put((np.abs(d - 9.6) < .5) & (x > cx + 2) & (y > 17), 16, "glass", 0, .86, same=True)
    for side in (-1, 0, 1):                   # claws that hold it
        c.rod((cx + side * 5.5, 29), (cx + side * 9.2, 21.5 + 3 * (side == 0)), 1.5, .5, "gold", 12, 0, .04)
    return c


def moon_gate(wide=164):
    """The closed gate across the stairs: forged bars with scrolls and a moon lock."""
    c = Carving(wide, 40, 51)
    x, y, mid = c.x, c.y, wide / 2
    u = np.abs(x - mid)
    top = 9.5 - 3.2 * np.exp(-(u / 26) ** 2) + 1.2 * np.cos(u * .076 * 2)
    beat = .06 * np.sin(x * .9 + c.wave(4)) + .04 * c.wave(2)          # hammer marks
    for yy, r, z in ((top, 1.7, 8), (15.5, 1.05, 7), (32.5, 1.7, 8)):
        d = np.abs(y - yy)
        c.put(d < r, z + np.sqrt(np.clip(r * r - d * d, 0, None)), "gold", beat - .06)
    step = 10.25
    for k in range(-8, 9):
        bx = mid + k * step
        if abs(k) < 2 or not 3 < bx < wide - 3:
            continue
        head = np.interp(bx, x[0], top[0])
        c.rod((bx, head), (bx, 36), 1.15, 1.15, "gold", 5, 0, -.1 + .05 * np.sin(y * 1.3))
        c.turned(bx, [(35, 1.2), (36, 2.0), (38, 1.2)], "gold", 5, 0, -.04)
        c.turned(bx, [(head - 5.6, .15), (head - 3, 1.9), (head - 1.2, 1.0), (head - .4, 1.7)], "gold", 8, 0, .06)      # spear tips
        c.turned(bx, [(22.4, 1.2), (23.6, 2.1), (25, 1.2)], "gold", 6, 0, .04)
        if k % 2 == 0 and abs(k) < 8:                                 # scrolls between the bars
            for side in (-1, 1):
                sx, sy = bx + side * step / 2, 27.8
                a = np.arctan2(y - sy, (x - sx) * side)
                d = np.hypot(x - sx, y - sy)
                curl = np.abs(d - (1.1 + (a + np.pi) * .48))
                c.put((curl < .62) & (d < 4.4), 6.6 - curl, "gold", -.02)
    # The lock.
    d = np.hypot(x - mid, y - 21)
    c.put(d < 15.6, 11 + .3 * np.sqrt(np.clip(15.6 ** 2 - d * d, 0, None)), "gold", -.02 + .06 * (np.sin(np.arctan2(y - 21, x - mid) * 16) > .3) * (d > 12.4))
    c.paint(np.abs(d - 12.2) < .55, None, -.24)
    c.put(d < 11, 17, "coat", -.16 + .05 * c.wave(4))
    crescent(c, mid - .5, 21.5, 8.6, 18, "glass", .7)
    for sx, sy in ((mid + 4, 17), (mid + 6.2, 23), (mid + 1.6, 21.4)):
        c.put(np.abs(x - sx) / 1.3 + np.abs(y - sy) / 1.3 < 1, 19, "gold", .3)
    return c


def masonry(c, left, right, top, rows, course, bump, dye, long=(23, 34), z=3.0):
    """Fitted blocks, each a little different in depth and tone, with chipped corners and dark joints."""
    x, y = c.x, c.y
    rough = .35 * c.wave(2)
    for row in range(rows):
        y0, y1 = top + row * course, top + row * course + course
        pos = left - (row % 2) * int(long[0] / 2)
        while pos < right:
            wide = int(c.rng.integers(*long))
            a, b = max(pos, left), min(pos + wide, right)
            pos += wide
            if b - a < 3:
                continue
            spot = np.s_[int(y0 * 6):int(y1 * 6), int(a * 6):int(b * 6)]
            block = np.zeros_like(x, bool)
            block[spot] = True
            edge = np.full_like(x, -1.0)
            across, down = np.minimum(x[spot] - a, b - x[spot]), np.minimum(y[spot] - y0, y1 - y[spot])
            edge[spot] = np.where(across + down > 1.6, np.minimum(across, down) + rough[spot], -1)
            c.put(edge > .35, z + np.clip(edge, 0, 1.7) * .9 + bump + c.rng.uniform(-.5, .5), "stone", dye + c.rng.uniform(-.07, .05) - .06)
            c.put(block, z - 1.6, "stone", -.3, same=True)


def front_wall(wide=856, gap=(312, 496)):
    """The terrace seen from the front: a coping, a band of enamel tiles in gold frames, and rough blocks at the water."""
    c = Carving(wide, 40, 81)
    x, y = c.x, c.y
    bump, dye, moss = c.weathered(.6, .3, 40)
    masonry(c, 0, wide, 6, 1, 18, bump, dye - .02, (30, 46))
    masonry(c, 0, wide, 24, 1, 14, bump, dye - .10, (20, 32), 4.5)
    lip = y < 6
    c.put(lip, 8 + np.clip(y, 0, 2) * .8 + bump, "stone", dye + .02)
    for tx in range(20, wide - 12, 38):
        if gap[0] - 10 < tx < gap[1] + 10:
            continue
        near = (np.abs(x - tx) < 14)
        d = np.where(near, np.abs(x - tx) / 1.15 + np.abs(y - 15), 99)
        c.put(d < 8.6, 8 + np.clip(8.6 - d, 0, 1.2), "gold", .02 * np.sin(x * 2))
        c.put(d < 6.2, 9.5, "coat", -.02 + .12 * ((x - tx) + (y - 15) < 0) - .10 * (np.abs(d - 4.2) < .45))
        c.put(d < 2.4, 10.6 - d * .3, "glass", -.05)
        c.touches.append((tx - 1, 14, "glass", 7))
    c.paint(moss & (c.mat == STONE) & ((y > 27) | (y < 4) & (c.wave((9, 30)) > .15)), "moss", .02 + .1 * c.wave(1.5), .6)
    for k in range(13):                        # vines that hang over the edge
        vx = float(c.rng.uniform(8, wide - 8))
        if gap[0] < vx < gap[1] or abs((vx - 1) % 38 - 19) < 11:
            continue
        for j in range(int(c.rng.integers(3, 9))):
            lx, ly = vx + 1.6 * np.sin(j * 1.1 + k) + c.rng.uniform(-.6, .6), 3.5 + j * 2.5
            c.ball(lx + (-1.3 if j % 2 else 1.1), ly, 1.9, 1.1, 1.2, "moss", 11 + j * .1, 0, .10 - .03 * j)
    return c


def moon_stairs(wide=160):
    """Worn steps: a rounded nose, a hollow where feet have walked, chips, and moss where nobody treads."""
    c = Carving(wide, 92, 91)
    x, y = c.x, c.y
    bump, dye, moss = c.weathered(.25, .3)
    u = (x - wide / 2) / (wide / 2)
    for i in range(7):
        y0 = i * 13 + (.7 * np.exp(-(u / .35) ** 2) if i else 0)
        tread, riser = (y >= y0) & (y < y0 + 8), (y >= y0 + 8) & (y < y0 + 13.8)
        joint = np.full_like(x, 9.0)
        pos = 14 + 17 * (i % 2)
        while pos < wide:
            joint = np.minimum(joint, np.abs(x - pos + .4 * np.sin(y)))
            pos += int(c.rng.integers(30, 44))
        slope = 10 + i * 2
        c.put(tread, slope + np.clip(y - y0, 0, 1) - .6 * (joint < .5) + bump, "stone", dye + .10 - .02 * i - .2 * (joint < .5) + .05 * np.exp(-(u / .4) ** 2))
        c.put(tread & (y > y0 + 6.2), slope + 1.2 + np.sqrt(np.clip(1.2 - (y - y0 - 7) ** 2, 0, None)), "stone", dye + .16 - .02 * i, same=True)
        c.put(riser, slope - 3 - .6 * (joint < .5) + bump, "stone", dye - .17 - .2 * (joint < .5))
        inlay = riser & (np.abs(y - y0 - 10.8) < .55) & (np.abs(u) < .93)
        c.put(inlay, slope - 1.6, "gold", .02 + .05 * np.sin(x * .8))
    c.paint(moss & (np.abs(u) > .62 + .16 * c.wave(9)), "moss", .02 + .1 * c.wave(1.5), .6)
    return c


def islet(rx, ry, seed):
    """A rock in the water: a few big broken faces with strata, grass and flowers on top, wet and dark at the foot."""
    w, h = int(rx * 2 + 8), int(ry * 2 + 14)
    c = Carving(w, h, seed)
    x, y, cx, cy = c.x, c.y, w / 2, h - ry - 3
    a = np.arctan2((y - cy) / ry, (x - cx) / rx)
    d = np.hypot((x - cx) / rx, (y - cy) / ry) / (1 + .09 * np.sin(a * 3 + seed) + .05 * np.sin(a * 7 + seed * 2))
    faces = c.rng.uniform(-.62, .62, (13, 2)) + [0, .1]                # tilted planes; the nearest one is what you see
    planes = np.stack([-(((x - cx) / rx - px) * px + ((y - cy) / ry - py) * py) * 1.1 - (px * px + py * py) * .5 for px, py in faces])
    order = np.sort(planes, 0)
    z = order[0] * ry * 2.6 + ry * (1 - d ** 3) * .7
    ridge = (order[1] - order[0]) < .035
    strata = np.sin((y + .3 * x) * 1.25 + 1.2 * c.wave((3, 12)))
    c.put(d < 1, 10 + z + .22 * strata, "rock", .05 * (strata > .55) - .07 * (strata < -.8) + .11 * ridge + .05 * c.wave(3) + .16 - .12 * np.clip((y - cy) / ry, 0, 1))
    top = np.hypot((x - cx) / (rx * .86), (y - cy + ry * .68) / (ry * .36)) < 1 + .16 * c.wave(3.5)
    c.put(top & (d < 1.06), 24 + ry * .4 + .5 * c.wave(2), "moss", -.06 + .14 * c.wave(2.5))
    for _ in range(int(rx * .35)):                                        # tongues of moss that run down the cracks
        t = c.rng.uniform(-.8, .8)
        c.ball(cx + t * rx, cy - ry * .42 + c.rng.uniform(0, ry * .25), 1.5, c.rng.uniform(1.4, 3.0), 1, "moss", 24 + ry * .35, 0, -.05)
    if rx > 9:
        c.grass(cx, cy - ry * .42, rx * .8, int(rx * 1.5), (3, 7.5), 30 + ry * .4, 3 if rx > 15 else 1)
    return c


def shrine_front():
    """The moon gate: big fitted blocks, an arch of wedge stones with a gold edge, and a moon over still water."""
    c = Carving(196, 92, 61)
    x, y, cx, cy = c.x, c.y, 98, 62
    bump, dye, moss = c.weathered(.5, .2, 92)
    top = 24
    masonry(c, 2, 194, top, 5, 14, bump, dye)
    cope = (y > top - 5) & (y < top + 1.5) & (x > .5) & (x < 195.5)
    c.put(cope, 7 + np.clip(y - top + 5, 0, 2.4) * .8 + bump, "stone", dye + .06)
    # Wedge stones around the opening.
    dx, dy = x - cx, y - cy
    d, a = np.hypot(dx, dy), np.degrees(np.arctan2(dy, dx))
    part = ((a + 360 + 90 + 9) % 18) - 9
    near = np.minimum(9 - np.abs(part), 9) * d * np.pi / 180
    lift = np.clip(np.minimum(near, np.minimum(d - 45.5, 58 - d)), 0, 2)
    tone = .05 * np.sin(np.floor((a + 450 + 9) / 18) * 2.4)
    c.put((d < 58) & (d > 45), 9 + lift * .9 + bump - .8 * (near < .5), "stone", dye + tone + .06 - .2 * (near < .5))
    key = c.shape([(cx - 8, 1.5), (cx + 8, 1.5), (cx + 5.6, 21), (cx - 5.6, 21)])          # keystone
    c.put(key, 14 + np.clip(8 - np.abs(dx), 0, 2) * .8 + bump, "stone", dye + .1)
    dia = np.abs(dx) / 4 + np.abs(y - 11) / 6
    c.put(dia < 1, 17.5 - dia, "gold", .02)
    c.put(dia < .55, 18.5 - dia, "glass", 0, .8)
    for k in range(-4, 5):                             # gold studs on every second wedge
        if k:
            t = np.radians(-90 + k * 18)
            c.ball(cx + np.cos(t) * 51.5, cy + np.sin(t) * 51.5, 1.7, 1.7, 1.5, "gold", 12, 0, .06)
    carved_ring(c, cx, cy, 44.6, 2.0, 11, "gold", .03 * np.sin(a * .5))
    # Night sky, thin cloud and a moon with craters, over water that repeats its light.
    inside = d < 43
    sky = .10 + .20 * np.clip((y - 18) / 40, 0, 1) + .05 * (c.wave((5, 22), 3) > .15) + .06 * (c.wave((3, 26), 3) > .42)
    c.put(inside, 9, "glass", 0, 0.0)
    level = 74
    c.dye[c.part == c.parts] = (sky - .66)[c.part == c.parts]
    water = inside & (y > level)
    ripple = np.sin((y - level) * 2.2 + 1.2 * c.wave((2, 12)))
    c.put(water, 9.5, "glass", -.42 + .10 * (ripple > .55))
    shine_ = water & (np.abs(dx + 2) < 13 - (y - level) * .3) & (ripple > -.1)
    c.put(shine_, 10, "glass", 0, .72, same=True)
    md, bite = np.hypot(dx + 1, y - 44), np.hypot(dx - 9.5, y - 38)
    halo = inside & (md < 29) & (y < level)
    c.dye[halo & (c.z < 9.2)] += .07
    c.dye[inside & (md < 25.5) & (c.z < 9.2)] += .06
    moon = (md < 21.5) & (bite > 18)
    craters = np.zeros_like(x)
    for px, py, pr in ((-15, 47, 2.4), (-8, 58, 3.0), (-14.5, 37, 1.6), (2, 61.5, 1.9), (-17, 54, 1.3)):
        q = np.hypot(dx - px, y - py)
        craters += np.where(q < pr, -.16, 0) + np.where((q < pr + .7) & (q > pr) & (dx - px + y - py > 0), .06, 0)
    c.put(moon, 10, "glass", 0, np.clip(.90 - .012 * (dx + 14) - .008 * (y - 40) + craters + .04 * c.wave(4), .55, .97))
    for sx, sy, big in ((13, 31, 1), (24, 46, 1), (6, 45, 0), (28, 33, 0), (17, 56, 0), (-28, 36, 0), (-30, 58, 0), (-20, 24, 0), (33, 60, 0), (2, 24, 0)):
        px, py = int(cx + sx), int(sy)
        c.touches.append((px, py, "glass", 7))
        if big:
            c.touches += [(px + i, py + j, "glass", 6) for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))]
    sill = (y > 86) & (np.abs(dx) < 96)
    c.put(sill, 16 + np.clip(y - 86, 0, 2), "stone", dye + .1)
    c.paint(moss & (c.mat == STONE) & ((y > 78) | (y < 25)) & (c.wave(14) > -.1) & (d > 44), "moss", .02 + .1 * c.wave(1.5), .6)
    return c


def tree_trunk(flip=1):
    """An old cherry tree: a leaning trunk that forks, bark that runs along it, and roots that hold on to the rock."""
    c = Carving(150, 150, 71 + flip)
    x, y = c.x, c.y
    X = (lambda v: v) if flip > 0 else (lambda v: 150 - v)

    def limb(points, r0, r1, z, moss=False):
        (ax, ay), (bx, by), (ex, ey) = [(X(px), py) for px, py in points]
        t = np.linspace(0, 1, 90)
        px, py = (1 - t) ** 2 * ax + 2 * t * (1 - t) * bx + t * t * ex, (1 - t) ** 2 * ay + 2 * t * (1 - t) * by + t * t * ey
        tx, ty = 2 * (1 - t) * (bx - ax) + 2 * t * (ex - bx), 2 * (1 - t) * (by - ay) + 2 * t * (ey - by)
        size = np.maximum(np.hypot(tx, ty), .01)
        far, k = cKDTree(np.stack([px, py], 1)).query(np.stack([x, y], 2), distance_upper_bound=r0 * 1.3)
        k = np.minimum(k, 89)                                     # nearest point of the limb's middle line
        along, wide = (t * size)[k], (r0 + (r1 - r0) * t ** .7)[k]
        side = (x - px[k]) * (ty / size)[k] - (y - py[k]) * (tx / size)[k]
        knob = 1 + .07 * c.wave(7)
        s = np.clip(side / (wide * knob), -1, 1)
        plates = np.sin(np.arcsin(s) * wide * .62 + 1.5 * c.wave((15, 5)) + along * .05)
        cut = np.where(plates > .72, -1.0, .22 * plates)
        c.put(far < wide * knob, z + wide * np.sqrt(1 - s * s) + .8 * cut, "wood", .15 * np.minimum(cut, 0) * 1.4 + .07 * c.wave((6, 3)) + .03)
        return far < wide * knob

    base = (52, 126)
    for ex, ey, r in ((18, 137, 6), (34, 143, 6.5), (60, 145, 6.5), (72, 140, 6), (77, 133, 4)):
        limb((base, ((base[0] * .55 + ex * .45), base[1] + 3), (ex, ey)), r, 1.3, 2)
    limb(((55, 88), (44, 60), (30, 40)), 8.5, 4.5, 1)
    limb(((70, 70), (92, 60), (112, 40)), 6.5, 3.0, 1)
    limb((base, (52, 82), (82, 26)), 13, 6.5, 4)
    d = np.hypot((x - X(56)) / 3.6, (y - 92) / 5.2)                     # a hollow with a thick lip
    c.paint(d < 1.45, None, .09, .8)
    c.paint(d < 1, None, -.5, -3)
    growth = (c.wave((5, 4), 3) + .8 * np.clip((y - 112) / 20, 0, 1) + .35 * (c.normal[..., 1] < -.3)) > .62
    c.paint(growth & (c.mat == WOOD) & (y > 84), "moss", .0 + .12 * c.wave(1.5), .7)
    return c


def main(folder, everything=False):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for name, prop in (PROPS | SCENERY if everything else PROPS).items():
        Image.fromarray(prop().picture()).save(folder / (name + ".png"))


PROPS = {"post": target_dummy, "sign": moonstone_sign, "sign_foes": lambda: moonstone_sign(True)}
SCENERY = {"lantern": lantern, "pillar": pillar, "tall_pillar": lambda: pillar(78, 14, 33), "orb": moon_orb, "gate": moon_gate, "shrine": shrine_front, "tree": tree_trunk, "wall": lambda: front_wall(300, (999, 999)), "stairs": moon_stairs, "islet": lambda: islet(27, 16, 3)}

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else HERE.parents[4] / "assets/rebirth/moonwell", len(sys.argv) > 2)
