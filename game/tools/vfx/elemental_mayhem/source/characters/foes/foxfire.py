"""The blue fox fire that burns over the Fox Girl's open hand."""
import math

import numpy as np

TAU = 2 * math.pi


def V(*a):
    return np.array(a, float)


FLAME = [tuple(int(c[k:k + 2], 16) for k in (0, 2, 4)) for c in ("1a2a80", "1f5cd0", "34a4f0", "8ae8ff", "f4ffff")]


def light(picture, scene, p, see, t):
    """Fox fire over her open hand: a drop of light with a flickering tip, in five blues."""
    size = p.get("fire", 0.)
    if size < .15:
        return
    x, y, _ = see(scene.joints["palm-1"] * 1.4 - scene.joints["hand-1"] * .4 + V(0, 3.5, 0))
    x, y = round(float(x)), round(float(y))
    Y, X = np.mgrid[:picture.shape[0], :picture.shape[1]].astype(float)
    tall = 13.5 * size
    up = (y - Y) / tall
    lean = 1.6 * np.sin(TAU * 4 / 3 * t + up * 3.4) * np.clip(up, 0, 1)
    half = 4.4 * size * np.where(up < .28, np.sqrt(np.clip(1 - ((up - .28) / .36) ** 2, 0, 1)), np.clip(1 - (up - .28) / .74, 0, 1) ** 1.15)
    half += .7 * np.sin(up * 11 - 2 * TAU * 4 / 3 * t) * (up > .3) * (half > .5)
    edge = np.abs(X - x - lean) / np.maximum(half, .01)
    core = 1 - np.hypot((X - x - lean * .5) / (4.4 * size), (up - .24) / .62)
    on = (edge < 1) & (up > -.10) & (up < 1.02) & (half > .4)
    step = np.digitize(core, [.02, .30, .55, .76])
    for i, c in enumerate(FLAME):
        g = on & (step == i)
        picture[g, :3], picture[g, 3] = c, 255
