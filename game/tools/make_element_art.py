#!/usr/bin/env python3
"""Draws the five element icons and the ground of the pools that spells leave.

    python3 game/tools/make_element_art.py          # needs numpy and Pillow
    -> game/assets/ui/elements/{fire,ice,lightning,earth,water}.png   16 x 16, for the HUD and the menu
    -> game/assets/vfx/mayhem/ground.png    five 16 x 16 tiles: water, ice, mud, embers, lava

The tiles repeat without a seam on all sides; items/mayhem_ground.gdshader cuts the pools from them.
"""
import os
import numpy as np
from PIL import Image

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")

# A dot is empty, 0 the ink outline, then from dark to light.
ICONS = {
    "fire": (("#2b0f2e", "#b5202f", "#ee4f1c", "#ff9a26", "#ffd84f", "#fffbd6"), """
        .......00.......
        ......0220......
        ......02220.....
        .....0222200....
        ..0..02232220...
        .020.022332220..
        .02200233322220.
        .022222333322210
        0222333343322210
        0223344444332210
        0223445544433210
        0123455555443210
        0123455555443110
        .01234555443110.
        ..011233332110..
        ....00000000....""".split()),
    "ice": (("#14204f", "#2f6fd0", "#4fa3f0", "#8fdcff", "#d8f8ff", "#ffffff"), """
        .......00.......
        ......0540......
        .00...0430...00.
        05400.0540.00340
        0454000430003430
        .04540054003430.
        ..045405403430..
        ...0454543430...
        ...0343432320...
        ..034303202320..
        .03430032002320.
        0343000210002320
        03300.0320.00220
        .00...0210...00.
        ......0210......
        .......00.......""".split()),
    "lightning": (("#33184f", "#c86a12", "#f7a81e", "#ffd93b", "#fff38a", "#ffffff"), """
        ........000000..
        .......0544430..
        ......0544430...
        .....0544430....
        ....0544430.....
        ...0544430000...
        ..054444443330..
        ..01233333320...
        ...000033320....
        .....033320.....
        ....033320......
        ....03320.......
        ...03320........
        ...0320.........
        ..0320..........
        ..000...........""".split()),
    "earth": (("#251535", "#5c3a4a", "#8f5a4c", "#c08455", "#e8b877", "#ffe9b8"), """
        ................
        ......00000.....
        ....005544300...
        ...05544433220..
        ..0544443332210.
        ..0444433321210.
        .05444333211210.
        .044433322122110
        0544333221222110
        0443302212221110
        0433330122211110
        0333322012211110
        .02222220111100.
        ..002222201100..
        ....000000000...
        ................""".split()),
    "water": (("#101f5a", "#1a4fc0", "#1f86ea", "#3fbcf6", "#93ecff", "#ffffff"), """
        .......00.......
        ......0440......
        ......0430......
        .....044330.....
        .....0433320....
        ....04433320....
        ...0443333220...
        ...0453333220...
        ..045533332220..
        ..045533332210..
        ..045333332210..
        ..043333322210..
        ..013332224210..
        ...0112244110...
        ....01111110....
        .....000000.....""".split()),
}


def rgb(code):
    return tuple(int(code[i:i + 2], 16) for i in (1, 3, 5))


def icon(name):
    colours, rows = ICONS[name]
    img = Image.new("RGBA", (16, 16))
    for y, row in enumerate(rows):
        assert len(row) == 16, (name, y, row)
        for x, bit in enumerate(row):
            if bit != ".":
                img.putpixel((x, y), rgb(colours[int(bit)]) + (255,))
    img.save(os.path.join(ASSETS, "ui", "elements", name + ".png"))


def cells(seed, n, stretch=1.0):
    """Distances to the nearest and second nearest of n points on a tile that wraps round."""
    points = np.random.default_rng(seed).uniform(0, 16, (n, 2))
    y, x = np.mgrid[0:16, 0:16] + 0.5
    near = []
    for px, py in points:
        dx, dy = np.abs(x - px), np.abs(y - py)
        near.append(np.hypot(np.minimum(dx, 16 - dx), np.minimum(dy, 16 - dy) * stretch))
    near = np.sort(near, 0)
    return near[0], near[1]


def shade(value, steps, colours):
    table = np.array([rgb(c) for c in colours], np.uint8)
    return table[np.digitize(value, steps)]


def ground():
    tiles = []
    a, b = cells(4, 4, 1.7)                 # water: bright threads between flat cells
    tiles.append(shade(b - a, (0.45, 1.1, 5.5), ("#c8fff6", "#5fe2ea", "#2cbcdc", "#25abd2")))
    a, b = cells(9, 3, 1.3)                 # ice: pale plates, white edges
    tiles.append(shade(b - a, (0.45, 1.2, 5.0), ("#f4ffff", "#b4ecff", "#86d6fb", "#74c6f4")))
    a, b = cells(16, 7, 1.6)                # mud: wet lumps
    tiles.append(shade(a, (1.0, 2.2, 3.6), ("#96694a", "#7a5140", "#643f38", "#4f2f32")))
    a, b = cells(21, 5, 1.2)                # embers: dark crust, glowing cracks
    tiles.append(shade(b - a, (0.45, 1.0, 4.0), ("#ff8a2a", "#c23a22", "#5c1a2a", "#421226")))
    a, b = cells(30, 4, 1.4)                # lava: the same the other way round
    tiles.append(shade(b - a, (0.5, 1.6, 4.4), ("#fff0a0", "#ffc03a", "#ff8420", "#ee5418")))
    Image.fromarray(np.hstack(tiles)).save(os.path.join(ASSETS, "vfx", "mayhem", "ground.png"))


if __name__ == "__main__":
    for element in ICONS:
        icon(element)
    ground()
