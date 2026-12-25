"""A foe on Kiana's own figure: her body, cloth and hair engine (../fighter/engine), with other clothes, another drawn head and extra parts.

dress(foe) must run before anything is drawn. It sets the outfit, so one process draws one foe."""
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "fighter"), str(HERE.parent / "fighter/engine")]
import options  # noqa: E402,F401  sets up the threads first
import outfits  # noqa: E402

NEW = "fur tip dark".split()                                                 # materials Kiana does not have

FACES = []                                                               # her drawn heads: eyes open, eyes shut, in pain


def dress(outfit, locks, flick, loose, tie, heads, keep, still, shut=None, hurt=None):
    """Puts the foe's clothes, hair and drawn heads into the engine. shut: the heads again with their eyes closed, hurt: with a face in pain."""
    import solid
    for name in NEW:
        solid.MAT.setdefault(name, len(solid.MAT))
    outfits.O.clear()
    outfits.O.update(outfit)
    import body
    import ink
    if len(ink.WEIGHT) < len(solid.MAT):
        ink.WEIGHT = np.r_[ink.WEIGHT, np.ones(len(solid.MAT) - len(ink.WEIGHT))]
    body.HAIR, body.FLICK, body.LOOSE = locks, flick, loose
    body.TIE, body.SKULL = tie, (7., 7., 7.4)
    for view, draw in heads.items():
        ink.HEADS[view] = ink.HEADS[view, "dyed"] = draw()
        ink.KEEP[view] = (None, keep[view])
        ink.STILL[view] = still[view]
    FACES[:] = [(ink.HEADS, ink.SWING)] * 3
    for k, other in ((1, shut), (2, hurt)):
        if other:
            drawn = {view: draw() for view, draw in other.items()}
            FACES[k] = {**drawn, **{(view, "dyed"): a for view, a in drawn.items()}}, {}
    ink.OVER, ink.FRONT = 99, 24                                                    # from behind, too, the drawn head lies over the long hair
    return body, ink


# -- the picture ---------------------------------------------------------------------------------------------------
DIRS = {"south": 0, "east": 76, "north": 180, "west": 284}               # the sides are seen a little from the front
CELL = (176, 152, 26)                                                    # width, height, feet above the lower edge
SLANT = .40                                                              # how steeply the arena's floor is seen
TICK = 60                                                                # steps a second in which cloth and hair move


def camera(direction):
    from solid import Cam
    w, h, feet = CELL
    return Cam(DIRS[direction], 8., W=w, H=h, cx=w / 2, ground=h - feet, slant=SLANT)


def film(foe, clip, direction, only=None):
    """Every picture of one clip from one side. Hair and cloth run through the whole clip, so they come late and settle.

    A clip is dict(f=pose at a second, long=seconds, n=pictures, loop=, way=pixels a second she travels)."""
    import body
    import ink
    from solid import rot
    c = foe.CLIPS[clip]
    if direction in ("south", "north"):
        c = c.get("wide", c)                                             # what goes straight at us needs a pose of its own
    yaw, cam = DIRS[direction], camera(direction)
    w, h, feet = CELL
    n, loop, way = c["n"], c.get("loop", False), c.get("way", 0.)
    steps = round(c["long"] * TICK)
    want = {round(k * steps / n): k for k in range(n)}
    warm = steps * math.ceil(60 / steps) if loop else 40
    cloth = Loop(steps if loop else 0)
    out, spot, seen, go = [None] * n, None, None, 0.
    for i in range(-warm, steps):
        if i > max(only or want.values()) * steps / n + 1:
            break
        t = (i % steps if loop else max(i, 0)) / TICK
        p, base, turn = c["f"](t, yaw)
        p = dict(p, yaw=yaw + turn)
        go += (way if loop or i >= 0 else c.get("came", 0.)) / TICK
        cloth.place(base + np.array([0, 0, go]), turn)
        scene, hc = body.build(p, cloth)
        foe.parts(scene, hc, p, cloth, body)
        view = ink.faced(yaw + turn)
        at = cam(base + rot("y", turn) @ hc)[:2] - np.array(ink.KEEP[view][1])
        if spot is None or view != seen:
            spot = [round(float(q)) for q in at]
        spot = [a if abs(q - a) < .8 else round(float(q)) for a, q in zip(spot, at)]
        seen, k = view, want.get(i)
        if k is None or i < 0 or only is not None and k not in only:
            continue
        ink.HEADS, ink.SWING = FACES[int(p.get("shut", 0))]
        b = cam(base)
        out[k] = ink.picture(scene, hc, view, yaw=yaw + turn, W=w, H=h, cx=w / 2, ground=h - feet, slant=SLANT,
                             off=(b[0] - w / 2, b[1] - (h - feet)), spot=tuple(spot))
        foe.light(out[k], scene, p, lambda q, base=base, turn=turn: cam(base + rot("y", turn) @ q), t)
    return out


def Loop(length):
    """Her loose things; in a repeating clip their slow waves fit into it a whole number of times."""
    from draw import Loop as Fit
    return Fit(length)
