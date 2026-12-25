"""The Moonwell: a stone terrace in a turquoise pool under blossom trees. Everything here is drawn by code.

    python arenas/moonwell.py [output folder]        (from source/, about twenty seconds)

960x540 art pixels, two per game unit. The walkable floor is FLOOR; the collision tiles in training_ground.tscn
end there, so scenery that stands on the floor may only overlap its edge.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as nd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "lib"), str(HERE)]
import props  # noqa: E402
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
    """The moon gate in the middle of the cliff, between two tall pillars."""
    props.shrine_front().stand(s, 382, 3, .85)
    for side in (-1, 1):
        props.pillar(78, 14, 33 + side).stand(s, 480 + side * 82 - 22, 11, .9)
    s.put((s.yy >= 93) & (s.yy < 97) & (np.abs(s.xx - 480) < 100), "slab", .3, 0, .8, .3)


def terrace(s):
    x0, y0, x1, y1 = FLOOR
    s.slabs((x0, y0 + 8, x1, y1))
    s.cracks(FLOOR, 26)
    # The rim: a raised kerb all around, bright on top, so the edge of the floor is always clear.
    for box in [(x0 - 8, y0 + 2, x1 + 8, y0 + 12), (x0 - 8, y1 - 8, x1 + 8, y1 + 6)]:
        kerb(s, box, True)
    for box in [(x0 - 8, y0 + 2, x0 + 6, y1 + 6), (x1 - 6, y0 + 2, x1 + 8, y1 + 6)]:
        kerb(s, box, False)
    props.front_wall(x1 - x0 + 16, (STAIRS[0] - x0 - 20, STAIRS[1] - x0 + 36)).stand(s, x0 - 8, y1 + 1, .5)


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
    props.moon_stairs(x1 - x0).stand(s, x0, FLOOR[3] + 2, .1)
    for cx in (x0 - 12, x1 + 12):
        props.pillar(40, 12, 35 + cx % 2).stand(s, cx - 22, 482, .8)
        props.moon_orb().stand(s, cx - 17, 455, .9)
    props.moon_gate().stand(s, (x0 + x1) // 2 - 82, 448, .5)      # nobody leaves this way, and it has to look like it


def banks(s):
    """Rocks and islets in the pool, east, west and south."""
    for x, y, rx, ry in [(14, 236, 24, 22), (34, 254, 13, 11), (6, 412, 22, 20), (30, 330, 25, 10), (946, 224, 23, 24), (924, 246, 12, 11), (956, 408, 24, 21), (930, 330, 25, 10),
                         (150, 528, 20, 14), (262, 536, 27, 16), (706, 534, 24, 15), (820, 526, 19, 13), (330, 512, 11, 8), (636, 514, 12, 9)]:
        rock = props.islet(rx, ry, int(x + y))
        rock.stand(s, int(x - rock.w / 2), int(y - rock.h + 3), .5)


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
    rock = props.islet(32, 14, 300 + flip)
    rock.stand(s, int(root[0] - rock.w / 2), int(root[1] + 17 - rock.h), .5)
    s.meadow(np.hypot((s.xx - root[0]) / 28, (s.yy - root[1] + 2) / 8) < 1, .6)
    props.tree_trunk(flip).stand(s, root[0] - (52 if flip > 0 else 98), root[1] - 126, 1)
    # Blossom on the tips of the branches. It belongs to the painting: in front it would hide the mage in the corner.
    s.foliage([(x + 12 * flip, y - 1, 20, 13), (x + 30 * flip, y - 16, 20, 15)], "bloom", "bloom", .085, 1, .6, .5, .1)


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
        props.lantern().stand(s, x - 28, y - 92, .8)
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
    props.main(folder)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else str(HERE.parents[4] / "assets/rebirth/moonwell")
    main(out)
